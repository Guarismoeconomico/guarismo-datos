#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/novedades.py — la BUSQUEDA de "novedades entre dos fechas" (D4). SOLO LECTURA.

Testigo de pegado: BUSCANOVEDADES.

QUE CONTESTA
    Dados dos dias (hora argentina), la lista de copias de archivos y de
    paginas que Guarismo guardo y tiene selladas en ese tramo, una por
    renglon, con lo que la hoja de novedades muestra de cada una. No abre
    ninguna copia: no hay valores.

    Contesta una de tres cosas:
      LISTA      los renglones del tramo (pueden ser cero).
      SIN_TRAMO  ese tramo no se puede pedir, o todavia no esta cerrado.
      SIN_HOJA   en el tramo hay algo para lo que la hoja no tiene texto
                 aprobado (los "casos sin texto"), o algo no cierra. Dice cual
                 es y no arma nada. Criterio de la 23.131-B: decir menos.

DE DONDE SALE CADA COSA (consultas 23.135-B a 23.141; los textos y las reglas
estan en el papel "textos de la hoja de novedades")
    · Que copias hay y de que dia son: de la CADENA de anclajes (las listas
      diarias selladas), recalculada contra los sellos publicados. Una copia
      es del tramo por la fecha y la hora de su NOMBRE, pasadas a hora
      argentina. Asi quien comprueba la hoja puede ver si le falta una.
    · Captura, direccion, tipo y ultima modificacion: del renglon del
      registro de descarga de la misma tanda (mismo modulo, misma fecha y
      corrida en el nombre), que figura con su huella en la cadena.
    · Copia anterior "con ese nombre": de la cadena sola, desde el anclaje
      inicial. La identidad es modulo + nombre sin fecha ni corrida +
      extension.

QUE ENTRA
    Objetos de boveda/indec/ y boveda/mecanicad/ que no son registros de
    descarga ni .sha256. Quedan afuera, por regla fija: boveda/bcra/,
    boveda/datosgob/, boveda/comtrade/, boveda/anclajes/ y boveda/semilla/
    (esta ultima, solo en el anclaje inicial). Otra carpeta en la cadena: no
    hay hoja hasta clasificarla.

COPIA ANTERIOR, PARA QUIEN REHAGA LA LISTA (la ventanilla)
    Las copias se ordenan por (lugar de su anclaje en la cadena, fecha y hora
    del nombre, clave) y la anterior de una copia es la ultima con su misma
    identidad en ese orden. Ademas se exige que ordenando solo por (fecha y
    hora del nombre, clave) de la misma anterior: si no, no hay hoja.

MOTIVOS DE "SIN_HOJA" QUE NO SON UNO DE LOS NUEVE CASOS DEL PAPEL
    Son de "decir menos", no tienen texto y no deberian pasar: un anclaje sin
    la forma conocida · el primer anclaje no arranca del principio · una
    carpeta sin clasificar · el mismo nombre en dos carpetas de un modulo ·
    algo con nombre del tramo listado despues del cierre · un registro que no
    es el que lista su anclaje · un registro que dice que guardo una copia que
    no es del tramo · el orden de la cadena y el de los nombres no coinciden ·
    un renglon sin direccion pedida, o con una direccion final que no se lee ·
    un renglon que no bajo nada y dice que cambio · un renglon del modulo
    INDEC con tipo.

EL TRAMO
    · El primer dia no puede ser anterior al 14-oct-2026 (primer dia con
      lista diaria sellada).
    · El ultimo dia tiene que estar CERRADO: tiene que haber en la cadena un
      anclaje cuyo `hasta` llegue al fin de ese dia (hora argentina) mas
      6 h 15 min, y el sello diario que lo cubre tiene que estar publicado
      con su .ots. Es el supuesto de siempre: una corrida no dura mas de 6
      horas y el reloj del almacen no se aparta mas de 15 minutos (23.92-A).
      Se mira el PRIMER anclaje que llega: si su sello no tiene .ots, el
      tramo no esta cerrado, aunque un anclaje posterior si lo tenga.
    · TODO se calcula con la cadena hasta ese anclaje de cierre, incluido. Lo
      que la cadena liste despues no cambia la respuesta de un tramo cerrado,
      salvo una cosa: si un anclaje posterior lista una copia o un registro
      con nombre del tramo, el supuesto se rompio y no hay hoja.

LO QUE ESTA BUSQUEDA NO PRUEBA (limite escrito, consulta 23.66)
    Que no haya nada guardado que ningun anclaje liste. Vale lo que lista la
    cadena.

EL LOG ES PUBLICO
    Todo lo que viene del almacen y se imprime pasa por _s(), que lo recorta
    y le saca los caracteres raros. No se imprime el texto de ningun error
    anotado en un registro. De una excepcion se imprime solo su tipo, salvo
    las de paquete.py (ErrorPaquete), que llevan un texto propio del motor.

USO
    python motor/novedades.py --desde=AAAA-MM-DD --hasta=AAAA-MM-DD
                              [--salida=archivo.json] [--raiz=carpeta_del_repo]

CODIGOS DE SALIDA
    0  LISTA
    1  no se pudo leer el almacen o los sellos, o la cadena no cierra
    2  parametros mal escritos, o faltan las credenciales de lectura
    3  SIN_TRAMO o SIN_HOJA: una respuesta legitima, sin lista
"""

import hashlib
import json
import logging
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indice import ARG, BUCKET_DEFAULT, PREFIJO_ANCLAJES, RAIZ_REPO, _leer, _utc, cliente_r2, listar  # noqa: E402
from paquete import AVISOS, INTERNO, ErrorPaquete, cadena_entera, leer_sellos  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

CORTE = date(2026, 10, 14)            # primer dia con lista diaria sellada
TOPE = 150                            # renglones por hoja (23.139-A); mas, dataset
CIERRE = timedelta(hours=6, minutes=15)
MODULOS = ("indec", "mecanicad")
AFUERA = ("bcra", "datosgob", "comtrade", "anclajes")   # lo de una API (23.136-A) y los propios anclajes
TIPOS = {"pagina": "pagina", "archivo": "archivo"}   # tipos de la mecanica D que entran
DIA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", re.ASCII)
HORA_ANCLAJE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\+00:00|Z)", re.ASCII)
RE_COPIA = re.compile(r"boveda/(indec|mecanicad)/\d{4}/\d{2}/([^/]+)_(\d{8}T\d{6}Z)_([^_/.]+)\.([^./]+)", re.ASCII)
RE_REGISTRO = re.compile(r"boveda/(indec|mecanicad)/manifiestos/\d{4}/\d{2}/manifiesto_(\d{8}T\d{6}Z)_([^_/.]+)\.json",
                         re.ASCII)
SHA = re.compile(r"[0-9a-f]{64}", re.ASCII)
# Una direccion va a la hoja "tal cual figura en el registro" (N11): puede traer espacios, si asi la escribio
# la fuente en su pagina (la captura anota el enlace como viene). Lo que no puede traer es un salto de linea
# ni otro caracter de control. El primer ensayo con el almacen real (1-ene-2027) freno aca, en un archivo de
# la SAGyP, cuando este control no admitia espacios.
DIRECCION = re.compile(r"https?://[^\s/\x00-\x1f\x7f-\x9f]+[^\x00-\x1f\x7f-\x9f\u2028\u2029]*")
# "La descarga termino en" (N11, precisada por la 23.146-B, 1-ene-2027): el segundo renglon sale solo si la
# direccion cambio de verdad. Un espacio no puede ir en una direccion (RFC 3986, seccion 2): quien la pide lo
# escribe %20, y el registro anota esa forma como direccion final. Es la misma direccion, no otra. La
# comparacion es estricta: solo iguala (1) un caracter que una direccion no admite con su codigo %XX,
# (2) las letras del codigo en mayuscula o minuscula y (3) el codigo de una letra, un numero o - . _ ~ con el
# caracter mismo (RFC 3986, 6.2.2). Cualquier otra diferencia (una barra, %2F contra /, mayusculas) cuenta
# como otra direccion y el renglon sale. El sitio (todo lo que va antes de la primera barra) tiene que ser
# identico letra por letra: ahi no se iguala nada. Y con una barra invertida nunca es la misma, porque no todos
# los programas la leen igual y podria esconder un desvio a otro sitio (hallazgo de la revision del 1-ene-2027).
_NO_RESERVADOS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
_ADMITIDOS = _NO_RESERVADOS | frozenset(":/?#[]@!$&'()*+,;=")
_HEXA = frozenset("0123456789ABCDEFabcdef")


def direccion_canonica(d):
    sale, i, n = [], 0, len(d)
    while i < n:
        c = d[i]
        if c == "%":
            if i + 2 < n and d[i + 1] in _HEXA and d[i + 2] in _HEXA:
                letra = chr(int(d[i + 1:i + 3], 16))
                sale.append(letra if letra in _NO_RESERVADOS else "%" + d[i + 1:i + 3].upper())
                i += 3
                continue
            sale.append("%25")
        elif c in _ADMITIDOS:
            sale.append(c)
        else:
            sale.append("".join("%%%02X" % b for b in c.encode("utf-8", "surrogatepass")))
        i += 1
    return "".join(sale)


_SITIO = re.compile(r"https?://[^/?#\\]*")


def misma_direccion(pedida, final):
    if pedida == final:
        return True
    if "\\" in pedida or "\\" in final:
        return False
    a, b = _SITIO.match(pedida), _SITIO.match(final)
    if not a or not b or a.group() != b.group():
        return False
    return direccion_canonica(pedida[a.end():]) == direccion_canonica(final[b.end():])


NUM = re.compile(r"[0-9]+", re.ASCII)
MESES = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
GMT = re.compile(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun), [0-9]{2} (" + "|".join(MESES) + r") [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT",
                 re.ASCII)
_RARO = re.compile(r"[^0-9A-Za-z_.,:;=()/ áéíóúñÁÉÍÓÚÑ-]")


logging.disable(logging.CRITICAL)     # las bibliotecas no escriben nada por su cuenta en el log


class SinHoja(Exception):
    """Una respuesta legitima sin lista: `resultado` SIN_TRAMO o SIN_HOJA."""

    def __init__(self, resultado, motivo, nombres=()):
        super().__init__(motivo)
        self.resultado, self.motivo, self.nombres = resultado, motivo, sorted(set(nombres))


def _s(v, largo=90):
    """Para imprimir algo que viene del almacen: recortado y sin caracteres raros."""
    return _RARO.sub("?", str(v))[:largo].replace("::", ": :")


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _iso(t):
    return t.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _dia(t):
    return t.astimezone(ARG).date()


def _hora_nombre(sello):
    try:
        return datetime.strptime(sello, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _hora_anclaje(t):
    if not isinstance(t, str) or not HORA_ANCLAJE.fullmatch(t):
        return None
    try:
        return _utc(t)
    except ValueError:
        return None


def _trae_interno(texto):
    """Como en medir_registros.py: un registro con un dato interno del almacen
    no puede viajar en un paquete."""
    host = urlsplit(os.getenv("R2_ENDPOINT") or "").hostname or ""
    propios = [host, host.split(".")[0] if host.endswith(".cloudflarestorage.com") else None,
               os.getenv("R2_ACCESS_KEY_ID"), os.getenv("R2_SECRET_ACCESS_KEY")]
    return bool(INTERNO.search(texto) or any(p and p.lower() in texto.lower() for p in propios))


# ---------------------------------------------------------------------------
# La cadena
# ---------------------------------------------------------------------------

def leer_anclaje(texto):
    """{"desde", "hasta", "generado", "objetos": [(clave, sha256, bytes)]} o
    None si el anclaje no tiene la forma que escribe anclar_boveda.py."""
    try:
        j = json.loads(texto)
        objetos, hasta, gen = j["objetos"], _hora_anclaje(j["hasta"]), _hora_anclaje(j["generado_utc"])
        desde = None if j["desde"] is None else _hora_anclaje(j["desde"])
        if (not isinstance(objetos, list) or isinstance(j["n_objetos"], bool) or len(objetos) != j["n_objetos"]
                or hasta is None or gen is None or (j["desde"] is not None and desde is None)):
            return None
        out = []
        for o in objetos:
            if (not isinstance(o["clave"], str) or not isinstance(o["sha256"], str) or not SHA.fullmatch(o["sha256"])
                    or isinstance(o["bytes"], bool) or not isinstance(o["bytes"], int) or o["bytes"] < 0
                    or _hora_anclaje(o["last_modified"]) is None):
                return None
            out.append((o["clave"], o["sha256"], o["bytes"]))
        return {"desde": desde, "hasta": hasta, "generado": gen, "objetos": out}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def sello_de_cada_anclaje(cadena, sellos):
    """{clave_del_anclaje: dia_del_sello}: el primer sello publicado cuya
    cadena lo incluye. Mismos cortes que paquete.cadena_entera."""
    out, previo, previo_t = {}, None, None
    for fecha in sorted(sellos):
        cab = sellos[fecha][1]
        if not cab or cab["hash_cadena"] == previo:
            continue
        cab_t = _utc(cab["capturado_en"])
        for gen, clave, _texto in cadena:
            if (previo_t is None or gen > previo_t) and gen <= cab_t:
                out[clave] = fecha
        previo, previo_t = cab["hash_cadena"], cab_t
    return out


def leer_cadena(s3, bucket, raiz):
    """[{"clave", "sello", "desde", "hasta", "objetos"}] de los anclajes que
    estan en la cadena sellada, en orden. ErrorPaquete si la cadena
    recalculada no llega a las cabezas de los sellos publicados."""
    sellos = leer_sellos(raiz)
    todos = []
    for clave in sorted(c for c in listar(s3, bucket, PREFIJO_ANCLAJES) if c.endswith(".json")):
        texto = _leer(s3, bucket, clave).decode("utf-8")
        gen = _hora_anclaje(json.loads(texto).get("generado_utc"))
        if gen is None:
            raise ErrorPaquete("anclaje sin generado_utc")
        todos.append((gen, clave, texto))
    todos.sort()
    del AVISOS[:]
    cadena = cadena_entera(todos, sellos)
    sello_de = sello_de_cada_anclaje(cadena, sellos)
    out = []
    for _gen, clave, texto in cadena:
        a = leer_anclaje(texto)
        if a is None:
            raise SinHoja("SIN_HOJA", "un anclaje de la cadena no tiene la forma conocida", [clave])
        if clave not in sello_de:       # de cinturon: con los mismos cortes que cadena_entera no pasa
            raise ErrorPaquete("un anclaje de la cadena no tiene sello")
        out.append(dict(a, clave=clave, sello=sello_de[clave]))
    return out


# ---------------------------------------------------------------------------
# La busqueda
# ---------------------------------------------------------------------------

def _clasificar(cadena):
    """Recorre la cadena y parte lo que lista. Devuelve (copias, registros):
      copias     {clave: {"modulo","nombre","sello","corrida","ext","sha256","bytes","anclaje"(indice),"t"}}
      registros  {(modulo, sello, corrida): {"clave","sha256","bytes","anclaje"(indice),"t"}}
    SinHoja si algo de la cadena no se puede clasificar (casos 4 y 8, y una
    carpeta que la hoja no conoce)."""
    copias, registros, vistas, nombres = {}, {}, {}, {}
    repetidas, saltos, no_encajan, carpetas, semilla_tarde, gemelos = [], [], [], [], [], []
    for i, a in enumerate(cadena):
        if i == 0 and a["desde"] is not None:
            raise SinHoja("SIN_HOJA", "el primer anclaje de la cadena no arranca desde el principio", [a["clave"]])
        if i > 0 and a["desde"] != cadena[i - 1]["hasta"]:
            saltos.append(a["clave"])
        for clave, sha, peso in a["objetos"]:
            if clave in vistas:
                repetidas.append(clave)
                continue
            vistas[clave] = i
            partes = clave.split("/")
            carpeta = partes[1] if len(partes) > 2 and partes[0] == "boveda" else ""
            if carpeta in AFUERA:
                continue
            if carpeta == "semilla":
                if i > 0:
                    semilla_tarde.append(clave)
                continue
            if carpeta not in MODULOS:
                carpetas.append(clave)
                continue
            if clave.endswith(".sha256"):
                continue
            mr, mc = RE_REGISTRO.fullmatch(clave), RE_COPIA.fullmatch(clave)
            nombre = (partes[1], partes[-1])
            if nombre in nombres:
                gemelos += [nombres[nombre], clave]
            nombres[nombre] = clave
            if mr and NUM.fullmatch(mr.group(3)) and _hora_nombre(mr.group(2)):
                registros[(mr.group(1), mr.group(2), mr.group(3))] = {
                    "clave": clave, "sha256": sha, "bytes": peso, "anclaje": i, "t": _hora_nombre(mr.group(2))}
            elif mc and NUM.fullmatch(mc.group(4)) and _hora_nombre(mc.group(3)):
                copias[clave] = {"modulo": mc.group(1), "nombre": mc.group(2), "sello": mc.group(3),
                                 "corrida": mc.group(4), "ext": mc.group(5), "sha256": sha, "bytes": peso,
                                 "anclaje": i, "t": _hora_nombre(mc.group(3))}
            else:
                no_encajan.append(clave)
    if repetidas:
        raise SinHoja("SIN_HOJA", "caso 8: una clave figura mas de una vez en la cadena", repetidas)
    if saltos:
        raise SinHoja("SIN_HOJA", "caso 8: un anclaje no arranca donde termino el anterior", saltos)
    if carpetas:
        raise SinHoja("SIN_HOJA", "la cadena lista una carpeta que la hoja no tiene clasificada", carpetas)
    if semilla_tarde:
        raise SinHoja("SIN_HOJA", "un anclaje diario lista boveda/semilla/, que la hoja no tiene clasificada",
                      semilla_tarde)
    if no_encajan:
        raise SinHoja("SIN_HOJA", "caso 4: un objeto de las dos carpetas no tiene el nombre esperado", no_encajan)
    if gemelos:
        raise SinHoja("SIN_HOJA", "caso 4: el mismo nombre en dos carpetas de un modulo", gemelos)
    return copias, registros


def _ultima_modificacion(e, clave):
    lm = e.get("last_modified")
    if lm is None or lm == "":
        return None
    try:
        m = GMT.fullmatch(lm) if isinstance(lm, str) else None
        if not m:
            raise ValueError
        return _iso(datetime(int(lm[12:16]), MESES.index(m.group(2)) + 1, int(lm[5:7]), int(lm[17:19]), int(lm[20:22]),
                             int(lm[23:25]), tzinfo=timezone.utc))
    except Exception:
        raise SinHoja("SIN_HOJA", "caso 9: una ultima modificacion no se lee como fecha GMT", [clave]) from None


def novedades(leer, cadena_toda, desde, hasta, ots):
    """El resultado LISTA. `leer(clave)` devuelve los bytes de un objeto;
    `ots(dia)` dice si sellos/<dia>.json.ots existe. SinHoja si no hay lista."""
    if hasta < desde:
        raise SinHoja("SIN_TRAMO", "el ultimo dia es anterior al primero")
    if desde < CORTE:
        raise SinHoja("SIN_TRAMO", f"el primer dia no puede ser anterior al {CORTE.isoformat()}")

    # ---- el cierre ----------------------------------------------------
    try:
        limite = datetime.combine(hasta + timedelta(days=1), datetime.min.time(), ARG) + CIERRE
    except OverflowError:
        raise SinHoja("SIN_TRAMO", "el ultimo dia todavia no esta cerrado: falta el anclaje de la noche siguiente, "
                                   "o su sello diario") from None
    n_cierre = next((i for i, a in enumerate(cadena_toda) if a["hasta"] >= limite), None)
    if n_cierre is None:
        raise SinHoja("SIN_TRAMO", "el ultimo dia todavia no esta cerrado: falta el anclaje de la noche siguiente, "
                                   "o su sello diario")
    cierre = cadena_toda[n_cierre]
    if not ots(cierre["sello"]):
        raise SinHoja("SIN_TRAMO", "el sello diario del anclaje de cierre todavia no tiene su .ots")
    cadena = cadena_toda[:n_cierre + 1]

    def en_tramo(t):
        return desde <= _dia(t) <= hasta

    copias, registros = _clasificar(cadena)

    # Lo que la cadena lista DESPUES del cierre con nombre del tramo rompe el supuesto.
    tarde = []
    for a in cadena_toda[n_cierre + 1:]:
        for clave, _sha, _peso in a["objetos"]:
            m = RE_REGISTRO.fullmatch(clave) or RE_COPIA.fullmatch(clave)
            if not m or clave.endswith(".sha256"):
                continue
            t = _hora_nombre(m.group(2) if RE_REGISTRO.fullmatch(clave) else m.group(3))
            if t is None or en_tramo(t):
                tarde.append(clave)
    if tarde:
        raise SinHoja("SIN_HOJA", "un anclaje posterior al cierre lista algo con nombre del tramo", tarde)

    del_tramo = {c: v for c, v in copias.items() if en_tramo(v["t"])}
    reg_tramo = {k: v for k, v in registros.items() if en_tramo(v["t"])}

    # ---- los registros del tramo, todos (casos 2, 3, 5 y 9) -----------
    por_objeto, leidos = defaultdict(list), 0
    for (modulo, sello, corrida), r in sorted(reg_tramo.items()):
        crudo = leer(r["clave"])
        if len(crudo) != r["bytes"] or hashlib.sha256(crudo).hexdigest() != r["sha256"]:
            raise SinHoja("SIN_HOJA", "un registro del tramo no tiene la huella o el tamano que lista su anclaje",
                          [r["clave"]])
        try:
            texto = crudo.decode("utf-8")
            entradas = json.loads(texto)["entradas"]
            if not isinstance(entradas, list):
                raise ValueError
        except Exception:
            raise SinHoja("SIN_HOJA", "caso 2: un registro del tramo no se puede leer", [r["clave"]]) from None
        if _trae_interno(texto):
            raise SinHoja("SIN_HOJA", "caso 2: un registro del tramo trae un dato interno del almacen", [r["clave"]])
        leidos += 1
        for e in entradas:
            if not isinstance(e, dict):
                raise SinHoja("SIN_HOJA", "caso 3: un renglon de un registro no es un objeto", [r["clave"]])
            if modulo == "indec" and "tipo" in e:
                raise SinHoja("SIN_HOJA", "caso 3: un renglon del modulo INDEC con tipo", [r["clave"]])
            if e.get("retroceso_por_error"):
                raise SinHoja("SIN_HOJA", "caso 9: un renglon con retroceso_por_error", [r["clave"]])
            tipo = e.get("tipo") if modulo == "mecanicad" else None
            if tipo == "pagina_sin_listado":
                raise SinHoja("SIN_HOJA", "caso 3: una pagina guardada sin su listado (pagina_sin_listado)",
                              [r["clave"]])
            if "cambio" in e and not isinstance(e["cambio"], bool):
                raise SinHoja("SIN_HOJA", "caso 3: un renglon con un cambio que no es si o no", [r["clave"]])
            if "error" in e or (modulo == "mecanicad" and tipo == "etiqueta_no_resuelta"):
                if e.get("cambio") is True:
                    raise SinHoja("SIN_HOJA", "caso 3: un renglon que no bajo nada y dice que cambio", [r["clave"]])
                continue                    # una descarga fallida (N8) o una etiqueta sin resolver: no bajo nada
            if modulo == "mecanicad":
                if tipo is None:
                    raise SinHoja("SIN_HOJA", "caso 9: un renglon de la mecanica D sin tipo", [r["clave"]])
                if not isinstance(tipo, str) or tipo not in TIPOS:
                    raise SinHoja("SIN_HOJA", "caso 3: un renglon de un tipo que la hoja no conoce", [r["clave"]])
            if e.get("cambio") is True:
                obj = e.get("objeto")
                if not isinstance(obj, str) or obj not in copias:
                    raise SinHoja("SIN_HOJA", "caso 5: un renglon con cambio nombra un objeto que la cadena no lista "
                                              "como copia", [r["clave"]])
                por_objeto[obj].append((modulo, sello, corrida, e))

    ajenos = [o for o in por_objeto if o not in del_tramo]
    if ajenos:
        raise SinHoja("SIN_HOJA", "un registro del tramo dice que guardo una copia que no es del tramo", ajenos)

    # ---- copia anterior con ese nombre (casos 6 y orden) ----------------
    anterior, ultima, ultima_por_nombre = {}, {}, {}
    for clave, v in sorted(copias.items(), key=lambda x: (x[1]["anclaje"], x[1]["t"], x[0])):
        ident = (v["modulo"], v["nombre"], v["ext"])
        anterior[clave] = ultima.get(ident)
        ultima[ident] = clave
    desorden = []
    for clave, v in sorted(copias.items(), key=lambda x: (x[1]["t"], x[0])):
        ident = (v["modulo"], v["nombre"], v["ext"])
        if clave in del_tramo and ultima_por_nombre.get(ident) != anterior[clave]:
            desorden.append(clave)
        ultima_por_nombre[ident] = clave
    if desorden:
        raise SinHoja("SIN_HOJA", "el orden de la cadena y el de los nombres no dan la misma copia anterior", desorden)

    # ---- un renglon por copia (casos 1, 6, 7 y 9) -----------------------
    renglones, sin_casar, iguales, otro_dia, sin_ots = [], [], [], [], []
    for clave, v in del_tramo.items():
        tanda = (v["modulo"], v["sello"], v["corrida"])
        suyos = por_objeto.get(clave, [])
        if tanda not in reg_tramo or len(suyos) != 1 or suyos[0][:3] != tanda:
            sin_casar.append(clave)
            continue
        e = suyos[0][3]
        if e.get("sha256") != v["sha256"] or isinstance(e.get("bytes"), bool) or e.get("bytes") != v["bytes"]:
            sin_casar.append(clave)
            continue
        ant = anterior[clave]
        if ant is not None and copias[ant]["sha256"] == v["sha256"]:
            iguales.append(clave)
            continue
        cap = None
        try:
            cap = _utc(e.get("capturado_utc"))
        except (ValueError, TypeError):
            pass
        if cap is None or _dia(cap) != _dia(v["t"]):
            otro_dia.append(clave)
            continue
        url = e.get("url")
        if not isinstance(url, str) or not re.match(r"https?://[^\s/]", url):
            raise SinHoja("SIN_HOJA", "un renglon del tramo no tiene una direccion pedida", [clave])
        if not DIRECCION.fullmatch(url):
            raise SinHoja("SIN_HOJA", "un renglon del tramo tiene una direccion pedida con un salto de linea u otro "
                                      "caracter de control", [clave])
        final = e.get("url_final")
        if final is not None and not (isinstance(final, str) and DIRECCION.fullmatch(final)):
            raise SinHoja("SIN_HOJA", "un renglon del tramo tiene una direccion final que no se lee", [clave])
        reg = reg_tramo[tanda]
        s_copia, s_reg = cadena[v["anclaje"]]["sello"], cadena[reg["anclaje"]]["sello"]
        sin_ots.extend(d for d in (s_copia, s_reg) if not ots(d))
        renglones.append({
            "capturado_utc": _iso(cap),
            "tipo": TIPOS[e["tipo"]] if v["modulo"] == "mecanicad" else "archivo",
            "direccion": url,
            "direccion_final": final if final and not misma_direccion(url, final) else None,
            "direccion_final_misma": final if final and final != url and misma_direccion(url, final) else None,
            "copia": clave.rsplit("/", 1)[-1],
            "objeto": clave,
            "bytes": v["bytes"],
            "sha256": v["sha256"],
            "ultima_modificacion_utc": _ultima_modificacion(e, clave),
            "copia_anterior": ant.rsplit("/", 1)[-1] if ant else None,
            "sello_copia": s_copia,
            "anclaje_copia": cadena[v["anclaje"]]["clave"],
            "registro": reg["clave"],
            "sello_registro": s_reg,
            "anclaje_registro": cadena[reg["anclaje"]]["clave"],
        })
    if sin_casar:
        raise SinHoja("SIN_HOJA", "caso 1: una copia del tramo no casa con un renglon del registro de su tanda",
                      sin_casar)
    if iguales:
        raise SinHoja("SIN_HOJA", "caso 6: una copia con la misma huella que su copia anterior con ese nombre", iguales)
    if otro_dia:
        raise SinHoja("SIN_HOJA", "caso 7: el dia del nombre de una copia no es el de su captura", otro_dia)
    if sin_ots:
        raise SinHoja("SIN_TRAMO", "un sello diario del tramo todavia no tiene su .ots", sin_ots)
    renglones.sort(key=lambda r: (r["capturado_utc"], r["copia"]))

    # ---- dias sin el registro de alguna de las dos tandas (N9) -----------
    con_registro = defaultdict(set)
    for (modulo, _s1, _c), r in reg_tramo.items():
        con_registro[_dia(r["t"])].add(modulo)
    dias_sin, d = [], desde
    while d <= hasta:
        if len(con_registro[d]) < len(MODULOS):
            dias_sin.append(d.isoformat())
        d += timedelta(days=1)

    return {
        "tipo": "novedades",
        "resultado": "LISTA",
        "desde": desde.isoformat(),
        "hasta": hasta.isoformat(),
        "n": len(renglones),
        "tope": TOPE,
        "va_en_archivo": len(renglones) > TOPE,       # N7: mas de 150 van en novedades.csv
        "renglones": renglones,
        "dias_sin_registro_de_una_tanda": dias_sin,
        "registros_leidos": leidos,
        "cierre": {"anclaje": cierre["clave"], "hasta": _iso(cierre["hasta"]), "sello": cierre["sello"]},
        "anclajes_hasta_el_cierre": len(cadena),
        "primer_anclaje": cadena[0]["clave"],
    }


# ---------------------------------------------------------------------------
# La linea de comandos
# ---------------------------------------------------------------------------

def _parametros(argv):
    args, vistos = {}, set()
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--desde", "--hasta", "--salida", "--raiz"):
            return None, "parametro desconocido"
        if k[2:] in vistos:
            return None, f"{k} esta repetido"
        vistos.add(k[2:])
        args[k[2:]] = v.strip()
    for k in ("desde", "hasta"):
        try:
            if not DIA.fullmatch(args.get(k) or ""):
                raise ValueError
            args[k] = date.fromisoformat(args[k])
        except ValueError:
            return None, f"--{k}=AAAA-MM-DD"
    return args, None


def _imprimir(r):
    print(f"\n▸ LISTA · del {r['desde']} al {r['hasta']} · {r['n']} copias"
          + (f" · mas de {TOPE}: van en archivo" if r["va_en_archivo"] else ""))
    print(f"   cadena hasta el cierre: {r['anclajes_hasta_el_cierre']} anclajes · "
          f"cierre {_s(r['cierre']['anclaje'].rsplit('/', 1)[-1])} (hasta {r['cierre']['hasta']}, "
          f"sello {r['cierre']['sello']})")
    print(f"   registros de descarga del tramo, leidos y con su huella: {r['registros_leidos']}")
    print(f"   dias sin el registro de alguna de las dos tandas: "
          f"{', '.join(r['dias_sin_registro_de_una_tanda']) or 'ninguno'}")
    por_dia, cuenta = defaultdict(lambda: [0, 0]), defaultdict(int)
    cuenta["la descarga termino en otra direccion"] += 0        # que salga el renglon aunque sea cero
    for x in r["renglones"]:
        d = _dia(_utc(x["capturado_utc"])).isoformat()
        por_dia[d][0 if x["tipo"] == "archivo" else 1] += 1
        cuenta["modulo indec" if x["objeto"].startswith("boveda/indec/") else "mecanica D"] += 1
        cuenta["archivo" if x["tipo"] == "archivo" else "pagina"] += 1
        cuenta["primera copia con ese nombre" if x["copia_anterior"] is None else "ya habia una con ese nombre"] += 1
        cuenta["con ultima modificacion" if x["ultima_modificacion_utc"] else "sin dato de ultima modificacion"] += 1
        if x["direccion_final"]:
            cuenta["la descarga termino en otra direccion"] += 1
        if x["direccion_final_misma"]:
            cuenta["final: la misma direccion, con codigos"] += 1
        if " " in x["direccion"]:
            cuenta["direccion pedida con espacios"] += 1
        elif re.search(r"\s", x["direccion"]):
            cuenta["direccion pedida con otro blanco"] += 1
    for k in sorted(cuenta):
        print(f"   {k:<40} {cuenta[k]:>5}")
    print(f"   dias con copias: {len(por_dia)}")
    for d in sorted(por_dia):
        print(f"      {d}  archivos {por_dia[d][0]:>3} · paginas {por_dia[d][1]:>3}")
    ver = r["renglones"] if r["n"] <= 12 else r["renglones"][:6] + r["renglones"][-3:]
    for x in ver:
        print(f"   · {x['capturado_utc']} · {x['tipo']:<7} · {_s(x['copia'], 110)}")
        print(f"       {x['bytes']} bytes · {x['sha256'][:12]}… · sello {x['sello_copia']} / {x['sello_registro']} · "
              f"anterior: {_s(x['copia_anterior'], 110) if x['copia_anterior'] else '(primera con ese nombre)'}")
        print(f"       ultima modificacion: {x['ultima_modificacion_utc'] or 'sin dato'} · {_s(x['direccion'], 140)}")
        if x["direccion_final"]:
            print(f"       la descarga termino en: {_s(x['direccion_final'], 140)}")
    if r["n"] > 12:
        print(f"   (se muestran 9 de {r['n']} renglones: los 6 primeros y los 3 ultimos)")


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · novedades entre dos fechas (busqueda) · SOLO LECTURA")
    print("=" * 66)
    args, por_que = _parametros(argv)
    if args is None:
        print(f"✗ parametros: {por_que}")
        print("   --desde=AAAA-MM-DD --hasta=AAAA-MM-DD [--salida=archivo] [--raiz=carpeta]")
        return 2
    bucket, raiz = os.getenv("R2_BUCKET") or BUCKET_DEFAULT, args.get("raiz") or RAIZ_REPO
    try:
        s3 = cliente_r2()
    except Exception as e:
        print(f"✗ no pude armar el cliente del almacen: {type(e).__name__}")
        return 1
    if s3 is None:
        print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
        return 2
    # Los errores van sin su texto: puede traer el host de R2, y el log es publico.
    try:
        try:
            cadena = leer_cadena(s3, bucket, raiz)
        except SinHoja:
            raise
        except ErrorPaquete as e:
            print(f"✗ la cadena de anclajes no cierra contra los sellos publicados: {_s(e, 160)}")
            return 1
        except Exception as e:
            print(f"✗ no pude leer la cadena de anclajes o los sellos: {type(e).__name__}")
            return 1
        print(f"   cadena sellada: {len(cadena)} anclajes · ultimo sello que la cubre: {cadena[-1]['sello']}"
              if cadena else "   cadena sellada: 0 anclajes")
        for aviso in AVISOS:
            print(f"   ⚠ {_s(aviso, 200)}")
        try:
            r = novedades(lambda clave: _leer(s3, bucket, clave), cadena, args["desde"], args["hasta"],
                          lambda dia: os.path.isfile(os.path.join(raiz, "sellos", f"{dia}.json.ots")))
        except SinHoja:
            raise
        except Exception as e:
            print(f"✗ no pude leer un registro del tramo: {type(e).__name__}. No se entrega ninguna lista.")
            return 1
    except SinHoja as e:
        r = {"tipo": "novedades", "resultado": e.resultado, "desde": args["desde"].isoformat(),
             "hasta": args["hasta"].isoformat(), "motivo": e.motivo, "cuantos": len(e.nombres)}
        print(f"\n▸ {e.resultado} · del {r['desde']} al {r['hasta']}")
        print(f"   {e.motivo}" + (f" ({len(e.nombres)})" if e.nombres else ""))
        for n in e.nombres[:20]:
            print(f"      ⚠ {_s(n, 200)}")
        if len(e.nombres) > 20:
            print(f"      … y {len(e.nombres) - 20} mas")
        print("   No se entrega ninguna lista.")
    else:
        _imprimir(r)
    texto = _canon(r)
    print(f"\n   sha256 del resultado: {hashlib.sha256(texto.encode('utf-8')).hexdigest()}")
    if args.get("salida"):
        try:
            with open(args["salida"], "w", encoding="utf-8") as f:
                f.write(texto + "\n")
        except OSError as e:
            print(f"✗ no pude escribir la salida: {type(e).__name__}")
            return 1
        print(f"   resultado en {_s(args['salida'])}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0 if r["resultado"] == "LISTA" else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
