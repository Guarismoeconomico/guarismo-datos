#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/serie.py — "SERIE ENTERA A UNA FECHA": la busqueda. SOLO LECTURA. Testigo: BUSCASERIE.

QUE CONTESTA
    Que traia la serie S, entera, en la captura de Guarismo del dia D: todos sus periodos con su valor.

LA CAPTURA es la misma que elige "Valor que figuraba a una fecha" (motor/asof.py, regla 23.8-B): la ultima
    valida de ese dia. Un dia sin cambios tambien contesta, con las dos pruebas (23.65-A). La lectura y sus
    controles (huella del objeto, huella de la serie, forma de cada punto) son los de asof.py e indec.py,
    sin tocarlos: aca solo se piden todos los periodos en vez de uno.

RESULTADOS
    SERIE      la serie entera, con su origen
    SIN_HOJA   ese dia no hay una captura valida, o la serie no se puede escribir como archivo. Dice por que.

USO     python motor/serie.py --serie=indec_emae_desest --fecha=2026-12-12 [--salida=carpeta/serie.json]
        --raiz=carpeta   solo para pruebas
SALIDAS 0 SERIE · 1 no se pudo leer o no se pudo comprobar · 2 parametros · 3 SIN_HOJA
"""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asof as A  # noqa: E402
from indice import BUCKET_DEFAULT, RAIZ_REPO, cliente_r2, construir_indice  # noqa: E402

MAX_PERIODOS = 20000


def buscar(s3, bucket, indice, serie, fecha):
    """SERIE o SIN_HOJA (con su motivo). Lanza ErrorLector si la captura elegida no se puede comprobar."""
    base = {"tipo": "serie", "serie": serie, "fecha": fecha}
    buenas = [c for c in indice[serie] if A._dia(c) == fecha and A._usable(c)]
    if not buenas:
        return {**base, "resultado": "SIN_HOJA", "motivo": "ese dia no hay una captura valida de esa serie"}
    s = (A.leer_serie_indec if A._es_indec(serie) else A.leer_serie)(s3, bucket, buenas[-1], serie)
    puntos = [[p, v] for p, v in s["valores"].items()]
    if len(puntos) > MAX_PERIODOS or any(not a[0] < b[0] for a, b in zip(puntos, puntos[1:])):
        return {**base, "resultado": "SIN_HOJA", "motivo": "los periodos de la serie no vienen en orden, o son demasiados"}
    return {**base, "resultado": "SERIE", "puntos": puntos,
            "as_of": A.as_of(s3, bucket, indice, serie, puntos[-1][0], fecha)}


def indice_de(s3, bucket, serie, raiz):
    if A._es_indec(serie):
        from indec import construir_indice_indec as construir
    else:
        construir = construir_indice
    return construir(s3, bucket, raiz=raiz)[0]


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · serie entera a una fecha · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--serie", "--fecha", "--salida", "--raiz") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    serie, fecha, salida = args.get("serie", ""), args.get("fecha", ""), args.get("salida")
    try:
        bien = A.SERIE.fullmatch(serie) and A.FECHA.fullmatch(fecha) and date.fromisoformat(fecha)
    except ValueError:
        bien = False
    if not bien or (salida is not None and (not salida or os.path.lexists(salida))):
        print("✗ parametros: --serie=nombre --fecha=AAAA-MM-DD [--salida=carpeta/serie.json, que no exista]")
        return 2
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
        indice = indice_de(s3, bucket, serie, args.get("raiz") or RAIZ_REPO)
        if serie not in indice:
            print("✗ esa serie no esta en el archivo")
            return 2
        r = buscar(s3, bucket, indice, serie, fecha)
    except Exception as e:      # el texto de un error puede traer la direccion del almacen: el log es publico
        print(f"✗ no se pudo leer o comprobar la captura: {type(e).__name__}. No se entrega ningun numero.")
        return 1
    if salida:
        try:
            with open(salida, "x", encoding="utf-8") as f:
                f.write(A._canon(r) + "\n")
        except OSError as e:
            print(f"✗ no se pudo escribir la salida: {type(e).__name__}")
            return 1
    if r["resultado"] == "SIN_HOJA":
        print(f"▸ SIN_HOJA · {serie} · {fecha}\n   {r['motivo']}")
        return 3
    o = r["as_of"]["origen"]
    print(f"▸ SERIE · {serie} · {fecha}\n   {len(r['puntos'])} periodos, de {r['puntos'][0][0]} a {r['puntos'][-1][0]}")
    print(f"   capturado: {o['capturado_arg']} · {o['objeto']}\n   huella de la serie: {o['sha256_puntos']}"
          f"\n   sello: {o['dia_de_sello'] or 'sin anclar todavia'}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
