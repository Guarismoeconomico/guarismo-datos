#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
medir_revisiones.py — Medicion HACIA ATRAS de los valores que cambiaron de una
foto a otra despues de vistos por primera vez (los cambio la fuente, o fallo
la captura: ver LIMITES). SOLO LECTURA. No escribe un byte en R2, ni en
Supabase, ni en ningun lado. Testigo: REVISIONMETRO.

POR QUE EXISTE (28-dic-2026)
    medir_bcra.py y medir_datosgob.py se escribieron para las guardias: miran
    series que se achican. De las revisiones dicen poco: el del BCRA cuenta
    DIAS con algun cambio (no valores, ni de cuanto), y el de datos.gob
    mezcla la revision con la captura fallida (valores vacios, la fuente
    sirviendo una version vieja). Este script mide una sola cosa, igual para
    las dos fuentes: por cada serie, cuantos valores cambiaron despues de
    vistos por primera vez, cuando, de cuanto, y de que tipo fue el cambio.

    ES UNA MEDICION, NO UN VEREDICTO. No clasifica series ni decide nada:
    imprime los numeros y los ejemplos para mirarlos.

QUE MIRA, POR CADA SERIE (fotos en orden de sello)
    Una foto NO SE USA si la serie vino con error, degradada o con 0 puntos
    (se cuenta aparte). En las que se usan, cada valor se compara contra el
    ULTIMO VALOR NO VACIO que tuvo esa misma fecha:
      · redondeo   -> cambio relativo <= UMBRAL_REDONDEO (ruido de la
                      representacion del numero: no es una revision)
      · REVISION   -> cambio mayor, a un valor que esa fecha no tuvo en
                      NINGUNA FOTO ANTERIOR
      · vuelta     -> cambio mayor, a un valor que esa fecha YA habia tenido
                      en una foto anterior (la fuente sirvio una version
                      anterior, o deshizo)
      · vaciado    -> tenia valor y viene vacio (null)
      · relleno    -> la ultima vez que vino estaba vacia y ahora trae valor
      · texto      -> alguno de los dos no es un numero y son distintos
    Ademas: fechas nuevas, fechas que dejan de venir (quitadas) y que
    reaparecen; que tan atras llega cada revision (posicion contando desde el
    ultimo punto de la serie); las fotos donde cambia casi toda la historia
    de una vez; y "primera contra ultima": cuantas fechas terminan con un
    valor distinto del primero que se les vio.

    Y tres mediciones cortas, de la misma pasada:
      · CATALOGO DEL BCRA: por variable, cuantas fechas distintas se le vieron
        como ultimo dato y cuantas veces cambio el valor de una misma fecha.
        Mas una busqueda de palabras en las descripciones (BUSCAR_EN_CATALOGO).
      · ANCLAJES: que trae cada lista sellada de la noche (campos, cuantos
        objetos, de que modulo) y si alguna clave figura en mas de una.
      · INVENTARIO: cuantos objetos y cuanto pesan por modulo, y cuantas
        ediciones hay guardadas de cada archivo.

LIMITES (leerlos antes de usar un numero)
    · Solo se ve lo que cambio ENTRE dos fotos. Lo que la fuente cambio y
      deshizo entre una foto y la siguiente no existe para esta medicion.
    · Una foto por dia: "cambio en la foto del dia D" no es "la fuente lo
      cambio el dia D".
    · Lo anterior a la primera foto no se mide.
    · REVISION NO PRUEBA QUE LA FUENTE HAYA REVISADO. Quiere decir solo
      "valor que esa fecha no tuvo en ninguna foto anterior". Una captura
      fallida, o la fuente sirviendo una copia vieja (anterior a la primera
      foto), dan lo mismo: REVISION ese dia y vuelta cuando se normaliza.
      El script no las distingue: hay que mirar las vueltas.
    · Las fotos anteriores a las guardias de serie degradada se usan tal como
      se archivaron: una serie recortada o con vacios guardada como OK
      aparece aca como quitadas/reaparecen o vaciados/rellenos.
    · Una foto ilegible se saltea (se avisa): lo que cambio ese dia aparece en
      la foto siguiente. Una serie que no vino en una foto figura "ausente".
    · Las fechas se cortan a 10 caracteres (AAAA-MM-DD). Si una serie trajera
      dos puntos el mismo dia queda el ultimo, y se avisa "fechas repetidas".
    · El umbral de redondeo es RELATIVO: en valores de 1e9 o mas, un cambio de
      una unidad cae en "redondeo"; y de 0 a cualquier valor es siempre un
      cambio (relativo 1). El redondeo se cuenta aparte, no se esconde.
    · Un cambio hacia o desde un valor que no es numero cuenta como "texto",
      no como REVISION, aunque el numero de antes y el de despues difieran.
    · "Primera contra ultima" compara el primer y el ultimo valor NO VACIO:
      una fecha que termino vacia o quitada no cuenta ahi.
    · INVENTARIO cuenta OBJETOS GUARDADOS con el mismo nombre, no contenidos
      distintos: una copia re-subida igual (estado perdido, backfill) o una
      pagina "_sin_listado" cuentan como una edicion mas. Lo que no lleva
      sello en el nombre (privadas, corridas locales) va a "otro formato".
    · Con pocos casos, un patron es una hipotesis.

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  medicion terminada (haya o no revisiones: es informacion, no error)
    1  no se pudo leer R2 o no hay ninguna foto
    2  faltan variables de entorno
"""

import datetime as dt
import gzip
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections import Counter

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

BUCKET_DEFAULT = "guarismo-crudo"
PREFIJO = "boveda/"
PREFIJO_ANCLAJES = "boveda/anclajes/"
FUENTES = (("bcra", "boveda/bcra/"), ("datosgob", "boveda/datosgob/"))

UMBRAL_REDONDEO = 1e-9     # cambio relativo hasta aca = ruido del numero
PARTE_HISTORIA = 0.9       # "toda la historia": revisadas >= 90% de las comunes
MINIMO_HISTORIA = 12       # ...y por lo menos 12 fechas en comun
TOPE_EVENTOS = 14          # cuantas fotos con cambios se listan por serie
TOPE_CATALOGO = 30         # cuantas variables del catalogo se listan
TOPE_EDICIONES = 90        # cuantos archivos con ediciones se listan por modulo
BALDES = ((1e-6, "hasta 1e-6"), (1e-4, "hasta 1e-4"), (1e-2, "hasta 1%"),
          (float("inf"), "mas de 1%"))
BUSCAR_EN_CATALOGO = ("banda", "piso", "techo")

_RE_EDICION = re.compile(r"^(.*?)_(\d{8}T\d{6}Z)(?:_\d+)?\.([A-Za-z0-9.]+)$")


# ---------------------------------------------------------------------------
# R2: solo listar y leer
# ---------------------------------------------------------------------------

class SoloLectura:
    """Envuelve el cliente de R2 y deja pasar UNICAMENTE listar y leer. Todo
    lo que no sea list_objects_v2 o get_object no existe para este script."""

    def __init__(self, s3):
        self._listar = s3.list_objects_v2
        self._leer = s3.get_object

    def listar(self, bucket, prefijo):
        """{clave: (bytes, last_modified o None)} de todo el prefijo."""
        objetos, token = {}, None
        while True:
            args = {"Bucket": bucket, "Prefix": prefijo}
            if token:
                args["ContinuationToken"] = token
            r = self._listar(**args)
            for o in r.get("Contents") or []:
                objetos[o["Key"]] = (int(o.get("Size") or 0), o.get("LastModified"))
            if not r.get("IsTruncated"):
                break
            token = r.get("NextContinuationToken")
        return objetos

    def leer(self, bucket, clave):
        return self._leer(Bucket=bucket, Key=clave)["Body"].read()


def cliente_r2():
    import boto3
    from botocore.config import Config

    endpoint = os.getenv("R2_ENDPOINT")
    key = os.getenv("R2_ACCESS_KEY_ID")
    secret = os.getenv("R2_SECRET_ACCESS_KEY")
    if not (endpoint and key and secret):
        return None
    return boto3.client(
        "s3",
        endpoint_url=endpoint.rstrip("/"),
        aws_access_key_id=key,
        aws_secret_access_key=secret,
        region_name="auto",
        config=Config(signature_version="s3v4",
                      retries={"max_attempts": 5, "mode": "standard"}),
    )


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _sello(clave):
    """'…/snapshot_20261014T221540Z_38646309882.ndjson.gz' -> '20261014T221540Z'."""
    nombre = clave.rsplit("/", 1)[-1]
    m = re.search(r"(\d{8}T\d{6}Z)", nombre)
    return m.group(1) if m else ""


def _dia_arg(sello):
    """Dia de la foto en hora argentina (UTC-3, sin horario de verano)."""
    try:
        t = dt.datetime.strptime(sello, "%Y%m%dT%H%M%SZ") - dt.timedelta(hours=3)
        return t.strftime("%Y-%m-%d")
    except Exception:
        return sello or "?"


def _es_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x


def _norm(texto):
    t = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def comparar(antes, ahora):
    """Que paso entre dos valores NO VACIOS de una misma fecha.
    Devuelve None (iguales), ("redondeo", rel), ("cambio", rel) o ("texto", None)."""
    if _es_numero(antes) and _es_numero(ahora):
        if antes == ahora:
            return None
        base = max(abs(antes), abs(ahora))
        rel = abs(ahora - antes) / base if base > 0 else float("inf")
        return ("redondeo", rel) if rel <= UMBRAL_REDONDEO else ("cambio", rel)
    if antes == ahora or (antes != antes and ahora != ahora):   # NaN contra NaN
        return None
    return ("texto", None)


def _balde(rel):
    for tope, nombre in BALDES:
        if rel <= tope:
            return nombre
    return BALDES[-1][1]


def _rango(fechas):
    if not fechas:
        return "—"
    return fechas[0] if len(fechas) == 1 else f"{fechas[0]}…{fechas[-1]}"


def _g(x):
    return "—" if x is None else f"{x:.3g}"


# ---------------------------------------------------------------------------
# Lectura de una foto
# ---------------------------------------------------------------------------

def _sidecar(r2, bucket, clave, cuerpo, claves):
    if clave + ".sha256" not in claves:
        return "sin sidecar"
    sha = hashlib.sha256(cuerpo).hexdigest()
    txt = r2.leer(bucket, clave + ".sha256")
    declarado = txt.decode("utf-8", "replace").split()[0] if txt.strip() else ""
    return "ok" if declarado == sha else f"NO COINCIDE (sidecar {declarado[:12]}… · objeto {sha[:12]}…)"


def _punto(p):
    """Un punto de cualquiera de las dos fuentes -> (fecha, valor, forma).
    datos.gob: [fecha, valor]. BCRA: {"fecha": …, "valor": …}. Si el punto
    del BCRA trae otras claves, el valor es el texto de todas ellas."""
    if isinstance(p, (list, tuple)):
        if len(p) < 2 or p[0] in (None, ""):
            return None
        return str(p[0])[:10], p[1], "lista"
    if isinstance(p, dict):
        if p.get("fecha") in (None, ""):
            return None
        resto = {k: v for k, v in p.items() if k != "fecha"}
        forma = "dict:" + ",".join(sorted(resto))
        if list(resto) == ["valor"]:
            return str(p["fecha"])[:10], resto["valor"], forma
        if not resto or all(v is None for v in resto.values()):
            return str(p["fecha"])[:10], None, forma
        return str(p["fecha"])[:10], json.dumps(resto, sort_keys=True, default=str), forma
    return None


def leer_foto(r2, bucket, clave, claves):
    """Devuelve (series, catalogo, estado_sidecar).
    series:   {serie: {"usable": bool, "motivo": str, "mapa": {fecha: valor},
               "repetidas": n, "formas": Counter}}
    catalogo: {idVariable: fila} (solo el BCRA; vacio si no trae o vino con error)."""
    cuerpo = r2.leer(bucket, clave)
    estado = _sidecar(r2, bucket, clave, cuerpo, claves)
    series, catalogo = {}, {}
    # split("\n") y no splitlines(): el que escribe corta SOLO con "\n", y
    # splitlines() tambien corta en U+2028, U+0085 y otros que el JSON deja
    # pasar sin escapar adentro de un texto (una descripcion, por ejemplo).
    for linea in gzip.decompress(cuerpo).decode("utf-8").split("\n"):
        if not linea.strip():
            continue
        f = json.loads(linea)
        if not isinstance(f, dict) or f.get("_manifiesto"):
            continue
        if f.get("tipo") == "catalogo":
            if not f.get("error") and isinstance(f.get("idVariable"), (int, str)):
                catalogo[f["idVariable"]] = f
            continue
        if not f.get("serie"):
            continue
        puntos = f.get("puntos")
        no_lista = puntos is not None and not isinstance(puntos, list)
        mapa, repetidas, formas, malos = {}, 0, Counter(), 0
        for p in ([] if no_lista or puntos is None else puntos):
            r = _punto(p)
            if r is None:
                malos += 1
                continue
            fecha, valor, forma = r
            formas[forma] += 1
            if fecha in mapa:
                repetidas += 1
            mapa[fecha] = valor
        if f.get("degradada"):
            usable, motivo = False, "degradada"
        elif f.get("error"):
            usable, motivo = False, "error"
        elif no_lista:
            usable, motivo = False, "'puntos' no es una lista"
        elif not mapa and malos:
            usable, motivo = False, "todos los puntos ilegibles"
        elif not mapa:
            usable, motivo = False, "0 puntos sin error"
        else:
            usable, motivo = True, ""
        series[str(f["serie"])] = {"usable": usable, "motivo": motivo, "mapa": mapa,
                                   "repetidas": repetidas, "formas": formas, "malos": malos}
    return series, catalogo, estado


# ---------------------------------------------------------------------------
# La medicion de una serie
# ---------------------------------------------------------------------------

def nuevo_estado():
    return {
        "fotos": 0, "no_usadas": Counter(), "primera": None, "ultima": None,
        "ult": {},          # fecha -> ultimo valor no vacio
        "primero": {},      # fecha -> primer valor no vacio
        "vistos": {},       # fecha -> valores distintos que tuvo (solo si cambio)
        "todas": set(),     # toda fecha vista alguna vez
        "vacias": set(),    # fechas que vinieron vacias la ultima vez que vinieron
        "ausente": 0,       # fotos leidas donde la serie no vino (lo pone medir_fuente)
        "prev": None,       # mapa crudo de la foto usada anterior
        "n": Counter(),     # totales por tipo de cambio
        "baldes": Counter(),
        "fechas_revisadas": set(),
        "eventos": [],      # una entrada por foto con algun cambio
        "historia": [],     # dias en que cambio casi toda la historia
        "hondo": Counter(), # que tan atras: "ultimos 3", "4 a 12", "13 o mas"
        "mas_vieja": None, "max_rel": None, "ej_max": None,
        "repetidas": 0, "malos": 0, "formas": Counter(),
    }


def _hondura(pos_desde_el_final):
    if pos_desde_el_final < 3:
        return "ultimos 3"
    if pos_desde_el_final < 12:
        return "4 a 12"
    return "13 o mas"


def medir_foto(e, sello, s):
    """Suma una foto de una serie al estado e."""
    if not s["usable"]:
        e["no_usadas"][s["motivo"]] += 1
        return
    mapa = s["mapa"]
    e["fotos"] += 1
    e["repetidas"] += s["repetidas"]
    e["malos"] += s["malos"]
    e["formas"].update(s["formas"])
    dia = _dia_arg(sello)
    if e["primera"] is None:
        e["primera"] = dia
    e["ultima"] = dia

    primera_foto = e["prev"] is None
    prev = e["prev"] or {}
    ev = {"dia": dia, "nuevas": 0, "quitadas": 0, "reaparecen": 0, "vaciados": 0,
          "rellenos": 0, "redondeo": 0, "revision": [], "vuelta": [], "texto": [],
          "max_rel": None, "ejemplos": []}
    comunes = 0
    orden = None

    for fecha, valor in mapa.items():
        vista = fecha in e["todas"]
        if not vista:
            e["todas"].add(fecha)
            if not primera_foto:
                ev["nuevas"] += 1
        elif fecha not in prev:
            ev["reaparecen"] += 1
        # vaciado y relleno van contra la ULTIMA VEZ QUE LA FECHA VINO, no
        # contra la foto de ayer: si en el medio la fecha falto (una foto
        # recortada), el vaciado y su relleno se tienen que contar igual.
        if valor is None:
            if fecha not in e["vacias"]:
                e["vacias"].add(fecha)
                if fecha in e["ult"]:
                    ev["vaciados"] += 1
            continue
        if fecha in e["vacias"]:
            e["vacias"].discard(fecha)
            ev["rellenos"] += 1
        if fecha not in e["ult"]:
            e["ult"][fecha] = valor
            e["primero"][fecha] = valor
            continue
        antes = e["ult"][fecha]
        comunes += 1
        c = comparar(antes, valor)
        if c is None:
            continue
        tipo, rel = c
        e["ult"][fecha] = valor
        if tipo == "redondeo":
            ev["redondeo"] += 1
            continue
        vistos = e["vistos"].setdefault(fecha, [antes])
        ya = False
        for v in vistos:
            cv = comparar(v, valor)
            if cv is None or cv[0] == "redondeo":
                ya = True
                break
        if not ya:
            vistos.append(valor)
        if tipo == "texto":
            ev["texto"].append(fecha)
            if len(ev["ejemplos"]) < 3:
                ev["ejemplos"].append(f"{fecha} {antes!r}→{valor!r}")
            continue
        if ya:
            ev["vuelta"].append(fecha)
            continue
        ev["revision"].append(fecha)
        e["fechas_revisadas"].add(fecha)
        e["baldes"][_balde(rel)] += 1
        if ev["max_rel"] is None or rel > ev["max_rel"]:
            ev["max_rel"] = rel
        if e["max_rel"] is None or rel > e["max_rel"]:
            e["max_rel"] = rel
            e["ej_max"] = f"{fecha} {antes!r}→{valor!r} (foto del {dia})"
        if e["mas_vieja"] is None or fecha < e["mas_vieja"]:
            e["mas_vieja"] = fecha
        if orden is None:
            fechas = sorted(mapa)
            orden = {f: len(fechas) - 1 - i for i, f in enumerate(fechas)}
        e["hondo"][_hondura(orden[fecha])] += 1
        ev["ejemplos"].append((fecha, antes, valor))

    if not primera_foto:
        ev["quitadas"] = sum(1 for f in prev if f not in mapa)

    e["n"]["nuevas"] += ev["nuevas"]
    e["n"]["quitadas"] += ev["quitadas"]
    e["n"]["reaparecen"] += ev["reaparecen"]
    e["n"]["vaciados"] += ev["vaciados"]
    e["n"]["rellenos"] += ev["rellenos"]
    e["n"]["redondeo"] += ev["redondeo"]
    e["n"]["revision"] += len(ev["revision"])
    e["n"]["vuelta"] += len(ev["vuelta"])
    e["n"]["texto"] += len(ev["texto"])
    if ev["revision"]:
        e["n"]["fotos_con_revision"] += 1
    if ev["vuelta"]:
        e["n"]["fotos_con_vuelta"] += 1
    if (len(ev["revision"]) >= MINIMO_HISTORIA
            and len(ev["revision"]) >= PARTE_HISTORIA * comunes):
        e["historia"].append(dia)

    if (ev["revision"] or ev["vuelta"] or ev["texto"] or ev["vaciados"]
            or ev["rellenos"] or ev["quitadas"] or ev["reaparecen"]):
        # de los ejemplos numericos, tres: el primero, el del medio y el ultimo
        numericos = sorted(x for x in ev["ejemplos"] if isinstance(x, tuple))
        textos = [x for x in ev["ejemplos"] if isinstance(x, str)]
        if numericos:
            idx = sorted({0, len(numericos) // 2, len(numericos) - 1})
            textos = [f"{numericos[i][0]} {numericos[i][1]!r}→{numericos[i][2]!r}"
                      for i in idx] + textos
        ev["ejemplos"] = textos[:4]
        ev["revision"] = sorted(ev["revision"])
        ev["vuelta"] = sorted(ev["vuelta"])
        ev["texto"] = sorted(ev["texto"])
        e["eventos"].append(ev)
    e["prev"] = mapa


def primera_contra_ultima(e):
    """Cuantas fechas terminan con un valor distinto del primero que tuvieron."""
    distintas, max_rel, texto = 0, None, 0
    for fecha, v0 in e["primero"].items():
        c = comparar(v0, e["ult"].get(fecha, v0))
        if c is None or c[0] == "redondeo":
            continue
        if c[0] == "texto":
            texto += 1
            continue
        distintas += 1
        if max_rel is None or c[1] > max_rel:
            max_rel = c[1]
    return distintas, max_rel, texto


# ---------------------------------------------------------------------------
# Impresion de las series
# ---------------------------------------------------------------------------

def imprimir_serie(nombre, e):
    n = e["n"]
    no = sum(e["no_usadas"].values())
    print(f"▸ {nombre}")
    print(f"      fotos usadas {e['fotos']} ({e['primera']} … {e['ultima']})"
          + (f" · no usadas {no}: " + ", ".join(f"{k} ×{v}" for k, v in sorted(e['no_usadas'].items())) if no else "")
          + (f" · ausente ×{e['ausente']}" if e["ausente"] else "")
          + f" · fechas vistas {len(e['todas'])}")
    if (e["repetidas"] or e["malos"] or len(e["formas"]) > 1
            or any(f not in ("lista", "dict:valor") for f in e["formas"])):
        print(f"      ⚠ forma de los puntos: {dict(e['formas'])} · fechas repetidas {e['repetidas']} · puntos ilegibles {e['malos']}")
    if e["fotos"] == 0:
        print("      sin ninguna foto usable: no se mide")
        return
    d, mr, tx = primera_contra_ultima(e)
    print(f"      REVISIONES {n['revision']} en {len(e['fechas_revisadas'])} fecha(s), "
          f"{n['fotos_con_revision']} foto(s) · vueltas {n['vuelta']} en {n['fotos_con_vuelta']} foto(s)"
          f" · redondeo {n['redondeo']} · texto {n['texto']}")
    print(f"      vaciados {n['vaciados']} · rellenos {n['rellenos']} · fechas nuevas {n['nuevas']}"
          f" · quitadas {n['quitadas']} · reaparecen {n['reaparecen']}")
    if n["revision"]:
        versiones = max(len(v) for v in e["vistos"].values()) if e["vistos"] else 1
        print("      tamaño: " + " · ".join(f"{nombre_b} {e['baldes'][nombre_b]}" for _, nombre_b in BALDES)
              + f" · mayor {_g(e['max_rel'])}: {e['ej_max']}")
        print("      que tan atras (posicion desde el ultimo punto): "
              + " · ".join(f"{k} {e['hondo'][k]}" for k in ("ultimos 3", "4 a 12", "13 o mas"))
              + f" · fecha mas vieja revisada {e['mas_vieja']} · hasta {versiones} valores distintos para una fecha")
    print(f"      primera contra ultima: {d} fecha(s) terminan distinto de como se vieron por primera vez"
          + (f" (mayor {_g(mr)})" if d else "") + (f" · {tx} por texto" if tx else ""))
    if e["historia"]:
        print(f"      ⚑ casi toda la historia cambio de una vez en {len(e['historia'])} foto(s): {', '.join(e['historia'])}")
    for ev in e["eventos"][:TOPE_EVENTOS]:
        partes = []
        if ev["revision"]:
            partes.append(f"{len(ev['revision'])} revision(es) ({_rango(ev['revision'])}) mayor {_g(ev['max_rel'])}")
        if ev["vuelta"]:
            partes.append(f"{len(ev['vuelta'])} vuelta(s) ({_rango(ev['vuelta'])})")
        if ev["texto"]:
            partes.append(f"{len(ev['texto'])} por texto ({_rango(ev['texto'])})")
        if ev["vaciados"]:
            partes.append(f"{ev['vaciados']} vaciado(s)")
        if ev["rellenos"]:
            partes.append(f"{ev['rellenos']} relleno(s)")
        if ev["quitadas"]:
            partes.append(f"{ev['quitadas']} quitada(s)")
        if ev["reaparecen"]:
            partes.append(f"{ev['reaparecen']} reaparecen")
        if ev["nuevas"]:
            partes.append(f"+{ev['nuevas']} nuevas")
        print(f"         {ev['dia']}  " + " · ".join(partes))
        if ev["ejemplos"]:
            print("                     ej.: " + " · ".join(ev["ejemplos"]))
    if len(e["eventos"]) > TOPE_EVENTOS:
        print(f"         … y {len(e['eventos']) - TOPE_EVENTOS} foto(s) mas con cambios")


def imprimir_tabla(filas):
    print()
    print("=" * 118)
    print("  TABLA · una linea por serie · SOLO LECTURA · es medicion, no veredicto")
    print("=" * 118)
    print(f"  {'fuente':<9}{'serie':<28}{'fotos':>6}{'fechas':>8}{'revis.':>8}{'en fechas':>10}"
          f"{'fotos c/rev':>12}{'vueltas':>8}{'vaciados':>9}{'1a≠ult':>8}{'mayor':>9}  mas vieja")
    for fuente, nombre, e in filas:
        if e["fotos"] == 0:
            print(f"  {fuente:<9}{nombre:<28}{0:>6}  sin fotos usables")
            continue
        d, mr, _ = primera_contra_ultima(e)
        n = e["n"]
        marca = "  ⚑ historia" if e["historia"] else ""
        print(f"  {fuente:<9}{nombre:<28}{e['fotos']:>6}{len(e['todas']):>8}{n['revision']:>8}"
              f"{len(e['fechas_revisadas']):>10}{n['fotos_con_revision']:>12}{n['vuelta']:>8}"
              f"{n['vaciados']:>9}{d:>8}{_g(e['max_rel']):>9}  {e['mas_vieja'] or '—'}{marca}")
    con = [x for x in filas if x[2]["n"]["revision"]]
    print(f"  {len(filas)} series · con alguna REVISION: {len(con)} · sin ninguna: {len(filas) - len(con)}")


# ---------------------------------------------------------------------------
# Catalogo del BCRA
# ---------------------------------------------------------------------------

def medir_catalogo(cat, dia, catalogo):
    for idv, f in catalogo.items():
        fecha = f.get("ultFechaInformada")
        valor = f.get("ultValorInformado")
        v = cat.setdefault(idv, {"desc": f.get("descripcion"), "fechas": {}, "cambios": [], "dias": 0})
        v["desc"] = f.get("descripcion") or v["desc"]
        v["dias"] += 1
        if fecha in (None, ""):
            continue
        fecha = str(fecha)[:10]
        if fecha not in v["fechas"]:
            v["fechas"][fecha] = valor
            continue
        antes = v["fechas"][fecha]
        if antes is None or valor is None:
            if valor is not None:
                v["fechas"][fecha] = valor
            continue
        c = comparar(antes, valor)
        if c is None or c[0] == "redondeo":
            continue
        v["cambios"].append((dia, fecha, antes, valor))
        v["fechas"][fecha] = valor


def imprimir_catalogo(cat, n_fotos, ultimo):
    print()
    print("=" * 66)
    print("  CATALOGO DEL BCRA · el ultimo dato de cada variable, foto a foto")
    print("=" * 66)
    if not cat:
        print("   ninguna foto trajo el catalogo")
        return
    con = sorted((v for v in cat.values() if v["cambios"]), key=lambda v: -len(v["cambios"]))
    una = sum(1 for v in cat.values() if len(v["fechas"]) <= 1)
    print(f"   {len(cat)} variables en {n_fotos} foto(s) con catalogo")
    print(f"   variables a las que se les vio UNA sola fecha (o ninguna): {una}")
    # un cero de abajo vale solo si estos dos son chicos: si el campo de la
    # fecha o el del valor no vinieran (o cambiaran de nombre), no se midio.
    sin_fecha = sum(1 for v in cat.values() if not v["fechas"])
    sin_valor = sum(1 for v in cat.values() if v["fechas"] and all(x is None for x in v["fechas"].values()))
    print(f"   variables sin ninguna fecha leida (ultFechaInformada): {sin_fecha}"
          f" · con fecha y sin ningun valor leido (ultValorInformado): {sin_valor}")
    print(f"   variables donde el valor de una misma fecha cambio alguna vez: {len(con)}")
    for v in con[:TOPE_CATALOGO]:
        dia, fecha, a, b = v["cambios"][-1]
        print(f"      {len(v['cambios']):>4} cambio(s) · {len(v['fechas']):>4} fechas · {str(v['desc'])[:70]}")
        print(f"            ultimo: foto del {dia}, fecha {fecha}: {a!r}→{b!r}")
    if len(con) > TOPE_CATALOGO:
        print(f"      … y {len(con) - TOPE_CATALOGO} variable(s) mas")
    print()
    print(f"   BUSQUEDA en las descripciones de la ultima foto con catalogo: {', '.join(BUSCAR_EN_CATALOGO)}")
    hallados = [(idv, f) for idv, f in sorted(ultimo.items(), key=lambda x: str(x[0]))
                if any(p in _norm(f.get("descripcion")) for p in BUSCAR_EN_CATALOGO)]
    if not hallados:
        print("      ninguna descripcion las trae")
    for idv, f in hallados[:60]:
        print(f"      id {idv} · {str(f.get('descripcion'))[:90]} · categoria {f.get('categoria')!r}"
              f" · ultimo {f.get('ultFechaInformada')} = {f.get('ultValorInformado')!r}")
    if len(hallados) > 60:
        print(f"      … y {len(hallados) - 60} mas")
    categorias = Counter(str(f.get("categoria")) for f in ultimo.values())
    print("   categorias: " + " · ".join(f"{k} ×{n}" for k, n in categorias.most_common(12)))


# ---------------------------------------------------------------------------
# Anclajes e inventario
# ---------------------------------------------------------------------------

def _modulo(clave):
    partes = clave.split("/")
    return partes[1] if len(partes) > 2 else "(raiz)"


def medir_anclajes(r2, bucket, objetos):
    print()
    print("=" * 66)
    print("  ANCLAJES · que trae la lista sellada de cada noche")
    print("=" * 66)
    claves = sorted((c for c in objetos if c.startswith(PREFIJO_ANCLAJES) and c.endswith(".json")),
                    key=_sello)
    if not claves:
        print("   no hay anclajes")
        return
    por_tipo, por_modulo, veces, malos = Counter(), Counter(), Counter(), []
    campos_raiz, campos_obj, dias = Counter(), Counter(), []
    ultimo, con_obs, ilegibles = None, 0, 0
    for clave in claves:
        nombre = clave.rsplit("/", 1)[-1]
        try:
            cuerpo = r2.leer(bucket, clave)
            estado = _sidecar(r2, bucket, clave, cuerpo, objetos)
            a = json.loads(cuerpo.decode("utf-8"))
            if not isinstance(a, dict):
                raise ValueError("el JSON no es un objeto")
        except Exception as e:
            malos.append(f"{nombre}: ILEGIBLE ({type(e).__name__})")
            con_obs += 1
            ilegibles += 1
            continue
        obs = [] if estado == "ok" else [estado]
        objs = a.get("objetos")
        if not isinstance(objs, list):
            if objs is not None:
                obs.append(f"'objetos' no es una lista ({type(objs).__name__})")
            objs = []
        if a.get("n_objetos") != len(objs):
            obs.append(f"n_objetos {a.get('n_objetos')} y trae {len(objs)}")
        por_tipo[str(a.get("tipo"))] += 1
        campos_raiz.update(a.keys())
        raros, aca, dobles = 0, set(), 0
        for o in objs:
            if isinstance(o, dict) and isinstance(o.get("clave"), str):
                campos_obj.update(o.keys())
                por_modulo[(str(a.get("tipo")), _modulo(o["clave"]))] += 1
                if o["clave"] in aca:       # dos veces en la MISMA lista no es "en mas de un anclaje"
                    dobles += 1
                else:
                    aca.add(o["clave"])
                    veces[o["clave"]] += 1
            else:
                raros += 1
        if raros:
            obs.append(f"{raros} objeto(s) de la lista sin clave legible")
        if dobles:
            obs.append(f"{dobles} clave(s) repetida(s) dentro de la misma lista")
        if obs:
            con_obs += 1
            malos += [f"{nombre}: {x}" for x in obs]
        dias.append((_dia_arg(_sello(clave)), str(a.get("tipo")), len(objs)))
        ultimo = (clave, a, objs)
    if dias:
        print(f"   {len(claves)} anclajes · {dias[0][0]} … {dias[-1][0]} · por tipo: "
              + " · ".join(f"{k} ×{n}" for k, n in por_tipo.items()))
    else:
        print(f"   {len(claves)} anclajes · no se pudo leer ninguno")
    print(f"   integridad: {len(claves) - con_obs}/{len(claves)} sin observaciones")
    for m in malos:
        print(f"      ⚠ {m}")
    if not dias:
        return
    print("   campos del anclaje: " + ", ".join(sorted(campos_raiz)))
    print("   campos de cada objeto: " + ", ".join(f"{k} ×{n}" for k, n in sorted(campos_obj.items())))
    repetidas = sum(1 for n in veces.values() if n > 1)
    print(f"   claves distintas ancladas: {len(veces)} · claves que figuran en mas de un anclaje: {repetidas}")
    for tipo in sorted({t for t, _ in por_modulo}):
        print(f"   objetos por modulo ({tipo}): "
              + " · ".join(f"{m} {n}" for (t, m), n in sorted(por_modulo.items()) if t == tipo))
    faltan = sorted(c for c in objetos
                    if not c.startswith(PREFIJO_ANCLAJES) and c not in veces)
    print(f"   objetos de la boveda que no figuran en ningun anclaje: {len(faltan)}"
          " (lo guardado despues del ultimo anclaje es esperable)"
          + (f" · OJO: {ilegibles} anclaje(s) ilegible(s), lo que listan cuenta aca como no anclado" if ilegibles else ""))
    for c in faltan[:8]:
        print(f"      {c}")
    dias_n = Counter(d for d, _, _ in dias)
    print("   dias con mas de un anclaje: "
          + (", ".join(f"{d} ×{n}" for d, n in sorted(dias_n.items()) if n > 1) or "ninguno"))
    if ultimo:
        clave, a, objs = ultimo
        print(f"   el ultimo: {clave} · tipo {a.get('tipo')} · desde {a.get('desde')} · hasta {a.get('hasta')}"
              f" · {len(objs)} objetos. Muestra:")
        for o in objs[:6]:
            print(f"      {json.dumps(o, ensure_ascii=False, default=str)[:200]}")


def medir_inventario(objetos):
    print()
    print("=" * 66)
    print("  INVENTARIO · lo que hay bajo boveda/")
    print("=" * 66)
    por_modulo = {}
    for clave, (peso, _) in objetos.items():
        m = por_modulo.setdefault(_modulo(clave), [0, 0, 0])
        if clave.endswith(".sha256"):
            m[2] += 1
        else:
            m[0] += 1
            m[1] += peso
    total = sum(m[0] for m in por_modulo.values())
    mb = sum(m[1] for m in por_modulo.values()) / 1024 / 1024
    print(f"   {total} objetos · {mb:.1f} MB (sin contar los .sha256)")
    for nombre, (n, peso, side) in sorted(por_modulo.items()):
        print(f"      {nombre:<14}{n:>6} objetos {peso / 1024 / 1024:>9.1f} MB · {side} .sha256")

    aparte = {"bcra", "datosgob", "comtrade", "anclajes", "(raiz)"}
    for modulo in sorted(m for m in por_modulo if m not in aparte):
        ediciones = {}
        sin_patron = 0
        for clave in objetos:
            if _modulo(clave) != modulo or clave.endswith(".sha256") or "/manifiestos/" in clave:
                continue
            m = _RE_EDICION.match(clave.rsplit("/", 1)[-1])
            if not m:
                sin_patron += 1
                continue
            ediciones.setdefault(m.group(1), []).append(m.group(2))
        varias = sorted(((k, sorted(v)) for k, v in ediciones.items() if len(v) > 1),
                        key=lambda x: (-len(x[1]), x[0]))
        print()
        print(f"▸ {modulo}: {len(ediciones)} archivos distintos · {len(varias)} con mas de una edicion guardada"
              + (f" · {sin_patron} objetos con otro formato de nombre" if sin_patron else ""))
        for nombre, sellos in varias[:TOPE_EDICIONES]:
            print(f"      {len(sellos):>4} ediciones · {nombre[:58]:<58} {_dia_arg(sellos[0])} … {_dia_arg(sellos[-1])}")
        if len(varias) > TOPE_EDICIONES:
            print(f"      … y {len(varias) - TOPE_EDICIONES} archivo(s) mas con varias ediciones")


# ---------------------------------------------------------------------------
# Principal
# ---------------------------------------------------------------------------

def medir_fuente(r2, bucket, fuente, prefijo, objetos, cat, ultimo_cat):
    """Recorre las fotos de una fuente. Devuelve ({serie: estado}, integridad)."""
    fotos = sorted((c for c in objetos if c.startswith(prefijo) and c.endswith(".ndjson.gz")
                    and c.rsplit("/", 1)[-1].startswith("snapshot_")), key=_sello)
    print()
    print("=" * 66)
    print(f"  {fuente.upper()} · valores que cambiaron despues de vistos")
    print("=" * 66)
    if not fotos:
        print(f"   no hay fotos bajo {prefijo}")
        return {}, 0, 0
    mb = sum(objetos[c][0] for c in fotos) / 1024 / 1024
    print(f"   {len(fotos)} fotos · {_sello(fotos[0])} … {_sello(fotos[-1])} · {mb:.1f} MB")
    estados, malos, n_cat, leidas = {}, [], 0, 0
    for clave in fotos:
        sello = _sello(clave)
        try:
            series, catalogo, estado = leer_foto(r2, bucket, clave, objetos)
        except Exception as e:
            malos.append(f"{clave.rsplit('/', 1)[-1]}: ILEGIBLE ({type(e).__name__}: {e})")
            continue
        leidas += 1
        if estado != "ok":
            malos.append(f"{clave.rsplit('/', 1)[-1]}: {estado}")
        for nombre, s in series.items():
            medir_foto(estados.setdefault(nombre, nuevo_estado()), sello, s)
        if catalogo:
            n_cat += 1
            medir_catalogo(cat, _dia_arg(sello), catalogo)
            ultimo_cat.clear()
            ultimo_cat.update(catalogo)
    print(f"   integridad: {len(fotos) - len(malos)}/{len(fotos)} con sidecar que coincide")
    for m in malos:
        print(f"      ⚠ {m}")
    print()
    for nombre in sorted(estados):
        e = estados[nombre]
        e["ausente"] = leidas - e["fotos"] - sum(e["no_usadas"].values())
        imprimir_serie(nombre, e)
    return estados, n_cat, len(fotos)


def main(r2=None):
    print("=" * 66)
    print("  GUARISMO — REVISIONMETRO · valores que cambiaron despues de vistos")
    print("  SOLO LECTURA")
    print("=" * 66)
    if r2 is None:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        r2 = SoloLectura(s3)
    bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
    print(f"   bucket {bucket} · redondeo: cambio relativo hasta {UMBRAL_REDONDEO:g}"
          f" · toda la historia: {PARTE_HISTORIA:.0%} de las fechas en comun, minimo {MINIMO_HISTORIA}")
    try:
        objetos = r2.listar(bucket, PREFIJO)
    except Exception as e:
        print(f"✗ no pude listar {bucket}/{PREFIJO}: {type(e).__name__}: {e}")
        return 1

    filas, cat, ultimo_cat, n_cat, hubo, n_fotos = [], {}, {}, 0, False, 0
    for fuente, prefijo in FUENTES:
        estados, nc, nf = medir_fuente(r2, bucket, fuente, prefijo, objetos, cat, ultimo_cat)
        n_cat += nc
        n_fotos += nf
        hubo = hubo or bool(estados)
        filas += [(fuente, nombre, estados[nombre]) for nombre in sorted(estados)]
    if not hubo:
        if n_fotos:
            print(f"✗ hay {n_fotos} foto(s) bajo {bucket}/{PREFIJO} y no se pudo leer ninguna serie (ver los ⚠ de arriba)")
        else:
            print(f"✗ no hay ninguna foto bajo {bucket}/{PREFIJO}")
        return 1

    imprimir_tabla(filas)
    imprimir_catalogo(cat, n_cat, ultimo_cat)
    try:
        medir_anclajes(r2, bucket, objetos)
    except Exception as e:
        print(f"   ✗ no pude medir los anclajes: {type(e).__name__}: {e}")
    medir_inventario(objetos)

    print()
    print("  COMO LEERLO")
    print("   · REVISION = en una foto, una fecha ya vista vino con un valor que no habia tenido en ninguna foto anterior.")
    print("     NO prueba que la fuente haya revisado: una captura fallida o una copia vieja de la fuente dan lo mismo.")
    print("   · vuelta = volvio un valor que ya habia tenido en una foto anterior: mirar si coincide con una captura fallida,")
    print("     y si la REVISION de antes fue en realidad la ida de esa misma falla.")
    print("   · Las fotos anteriores a las guardias de serie degradada se usan tal como se archivaron.")
    print("   · Solo se ve lo que cambio entre dos fotos; una foto por dia. Lo anterior a la primera foto no se mide.")
    print("  SOLO LECTURA: no se escribio nada en ningun lado.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main())
