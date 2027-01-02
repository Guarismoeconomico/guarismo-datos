#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/paquete_serie.py — EL PAQUETE DE PRUEBA DE "SERIE ENTERA A UNA FECHA". SOLO LECTURA. Testigo: PAQUETESERIE.

QUE LLEVA: exactamente lo mismo que el de "Valor que figuraba a una fecha" para esa captura (motor/paquete.py,
    sin tocarlo): guarismo.paquete/2 con la planilla, el registro y sus sellos si la serie es del Excel del INDEC;
    guarismo.paquete/1 con la foto de ese dia si es de datos.gob. "serie.csv" NO viaja: sale de ahi (23.175-A).

ANTES DE ARMARLO, REHACE LA HOJA sobre el almacen: si no sale byte a byte la que le dieron, NO sale paquete.

USO     python motor/paquete_serie.py --hoja=carpeta/hoja.json --salida=carpeta/paquete.json
SALIDAS 0 paquete armado · 1 algo no cierra o no se pudo leer · 2 parametros, credenciales o la salida ya existe
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asof import ErrorLector  # noqa: E402
from hoja import SERIES_INDEC, ErrorHoja, canonica, leer_asof  # noqa: E402
from indice import BUCKET_DEFAULT, RAIZ_REPO, cliente_r2  # noqa: E402
from paquete import (ESQUEMA, ESQUEMA_INDEC, ErrorPaquete, _canon, _sha_texto, leer_sellos,  # noqa: E402
                     prueba_de_captura, pruebas_indec)
from paquete_novedades import UnaVez  # noqa: E402
import hoja_serie as H  # noqa: E402
import serie as S  # noqa: E402

HOJA_SERIE = (H.ESQUEMA, H.PLANTILLA, "serie")


def armar_paquete(s3, bucket, texto_hoja, raiz):
    try:
        hoja = json.loads(texto_hoja)
    except ValueError:
        raise ErrorPaquete("la hoja no se lee")
    if not isinstance(hoja, dict) or (hoja.get("esquema"), hoja.get("plantilla"), hoja.get("tipo")) != HOJA_SERIE:
        raise ErrorPaquete("no es una hoja de serie entera de la plantilla que este paquete conoce")
    pedido = hoja.get("pedido")
    if not isinstance(pedido, dict) or not all(isinstance(pedido.get(k), str) for k in ("serie", "fecha")):
        raise ErrorPaquete("la hoja no trae su pedido")
    almacen, serie = UnaVez(s3), pedido["serie"]
    indice = S.indice_de(almacen, bucket, serie, raiz)
    if serie not in indice:
        raise ErrorPaquete("esa serie no esta en el archivo")
    try:
        rehecha, _csv = H.armar_hoja(leer_asof(_canon(S.buscar(almacen, bucket, indice, serie, pedido["fecha"]))))
        rehecha = canonica(rehecha).decode("utf-8")
    except (H.Mal, H.SinTexto, ErrorHoja, ErrorLector):
        raise ErrorPaquete("con ese pedido el motor no arma una hoja")
    if rehecha != texto_hoja:
        raise ErrorPaquete("la hoja no es la que arma hoy el motor con el almacen para ese pedido")
    cap, sellos = hoja["captura"], leer_sellos(raiz)
    comun = {"hoja": texto_hoja, "hoja_sha256": _sha_texto(texto_hoja)}
    if serie in SERIES_INDEC:
        archivos, usados = pruebas_indec(almacen, bucket, [cap], sellos, raiz)
        return {"esquema": ESQUEMA_INDEC, **comun, "archivos": archivos, "sellos": usados}
    return {"esquema": ESQUEMA, **comun, "capturas": [prueba_de_captura(almacen, bucket, cap, sellos, raiz)]}


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · el paquete de la serie entera · SOLO LECTURA")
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
        paquete = armar_paquete(s3, os.getenv("R2_BUCKET") or BUCKET_DEFAULT, texto, args.get("raiz") or RAIZ_REPO)
        datos = _canon(paquete).encode("utf-8")
        with open(salida, "xb") as f:
            f.write(datos)
    except ErrorPaquete as e:
        print(f"✗ no sale paquete: {str(e)[:200]}")
        return 1
    except Exception as e:
        print(f"✗ no sale paquete: {type(e).__name__}")
        return 1
    print("   la hoja es, byte a byte, la que arma hoy el motor con el almacen para ese pedido")
    print(f"   {paquete['esquema']} · {len(datos)} bytes · hoja sha256 {paquete['hoja_sha256']}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
