#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/paquete_documento.py — EL PAQUETE DE PRUEBA DE "COPIA DE UN DOCUMENTO" (D5). SOLO LECTURA.
Testigo: PAQUETEDOCUMENTO.

QUE LLEVA (el mismo guarismo.paquete/2: hoja, archivos, sellos)
    · archivos: dos, la COPIA del documento, entera, y el REGISTRO de la descarga de la captura.
    · sellos: el que incluye la copia y el que incluye el registro (uno solo si es el mismo), cada
      uno con su .ots y los anclajes que van desde el sello anterior hasta el (como en las hojas del
      INDEC, motor/paquete.py).
    No va la cadena entera: esta hoja no afirma que no haya otra captura ni otra copia.

ANTES DE ARMARLO, REHACE LA HOJA: vuelve a correr la busqueda y a armar la hoja sobre el almacen, y
    si no sale byte a byte la que le dieron, NO sale paquete.

El paquete es publico: ni el registro ni los anclajes pueden traer un dato interno del almacen. El
    registro viaja entero, con el texto de los errores de otras descargas de esa noche: antes de
    publicar un paquete hay que mirar que traen (23.69 y 23.70).

USO     python motor/paquete_documento.py --hoja=carpeta/hoja.json --salida=carpeta/paquete.json
SALIDAS 0 paquete armado · 1 algo no cierra o no se pudo leer · 2 parametros, credenciales o la salida ya existe
"""

import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hoja import ErrorHoja, canonica  # noqa: E402
from indice import BUCKET_DEFAULT, RAIZ_REPO, cliente_r2  # noqa: E402
from paquete import (ESQUEMA_INDEC, ErrorPaquete, _canon, _controlar_interno, _sha, _sha_texto,  # noqa: E402
                     cadena_del_sello, controlar_listado, leer_sellos, sello_y_ots)
from paquete_novedades import UnaVez, _dia  # noqa: E402
import documento as D  # noqa: E402
import hoja_documento as H  # noqa: E402
import novedades as N  # noqa: E402

HOJA_DOCUMENTO = (H.ESQUEMA, H.PLANTILLA, "documento")


def armar_paquete(s3, bucket, texto_hoja, raiz):
    try:
        hoja = json.loads(texto_hoja)
    except ValueError:
        raise ErrorPaquete("la hoja no se lee")
    if not isinstance(hoja, dict) or (hoja.get("esquema"), hoja.get("plantilla"), hoja.get("tipo")) != HOJA_DOCUMENTO:
        raise ErrorPaquete("no es una hoja de documento de la plantilla que este paquete conoce")
    almacen, pedido = UnaVez(s3), hoja.get("pedido")
    if not isinstance(pedido, dict) or not isinstance(pedido.get("documento"), str):
        raise ErrorPaquete("la hoja no trae su pedido")
    modulo, _barra, nombre = pedido["documento"].partition("/")
    try:
        cadena = N.leer_cadena(almacen, bucket, raiz)
        r = D.buscar(lambda c: almacen.leer(bucket, c), cadena, modulo, nombre, _dia(pedido.get("fecha")),
                     lambda d: os.path.isfile(os.path.join(raiz, "sellos", f"{d}.json.ots")))
        rehecha = canonica(H.armar_hoja(json.loads(_canon(r)))).decode("utf-8")
    except N.SinHoja:
        raise ErrorPaquete("la busqueda ya no da un documento para ese pedido")
    except (H.Mal, H.SinTexto, ErrorHoja):
        raise ErrorPaquete("con ese pedido el motor no arma una hoja")
    if rehecha != texto_hoja:
        raise ErrorPaquete("la hoja no es la que arma hoy el motor con el almacen para ese pedido")
    sellos, memo, archivos, usados = leer_sellos(raiz), {}, {}, {}
    for que, clave, sha, dia, anclaje in (
            ("la copia", r["objeto"], r["sha256"], r["sello_copia"], r["anclaje_copia"]),
            ("el registro", r["registro"], r["sha256_registro"], r["sello_registro"], r["anclaje_registro"])):
        datos = almacen.leer(bucket, clave)
        if _sha(datos) != sha:
            raise ErrorPaquete(f"{que}: el almacen no da la huella de la hoja")
        if que == "el registro":
            _controlar_interno(datos.decode("utf-8"), que)
        if dia not in usados:
            previo, pasos = cadena_del_sello(almacen, bucket, dia, sellos, que, memo)
            for p in pasos:
                _controlar_interno(p["texto"], "un anclaje")
            usados[dia] = {**sello_y_ots(dia, sellos, raiz), "cadena": {"previo": previo, "pasos": pasos}}
        controlar_listado(usados[dia]["cadena"]["pasos"], anclaje, dia, clave, sha, que)
        archivos[clave] = base64.b64encode(datos).decode("ascii")
    return {"esquema": ESQUEMA_INDEC, "hoja": texto_hoja, "hoja_sha256": _sha_texto(texto_hoja),
            "archivos": archivos, "sellos": usados}, r


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · el paquete de la copia de un documento · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--hoja", "--salida", "--raiz") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    salida = args.get("salida", "")
    if not args.get("hoja") or not salida or os.path.lexists(salida):
        print("✗ parametros: --hoja=carpeta/hoja.json --salida=carpeta/paquete.json (que no exista)")
        return 2
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        with open(args["hoja"], "rb") as f:
            texto = f.read().decode("utf-8")
        paquete, r = armar_paquete(s3, os.getenv("R2_BUCKET") or BUCKET_DEFAULT, texto, args.get("raiz") or RAIZ_REPO)
        datos = _canon(paquete).encode("utf-8")
        with open(salida, "xb") as f:
            f.write(datos)
    except ErrorPaquete as e:
        print(f"✗ no sale paquete: {N._s(e, 200)}")
        return 1
    except Exception as e:
        print(f"✗ no sale paquete: {type(e).__name__}")
        return 1
    pasos = sum(len(s["cadena"]["pasos"]) for s in paquete["sellos"].values())
    print("   la hoja es, byte a byte, la que arma hoy el motor con el almacen para ese pedido")
    print(f"   copia {r['bytes']} bytes · registro {len(base64.b64decode(paquete['archivos'][r['registro']]))} bytes · "
          f"{len(paquete['sellos'])} sello(s) · {pasos} anclaje(s)")
    print(f"   paquete: {len(datos)} bytes · hoja sha256 {paquete['hoja_sha256']}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
