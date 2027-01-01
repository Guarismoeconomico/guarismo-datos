#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/hoja_novedades.py — LA HOJA DE "NOVEDADES ENTRE DOS FECHAS" (D4). SOLO LECTURA.

QUE HACE (23.135-B a 23.141, 31-dic-2026; 23.146-B y 23.148-A, 1-ene-2027)
    Toma el resultado de la busqueda (el JSON de motor/novedades.py, con
    resultado LISTA) y arma la hoja canonica: los datos de cada renglon y el
    texto de plantilla. Es hermana de motor/hoja_primera.py y usa la misma forma
    canonica, con el sha256 aparte. Funcion pura de su entrada: no lee R2 ni
    escribe nada, salvo sus archivos de salida.

LOS TEXTOS SON PLANTILLAS APROBADAS (claude/GUARISMO-textos-hoja-de-novedades.md,
    23.141). Aca no se redacta nada: si para un caso no hay texto aprobado, no
    sale ninguna hoja y se dice cual es (codigo 3). Hoy son dos:
    · un tramo de un solo dia al que le falta el registro de una tanda (N9 esta
      escrito para dos fechas);
    · una celda del archivo novedades.csv que no empieza con una letra o un
      numero: una planilla de calculo toma como formula lo que empieza con
      = + - @ (OWASP, "CSV injection"), y el dato no se retoca para evitarlo.
    Tampoco lleva "numero de registro": las hojas hermanas dicen "Sin numero de
    registro" y ese texto no esta entre los aprobados de esta hoja.

NINGUNA COPIA EN EL TRAMO (23.149-A, 1-ene-2027): hoja corta, solo con textos
    ya aprobados. Lleva titulo, presentacion, pregunta, definicion, lo que no
    incluye, N6 con la regla del dia, N9 si corresponde, la nota de lo que la
    hoja no dice y "cualquiera puede comprobar". No lleva columnas, notas de
    columnas, nota de horas, origen, sellos ni alcance: esos textos estan
    escritos para una hoja que lista copias.

EL ALCANCE DE UN SOLO DIA es la oracion aprobada en la 23.150-A.

MAS DE 150 RENGLONES (23.139-A)
    La hoja lleva todo menos los renglones, que van en "novedades.csv", al lado
    de la hoja. La hoja anota el sha256 y el tamano de ese archivo. En esa
    forma el alcance empieza "Esta hoja, con su archivo «novedades.csv»,
    lista las copias..." (23.151-A): arriba dice que la hoja no las lista.
    FORMATO DEL ARCHIVO (23.148-A), fijo y sin opciones: UTF-8 con marca de
    orden (BOM), separador punto y coma, fin de linea CRLF, todos los campos
    entre comillas dobles y una comilla dentro de un campo escrita dos veces
    (RFC 4180, con el separador cambiado). Primera linea: las diez columnas de
    N10. Despues un renglon por copia, con los mismos textos de celda de la hoja
    (N11). "La descarga termino en" va en la misma celda de la direccion,
    despues de un salto de linea.

"LA DESCARGA TERMINO EN" (N11, precisada por la 23.146-B)
    Sale solo si la direccion cambio de verdad. La busqueda ya lo decide
    (misma_direccion); aca se vuelve a controlar.

EL TAMANO se escribe con la regla de la 23.17-A: punto de miles desde cinco
    cifras ("216.576 bytes", "9876 bytes").

FALLA RUIDOSO
    Todo lo que la hoja dice se vuelve a controlar con la entrada: las fechas
    del tramo, el cierre (23.92-A), el dia de cada copia, que el nombre, el
    registro y el modulo cierren entre si, el orden, los sellos. Si algo no
    cierra: codigo 1 y no sale ninguna hoja.
    EL LOG ES PUBLICO: un error se dice con una frase fija y, si hace falta, el
    numero de renglon. Nunca con un dato de la entrada.

    LIMITES (lo que desde aca no se puede controlar): que las copias sean todas
    las del tramo, que cada renglon sea el del registro, cual es la copia
    anterior de la primera copia de cada nombre dentro del tramo, y los sellos.
    Lo dice la busqueda y lo comprueba la ventanilla con el paquete. Dentro del
    tramo si se controla: cada copia nombra como anterior a la que la hoja
    lista justo antes con ese nombre.

NO PISA NADA: la hoja se escribe en una carpeta donde no haya ya una hoja, su
    .sha256 ni un novedades.csv. Si algo de eso existe, frena (codigo 2) y no
    borra nada que no haya escrito esta corrida.

ESTA HOJA NO SE ENTREGA A NADIE hasta que la ventanilla sepa comprobarla: el
    texto dice "Cualquiera puede comprobar esta hoja". Testigo: HOJANOVEDADES.

USO
    python motor/hoja_novedades.py --entrada=novedades.json --salida=carpeta/hoja.json

CODIGOS DE SALIDA
    0  hoja armada
    1  la entrada no se pudo leer o no cierra: no sale ninguna hoja
    2  parametros invalidos
    3  no hay hoja: la busqueda no dio una lista, o es un caso sin texto aprobado
"""

import hashlib
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hoja import MESES, ErrorHoja, _con_coma, canonica  # noqa: E402
from novedades import (ARG, CIERRE, CORTE, DIRECCION, RE_COPIA, RE_REGISTRO, SHA, TOPE, _s,  # noqa: E402
                       misma_direccion)

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

ESQUEMA = "guarismo.hoja/2"
# Cambia con CADA cambio de texto, igual que en las hojas hermanas.
PLANTILLA = "plantilla-novedades-2027-01-01b"
ARCHIVO = "novedades.csv"

# --- Textos que se reutilizan tal cual de las hojas aprobadas ---------------
TXT_PRESENTA = "Guarismo guarda copias fechadas de datos que publican otros. No produce esos datos."
TXT_COMPROBAR = ("Cualquiera puede comprobar esta hoja en la ventanilla pública de Guarismo, sin ser "
                 "cliente y sin crear una cuenta.")
TXT_SELLO = ("Un sello prueba que lo sellado ya existía cuando se selló. La fecha y la hora de cada "
             "captura son las que anotó Guarismo en el registro.")
TXT_HORAS = "Las horas son de Argentina (UTC−3)."

# --- Textos nuevos (N1 a N15) ------------------------------------------------
N1 = "GUARISMO · Hoja de novedades"
N2 = "Novedades guardadas por Guarismo desde el {a} hasta el {b}, los dos días incluidos."
N2_UN_DIA = "Novedades guardadas por Guarismo el {a}."
N3A = ("En esta hoja, una novedad es una copia de un archivo o de una página que Guarismo guardó en "
       "una captura. No es una afirmación sobre todo lo que publicaron las fuentes: entre una captura "
       "y la siguiente pudo haber otros cambios, y Guarismo solo captura los archivos y las páginas "
       "que sigue.")
N3B = ("Una captura es una bajada de un archivo o de una página, con su fecha y hora. Cada copia de "
       "esta hoja figura en el registro de la descarga de su captura. Guarismo guardó una copia "
       "cuando no tenía anotada ninguna con ese nombre o cuando lo que bajó no coincidía con la "
       "última que tenía anotada.")
N3C = ("En las páginas web, Guarismo no siempre compara el archivo entero, porque hay páginas cuyo "
       "archivo puede cambiar de un pedido a otro aunque su listado sea el mismo. Según la página, "
       "mira el listado, el contenido visible, la fecha de modificación que la propia página declara "
       "o, si no hay otro dato, el archivo entero. Cuando no comparó el archivo entero, el criterio "
       "que usó queda anotado en el registro de la descarga.")
N4 = ("Esta hoja lista solo copias de archivos y de páginas web. No incluye los datos que Guarismo "
      "baja de servicios de consulta (API), como los del BCRA, datos.gob.ar y UN Comtrade, ni las "
      "series de su tablero.")
N5_TRAMO = "Desde el {a} hasta el {b}, los dos días incluidos, Guarismo guardó"
N5_UN_DIA = "El {a} Guarismo guardó"
N5_VARIAS = ("{n} copias de archivos o de páginas que tiene selladas, sin contar lo que nombra el "
             "párrafo anterior.")
N5_SON = "Son las {n} que lista esta hoja."
N5_UNA = ("1 copia de un archivo o de una página, que tiene sellada, sin contar lo que nombra el "
          "párrafo anterior. Es la que lista esta hoja.")
N5_DIA = ("Cada copia cuenta en el día de la fecha y la hora que lleva su nombre, pasadas a hora de "
          "Argentina (el nombre las lleva en UTC).")
N6 = ("Desde el {a} hasta el {b}, los dos días incluidos, no hay ninguna copia de un archivo ni de "
      "una página guardada y sellada por Guarismo, sin contar lo que nombra el párrafo anterior.")
N6_UN_DIA = ("Del {a} no hay ninguna copia de un archivo ni de una página guardada y sellada por "
             "Guarismo, sin contar lo que nombra el párrafo anterior.")
N7 = ("Son más de 150 y esta hoja no las lista: van en el archivo «novedades.csv» de su paquete, una "
      "por renglón, con los mismos datos que describe esta hoja.")
N8 = ("Si un archivo o una página no figura en un día, esta hoja no dice por qué: puede ser, entre "
      "otros motivos, que no haya cambiado, que haya cambiado de un modo que Guarismo no mira, que "
      "Guarismo no lo haya bajado ese día o que la descarga haya fallado. Esta hoja no lista las "
      "descargas fallidas.")
N9 = ("Entre el {a} y el {b} hay días de los que Guarismo no tiene sellado el registro de descarga "
      "de alguna de sus dos tandas diarias de capturas: {dias}.")
N10 = ["Captura", "Tipo", "Dirección pedida", "Copia", "Tamaño", "Huella (SHA-256)",
       "Última modificación que declaró el servidor de la fuente", "Copias anteriores",
       "Sello de la copia (fecha UTC)", "Sello del registro (fecha UTC)"]
N11_CUANDO = "{dia} a las {hora}"
N11_TIPO = {"archivo": "Archivo", "pagina": "Página"}
N11_TERMINO = "La descarga terminó en: {direccion}"
N11_BYTES = "{n} bytes"
N11_SIN_DATO = "Sin dato"
N11_PRIMERA = "Primera copia guardada con ese nombre."
N11_ANTERIOR = "Copia anterior con ese nombre: {nombre}."
N12A = ("«Página» es lo que el servidor entregó en la dirección de una página web que Guarismo sigue "
        "(un listado, un calendario o la página de una publicación). «Archivo» es cualquier otro: una "
        "planilla, un documento o una página web suelta, como una noticia.")
N12B = ("«Primera copia guardada con ese nombre» quiere decir que Guarismo no tiene sellada una copia "
        "anterior con ese nombre. No dice cuándo lo publicó la fuente, ni que Guarismo no tuviera el "
        "mismo contenido con otro nombre: puede ser que haya empezado a capturarlo ese día o que le "
        "haya cambiado el nombre. Un mismo nombre no garantiza que sea el mismo archivo de la fuente: "
        "copias con el mismo nombre pueden venir de direcciones distintas. La dirección de cada copia "
        "de esta hoja es la de su renglón. El nombre de cada copia termina con la fecha y la hora "
        "(UTC) en que empezó la tanda de capturas en la que se guardó, y con un número interno. Por "
        "eso puede diferir en algunos minutos de la hora de la captura. «Con ese nombre» compara el "
        "nombre sin esa parte final.")
N12C = ("La última modificación es la que declaró el servidor al responder el pedido, según la anotó "
        "Guarismo en el registro de la descarga. Guarismo no la comprobó. No es una fecha de "
        "publicación, y no es la fecha que algunas páginas declaran dentro de su propio código. «Sin "
        "dato»: el registro de la descarga no trae una última modificación.")
N12D = "La huella es el SHA-256 de la copia guardada."
N13 = ("Guarismo pidió cada archivo y cada página a la dirección que muestra su renglón, en la fecha "
       "y hora de su captura, según lo anotó en el registro de la descarga.")
N14 = ("Cada copia y cada registro están incluidos en el sello diario de Guarismo de la fecha que "
       "muestra su renglón (UTC). Los sellos se anclan en Bitcoin con OpenTimestamps.")
N15 = ("Esta hoja lista las copias de archivos y de páginas que Guarismo guardó entre las dos fechas "
       "que nombra y tiene selladas, con la dirección a la que pidió cada archivo o cada página, y "
       "cuándo. No dice qué contienen, no afirma que su contenido sea correcto, ni dice qué cambió en "
       "ellos ni por qué.")
N15_UN_DIA = ("Esta hoja lista las copias de archivos y de páginas que guardó Guarismo en la fecha "
              "que nombra y tiene selladas, con la dirección a la que pidió cada archivo o cada "
              "página, y cuándo. No dice qué contienen, no afirma que su contenido sea correcto, ni "
              "dice qué cambió en ellos ni por qué.")

# 23.151-A: con mas de 150 renglones el alcance empieza de otro modo; el resto, igual.
N15_EMPIEZA = "Esta hoja lista las copias"
N15_EMPIEZA_CON_ARCHIVO = "Esta hoja, con su archivo «novedades.csv», lista las copias"

# --- Formas -------------------------------------------------------------------
FECHA = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
HORA_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", re.ASCII)
# Como los nombra anclar_boveda.py: boveda/anclajes/AAAA/MM/anclaje_<fecha>_<corrida>.json
ANCLAJE = re.compile(r"boveda/anclajes/\d{4}/\d{2}/anclaje_\d{8}T\d{6}Z_[0-9A-Za-z]+\.json", re.ASCII)
NOMBRE = re.compile(r"([^/]+)_(\d{8}T\d{6}Z)_([^_/.]+)\.([^./]+)", re.ASCII)
CONTROL = re.compile("[\x00-\x1f\x7f-\x9f\u2028\u2029]")
EMPIEZA_BIEN = re.compile(r"[0-9A-Za-z]", re.ASCII)      # una celda del archivo: letra o numero
NUMERO = re.compile(r"[0-9]+", re.ASCII)
ENTERO_MAX = 2 ** 53
CAMPOS = ("capturado_utc", "tipo", "direccion", "direccion_final", "copia", "objeto", "bytes",
          "sha256", "ultima_modificacion_utc", "copia_anterior", "sello_copia", "anclaje_copia",
          "registro", "sello_registro", "anclaje_registro")
DATOS = tuple(c for c in CAMPOS if c != "copia")      # lo que la hoja guarda de cada renglon


class Mal(Exception):
    """La entrada no cierra: no sale ninguna hoja (codigo 1). El mensaje es una
    frase fija: nunca lleva un dato de la entrada."""


class SinTexto(Exception):
    """Un caso legitimo sin texto aprobado: no sale ninguna hoja (codigo 3)."""


# ---------------------------------------------------------------------------
# Castellano
# ---------------------------------------------------------------------------

def _larga(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _cuando(t):
    try:
        a = t.astimezone(ARG)
    except (OverflowError, ValueError):
        raise Mal("una hora fuera del calendario")
    return N11_CUANDO.format(dia=_larga(a.date()), hora=a.strftime("%H:%M"))


def _dias_texto(dias):
    """Como T14 de la hoja de versiones: "{dia}" o "del {dia} al {dia}", con la
    fecha completa, unidos con "; "."""
    tramos = []
    for x in dias:
        if tramos and x - tramos[-1][1] == timedelta(days=1):
            tramos[-1][1] = x
        else:
            tramos.append([x, x])
    return "; ".join(_larga(a) if a == b else f"del {_larga(a)} al {_larga(b)}" for a, b in tramos)


# ---------------------------------------------------------------------------
# La entrada, controlada (los mensajes son fijos)
# ---------------------------------------------------------------------------

def _fecha(v, que):
    if not isinstance(v, str) or not FECHA.fullmatch(v):
        raise Mal(f"{que}: no es una fecha AAAA-MM-DD")
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise Mal(f"{que}: una fecha que no existe en el calendario")


def _hora(v, que):
    if not isinstance(v, str) or not HORA_UTC.fullmatch(v):
        raise Mal(f"{que}: no es una hora UTC AAAA-MM-DDTHH:MM:SSZ")
    try:
        return datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise Mal(f"{que}: una hora que no existe")


def _hora_nombre(v, que):
    try:
        return datetime.strptime(v, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise Mal(f"{que}: el nombre lleva una fecha que no existe")


def _entero(v, que, minimo=0):
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v < ENTERO_MAX:
        raise Mal(f"{que}: no es un entero valido")
    return v


def _anclaje(v, que):
    if not isinstance(v, str) or not ANCLAJE.fullmatch(v):
        raise Mal(f"{que}: no es el nombre de un anclaje")
    return v


def _direccion(v, que):
    if not isinstance(v, str) or not re.match(r"https?://[^\s/]", v) or not DIRECCION.fullmatch(v):
        raise Mal(f"{que}: no es una direccion que se pueda mostrar")
    return v


def _renglon(x, i, desde, hasta, sello_cierre):
    r = f"renglon {i + 1}"
    if not isinstance(x, dict) or any(c not in x for c in CAMPOS):
        raise Mal(f"{r}: le falta un campo")
    objeto = x["objeto"]
    m = RE_COPIA.fullmatch(objeto) if isinstance(objeto, str) else None
    if not m or CONTROL.search(objeto):
        raise Mal(f"{r}: el objeto no es una copia de las dos carpetas")
    modulo, nombre, sello, corrida, ext = m.groups()
    if not NUMERO.fullmatch(corrida):
        raise Mal(f"{r}: el nombre de la copia no lleva una corrida numerica (caso 4)")
    copia = objeto.rsplit("/", 1)[-1]
    if x["copia"] != copia:
        raise Mal(f"{r}: el nombre de la copia no es el de su objeto")
    t_nombre = _hora_nombre(sello, r)
    dia = t_nombre.astimezone(ARG).date()
    if not desde <= dia <= hasta:
        raise Mal(f"{r}: la copia no es de un dia del tramo")
    cap = _hora(x["capturado_utc"], f"{r}, captura")
    if cap.astimezone(ARG).date() != dia:
        raise Mal(f"{r}: el dia de la captura no es el del nombre de la copia (caso 7)")
    if not isinstance(x["tipo"], str) or x["tipo"] not in N11_TIPO \
            or (modulo == "indec" and x["tipo"] != "archivo"):
        raise Mal(f"{r}: tipo desconocido, o una pagina en el modulo INDEC")
    direccion = _direccion(x["direccion"], f"{r}, direccion pedida")
    final = x["direccion_final"]
    if final is not None and misma_direccion(direccion, _direccion(final, f"{r}, direccion final")):
        raise Mal(f"{r}: la direccion final es la misma que la pedida (23.146-B)")
    misma = x.get("direccion_final_misma")
    if misma is not None and (final is not None or misma == direccion
                              or not misma_direccion(direccion, _direccion(misma, f"{r}, direccion final"))):
        raise Mal(f"{r}: las dos direcciones finales no cierran")
    _entero(x["bytes"], f"{r}, tamano")
    if not isinstance(x["sha256"], str) or not SHA.fullmatch(x["sha256"]):
        raise Mal(f"{r}: la huella no es un sha256")
    um = x["ultima_modificacion_utc"]
    t_um = None if um is None else _hora(um, f"{r}, ultima modificacion")
    ant = x["copia_anterior"]
    if ant is not None:
        a = NOMBRE.fullmatch(ant) if isinstance(ant, str) else None
        if not a or CONTROL.search(ant) or ant == copia or (a.group(1), a.group(4)) != (nombre, ext) \
                or _hora_nombre(a.group(2), f"{r}, copia anterior") > t_nombre:
            raise Mal(f"{r}: la copia anterior no cierra con el nombre de la copia")
    reg = RE_REGISTRO.fullmatch(x["registro"]) if isinstance(x["registro"], str) else None
    if not reg or reg.groups() != (modulo, sello, corrida):
        raise Mal(f"{r}: el registro no es el de la tanda de la copia")
    sellos = {}
    for k in ("sello_copia", "sello_registro"):
        sellos[k] = _fecha(x[k], f"{r}, {k}")
        if not cap.date() <= sellos[k] <= sello_cierre:
            raise Mal(f"{r}: un sello anterior a la captura o posterior al cierre")
    for k in ("anclaje_copia", "anclaje_registro"):
        _anclaje(x[k], f"{r}, {k}")
    fila = {
        "captura": _cuando(cap),
        "tipo": N11_TIPO[x["tipo"]],
        "direccion": direccion,
        "termino_en": None if final is None else N11_TERMINO.format(direccion=final),
        "copia": copia,
        "tamano": N11_BYTES.format(n=_con_coma(str(x["bytes"]))),
        "huella": x["sha256"],
        "ultima_modificacion": N11_SIN_DATO if t_um is None else _cuando(t_um),
        "copias_anteriores": N11_PRIMERA if ant is None else N11_ANTERIOR.format(nombre=ant),
        "sello_copia": _larga(sellos["sello_copia"]),
        "sello_registro": _larga(sellos["sello_registro"]),
    }
    return (cap, copia), {k: x[k] for k in DATOS}, fila, (modulo, nombre, ext, t_nombre, dia, ant)


# ---------------------------------------------------------------------------
# El archivo de los renglones (23.148-A)
# ---------------------------------------------------------------------------

def celdas(fila):
    """Las diez celdas de un renglon, en el orden de N10."""
    direccion = fila["direccion"] if fila["termino_en"] is None \
        else f"{fila['direccion']}\n{fila['termino_en']}"
    return [fila["captura"], fila["tipo"], direccion, fila["copia"], fila["tamano"], fila["huella"],
            fila["ultima_modificacion"], fila["copias_anteriores"], fila["sello_copia"],
            fila["sello_registro"]]


def archivo_csv(filas):
    """Los bytes exactos de novedades.csv."""
    lineas = [N10] + [celdas(f) for f in filas]
    for i, linea in enumerate(lineas[1:]):
        for c in linea:
            if not EMPIEZA_BIEN.match(c) or CONTROL.search(c.replace("\n", "")):
                raise SinTexto(f"renglon {i + 1}: una celda del archivo no empieza con una letra o un "
                               "numero (una planilla de calculo puede tomarla como formula), o trae "
                               "un caracter de control")
    texto = "".join(";".join('"' + c.replace('"', '""') + '"' for c in linea) + "\r\n" for linea in lineas)
    return b"\xef\xbb\xbf" + texto.encode("utf-8")


# ---------------------------------------------------------------------------
# La hoja
# ---------------------------------------------------------------------------

def armar_hoja(r):
    """Del resultado de motor/novedades.py a (hoja canonica, bytes del archivo o None)."""
    if not isinstance(r, dict) or r.get("tipo") != "novedades":
        raise Mal("la entrada no es un resultado de la busqueda de novedades")
    if r.get("resultado") in ("SIN_TRAMO", "SIN_HOJA"):
        raise SinTexto("la busqueda no dio una lista")
    if r.get("resultado") != "LISTA":
        raise Mal("la entrada trae un resultado que la hoja no conoce")
    desde, hasta = _fecha(r.get("desde"), "primer dia"), _fecha(r.get("hasta"), "ultimo dia")
    if not CORTE <= desde <= hasta:
        raise Mal("los dos dias del tramo no cierran")
    c = r.get("cierre")
    if not isinstance(c, dict):
        raise Mal("falta el cierre")
    cierre = {"anclaje": _anclaje(c.get("anclaje"), "cierre"), "hasta": c.get("hasta"), "sello": c.get("sello")}
    sello_cierre = _fecha(cierre["sello"], "sello del cierre")
    fin = datetime(hasta.year, hasta.month, hasta.day, tzinfo=ARG) + timedelta(days=1)
    cierre_hasta = _hora(cierre["hasta"], "cierre")
    if cierre_hasta < fin + CIERRE:
        raise Mal("el ultimo dia no esta cerrado (23.92-A)")
    if sello_cierre < cierre_hasta.date():
        raise Mal("el sello del cierre es anterior al cierre")
    renglones = r.get("renglones")
    if not isinstance(renglones, list) or _entero(r.get("n"), "la cuenta de copias") != len(renglones) \
            or type(r.get("tope")) is not int or r.get("tope") != TOPE or r.get("va_en_archivo") is not (len(renglones) > TOPE):
        raise Mal("la cuenta de copias no cierra con los renglones")
    n = len(renglones)
    claves, datos, filas, nombres = [], [], [], []
    for i, x in enumerate(renglones):
        k, d, f, nom = _renglon(x, i, desde, hasta, sello_cierre)
        claves.append(k), datos.append(d), filas.append(f), nombres.append(nom)
    if claves != sorted(claves) or len({d["objeto"] for d in datos}) != n:
        raise Mal("los renglones no estan en orden, o una copia se repite")
    # Las copias anteriores, contra la propia lista: dentro del tramo cada copia nombra a la que
    # la hoja lista justo antes con ese nombre, y la primera nombra una de antes del tramo (o ninguna).
    if len({(nom[0], k[1]) for nom, k in zip(nombres, claves)}) != n:
        raise Mal("dos renglones del mismo modulo llevan el mismo nombre de copia")
    grupos = {}
    for nom, k, d in zip(nombres, claves, datos):
        grupos.setdefault(nom[:3], []).append((nom[3], d["objeto"], k[1], nom[5]))
    for grupo in grupos.values():
        grupo.sort()
        for j, (_t, _objeto, _copia, ant) in enumerate(grupo):
            if j and ant != grupo[j - 1][2]:
                raise Mal("una copia no nombra como anterior a la que la hoja lista antes con ese nombre")
            if not j and ant is not None and not _hora_nombre(
                    NOMBRE.fullmatch(ant).group(2), "copia anterior").astimezone(ARG).date() < desde:
                raise Mal("la copia anterior de un renglon es del tramo y la hoja no la lista")
    dias = r.get("dias_sin_registro_de_una_tanda")
    if not isinstance(dias, list):
        raise Mal("faltan los dias sin registro")
    sin = [_fecha(d, "dia sin registro") for d in dias]
    if sin != sorted(set(sin)) or any(not desde <= d <= hasta for d in sin):
        raise Mal("los dias sin registro no cierran con el tramo")
    con_tanda = {}
    for nom in nombres:
        con_tanda.setdefault(nom[4], set()).add(nom[0])
    if any(len(con_tanda.get(d, ())) == 2 for d in sin):
        raise Mal("un dia figura sin el registro de una tanda y la hoja lista copias de las dos")
    anclajes = _entero(r.get("anclajes_hasta_el_cierre"), "la cuenta de anclajes", 1)
    primero = _anclaje(r.get("primer_anclaje"), "primer anclaje")
    if (anclajes == 1) != (primero == cierre["anclaje"]):
        raise Mal("el primer anclaje y el del cierre no cierran con la cuenta de anclajes")

    # El caso sin texto aprobado que se ve desde aca (el otro es una celda del archivo)
    un_dia = desde == hasta
    if sin and un_dia:
        raise SinTexto("un tramo de un solo dia al que le falta el registro de una tanda: N9 esta "
                       "escrito para dos fechas")

    a, b = _larga(desde), _larga(hasta)
    forma = "ninguna" if n == 0 else "archivo" if n > TOPE else "lista"
    if forma == "ninguna":
        sostiene = [N6_UN_DIA.format(a=a) if un_dia else N6.format(a=a, b=b)]
    else:
        sostiene = [N5_UN_DIA.format(a=a) if un_dia else N5_TRAMO.format(a=a, b=b)]
        if n == 1:
            sostiene.append(N5_UNA)
        else:
            cuantas = _con_coma(str(n))
            sostiene += [N5_VARIAS.format(n=cuantas), N7 if forma == "archivo" else N5_SON.format(n=cuantas)]
    sostiene.append(N5_DIA)
    alcance = N15_UN_DIA if un_dia else N15
    if forma == "archivo":
        if not alcance.startswith(N15_EMPIEZA):
            raise Mal("el alcance no empieza como se espera")
        alcance = N15_EMPIEZA_CON_ARCHIVO + alcance[len(N15_EMPIEZA):]
    crudo = archivo_csv(filas) if forma == "archivo" else None
    con_copias = forma != "ninguna"           # 23.149-A: sin copias, solo los textos que no hablan de renglones
    texto = {
        "titulo": N1,
        "presentacion": TXT_PRESENTA,
        "pregunta": N2_UN_DIA.format(a=a) if un_dia else N2.format(a=a, b=b),
        "definicion": [N3A, N3B, N3C],
        "no_incluye": N4,
        "sostiene": " ".join(sostiene),
        "dias_sin_registro": N9.format(a=a, b=b, dias=_dias_texto(sin)) if sin else None,
        "columnas": N10 if con_copias else [],
        "filas": filas if forma == "lista" else [],
        "no_dice": N8,
        "notas_columnas": [N12A, N12B, N12C, N12D] if con_copias else [],
        "horas": TXT_HORAS if con_copias else None,
        "origen": N13 if con_copias else None,
        "sellos": [N14, TXT_SELLO] if con_copias else [],
        "comprobar": TXT_COMPROBAR,
        "alcance": alcance if con_copias else None,
    }
    hoja = {
        "esquema": ESQUEMA, "plantilla": PLANTILLA, "tipo": "novedades", "registro": None,
        "forma": forma,
        "pedido": {"desde": desde.isoformat(), "hasta": hasta.isoformat()},
        "cierre": cierre, "primer_anclaje": primero, "anclajes_hasta_el_cierre": anclajes,
        "copias": n, "tope": TOPE,
        "renglones": datos if forma == "lista" else [],
        "archivo": None if crudo is None else {"nombre": ARCHIVO, "sha256": hashlib.sha256(crudo).hexdigest(),
                                               "bytes": len(crudo), "renglones": n},
        "dias_sin_registro": [d.isoformat() for d in sin],
        "texto": texto,
    }
    return hoja, crudo, filas


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def _imprimir(h, filas):
    t = h["texto"]
    print(f"   {t['titulo']}\n   {t['presentacion']}\n   {t['pregunta']}\n   {t['sostiene']}")
    if t["dias_sin_registro"]:
        print(f"   {t['dias_sin_registro']}")
    print(f"   forma: {h['forma']} · copias: {h['copias']} · renglones en la hoja: {len(t['filas'])}"
          f" · con 'La descarga termino en': {sum(1 for f in filas if f['termino_en'])}")
    ver = filas if len(filas) <= 4 else filas[:2] + filas[-2:]
    for f in ver:
        print("   · " + " | ".join(_s(c.replace("\n", " / "), 110) for c in celdas(f)))
    if len(filas) > 4:
        print(f"   (se muestran 4 de {len(filas)} renglones: los 2 primeros y los 2 ultimos)")
    if h["archivo"]:
        print(f"   {ARCHIVO}: {h['archivo']['bytes']} bytes · {h['archivo']['renglones']} renglones · "
              f"sha256 {h['archivo']['sha256']}")


def _borrar(rutas):
    for ruta in rutas:
        try:
            os.remove(ruta)
        except OSError:
            pass


def _sin_repetidas(pares):
    d = dict(pares)
    if len(d) != len(pares):
        raise Mal("la entrada trae una clave repetida")
    return d


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la hoja de novedades · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for x in argv:
        k, igual, v = x.partition("=")
        if not igual or k not in ("--entrada", "--salida") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    salida = args.get("salida", "")
    if not args.get("entrada") or not salida or os.path.basename(salida).lower() in ("", ARCHIVO):
        print("✗ parametros: --entrada=novedades.json --salida=carpeta/hoja.json")
        return 2
    al_lado = os.path.join(os.path.dirname(salida), ARCHIVO)
    rutas = [salida, salida + ".sha256", al_lado]
    if any(os.path.lexists(ruta) for ruta in rutas):
        print(f"✗ en la carpeta de salida ya hay una hoja, su .sha256 o un {ARCHIVO}: la hoja se "
              "escribe en una carpeta nueva. No se toco nada.")
        return 2
    try:
        with open(args["entrada"], encoding="utf-8") as f:
            entrada = json.loads(f.read(), object_pairs_hook=_sin_repetidas)
        hoja, crudo, filas = armar_hoja(entrada)
        datos = canonica(hoja)
    except SinTexto as e:
        print(f"▸ NO HAY HOJA · {e}\n   No se escribio ninguna hoja.")
        print("=" * 66)
        return 3
    except Mal as e:
        print(f"✗ no sale ninguna hoja: la entrada no cierra · {e}")
        return 1
    except (OSError, ValueError, ErrorHoja, KeyError, TypeError, AttributeError, IndexError,
            ArithmeticError, RecursionError) as e:
        print(f"✗ no sale ninguna hoja: {type(e).__name__}")
        return 1
    sha = hashlib.sha256(datos).hexdigest()
    escritos = []                            # solo se borra lo que escribio esta corrida
    try:
        for ruta, contenido in ((al_lado, crudo), (salida, datos),
                                (salida + ".sha256", f"{sha}  {os.path.basename(salida)}\n".encode("utf-8"))):
            if contenido is None:
                continue
            with open(ruta, "xb") as f:      # "x": si ya existe, falla; nunca pisa
                escritos.append(ruta)
                f.write(contenido)
    except OSError as e:
        _borrar(escritos)                    # nunca una hoja sin su sha256 ni sin su archivo
        print(f"✗ no se pudo escribir la hoja: {type(e).__name__}")
        return 1
    _imprimir(hoja, filas)
    print(f"\n   esquema {hoja['esquema']} · {hoja['plantilla']} · {len(datos)} bytes")
    print(f"   sha256 de la hoja: {sha}")
    print(f"   hoja en {_s(salida)} · sha256 en {_s(salida)}.sha256"
          + (f" · renglones en {_s(al_lado)}" if crudo is not None else ""))
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
