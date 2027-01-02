#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/documento.py — la BUSQUEDA de "copia de un documento a una fecha" (D5). SOLO LECTURA.

Testigo de pegado: BUSCADOCUMENTO.

QUE CONTESTA
    Dados UN documento (modulo y nombre con que Guarismo lo guarda) y UN dia
    (hora argentina), cual es la copia que Guarismo bajo en su captura de ese
    dia, con lo que hace falta para la hoja. No lee nada de lo que el documento
    dice adentro: mira solo como empieza, para no entregar una pagina de error
    guardada con nombre de planilla.

    Contesta una de dos cosas:
      DOCUMENTO  la copia y su captura.
      SIN_HOJA   ese dia no hay una captura que se pueda entregar. Dice por que.

UN DIA SIN CAMBIOS TAMBIEN CONTESTA (el criterio de la 23.65-A)
    La copia se guarda solo cuando cambia; los demas dias queda el registro de
    la descarga, que dice la huella de lo que se bajo y que copia le
    corresponde. Ese dia se contesta con las dos pruebas: el registro del dia y
    la copia guardada antes. SOLO si lo que se bajo era identico, byte por
    byte, a la copia: en algunas paginas web Guarismo compara el listado o el
    contenido visible y no el archivo entero; si ese dia el archivo era otro,
    no hay copia exacta de lo que se bajo y no hay hoja.

VARIAS CAPTURAS EN UN DIA (las primeras semanas de la boveda): vale la ultima
    que se puede usar, como en la hoja de "un dia" (motor/asof.py).

QUE DOCUMENTOS: los de boveda/indec/ y boveda/mecanicad/ pedidos a un sitio
    .gob.ar. Los de afuera (USDA, NOAA) no salen hasta confirmar su licencia
    (23.97-A). El almacen de fuentes privadas no se mira: es otro.

DE DONDE SALE CADA COSA: de la cadena de anclajes, recalculada contra los
    sellos publicados (motor/novedades.py), y del registro de descarga de ese
    dia, que figura en ella con su huella.

EL LOG ES PUBLICO: lo que viene del almacen se imprime recortado y limpio; de
    un error, solo el tipo.

USO
    python motor/documento.py --documento=indec/emae_mensual --fecha=AAAA-MM-DD
                              [--salida=archivo.json] [--raiz=carpeta_del_repo]

CODIGOS DE SALIDA
    0  DOCUMENTO
    1  no se pudo leer el almacen o los sellos, o la cadena no cierra
    2  parametros mal escritos, o faltan las credenciales de lectura
    3  SIN_HOJA: una respuesta legitima
"""

import hashlib
import json
import os
import re
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indice import BUCKET_DEFAULT, RAIZ_REPO, _leer, _utc, cliente_r2  # noqa: E402
from paquete import AVISOS, ErrorPaquete  # noqa: E402
import novedades as N  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

NOMBRE = re.compile(r"[0-9A-Za-z][0-9A-Za-z_.-]{0,180}", re.ASCII)
# El sitio tiene que ser .gob.ar, escrito en minusculas y sin usuario ni nada raro antes de la barra.
OFICIAL = re.compile(r"https?://(?:[a-z0-9-]+\.)+gob\.ar(?::(?:80|443))?/", re.ASCII)
PAGINAS = ("html", "htm")
MAX_CORRIDA = timedelta(hours=6)         # los dos supuestos de siempre (23.92-A)
RELOJ = timedelta(minutes=15)
MAX_BYTES = 32 * 1024 * 1024

HORA_CAPTURA = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\+00:00|Z)", re.ASCII)   # como la escribe la captura
EXTENSION = re.compile(r"[0-9A-Za-z]{1,8}", re.ASCII)

SinHoja = N.SinHoja


def no(motivo, nombres=()):
    raise SinHoja("SIN_HOJA", motivo, nombres)


def parece_pagina(b):
    """True si el archivo empieza como una pagina web. La misma regla que
    _es_html de los modulos de captura, sin mirar las cabeceras."""
    cabeza = b[:2048]
    if cabeza.startswith(b"\xef\xbb\xbf"):
        cabeza = cabeza[3:]
    cabeza = cabeza.lstrip(b" \t\n\r\x0b\x0c").lower()
    return cabeza.startswith(b"<!doctype") or cabeza.startswith(b"<html") or b"<html" in cabeza[:1024]


def _subida(leer, anclaje, clave):
    """La hora en que el almacen dice que recibio el objeto, segun su anclaje."""
    for o in json.loads(leer(anclaje).decode("utf-8"))["objetos"]:
        if o["clave"] == clave:
            return N._hora_anclaje(o["last_modified"])
    return None


def _de_este_documento(e, modulo, nombre):
    """El renglon es de este documento. Un archivo lleva su nombre en `archivo`;
    una pagina, solo en el nombre de su copia."""
    if e.get("archivo") is not None:
        return e["archivo"] == nombre
    m = N.RE_COPIA.fullmatch(e["objeto"]) if isinstance(e.get("objeto"), str) else None
    return bool(m) and m.group(1) == modulo and m.group(2) == nombre


def _una_captura(e, modulo, reg, copias, cadena, leer, ots, dia):
    """Lo que dice un renglon, controlado. SinHoja con el motivo si no se puede entregar."""
    if "error" in e:
        no("ese dia la descarga del documento fallo")
    tipo = e.get("tipo")
    if modulo == "indec":
        if "tipo" in e:
            no("un renglon del modulo INDEC con tipo")
        tipo = "archivo"
    if not isinstance(tipo, str) or tipo not in N.TIPOS:
        no("un renglon de un tipo que la hoja no conoce")
    if e.get("retroceso_por_error"):
        no("ese dia se bajo el archivo de otro periodo porque el vigente no respondio")
    if not isinstance(e.get("cambio"), bool):
        no("el registro no dice si la copia se guardo en esa captura")
    objeto = e.get("objeto")
    if not isinstance(objeto, str) or objeto not in copias:
        no("el registro no nombra una copia que figure en la cadena")
    c = copias[objeto]
    guardo = (c["modulo"], c["sello"], c["corrida"]) == reg["tanda"]
    if c["modulo"] != modulo or guardo is not e["cambio"] or (not guardo and not c["t"] < reg["t"]):
        no("el registro y la copia que nombra no cierran")
    if e.get("sha256") != c["sha256"] or isinstance(e.get("bytes"), bool) or e.get("bytes") != c["bytes"]:
        if e["cambio"]:
            no("la copia no tiene la huella o el tamano que dice su registro")
        no("lo que se bajo ese dia no era identico, byte por byte, a la copia guardada: no hay copia exacta")
    if not EXTENSION.fullmatch(c["ext"]):
        no("la copia tiene una extension que la hoja no muestra")
    try:
        cap = _utc(e["capturado_utc"]) if HORA_CAPTURA.fullmatch(e["capturado_utc"]) else None
    except (KeyError, ValueError, TypeError):
        cap = None
    if cap is None or N._dia(cap) != dia:
        no("la hora de la captura no es de ese dia")
    url, final = e.get("url"), e.get("url_final")
    if not isinstance(url, str) or not N.DIRECCION.fullmatch(url):
        no("el registro no trae una direccion pedida que se pueda mostrar")
    if final is not None and not (isinstance(final, str) and N.DIRECCION.fullmatch(final)):
        no("el registro trae una direccion final que no se lee")
    if not OFICIAL.match(url) or (final and not OFICIAL.match(final)):
        no("el documento no es de un sitio oficial argentino (.gob.ar): falta confirmar su licencia")
    a_copia, a_reg = cadena[c["anclaje"]], cadena[reg["anclaje"]]
    for s in (a_copia["sello"], a_reg["sello"]):
        if not ots(s):
            no("un sello diario todavia no tiene su .ots")
    sube = _subida(leer, a_reg["clave"], reg["clave"])
    if sube is None or not cap - RELOJ <= sube <= cap + MAX_CORRIDA + RELOJ:
        no("la hora en que se subio el registro no cierra con la de la captura")
    # La hoja dice que cada sello es posterior a la captura de lo que incluye: la lista diaria no pudo armarse antes.
    if a_reg["generado"] < cap - RELOJ or a_copia["generado"] < c["t"] - RELOJ:
        no("una lista diaria dice haberse armado antes que la captura que incluye")
    # Y la copia: se subio en su tanda y, si no se guardo en esta captura, antes de esta captura. Sin esto,
    # un objeto vuelto a subir despues pasaria por "una copia que Guarismo habia guardado".
    subio = _subida(leer, a_copia["clave"], objeto)
    if subio is None or not c["t"] - RELOJ <= subio <= c["t"] + MAX_CORRIDA + RELOJ or (not guardo and subio > cap + RELOJ):
        no("la hora en que se subio la copia no cierra con la de su captura")
    if not 0 < c["bytes"] <= MAX_BYTES:
        no("la copia esta vacia o es demasiado grande para viajar en un paquete")
    datos = leer(objeto)
    if len(datos) != c["bytes"] or hashlib.sha256(datos).hexdigest() != c["sha256"]:
        raise ErrorPaquete("la copia del almacen no da la huella que lista su anclaje")
    declara = e.get("content_type")
    if c["ext"].lower() not in PAGINAS and (parece_pagina(datos) or (isinstance(declara, str) and "html" in declara.lower())):
        no("lo guardado ese dia es una pagina web con nombre de otro tipo de archivo: es una captura fallida")
    return {
        "capturado_utc": N._iso(cap),
        "tipo_de_documento": N.TIPOS[tipo],
        "direccion": url,
        "direccion_final": final if final and not N.misma_direccion(url, final) else None,
        "copia": objeto.rsplit("/", 1)[-1], "objeto": objeto,
        "bytes": c["bytes"], "sha256": c["sha256"],
        "ultima_modificacion_utc": N._ultima_modificacion(e, objeto),
        "guardada_en_esta_captura": guardo,
        "sello_copia": a_copia["sello"], "anclaje_copia": a_copia["clave"],
        "registro": reg["clave"], "sha256_registro": reg["sha256"],
        "sello_registro": a_reg["sello"], "anclaje_registro": a_reg["clave"],
    }


def buscar(leer, cadena, modulo, nombre, dia, ots):
    """El resultado DOCUMENTO, o SinHoja. `leer(clave)` devuelve los bytes de un
    objeto; `ots(dia)` dice si sellos/<dia>.json.ots existe."""
    copias, registros = N._clasificar(cadena)
    del_dia = sorted(((r["t"], k, r) for k, r in registros.items() if k[0] == modulo and N._dia(r["t"]) == dia),
                     key=lambda x: (x[0], x[1]), reverse=True)
    if not del_dia:
        no("ese dia no hay ningun registro de descarga sellado de ese grupo de documentos")
    motivos, vistos, usable = [], 0, None
    for t, tanda, r in del_dia:
        crudo = leer(r["clave"])
        if len(crudo) != r["bytes"] or hashlib.sha256(crudo).hexdigest() != r["sha256"]:
            raise ErrorPaquete("un registro de descarga no da la huella que lista su anclaje")
        try:
            texto = crudo.decode("utf-8")
            entradas = json.loads(texto)["entradas"]
            if not isinstance(entradas, list) or any(not isinstance(e, dict) for e in entradas):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            no("un registro de ese dia no se puede leer", [r["clave"]])
        suyos = [e for e in entradas if _de_este_documento(e, modulo, nombre)]
        if not suyos:
            continue
        vistos += 1
        try:
            if N._trae_interno(texto):
                no("el registro de ese dia trae un dato interno del almacen: no puede viajar")
            if len(suyos) != 1:
                no("el registro trae mas de un renglon de ese documento")
            usable = usable or _una_captura(suyos[0], modulo, dict(r, tanda=tanda), copias, cadena, leer, ots, dia)
        except SinHoja as e:
            motivos.append(e.motivo)
    if usable is None:
        no(motivos[0] if motivos else "ese dia no hay ninguna captura de ese documento, o su descarga fallo")
    return dict(usable, tipo="documento", resultado="DOCUMENTO", modulo=modulo, nombre=nombre,
                fecha=dia.isoformat(), capturas_de_ese_dia=vistos)


def _parametros(argv):
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--documento", "--fecha", "--salida", "--raiz") or k[2:] in args:
            return None, "parametro desconocido o repetido"
        args[k[2:]] = v.strip()
    modulo, barra, nombre = (args.get("documento") or "").partition("/")
    if not barra or modulo not in N.MODULOS or not NOMBRE.fullmatch(nombre):
        return None, "--documento=indec/<nombre> o --documento=mecanicad/<nombre>"
    try:
        if not N.DIA.fullmatch(args.get("fecha") or ""):
            raise ValueError
        args["dia"] = date.fromisoformat(args["fecha"])
    except ValueError:
        return None, "--fecha=AAAA-MM-DD"
    return dict(args, modulo=modulo, nombre=nombre), None


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · copia de un documento a una fecha (busqueda) · SOLO LECTURA")
    print("=" * 66)
    args, por_que = _parametros(argv)
    if args is None:
        print(f"✗ parametros: {por_que}")
        return 2
    bucket, raiz = os.getenv("R2_BUCKET") or BUCKET_DEFAULT, args.get("raiz") or RAIZ_REPO
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        cadena = N.leer_cadena(s3, bucket, raiz)
        print(f"   cadena sellada: {len(cadena)} anclajes")
        for aviso in AVISOS:
            print(f"   ⚠ {N._s(aviso, 200)}")
        r = buscar(lambda clave: _leer(s3, bucket, clave), cadena, args["modulo"], args["nombre"], args["dia"],
                   lambda d: os.path.isfile(os.path.join(raiz, "sellos", f"{d}.json.ots")))
    except SinHoja as e:
        r = {"tipo": "documento", "resultado": "SIN_HOJA", "modulo": args["modulo"], "nombre": args["nombre"],
             "fecha": args["dia"].isoformat(), "motivo": e.motivo}
        print(f"\n▸ SIN_HOJA · {N._s(args['nombre'])} · {r['fecha']}\n   {e.motivo}")
        for n in e.nombres[:5]:
            print(f"      ⚠ {N._s(n, 200)}")
    except ErrorPaquete as e:
        print(f"✗ algo del almacen no cierra: {N._s(e, 160)}")
        return 1
    except Exception as e:
        print(f"✗ no pude leer el almacen o los sellos: {type(e).__name__}")
        return 1
    else:
        print(f"\n▸ DOCUMENTO · {N._s(r['copia'], 140)}")
        print(f"   captura {r['capturado_utc']} · {r['tipo_de_documento']} · {r['bytes']} bytes · {r['sha256'][:12]}…")
        print(f"   {'la copia se guardo en esta captura' if r['guardada_en_esta_captura'] else 'identico a una copia guardada antes'}"
              f" · capturas de ese dia: {r['capturas_de_ese_dia']}")
        print(f"   {N._s(r['direccion'], 140)}")
        print(f"   ultima modificacion: {r['ultima_modificacion_utc'] or 'sin dato'} · sellos {r['sello_copia']} / {r['sello_registro']}")
    texto = N._canon(r)
    print(f"\n   sha256 del resultado: {hashlib.sha256(texto.encode('utf-8')).hexdigest()}")
    if args.get("salida"):
        try:
            with open(args["salida"], "w", encoding="utf-8") as f:
                f.write(texto + "\n")
        except OSError as e:
            print(f"✗ no pude escribir la salida: {type(e).__name__}")
            return 1
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0 if r["resultado"] == "DOCUMENTO" else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
