#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
medir_registros.py — Barrido de los REGISTROS DE DESCARGA (los "manifiestos")
de boveda/indec/ y boveda/mecanicad/, y de como casa cada copia guardada con
su renglon. SOLO LECTURA. No escribe un byte en R2, ni en Supabase, ni en
ningun lado. Testigo: REGISTROMETRO.

POR QUE EXISTE (31-dic-2026)
    La hoja de novedades (D4, consultas 23.135 a 23.141) arma cada renglon con
    la lista sellada (los anclajes) MAS el registro de descarga de esa tanda.
    Los registros del modulo INDEC se vieron de verdad (9, en un paquete). Los
    de la mecanica D se leyeron SOLO EN EL CODIGO. Este barrido mide los
    registros reales antes de escribir la plantilla.

    ES UNA MEDICION, NO UN VEREDICTO. No borra, no mueve ni marca nada: cuenta.

QUE HACE
    1. Lista todo lo que hay bajo boveda/ y lo parte: copias de los dos
       modulos, registros, .sha256, anclajes y lo demas.
    2. Lee todos los anclajes (la huella y el tamano de cada objeto sellado).
    3. Lee todos los registros de los dos modulos.
    4. Para cada copia busca el registro de su misma tanda (mismo modulo, misma
       fecha y corrida en el nombre) y cuenta los renglones con ese `objeto` y
       `cambio` verdadero. Tiene que haber exactamente uno, con la misma huella
       y el mismo tamano.
    5. De los renglones que casan cuenta que traen: tipo, direccion, ultima
       modificacion, criterio de cambio, direccion final.
    6. Cuenta los casos en que la hoja no saldria (ver el papel
       claude/GUARISMO-textos-hoja-de-novedades.md, "Casos sin texto").

LIMITES (leerlos antes de usar un numero)
    · NO IMPRIME el texto de ningun error anotado en un registro, ni el
      contenido de ningun registro: solo cuentas, nombres de campos, nombres de
      objetos y sitios (host) de las direcciones. El log de Actions es publico.
    · "Casa" compara contra la huella que lista el ANCLAJE. Una copia que
      todavia no esta en ningun anclaje (la de hoy) se compara solo por tamano
      contra el listado, y se cuenta aparte.
    · No abre ninguna copia: no comprueba que el contenido tenga esa huella
      (eso lo hacen la copia diaria y los otros medidores).
    · "Dato interno" usa la misma regla que motor/paquete.py
      (_controlar_interno). Dice CUANTOS registros no podrian viajar en un
      paquete publico y cuales; no dice que dato es.
    · La fecha "desde el 14-oct" es el dia del NOMBRE pasado a hora argentina.

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  barrido terminado (haya o no casos raros: es informacion)
    1  no se pudo listar R2 o no hay ningun objeto
    2  faltan variables de entorno
    3  el barrido se corto por un error inesperado (se imprime solo el tipo)
    4  medicion incompleta: no se leyo algun anclaje, o demasiados registros
"""

import datetime as dt
import email.utils
import hashlib
import json
import logging
import os
import re
import statistics
import sys
from collections import Counter, defaultdict
from urllib.parse import urlsplit

from medir_revisiones import BUCKET_DEFAULT, SoloLectura, cliente_r2

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

PREFIJO = "boveda/"
MODULOS = ("indec", "mecanicad")
CORTE = "2026-10-14"       # primer dia con lista diaria sellada (dia del nombre, hora argentina)
TOPE = 20                  # cuantos nombres se listan como mucho por caso
TIPOS_QUE_ENTRAN = {"pagina": "Pagina", "archivo": "Archivo"}

RE_COPIA = re.compile(r"^boveda/(indec|mecanicad)/\d{4}/\d{2}/([^/]+)_(\d{8}T\d{6}Z)_([^_/.]+)\.([^./]+)$")
RE_REGISTRO = re.compile(r"^boveda/(indec|mecanicad)/manifiestos/\d{4}/\d{2}/manifiesto_(\d{8}T\d{6}Z)_([^_/.]+)\.json$")
RE_ANCLAJE = re.compile(r"^boveda/anclajes/\d{4}/\d{2}/anclaje_\d{8}T\d{6}Z[^/]*\.json$")
# La misma regla que motor/paquete.py (INTERNO y _controlar_interno).
INTERNO = re.compile(r"cloudflarestorage|x-amz-|awsaccesskeyid", re.IGNORECASE)
ARG = dt.timezone(dt.timedelta(hours=-3))
# Todo lo que viene del almacen y se imprime pasa por _s(): una sola linea, sin
# caracteres raros y recortado. El runner de Actions lee como COMANDOS las
# lineas que empiezan con "::", y el log es publico.
_RARO = re.compile(r"[^0-9A-Za-z_.,:;=()/ áéíóúñÁÉÍÓÚÑ-]")
# Las bibliotecas no escriben nada por su cuenta en el log.
logging.disable(logging.CRITICAL)


def _s(v, largo=80):
    return _RARO.sub("?", str(v))[:largo].replace("::", ": :")


def _t_nombre(sello):
    return dt.datetime.strptime(sello, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc)


def _t_iso(texto):
    try:
        t = dt.datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def _dia(t):
    return t.astimezone(ARG).strftime("%Y-%m-%d")


def _host(url):
    try:
        return _s(urlsplit(str(url)).hostname or "(sin host)")
    except Exception:
        return "(no se lee)"


def _entero(v):
    try:
        return int(v)
    except Exception:
        return -1


def _trae_interno(texto):
    host = urlsplit(os.getenv("R2_ENDPOINT") or "").hostname or ""
    propios = [host, host.split(".")[0] if host.endswith(".cloudflarestorage.com") else None,
               os.getenv("R2_ACCESS_KEY_ID"), os.getenv("R2_SECRET_ACCESS_KEY")]
    return bool(INTERNO.search(texto) or any(p and p.lower() in texto.lower() for p in propios))


def _lista(titulo, nombres):
    print(f"   {titulo}: {len(nombres)}")
    for n in sorted(nombres)[:TOPE]:
        print(f"        ⚠ {_s(n, 200)}")
    if len(nombres) > TOPE:
        print(f"        … y {len(nombres) - TOPE} mas")


def _tramo(dia):
    return "desde 14-oct" if dia >= CORTE else "antes"


def main(r2=None):
    print("=" * 70)
    print("  GUARISMO — REGISTROMETRO · los registros de descarga y sus copias")
    print("  SOLO LECTURA")
    print("=" * 70)
    if r2 is None:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        r2 = SoloLectura(s3)
    bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
    try:
        objetos = r2.listar(bucket, PREFIJO)
    except Exception as e:
        print(f"✗ no pude listar {bucket}/{PREFIJO}: {type(e).__name__}")
        return 1
    if not objetos:
        print(f"✗ no hay nada bajo {bucket}/{PREFIJO}")
        return 1

    # ---- 1. partir el listado -------------------------------------------
    copias, registros, anclajes, sidecars = {}, {}, [], 0
    otros, no_encajan, anc_raros = Counter(), [], []
    for clave in sorted(objetos):
        if clave.endswith(".sha256"):
            sidecars += 1
            continue
        partes = clave.split("/")
        modulo = partes[1] if len(partes) > 2 else "(raiz)"
        if RE_ANCLAJE.match(clave):
            anclajes.append(clave)
        elif modulo == "anclajes":
            anc_raros.append(clave)
        elif modulo in MODULOS:
            m = RE_REGISTRO.match(clave) or RE_COPIA.match(clave)
            try:
                _t_nombre(m.group(2) if RE_REGISTRO.match(clave) else m.group(3))
            except Exception:
                m = None                      # no encaja, o su fecha no existe
            if m and RE_REGISTRO.match(clave):
                registros[clave] = (m.group(1), m.group(2), m.group(3))
            elif m and "/manifiestos/" not in clave:
                copias[clave] = (m.group(1), m.group(2), m.group(3), m.group(4), m.group(5))
            else:
                no_encajan.append(clave)
        else:
            otros[_s(modulo, 30)] += 1
    total = (len(copias) + len(registros) + len(anclajes) + len(anc_raros) + sidecars
             + len(no_encajan) + sum(otros.values()))
    print(f"   bucket {bucket} · {len(objetos)} objetos bajo {PREFIJO}")
    print(f"   copias de los dos modulos: {len(copias)} "
          f"({' · '.join(f'{m} {sum(1 for c in copias.values() if c[0] == m)}' for m in MODULOS)})")
    print(f"   registros de descarga: {len(registros)} "
          f"({' · '.join(f'{m} {sum(1 for c in registros.values() if c[0] == m)}' for m in MODULOS)})")
    print(f"   anclajes: {len(anclajes)} · .sha256: {sidecars} · "
          f"otras carpetas: {' · '.join(f'{m} {n}' for m, n in sorted(otros.items())) or 'ninguna'}")
    print(f"   suma: {total} · " + ("cierra" if total == len(objetos) else "⚠ NO CIERRA: no usar estos numeros")
          + " (control del propio script: no prueba nada del almacen)")
    _lista("objetos bajo boveda/anclajes/ cuyo nombre no es el de un anclaje", anc_raros)
    _lista("copias sin su .sha256 al lado", [c for c in copias if c + ".sha256" not in objetos])
    _lista("objetos de los dos modulos que NO encajan en <nombre>_<fecha>_<corrida>.<ext> (caso 4)", no_encajan)
    no_num = [c for c, v in copias.items() if not v[3].isdigit()] + [c for c, v in registros.items() if not v[2].isdigit()]
    _lista("copias o registros con la corrida NO numerica (caso 4)", no_num)

    # ---- 2. los anclajes --------------------------------------------------
    sellado, repetidas, anc_mal, tramos, donde = {}, [], [], [], {}
    for clave in anclajes:
        try:
            a = json.loads(r2.leer(bucket, clave))
            lote = {}
            for o in a["objetos"]:
                lote[str(o["clave"])] = (o.get("sha256"), _entero(o.get("bytes")))
            tramos.append((str(a.get("hasta")), str(a.get("desde")), clave))
        except Exception as e:
            anc_mal.append(f"{clave} ({type(e).__name__})")
            continue
        for k, v in lote.items():
            if k in sellado:
                repetidas.append(f"{k} en {donde[k].rsplit('/', 1)[-1]} y en {clave.rsplit('/', 1)[-1]}")
            sellado[k], donde[k] = v, clave
    # La otra mitad del caso 8: cada anclaje arranca donde termino el anterior.
    tramos.sort()
    saltos_anc = [f"{c.rsplit('/', 1)[-1]} arranca en otro momento que el fin del anterior"
                  for (_h0, _d0, _c0), (_h, d, c) in zip(tramos, tramos[1:]) if d != _h0]
    print()
    print(f"   anclajes leidos: {len(anclajes) - len(anc_mal)} de {len(anclajes)} · objetos sellados: {len(sellado)}")
    _lista("anclajes que no se pudieron leer", anc_mal)
    _lista("claves repetidas entre anclajes (caso 8; puede ser un anclaje que quedo fuera de la cadena)", repetidas)
    _lista("anclajes que no arrancan donde termino el anterior, ordenados por su 'hasta' (caso 8)", saltos_anc)
    _lista("objetos sellados que ya NO estan en el almacen", [c for c in sellado if c not in objetos])
    _lista("objetos sellados cuyo tamano en el almacen NO es el del anclaje",
           [c for c in sellado if c in objetos and objetos[c][0] != sellado[c][1]])
    sin_anclar = [c for c in copias if c not in sellado]
    print(f"   copias que todavia no lista ningun anclaje: {len(sin_anclar)} "
          f"(dias del nombre: {' · '.join(sorted({_dia(_t_nombre(copias[c][2])) for c in sin_anclar})[-6:]) or '-'})")
    reg_sin_anclar = [c for c in registros if c not in sellado]
    print(f"   registros que todavia no lista ningun anclaje: {len(reg_sin_anclar)}")

    # ---- 3. los registros -------------------------------------------------
    leidos, reg_mal, reg_interno, reg_otra_huella, tamanos = {}, [], [], [], defaultdict(list)
    cabecera = Counter()
    for clave, (modulo, sello, corrida) in sorted(registros.items()):
        try:
            crudo = r2.leer(bucket, clave)
            texto = crudo.decode("utf-8")
            reg = json.loads(texto)
            entradas = reg["entradas"]
            if not isinstance(entradas, list):
                raise ValueError("entradas")
            _t_nombre(sello)
        except Exception as e:
            reg_mal.append(f"{clave} ({type(e).__name__})")
            continue
        leidos[(modulo, sello, corrida)] = (clave, reg)
        tamanos[modulo].append(len(crudo))
        if _trae_interno(texto):
            reg_interno.append(clave)
        dia = _dia(_t_nombre(sello))
        if clave in sellado and (sellado[clave][1] != len(crudo)
                                 or sellado[clave][0] != hashlib.sha256(crudo).hexdigest()):
            reg_otra_huella.append(clave)
        if str(reg.get("run_id")) != corrida:
            cabecera[(modulo, "run_id distinto del nombre")] += 1
        if modulo == "mecanicad":
            cabecera[(modulo, _tramo(dia), f"modo={_s(reg.get('modo'))}")] += 1
            cabecera[(modulo, _tramo(dia), f"{len(reg.get('fuentes') or [])} fuentes")] += 1
        else:
            cabecera[(modulo, _tramo(dia), f"seleccion_parcial={'si' if reg.get('seleccion_parcial') else 'no'}")] += 1
    print()
    print("=" * 70)
    print(f"  REGISTROS: leidos {len(leidos)} de {len(registros)}")
    print("=" * 70)
    _lista("registros que no se pudieron leer (caso 2)", reg_mal)
    _lista("registros con un dato interno del almacen: no podrian viajar en un paquete (caso 2)", reg_interno)
    _lista("registros cuya huella o tamano NO es el que lista el anclaje", reg_otra_huella)
    for modulo in MODULOS:
        t = sorted(tamanos[modulo])
        if t:
            print(f"   tamano de los registros de {modulo}: minimo {t[0]} · mediana {int(statistics.median(t))} · "
                  f"maximo {t[-1]} bytes · suma {sum(t)}")
    for k, n in sorted(cabecera.items(), key=lambda x: tuple(map(str, x[0]))):
        print(f"   {' · '.join(k)}: {n}")

    # registros por dia (nombre, hora argentina) y por modulo
    por_dia = defaultdict(Counter)
    for (modulo, sello, _c) in leidos:
        por_dia[_dia(_t_nombre(sello))][modulo] += 1
    for clave in reg_mal:
        m = RE_REGISTRO.match(clave.split(" (")[0])
        if m:
            por_dia[_dia(_t_nombre(m.group(2)))][m.group(1)] += 1
    if por_dia:
        d, fin = dt.date.fromisoformat(max(min(por_dia), CORTE)), dt.date.fromisoformat(max(por_dia))
        faltan, de_mas, dias = [], [], 0
        while d <= fin:
            dias += 1
            sin = [m for m in MODULOS if por_dia[d.isoformat()][m] == 0]
            if sin:
                faltan.append(f"{d} sin registro de {' ni de '.join(sin)}")
            for modulo in MODULOS:
                n = por_dia[d.isoformat()][modulo]
                if n > 1:
                    de_mas.append(f"{d} con {n} registros de {modulo}")
            d += dt.timedelta(days=1)
        print(f"   dias mirados desde el 14-oct: {dias} (hasta el {fin})")
        _lista("dias sin el registro de alguna de las dos tandas (texto N9; el ultimo dia puede estar a medio hacer)", faltan)
        _lista("dias con mas de un registro de un modulo", de_mas)

    # ---- 4. renglones ------------------------------------------------------
    tipos, campos = Counter(), defaultdict(Counter)
    por_objeto = defaultdict(list)          # objeto -> [(modulo, sello, corrida, renglon)]
    errores, motivos_pag, archivo_rep = Counter(), Counter(), []
    for (modulo, sello, corrida), (_clave, reg) in leidos.items():
        tramo = _tramo(_dia(_t_nombre(sello)))
        vistos_arch = Counter()
        for e in reg["entradas"]:
            if not isinstance(e, dict):
                tipos[(modulo, tramo, "(renglon que no es un objeto)")] += 1
                continue
            tipo = _s(e.get("tipo")) if modulo == "mecanicad" else "(indec)"
            if "error" in e and tipo != "pagina_sin_listado":
                errores[(modulo, tramo, tipo)] += 1
                continue
            tipos[(modulo, tramo, tipo)] += 1
            for k in e:
                campos[(modulo, tipo)][_s(k, 40)] += 1
            campos[(modulo, tipo)]["(renglones)"] += 1
            if tipo == "pagina":
                motivos_pag[(tramo, _s(e.get("motivo_cambio")), "se guardo" if e.get("cambio") is True else "no se guardo")] += 1
            if isinstance(e.get("archivo"), str):
                vistos_arch[e["archivo"]] += 1
            if isinstance(e.get("objeto"), str) and e.get("cambio") is True:
                por_objeto[e["objeto"]].append((modulo, sello, corrida, e))
        if any(n > 1 for n in vistos_arch.values()):
            archivo_rep.append(f"{_clave} ({sum(1 for n in vistos_arch.values() if n > 1)} nombres repetidos)")
    print()
    print("=" * 70)
    print("  RENGLONES de los registros leidos (sin contar los que anotan un error)")
    print("=" * 70)
    for k, n in sorted(tipos.items()):
        print(f"   {k[0]:<10} {k[1]:<13} tipo {k[2]:<24} {n:>7}")
    print("   renglones con error anotado (no se imprime el texto): "
          + (" · ".join(f"{k[0]} {k[1]} tipo {k[2]}: {n}" for k, n in sorted(errores.items())) or "ninguno"))
    _lista("registros con dos renglones del mismo 'archivo' (nombres compartidos)", archivo_rep)
    print("   criterio de cambio anotado en TODOS los renglones de pagina (texto N3c):")
    for (tramo, motivo, que_paso), n in sorted(motivos_pag.items()):
        print(f"        {tramo:<13} {motivo:<60} {que_paso:<13} {n:>6}")
    print()
    print("   campos por modulo y tipo (campo: en cuantos renglones aparece):")
    for k in sorted(campos):
        n = campos[k]["(renglones)"]
        siempre = sorted(c for c, v in campos[k].items() if v == n and c != "(renglones)")
        aveces = sorted((c, v) for c, v in campos[k].items() if v != n)
        print(f"   · {k[0]} tipo {k[1]} ({n} renglones)")
        print(f"        siempre: {', '.join(siempre)}")
        print(f"        a veces: {', '.join(f'{c} {v}' for c, v in aveces) or '-'}")

    # ---- 5. casar cada copia con su renglon -------------------------------
    resultado = Counter()
    sin_huella = []
    casadas = []                             # (clave, modulo, renglon)
    listas = defaultdict(list)
    for clave, (modulo, _nombre, sello, corrida, _ext) in sorted(copias.items()):
        tramo = _tramo(_dia(_t_nombre(sello)))
        if (modulo, sello, corrida) not in leidos:
            r = "sin registro leido de su tanda"
        else:
            suyos = [x for x in por_objeto.get(clave, []) if x[:3] == (modulo, sello, corrida)]
            ajenos = [x for x in por_objeto.get(clave, []) if x[:3] != (modulo, sello, corrida)]
            if ajenos:
                listas["copias con un renglon 'cambio' en un registro de OTRA tanda"].append(clave)
            if len(suyos) == 0:
                # ¿figura con otro tipo, sin cambio? (pagina_sin_listado, etc.)
                _c, reg = leidos[(modulo, sello, corrida)]
                otros_r = [_s(e.get("tipo")) for e in reg["entradas"]
                           if isinstance(e, dict) and e.get("objeto") == clave]
                r = ("ningun renglon con cambio; figura como tipo " + "/".join(sorted(set(otros_r)))
                     if otros_r else "ningun renglon la nombra")
            elif len(suyos) > 1:
                r = "mas de un renglon con cambio"
            else:
                e = suyos[0][3]
                sha, peso = sellado.get(clave, (None, objetos[clave][0]))
                if _entero(e.get("bytes")) != peso:
                    r = "un renglon, con OTRO tamano"
                elif sha is None:
                    r = "un renglon, tamano igual (sin anclaje todavia: huella sin comparar)"
                    sin_huella.append(clave)
                    casadas.append((clave, modulo, e))
                elif e.get("sha256") != sha:
                    r = "un renglon, con OTRA huella"
                else:
                    r = "CASA: un renglon, misma huella y tamano"
                    casadas.append((clave, modulo, e))
        resultado[(modulo, tramo, r)] += 1
        if not r.startswith(("CASA", "un renglon, tamano igual")):
            listas[r].append(clave)
    print()
    print("=" * 70)
    print(f"  CASAMIENTO: {len(copias)} copias contra el registro de su tanda (caso 1)")
    print("=" * 70)
    for k, n in sorted(resultado.items()):
        print(f"   {k[0]:<10} {k[1]:<13} {n:>5}  {k[2]}")
    suma = sum(resultado.values())
    print(f"   suma: {suma} · copias: {len(copias)} · " + ("cierra" if suma == len(copias) else "⚠ NO CIERRA"))
    for titulo in sorted(listas):
        _lista(titulo, listas[titulo])
    huerfanos = sorted(o for o in por_objeto if o not in objetos)
    _lista("renglones con cambio cuyo objeto NO esta en el almacen", huerfanos)
    no_sellados = sorted(o for o in por_objeto if o in objetos and o not in sellado)
    print(f"   renglones con cambio cuyo objeto todavia no lista ningun anclaje: {len(no_sellados)}")

    # ---- 6. lo que traen los renglones que casan --------------------------
    que = Counter()
    hosts, fuentes_pag, motivos, saltos = Counter(), Counter(), Counter(), Counter()
    demoras, otro_dia, lm_mal, sin_tipo = [], [], [], []
    for clave, modulo, e in casadas:
        _m, _n, sello, _c, ext = copias[clave]
        tramo = _tramo(_dia(_t_nombre(sello)))
        tipo = _s(e.get("tipo")) if modulo == "mecanicad" else "(indec)"
        k = (modulo, tramo, tipo)
        que[k + ("renglones",)] += 1
        if modulo == "mecanicad" and tipo not in TIPOS_QUE_ENTRAN:
            sin_tipo.append(f"{clave} (tipo {tipo})")
        que[k + ("con direccion",)] += 1 if e.get("url") else 0
        hosts[_host(e.get("url"))] += 1
        lm = e.get("last_modified")
        if lm:
            try:
                email.utils.parsedate_to_datetime(lm)
                que[k + ("con ultima modificacion",)] += 1
                if not str(lm).strip().endswith("GMT"):
                    lm_mal.append(f"{clave} (no termina en GMT)")
            except Exception:
                lm_mal.append(f"{clave} (no se lee como fecha)")
        else:
            que[k + ("SIN ultima modificacion",)] += 1
            if e.get("http_date"):
                que[k + ("  …sin ultima modificacion pero con http_date",)] += 1
            else:
                que[k + ("  …sin ultima modificacion NI http_date (¿cabeceras en minuscula?)",)] += 1
        if e.get("url_final") and e.get("url_final") != e.get("url"):
            que[k + ("con direccion final distinta",)] += 1
            saltos[f"{_host(e.get('url'))} → {_host(e.get('url_final'))}"] += 1
        if "motivo_cambio" in e:
            motivos[(tipo, _s(e.get("motivo_cambio")))] += 1
        elif modulo == "mecanicad":
            motivos[(tipo, "(sin motivo_cambio) ." + ext.lower())] += 1
        if e.get("reserializa"):
            que[k + ("guardada con reserializa=verdadero",)] += 1
        if e.get("article_modified_time"):
            que[k + ("con article_modified_time",)] += 1
        if e.get("retroceso_por_error"):
            que[k + ("con retroceso_por_error (caso 9)",)] += 1
        if e.get("posible_resubida"):
            que[k + ("con posible_resubida",)] += 1
        if e.get("candidatos_descartados"):
            que[k + ("con candidatos_descartados",)] += 1
        if e.get("url_plantilla"):
            que[k + ("con url_plantilla",)] += 1
        if tipo == "pagina":
            fuentes_pag[_s(e.get("fuente"), 40)] += 1
        t_cap, t_nom = _t_iso(e.get("capturado_utc")), _t_nombre(sello)
        if t_cap is None:
            que[k + ("SIN hora de captura legible",)] += 1
        else:
            demoras.append((t_cap - t_nom).total_seconds())
            if _dia(t_cap) != _dia(t_nom):
                otro_dia.append(clave)
    print()
    print("=" * 70)
    print(f"  LO QUE TRAEN los {len(casadas)} renglones que casan")
    print("=" * 70)
    for k, n in sorted(que.items()):
        print(f"   {k[0]:<10} {k[1]:<13} tipo {k[2]:<10} {k[3]:<66} {n:>5}")
    _lista("renglones de la mecanica D que casan y no son 'pagina' ni 'archivo' (casos 3 y 9)", sin_tipo)
    _lista("ultima modificacion que no se lee como fecha GMT (caso 9)", lm_mal)
    _lista("copias cuyo dia de nombre no es el dia de su captura (caso 7)", otro_dia)
    if demoras:
        print(f"   captura menos hora del nombre, en segundos: minimo {min(demoras):.0f} · "
              f"mediana {statistics.median(demoras):.0f} · maximo {max(demoras):.0f}")
    print("   sitios de la direccion pedida: " + " · ".join(f"{h} {n}" for h, n in hosts.most_common()))
    print("   direccion final distinta, por sitio: " + (" · ".join(f"{h} {n}" for h, n in saltos.most_common()) or "ninguna"))
    print("   criterio de cambio anotado (mecanica D):")
    for (tipo, motivo), n in sorted(motivos.items()):
        print(f"        tipo {tipo:<10} {motivo:<60} {n:>5}")
    print("   paginas guardadas, por fuente de la configuracion (texto N12a):")
    for f, n in sorted(fuentes_pag.items()):
        print(f"        {f:<34} {n:>5}")

    # ---- 7. copia con la misma huella que su anterior con ese nombre ------
    ultima, iguales, primeras = {}, [], Counter()
    huella_vista, otro_nombre = {}, []
    for clave, (modulo, nombre, sello, _c, ext) in sorted(copias.items(), key=lambda x: (x[1][2], x[0])):
        ident = (modulo, nombre, ext)
        sha = sellado.get(clave, (None,))[0]
        tramo = _tramo(_dia(_t_nombre(sello)))
        if ident in ultima:
            primeras[(modulo, tramo, "ya habia una copia con ese nombre")] += 1
            if sha and sha == ultima[ident][1]:
                iguales.append(f"{clave} = {ultima[ident][0].rsplit('/', 1)[-1]}")
        else:
            primeras[(modulo, tramo, "primera copia con ese nombre")] += 1
            if sha and sha in huella_vista and tramo != "antes":
                otro_nombre.append(f"{clave} = {huella_vista[sha].rsplit('/', 1)[-1]}")
        if sha:
            huella_vista.setdefault(sha, clave)
        ultima[ident] = (clave, sha)
    print()
    print("=" * 70)
    print("  COPIAS ANTERIORES (por nombre sin fecha ni corrida)")
    print("=" * 70)
    for k, n in sorted(primeras.items()):
        print(f"   {k[0]:<10} {k[1]:<13} {k[2]:<36} {n:>5}")
    _lista("copias con la misma huella que su anterior con ese nombre (caso 6)", iguales)
    _lista("desde el 14-oct: primera copia con ese nombre, con una huella ya sellada antes con OTRO nombre (texto N12b)",
           otro_nombre)

    print()
    print("  COMO LEERLO")
    print("   · 'CASA' = la copia tiene exactamente un renglon con cambio en el registro de su tanda, con la")
    print("     misma huella y tamano que lista el anclaje. Es lo que la hoja de novedades necesita.")
    print("   · Todo lo que no casa, y cada lista con ⚠, es un caso en que la hoja NO saldria para ese dia.")
    print("   · No se abrio ninguna copia y no se imprimio el contenido de ningun registro.")
    print("  SOLO LECTURA: no se escribio nada en ningun lado.")
    print("=" * 70)
    if anc_mal or not leidos or len(reg_mal) > len(registros) // 10 or len(sin_huella) > len(copias) // 2:
        print("✗ MEDICION INCOMPLETA: hubo anclajes o registros que no se leyeron. No usar estos numeros.")
        return 4
    return 0


if __name__ == "__main__":
    # El log es publico: si algo inesperado revienta, no se imprime el mensaje
    # de la excepcion (puede citar un dato de un registro o del almacen), solo
    # su tipo y la linea de este archivo.
    try:
        sys.exit(main())
    except Exception as e:
        tb = e.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"✗ el barrido se corto: {type(e).__name__} en la linea {tb.tb_lineno} "
              f"de {os.path.basename(tb.tb_frame.f_code.co_filename)}. No se escribio nada.")
        sys.exit(3)
