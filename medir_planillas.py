#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
medir_planillas.py — Medicion HACIA ATRAS de las celdas que cambiaron entre las
ediciones guardadas de un mismo archivo (boveda/indec/). SOLO LECTURA. No
escribe un byte en R2, ni en Supabase, ni en ningun lado. Testigo: PLANILLOMETRO.

POR QUE EXISTE (28-dic-2026)
    medir_revisiones.py mide las series que llegan por API (BCRA, datos.gob).
    Los archivos de direccion fija (planillas del INDEC y otros) se guardan
    enteros cada vez que cambian, y nadie comparo todavia una edicion con la
    siguiente. Este script hace eso, con las mismas reglas y las mismas
    palabras que medir_revisiones.py: usa su medicion (medir_foto), tomando
    cada celda como si fuera una fecha.

    ES UNA MEDICION, NO UN VEREDICTO. No clasifica archivos ni decide nada.

QUE COMPARA
    Por cada archivo con sello en el nombre (<clave>_<sello>[_<corrida>].<ext>),
    sus ediciones en orden de sello. Dos objetos seguidos con el mismo
    contenido cuentan como una sola edicion (copia repetida).
      · .xls   -> con xlrd, todas las hojas. La celda es (hoja, fila, columna).
                  COMPARA POR POSICION: no sabe que serie ni que mes hay en
                  cada celda.
      · .csv   -> por renglon. Las columnas se separan en CLAVE y VALOR segun
                  lo que traen (ver columnas_de_valor); la celda es (clave del
                  renglon, nombre de la columna de valor).
      · .txt   -> igual que el .csv, separando por espacios. Si no tiene forma
                  de tabla, cada linea es una celda de texto.
    Todo lo demas (.pdf, .xlsx, .xml, .zip...) se lista como NO COMPARADO.

    Para cada edicion contra lo anterior, las mismas clases que
    medir_revisiones.py: REVISION (un numero que esa celda no tuvo en ninguna
    edicion anterior), vuelta, redondeo, texto (cambio un rotulo o un valor que
    no es numero), vaciados, rellenos, celdas nuevas, quitadas y que
    reaparecen. Y "primera contra ultima": celdas que terminan con un numero
    distinto del primero que tuvieron.

LIMITES (leerlos antes de usar un numero)
    · REVISION NO PRUEBA QUE LA FUENTE HAYA REVISADO UN DATO. En un .xls la
      comparacion es por posicion: si la fuente inserta una fila o una columna,
      todo lo que esta despues se corre y aparece como cambiado. Para verlo
      hay dos avisos, y NINGUNO DE LOS DOS ES COMPLETO:
        - "rotulos corridos": por hoja, cuantos ROTULOS (textos y fechas de
          las tres primeras columnas y de las doce filas de arriba) ya no
          estan en su lugar. Salta solo si son mas del 20%: una fila insertada
          cerca del final, o una hoja cuyos periodos son numeros (2024, 202401)
          y no textos ni fechas, no lo dispara.
        - "celda de al lado": de las REVISIONES de una edicion, cuantas traen
          justo el numero que la edicion anterior tenia hasta 3 celdas arriba,
          abajo, a la izquierda o a la derecha. Un corrimiento de mas de 3
          celdas no se ve; y en una columna con pocos valores distintos
          (variaciones de un decimal) puede coincidir por casualidad.
      Una edicion con cualquiera de los dos avisos no se debe leer como
      revision sin abrir la planilla. Y QUE NO HAYA AVISO NO PRUEBA QUE NO
      HUBO CORRIMIENTO.
    · Una celda no es un dato: la misma cifra puede estar en dos hojas, y una
      hoja puede traer totales, variaciones y notas. Los conteos son de celdas.
    · En los .csv y .txt la clave del renglon se arma sola, mirando que
      columnas traen decimales. Se imprime cuales quedaron como clave y cuales
      como valor: si estan mal, los numeros de ese archivo no sirven. Una
      columna de enteros, o con signos pegados al numero ("2,1%"), queda como
      CLAVE: un cambio ahi se ve como celdas quitadas y nuevas, nunca como
      REVISION. Un archivo sin ninguna columna con decimales no se compara
      (se avisa). Si una columna es clave en una edicion y valor en otra,
      todas las celdas salen como quitadas y nuevas (se avisa).
    · "1.234" es ambiguo (mil doscientos, o uno coma dos). Se decide por
      archivo: si hay numeros con coma decimal, el punto es de miles; si hay
      numeros con punto que no pueden ser miles ("12.5", "0.123"), el punto es
      decimal. Si todo el archivo es ambiguo se toma decimal cuando separa por
      coma o por espacios y miles cuando separa por punto y coma, y se avisa.
    · En un .txt con forma de tabla, las lineas con otra cantidad de columnas
      (una celda vacia en un archivo de ancho fijo) quedan FUERA y no se
      comparan (se avisa cuantas). En un .txt sin forma de tabla un numero que
      cambia se ve como una linea quitada y otra nueva, nunca como REVISION.
    · En un .xls, una celda con formato de fecha se toma como texto
      ("fecha AAAA-MM-DD"): si cambia cuenta como "texto". Un numero guardado
      como texto ("12,5") tambien cuenta como "texto", no como REVISION.
    · En un .xls una celda que queda vacia cuenta como "quitada" (y como
      "reaparece" si vuelve), no como "vaciado": xlrd no distingue una celda
      vacia de una que no existe.
    · Una edicion ilegible se saltea (se avisa): lo que cambio ahi aparece en
      la edicion siguiente.
    · Solo se ven las ediciones guardadas: la boveda guarda una copia cuando el
      archivo cambia, mirando una vez por dia.
    · xlrd lee el valor guardado de cada celda; de una formula toma el ultimo
      resultado guardado en el archivo.
    · Los limites de medir_revisiones.py valen tambien aca (umbral de redondeo
      relativo, "texto", "primera contra ultima").

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  medicion terminada (haya o no cambios: es informacion, no error)
    1  no se pudo leer R2 o no hay ningun archivo con ediciones
    2  faltan variables de entorno
"""

import csv
import hashlib
import io
import os
import re
import sys
from collections import Counter

from medir_revisiones import (BUCKET_DEFAULT, SoloLectura, _dia_arg, _g, _sidecar,
                              cliente_r2, comparar, medir_foto, nuevo_estado,
                              primera_contra_ultima)

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

PREFIJO = "boveda/indec/"
COMPARABLES = ("xls", "csv", "txt")
TOPE_EVENTOS = 8           # cuantas ediciones con cambios se listan por archivo
TOPE_HOJAS = 8             # cuantas hojas se listan en "primera contra ultima"
COLUMNAS_ROTULO = 3        # rotulos: textos de las primeras columnas...
FILAS_ROTULO = 12          # ...y de las primeras filas de cada hoja
PARTE_ROTULOS = 0.2        # "rotulos corridos": cambio mas del 20% de los rotulos
MINIMO_ROTULOS = 5
ALCANCE_VECINA = 3         # "celda de al lado": hasta 3 celdas en cada direccion

_RE_EDICION = re.compile(r"^(.*?)_(\d{8}T\d{6}Z)(?:_\d+)?\.([A-Za-z0-9]+)$")
_RE_MILES = re.compile(r"^-?[1-9]\d{0,2}(\.\d{3})+(,\d+)?$")
_RE_COMA = re.compile(r"^-?\d+,\d+$")
_RE_PLANO = re.compile(r"^-?\d+(\.\d+)?([eE][-+]?\d+)?$")


class Ilegible(Exception):
    """El archivo no se pudo leer como lo que dice su extension."""


# ---------------------------------------------------------------------------
# Lectores: cada uno devuelve ({celda: valor}, {grupo: [rotulos]}, nota)
# ---------------------------------------------------------------------------

def leer_xls(cuerpo):
    import xlrd

    try:
        libro = xlrd.open_workbook(file_contents=cuerpo, on_demand=True,
                                   logfile=io.StringIO())
    except Exception as e:
        raise Ilegible(f"xlrd no lo abre ({type(e).__name__}: {str(e)[:80]})") from e
    celdas, rotulos = {}, {}
    try:
        for i, nombre in enumerate(libro.sheet_names()):
            hoja = libro.sheet_by_index(i)      # por indice: dos hojas con el mismo nombre no se pisan
            if nombre in rotulos:
                nombre = f"{nombre} (hoja {i + 1})"
            rot = rotulos.setdefault(nombre, {})
            for f in range(hoja.nrows):
                tipos, valores = hoja.row_types(f), hoja.row_values(f)
                for c, (t, v) in enumerate(zip(tipos, valores)):
                    if t in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                        continue
                    if t == xlrd.XL_CELL_DATE:
                        try:        # una fecha es un rotulo, no un dato: va como texto
                            a = xlrd.xldate_as_tuple(v, libro.datemode)
                            v, t = f"fecha {a[0]:04d}-{a[1]:02d}-{a[2]:02d}" + (f" {a[3]:02d}:{a[4]:02d}" if any(a[3:]) else ""), xlrd.XL_CELL_TEXT
                        except Exception:
                            pass    # fecha fuera de rango: queda el numero
                    if t == xlrd.XL_CELL_TEXT:
                        v = " ".join(str(v).split())
                        if not v:
                            continue
                        if c < COLUMNAS_ROTULO or f < FILAS_ROTULO:
                            rot[(f, c)] = v
                    elif t == xlrd.XL_CELL_ERROR:
                        v = f"#ERROR{v}"
                    elif t == xlrd.XL_CELL_BOOLEAN:
                        v = "VERDADERO" if v else "FALSO"
                    celdas[f"{nombre}!F{f + 1}C{c + 1}"] = v
            libro.unload_sheet(i)
    except Exception as e:
        raise Ilegible(f"xlrd se corta al leer ({type(e).__name__}: {str(e)[:80]})") from e
    return celdas, rotulos, f"{len(rotulos)} hoja(s)"


def _punto_decimal(filas, por_defecto):
    """Como se lee '1.234' en este archivo. Devuelve (el_punto_es_decimal,
    cuantos numeros ambiguos se resolvieron por defecto)."""
    coma = punto = dudoso = 0
    for fila in filas:
        for x in fila:
            x = x.strip()
            if "," in x:
                coma += 1 if (_RE_COMA.match(x) or _RE_MILES.match(x)) else 0
            elif "." in x and _RE_PLANO.match(x):
                if _RE_MILES.match(x):
                    dudoso += 1
                else:
                    punto += 1
    if coma:
        return False, 0
    if punto:
        return True, 0
    return por_defecto, dudoso


def _numero(texto, punto_decimal=False):
    """'1.234,5' -> 1234.5 · '12,5' -> 12.5 · '12.5' -> 12.5 · otro -> None.
    '1.234' -> 1234, o 1.234 si punto_decimal. Devuelve (numero, trae_decimales)."""
    t = texto.strip()
    if _RE_MILES.match(t) and not (punto_decimal and "," not in t):
        return float(t.replace(".", "").replace(",", ".")), "," in t
    if _RE_COMA.match(t):
        return float(t.replace(",", ".")), True
    if _RE_PLANO.match(t):
        try:
            return float(t), ("." in t or "e" in t.lower())
        except ValueError:
            return None, False
    return None, False


def columnas_de_valor(filas, ancho, punto_decimal=False):
    """Que columnas son de VALOR: mas de la mitad de sus celdas no vacias son
    numeros y por lo menos una trae decimales. Las demas son de CLAVE (periodo,
    codigos, nombres). Una columna de enteros queda como clave: un cambio ahi
    se ve como un renglon que sale y otro que entra, no como revision."""
    valor = []
    for c in range(ancho):
        llenas = numeros = decimales = 0
        for fila in filas:
            x = fila[c].strip() if c < len(fila) else ""
            if not x:
                continue
            llenas += 1
            n, dec = _numero(x, punto_decimal)
            if n is not None:
                numeros += 1
                decimales += 1 if dec else 0
        if llenas and numeros * 2 > llenas and decimales:
            valor.append(c)
    return valor


def _tabla(filas, encabezado, punto_por_defecto=False):
    """Filas de texto -> ({celda: valor}, rotulos, nota). La celda es
    'clave del renglon | columna'."""
    ancho = len(encabezado)
    encabezado = [h.replace(" | ", " / ") for h in encabezado]   # " | " separa clave y columna
    punto, dudosos = _punto_decimal(filas, punto_por_defecto)
    valor = columnas_de_valor(filas, ancho, punto)
    clave = [c for c in range(ancho) if c not in valor]
    celdas, repetidas = {}, 0
    for fila in filas:
        fila = list(fila) + [""] * (ancho - len(fila))
        k = " · ".join(fila[c].strip() for c in clave)
        for c in valor:
            x = fila[c].strip()
            n, _ = _numero(x, punto)
            nombre = f"{k} | {encabezado[c]}"
            if nombre in celdas:
                repetidas += 1
            celdas[nombre] = n if n is not None else (x or None)
    nota = (f"{len(filas)} renglones · clave: {', '.join(encabezado[c] for c in clave) or '(ninguna)'}"
            f" · valor: {', '.join(encabezado[c] for c in valor) or '(ninguna)'}"
            + (f" · ⚠ {repetidas} celdas con la clave repetida (queda la ultima)" if repetidas else "")
            + (f" · ⚠ {dudosos} numeros como '1.234' leidos como {'decimales' if punto else 'miles'} por defecto"
               if dudosos and valor else ""))
    return celdas, {"encabezado": {(0, i): h for i, h in enumerate(encabezado)}}, nota


def _texto(cuerpo):
    for cod in ("utf-8-sig", "latin-1"):
        try:
            texto = cuerpo.decode(cod)
        except UnicodeDecodeError:
            continue
        if "\x00" in texto:     # latin-1 decodifica cualquier cosa: un binario no es texto
            break
        return texto
    raise Ilegible("no es texto (trae bytes nulos o no decodifica)")


def leer_csv(cuerpo):
    texto = _texto(cuerpo)
    primera = texto.split("\n", 1)[0]
    sep = max((";", ",", "\t", "|"), key=primera.count)
    if primera.count(sep) == 0:
        raise Ilegible("la primera linea no trae separador")
    try:
        filas = [f for f in csv.reader(io.StringIO(texto, newline=""), delimiter=sep) if any(x.strip() for x in f)]
    except csv.Error as e:      # una comilla sin cerrar, un binario...
        raise Ilegible(f"el lector de csv se corta ({str(e)[:80]})") from e
    if len(filas) < 2:
        raise Ilegible("menos de dos renglones")
    encabezado = [" ".join(h.split()) or f"col{i + 1}" for i, h in enumerate(filas[0])]
    if len(set(encabezado)) != len(encabezado):
        encabezado = [f"{h}#{i + 1}" for i, h in enumerate(encabezado)]
    largas = sum(1 for f in filas[1:] if len(f) > len(encabezado))
    celdas, rot, nota = _tabla(filas[1:], encabezado, punto_por_defecto=(sep == ","))
    return celdas, rot, nota + (f" · ⚠ {largas} renglones con mas columnas que el encabezado" if largas else "")


def leer_txt(cuerpo):
    lineas = [" ".join(l.split()) for l in _texto(cuerpo).split("\n")]
    lineas = [l for l in lineas if l]
    if not lineas:
        raise Ilegible("vacio")
    partes = [l.split(" ") for l in lineas]
    anchos = Counter(len(p) for p in partes)
    ancho, cuantas = anchos.most_common(1)[0]
    if ancho >= 2 and cuantas >= 0.9 * len(partes) and len(partes) >= 3:
        cuerpo_t = [p for p in partes if len(p) == ancho]
        fuera = len(partes) - len(cuerpo_t)
        if all(_numero(x)[0] is None for x in cuerpo_t[0]):
            encabezado, cuerpo_t = cuerpo_t[0], cuerpo_t[1:]
        else:
            encabezado = [f"col{i + 1}" for i in range(ancho)]
        if len(set(encabezado)) != len(encabezado):
            encabezado = [f"{h}#{i + 1}" for i, h in enumerate(encabezado)]
        celdas, rot, nota = _tabla(cuerpo_t, encabezado, punto_por_defecto=True)
        if celdas:
            return celdas, rot, "tabla por espacios · " + nota + (
                f" · ⚠ {fuera} linea(s) con otra cantidad de columnas quedaron fuera de la tabla y no se comparan"
                if fuera else "")
    veces = Counter(lineas)
    return ({f"linea: {l}": ("esta" if n == 1 else f"esta {n} veces") for l, n in veces.items()}, {},
            f"{len(lineas)} lineas, sin forma de tabla: cada linea es una celda de texto")


LECTORES = {"xls": leer_xls, "csv": leer_csv, "txt": leer_txt}


# ---------------------------------------------------------------------------
# Rotulos corridos
# ---------------------------------------------------------------------------

def rotulos_corridos(antes, ahora):
    """Por grupo (hoja): cuantos rotulos de la edicion anterior ya no estan en
    su lugar (en esa posicion hay otro texto, un numero o nada). Devuelve
    [(grupo, cambiados, rotulos_de_antes)] de los que pasan PARTE_ROTULOS, mas
    los grupos que entran y salen. Un rotulo NUEVO no cuenta: una fila o una
    columna agregada al final no corre nada."""
    avisos = []
    for grupo in sorted(set(antes) & set(ahora)):
        a, b = antes[grupo], ahora[grupo]
        cambiados = sum(1 for k in a if b.get(k) != a[k])
        if len(a) >= MINIMO_ROTULOS and cambiados > PARTE_ROTULOS * len(a):
            avisos.append((grupo, cambiados, len(a)))
    return avisos, sorted(set(ahora) - set(antes)), sorted(set(antes) - set(ahora))


# ---------------------------------------------------------------------------
# Un archivo
# ---------------------------------------------------------------------------

def _grupo(celda, ext):
    """La hoja de una celda de .xls, o la columna de una celda de tabla."""
    if ext == "xls":
        return celda.rsplit("!F", 1)[0]
    if " | " in celda and not celda.startswith("linea: "):
        return celda.rsplit(" | ", 1)[1]
    return "(lineas)"


def vecinas(revisadas, antes, ahora):
    """De las celdas de .xls con REVISION en esta edicion, cuantas traen justo
    el numero que la edicion anterior tenia hasta ALCANCE_VECINA celdas arriba,
    abajo, a la izquierda o a la derecha. Devuelve (cuantas, Counter por lado).
    Cada celda cuenta una sola vez, por el lado mas cercano que coincide."""
    lados = Counter()
    for celda in revisadas:
        hoja, pos = celda.rsplit("!F", 1)
        f, c = (int(x) for x in pos.split("C"))
        v = ahora[celda]
        for d in range(1, ALCANCE_VECINA + 1):
            lado = None
            for nombre, ff, cc in (("arriba", f - d, c), ("abajo", f + d, c),
                                   ("izquierda", f, c - d), ("derecha", f, c + d)):
                w = antes.get(f"{hoja}!F{ff}C{cc}")
                if w is not None and not isinstance(w, str) and w == v:
                    lado = nombre
                    break
            if lado:
                lados[lado] += 1
                break
    return sum(lados.values()), lados


def medir_archivo(r2, bucket, nombre, ext, ediciones, objetos):
    """ediciones: [(sello, clave)] en orden. Devuelve el resumen del archivo."""
    e = nuevo_estado()
    res = {"nombre": nombre, "ext": ext, "objetos": len(ediciones), "ediciones": 0,
           "repetidas": 0, "ilegibles": [], "sidecar": [], "corridos": [], "notas": [],
           "lectura": [], "vecinas": [], "hojas": [], "estado": e}
    sha_previo, rot_previo = None, None
    for sello, clave in ediciones:
        dia = _dia_arg(sello)
        try:
            cuerpo = r2.leer(bucket, clave)
            estado = _sidecar(r2, bucket, clave, cuerpo, objetos)
        except Exception as ex:
            res["ilegibles"].append(f"{dia}: no se pudo bajar ({type(ex).__name__})")
            continue
        if estado != "ok":
            res["sidecar"].append(f"{dia}: {estado}")
        sha = hashlib.sha256(cuerpo).hexdigest()
        if sha == sha_previo:
            res["repetidas"] += 1
            continue
        sha_previo = sha
        try:
            celdas, rotulos, nota = LECTORES[ext](cuerpo)
        except Ilegible as ex:
            res["ilegibles"].append(f"{dia}: {ex}")
            continue
        except Exception as ex:     # una edicion rara no tira las demas del archivo
            res["ilegibles"].append(f"{dia}: el lector se corta ({type(ex).__name__}: {str(ex)[:80]})")
            continue
        if not celdas:
            res["ilegibles"].append(f"{dia}: se abre pero no trae ninguna celda para comparar"
                                    + (f" ({nota[:160]})" if ext != "xls" else ""))
            continue
        if "⚠" in nota:
            res["lectura"].append(f"{dia}: " + nota.split("⚠", 1)[1].strip()[:300])
        res["ediciones"] += 1
        res["notas"].append((dia, len(celdas), nota))
        if rot_previo is not None:
            avisos, entran, salen = rotulos_corridos(rot_previo, rotulos)
            if avisos or entran or salen:
                res["corridos"].append((dia, avisos, entran, salen))
        rot_previo = rotulos
        antes, n_eventos = e["prev"], len(e["eventos"])
        medir_foto(e, sello, {"usable": True, "motivo": "", "mapa": celdas,
                              "repetidas": 0, "formas": Counter(), "malos": 0})
        if ext == "xls" and antes and len(e["eventos"]) > n_eventos and e["eventos"][-1]["revision"]:
            revisadas = e["eventos"][-1]["revision"]
            cuantas, lados = vecinas(revisadas, antes, celdas)
            if cuantas:
                res["vecinas"].append((dia, cuantas, len(revisadas), lados))
    # primera contra ultima, por hoja o columna
    por_grupo = Counter()
    for celda, v0 in e["primero"].items():
        c = comparar(v0, e["ult"].get(celda, v0))
        if c is not None and c[0] == "cambio":
            por_grupo[_grupo(celda, ext)] += 1
    res["hojas"] = por_grupo.most_common()
    return res


def imprimir_archivo(res):
    e, n = res["estado"], res["estado"]["n"]
    print(f"▸ {res['nombre']}.{res['ext']}")
    print(f"      {res['objetos']} objeto(s) guardado(s) · {res['ediciones']} edicion(es) distintas leidas"
          + (f" · {res['repetidas']} copia(s) repetida(s)" if res["repetidas"] else "")
          + (f" · {e['primera']} … {e['ultima']}" if e["fotos"] else ""))
    for x in res["sidecar"]:
        print(f"      ⚠ sidecar {x}")
    for x in res["ilegibles"]:
        print(f"      ⚠ ilegible {x}")
    for x in res["lectura"][:TOPE_EVENTOS]:
        print(f"      ⚠ lectura {x}")
    if len(res["lectura"]) > TOPE_EVENTOS:
        print(f"      ⚠ lectura … y {len(res['lectura']) - TOPE_EVENTOS} edicion(es) mas con avisos de lectura")
    if res["notas"]:
        dia, cuantas, nota = res["notas"][-1]
        print(f"      ultima edicion ({dia}): {cuantas} celdas · {nota[:300]}")
        if res["ext"] != "xls":
            claves = {(nota.split(" · clave: ", 1)[-1].split(" · ⚠", 1)[0] if " · clave: " in nota else "(lineas)")
                      for _, _, nota in res["notas"]}
            if len(claves) > 1:
                print(f"      ⚠ las columnas de clave y de valor no quedaron iguales en todas las ediciones ({len(claves)} formas):"
                      " donde cambian, las celdas salen como quitadas y nuevas")
    if e["fotos"] < 2:
        print("      menos de dos ediciones leidas: no hay con que comparar")
        return
    d, mr, tx = primera_contra_ultima(e)
    print(f"      REVISIONES {n['revision']} en {len(e['fechas_revisadas'])} celda(s), "
          f"{n['fotos_con_revision']} edicion(es) · vueltas {n['vuelta']} · redondeo {n['redondeo']} · texto {n['texto']}")
    print(f"      vaciados {n['vaciados']} · rellenos {n['rellenos']} · celdas nuevas {n['nuevas']}"
          f" · quitadas {n['quitadas']} · reaparecen {n['reaparecen']} · celdas vistas {len(e['todas'])}")
    print(f"      primera contra ultima: {d} celda(s) terminan con otro numero"
          + (f" (mayor {_g(mr)})" if d else "") + (f" · {tx} por texto" if tx else ""))
    if res["hojas"]:
        print("         por hoja o columna: " + " · ".join(f"{h[:40]} {c}" for h, c in res["hojas"][:TOPE_HOJAS])
              + (f" · … y {len(res['hojas']) - TOPE_HOJAS} mas" if len(res["hojas"]) > TOPE_HOJAS else ""))
    if n["revision"]:
        print(f"      mayor cambio {_g(e['max_rel'])}: {e['ej_max']}")
    if e["historia"]:
        print(f"      ⚑ REVISION en el 90% o mas de las celdas que ya tenian valor, en {len(e['historia'])} edicion(es): {', '.join(e['historia'])}")
    for dia, avisos, entran, salen in res["corridos"]:
        partes = [f"{g[:40]}: {c} de {t} rotulos" for g, c, t in avisos]
        if entran:
            partes.append("hojas nuevas: " + ", ".join(x[:30] for x in entran[:6]))
        if salen:
            partes.append("hojas que ya no estan: " + ", ".join(x[:30] for x in salen[:6]))
        print(f"      ⚠ rotulos corridos o forma distinta en la edicion del {dia} · " + " · ".join(partes)[:400])
    for dia, cuantas, de, lados in res["vecinas"]:
        print(f"      ⚠ celda de al lado, edicion del {dia}: {cuantas} de las {de} revisiones traen el numero que la edicion"
              f" anterior tenia en una celda vecina ("
              + " · ".join(f"{k} {lados[k]}" for k in ("arriba", "abajo", "izquierda", "derecha") if lados[k])
              + "): mirar si se corrio una fila o una columna")
    for ev in e["eventos"][:TOPE_EVENTOS]:
        partes = []
        if ev["revision"]:
            partes.append(f"{len(ev['revision'])} revision(es), mayor {_g(ev['max_rel'])}")
        if ev["vuelta"]:
            partes.append(f"{len(ev['vuelta'])} vuelta(s)")
        if ev["texto"]:
            partes.append(f"{len(ev['texto'])} texto(s)")
        for k, rotulo in (("vaciados", "vaciado(s)"), ("rellenos", "relleno(s)"), ("quitadas", "quitada(s)"),
                          ("reaparecen", "reaparecen"), ("nuevas", "nuevas")):
            if ev[k]:
                partes.append(f"{ev[k]} {rotulo}")
        print(f"         {ev['dia']}  " + " · ".join(partes))
        if ev["ejemplos"]:
            print("                     ej.: " + " · ".join(x[:110] for x in ev["ejemplos"][:3]))
    if len(e["eventos"]) > TOPE_EVENTOS:
        print(f"         … y {len(e['eventos']) - TOPE_EVENTOS} edicion(es) mas con cambios")


def imprimir_tabla(resumenes, no_medidos=()):
    print()
    print("=" * 122)
    print("  TABLA · una linea por archivo · SOLO LECTURA · es medicion, no veredicto · los conteos son de CELDAS")
    print("=" * 122)
    print(f"  {'archivo':<34}{'edic.':>6}{'celdas':>9}{'revis.':>8}{'en celdas':>10}{'edic c/rev':>11}"
          f"{'vueltas':>8}{'texto':>7}{'1a≠ult':>8}{'mayor':>9}  avisos")
    for res in resumenes:
        e, n = res["estado"], res["estado"]["n"]
        nombre = f"{res['nombre']}.{res['ext']}"[:33]
        if e["fotos"] < 2:
            print(f"  {nombre:<34}{res['ediciones']:>6}  sin comparar"
                  + ("  ⚠ilegible" if res["ilegibles"] else ""))
            continue
        d, _, _ = primera_contra_ultima(e)
        avisos = " ".join(x for x in ("⚑" if e["historia"] else "", "⚠rotulos" if res["corridos"] else "",
                                      "⚠vecinas" if res["vecinas"] else "", "⚠lectura" if res["lectura"] else "",
                                      "⚠ilegible" if res["ilegibles"] else "") if x)
        print(f"  {nombre:<34}{res['ediciones']:>6}{len(e['todas']):>9}{n['revision']:>8}"
              f"{len(e['fechas_revisadas']):>10}{n['fotos_con_revision']:>11}{n['vuelta']:>8}{n['texto']:>7}"
              f"{d:>8}{_g(e['max_rel']):>9}  {avisos}")
    comparados = [r for r in resumenes if r["estado"]["fotos"] >= 2]
    con = [r for r in comparados if r["estado"]["n"]["revision"]]
    print(f"  {len(resumenes)} archivos · comparados {len(comparados)} · con alguna REVISION {len(con)}"
          f" · sin ninguna {len(comparados) - len(con)}"
          + (f" · NO SE PUDIERON MEDIR {len(no_medidos)}: {', '.join(no_medidos)[:300]}" if no_medidos else ""))
    print("  Un 0 vale solo en un archivo comparado y sin avisos. 'sin comparar' y 'no se pudo medir' no son un 0.")


# ---------------------------------------------------------------------------
# Principal
# ---------------------------------------------------------------------------

def agrupar(objetos):
    """{(nombre, ext): [(sello, clave)]} de lo que hay bajo boveda/indec/, sin
    manifiestos ni sidecars; y los que no tienen sello en el nombre."""
    grupos, otros = {}, 0
    for clave in objetos:
        if clave.endswith(".sha256") or "/manifiestos/" in clave:
            continue
        m = _RE_EDICION.match(clave.rsplit("/", 1)[-1])
        if not m:
            otros += 1
            continue
        grupos.setdefault((m.group(1), m.group(3).lower()), []).append((m.group(2), clave))
    for lista in grupos.values():
        lista.sort()
    return grupos, otros


def main(r2=None):
    print("=" * 66)
    print("  GUARISMO — PLANILLOMETRO · celdas que cambiaron entre ediciones")
    print("  SOLO LECTURA")
    print("=" * 66)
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
        print(f"✗ no pude listar {bucket}/{PREFIJO}: {type(e).__name__}: {e}")
        return 1
    grupos, otros = agrupar(objetos)
    if not grupos:
        print(f"✗ no hay archivos con sello en el nombre bajo {bucket}/{PREFIJO}")
        return 1
    por_ext = Counter(ext for _, ext in grupos)
    print(f"   bucket {bucket} · {len(grupos)} archivos distintos · por formato: "
          + " · ".join(f"{k} {v}" for k, v in sorted(por_ext.items()))
          + (f" · {otros} objeto(s) sin sello en el nombre" if otros else ""))
    print(f"   se comparan: {', '.join(COMPARABLES)} · rotulos corridos: mas del {PARTE_ROTULOS:.0%} de los rotulos de una hoja")
    print()

    resumenes, no_medidos = [], []
    for (nombre, ext) in sorted(grupos):
        if ext not in COMPARABLES:
            continue
        try:
            res = medir_archivo(r2, bucket, nombre, ext, grupos[(nombre, ext)], objetos)
        except Exception as e:      # un archivo raro no tira la medicion entera
            print(f"▸ {nombre}.{ext}")
            print(f"      ✗ no se pudo medir: {type(e).__name__}: {str(e)[:160]}")
            no_medidos.append(f"{nombre}.{ext}")
            continue
        imprimir_archivo(res)
        resumenes.append(res)

    imprimir_tabla(resumenes, no_medidos)

    print()
    print("  NO COMPARADO (otro formato): archivo · objetos guardados · primero … ultimo")
    for (nombre, ext) in sorted(grupos):
        if ext in COMPARABLES:
            continue
        lista = grupos[(nombre, ext)]
        print(f"      {nombre + '.' + ext:<42}{len(lista):>4}   {_dia_arg(lista[0][0])} … {_dia_arg(lista[-1][0])}")

    print()
    print("  COMO LEERLO")
    print("   · Los conteos son de CELDAS, no de datos. En los .xls se compara por posicion (hoja, fila, columna).")
    print("   · REVISION = una celda con numero vino con un numero que no habia tenido en ninguna edicion anterior.")
    print("     NO prueba que la fuente haya revisado un dato: si se inserto una fila o una columna, todo lo que")
    print("     sigue se corre. Mirar los avisos de rotulos corridos y de celda de al lado antes de leer un numero;")
    print("     que no haya aviso no prueba que no hubo corrimiento.")
    print("   · En .csv y .txt, mirar que columnas quedaron como clave y cuales como valor: un cambio en una columna")
    print("     de clave (enteros, textos) se ve como celdas quitadas y nuevas, no como REVISION.")
    print("  SOLO LECTURA: no se escribio nada en ningun lado.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main())
