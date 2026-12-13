#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/paquete.py — PIEZA 5 DEL MOTOR (1 de 2): el paquete de prueba. SOLO LECTURA.

POR QUE EXISTE (consulta 23.19 -> A, ajustada por Fredjug: "listo y con moño")
    La ventanilla publica tiene que poder comprobar una hoja SIN entrar a la
    boveda: guarismo-crudo NO es de lectura publica (23.3-A, verificado el
    21-nov-2026) y asi tiene que seguir. Entonces la prueba viaja con la hoja.

    El paquete junta, para cada captura de la hoja que trae un valor:
      · el archivo capturado, entero (los bytes del .ndjson.gz de R2)
      · el anclaje que lo lista, y los anclajes que siguen hasta el sello
        (el texto exacto que esta en R2)
      · el hash_cadena previo, para recalcular la cadena boveda
      · el sello del dia (sellos/AAAA-MM-DD.json) y su .ots, tal como estan
        en el repo
    Con eso, cualquiera recalcula todo en su propia compu (motor/ventanilla/):
    el sha del archivo, el valor adentro, el anclaje, la cadena hasta la
    cabeza "boveda" del sello, y el sello en Bitcoin. No hace falta confiar en
    Guarismo ni en ningun servidor nuestro.

LA CADENA, TAL COMO LA ESCRIBE anclar_boveda.py (verificado en el codigo)
    texto_anclaje  = _canon(anclaje) + "\\n"            (los bytes de R2)
    sha256_anclaje = sha256(texto_anclaje)
    contenido      = _canon({guarismo: "anclaje de la bóveda", tipo, anclaje
                             (la clave), sha256_anclaje, n_objetos,
                             bytes_total, desde, hasta, run_id, commit})
    hash_contenido = sha256(contenido)
    hash_cadena    = sha256((hash_cadena_previo or "") + hash_contenido)
    La fila usa generado_utc del anclaje como capturado_en, y el sello copia
    ese capturado_en en su cabeza "boveda". Todos los campos del contenido
    salen del anclaje mismo: la fila se reconstruye sin leer Supabase.

    El sello de la hoja es el PRIMERO cuya cabeza boveda es de ese anclaje o
    posterior (indice.dia_de_sello). Puede haber mas de un anclaje entre el
    sello anterior y ese: el paquete lleva todos, en orden. Si la cadena
    recalculada no llega a la cabeza del sello, NO sale paquete.

QUE NO HACE
    No escribe en R2, ni en Supabase, ni en el repo. Lleva solo R2_* (lectura).
    No publica el paquete: eso es la pieza 7 (enero, con SI explicito), en un
    deposito publico aparte que guarda solo paquetes de hojas emitidas.

USO
    python motor/paquete.py --hoja=hoja.json --salida=paquete.json

CODIGOS DE SALIDA
    0  paquete armado
    1  no se pudo leer R2 o la hoja, o algo no cierra: no sale paquete
    2  parametros invalidos o faltan credenciales
"""

import base64
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indice import (BUCKET_DEFAULT, PREFIJO_ANCLAJES, RAIZ_REPO,  # noqa: E402
                    _leer, _utc, cliente_r2, listar)

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

ESQUEMA = "guarismo.paquete/1"
CON_ARCHIVO = ("VALOR", "VACIO", "PERIODO_FUERA")


class ErrorPaquete(Exception):
    """Algo no cierra. No sale paquete."""


def _canon(obj):
    """Identico a anclar_boveda._canon y al sellador."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str)


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _sha_texto(s):
    return _sha(s.encode("utf-8"))


def contenido_de_fila(clave, texto_anclaje):
    """La fila de guarismo_historico que anclar_boveda.py inserta por este
    anclaje, reconstruida desde el anclaje (mismo codigo, mismos campos)."""
    a = json.loads(texto_anclaje)
    return _canon({
        "guarismo": "anclaje de la bóveda",
        "tipo": a["tipo"],
        "anclaje": clave,
        "sha256_anclaje": _sha_texto(texto_anclaje),
        "n_objetos": a["n_objetos"],
        "bytes_total": a["bytes_total"],
        "desde": a["desde"],
        "hasta": a["hasta"],
        "run_id": a["run_id"],
        "commit": a["commit"],
    })


def encadenar(previo, pasos):
    """hash_cadena despues de aplicar, en orden, los anclajes de `pasos`."""
    h = previo
    for p in pasos:
        h = _sha_texto((h or "") + _sha_texto(contenido_de_fila(p["clave"], p["texto"])))
    return h


def leer_sellos(raiz):
    """{fecha: (texto, cabeza_boveda)} de sellos/AAAA-MM-DD.json."""
    carpeta = os.path.join(raiz, "sellos")
    out = {}
    for nombre in sorted(os.listdir(carpeta)):
        if len(nombre) != 15 or not nombre.endswith(".json"):
            continue
        with open(os.path.join(carpeta, nombre), "rb") as f:
            crudo = f.read()
        s = json.loads(crudo.decode("utf-8"))
        out[nombre[:10]] = (crudo, (s.get("cabezas") or {}).get("boveda"))
    return out


def anclajes_del_tramo(s3, bucket, desde, hasta):
    """[(generado_utc, clave, texto)] de los anclajes con generado_utc en
    (desde, hasta], en orden. desde=None: desde el principio."""
    tramo = []
    for clave in sorted(c for c in listar(s3, bucket, PREFIJO_ANCLAJES) if c.endswith(".json")):
        texto = _leer(s3, bucket, clave).decode("utf-8")
        gen = _utc(json.loads(texto).get("generado_utc"))
        if gen is None:
            raise ErrorPaquete(f"anclaje sin generado_utc: {clave}")
        if (desde is None or gen > desde) and gen <= hasta:
            tramo.append((gen, clave, texto))
    tramo.sort()
    return tramo


def prueba_de_captura(s3, bucket, cap, sellos, raiz):
    """Todo lo que hace falta para comprobar UNA captura de la hoja."""
    rot = cap["rotulo"]
    datos = _leer(s3, bucket, cap["objeto"])
    if _sha(datos) != cap["sha256_objeto"]:
        raise ErrorPaquete(f"{rot}: el objeto de R2 no da el sha de la hoja")
    dia = cap.get("dia_de_sello")
    if not dia:
        raise ErrorPaquete(f"{rot}: la captura todavia no tiene sello (pieza 7: no se emite sin sello)")
    if dia not in sellos or not sellos[dia][1]:
        raise ErrorPaquete(f"{rot}: no encuentro sellos/{dia}.json con cabeza boveda")
    texto_sello, cab = sellos[dia]
    cab_t = _utc(cab["capturado_en"])

    # El sello anterior con una cabeza boveda MAS VIEJA da el hash_cadena previo.
    previo, previo_t = None, None
    for fecha in sorted(f for f in sellos if f < dia):
        c = sellos[fecha][1]
        if c and _utc(c["capturado_en"]) < cab_t:
            previo, previo_t = c["hash_cadena"], _utc(c["capturado_en"])

    tramo = anclajes_del_tramo(s3, bucket, previo_t, cab_t)
    pasos = [{"clave": clave, "texto": texto} for _, clave, texto in tramo]
    if cap["anclaje"] not in {p["clave"] for p in pasos}:
        raise ErrorPaquete(f"{rot}: el anclaje {cap['anclaje']} no esta entre el sello "
                           f"anterior y el del {dia}")
    if encadenar(previo, pasos) != cab["hash_cadena"]:
        raise ErrorPaquete(f"{rot}: la cadena recalculada no llega a la cabeza boveda "
                           f"del sello del {dia}")
    anc = next(p for p in pasos if p["clave"] == cap["anclaje"])
    listado = {o.get("clave"): o.get("sha256") for o in json.loads(anc["texto"]).get("objetos") or []}
    if listado.get(cap["objeto"]) != cap["sha256_objeto"]:
        raise ErrorPaquete(f"{rot}: el anclaje no lista el objeto con su sha")

    ots_ruta = os.path.join(raiz, "sellos", f"{dia}.json.ots")
    with open(ots_ruta, "rb") as f:
        ots = f.read()
    return {
        "rotulo": rot,
        "objeto": {"clave": cap["objeto"], "sha256": cap["sha256_objeto"],
                   "bytes": len(datos), "gz_base64": base64.b64encode(datos).decode("ascii")},
        "cadena": {"previo": previo, "pasos": pasos},
        "sello": {"dia": dia, "archivo": f"sellos/{dia}.json",
                  "json": texto_sello.decode("utf-8"),
                  "ots_base64": base64.b64encode(ots).decode("ascii")},
    }


def armar_paquete(s3, bucket, texto_hoja, raiz):
    hoja = json.loads(texto_hoja)
    if not isinstance(hoja, dict) or hoja.get("esquema") != "guarismo.hoja/1":
        raise ErrorPaquete("la hoja no tiene el esquema guarismo.hoja/1")
    sellos = leer_sellos(raiz)
    capturas = [prueba_de_captura(s3, bucket, c, sellos, raiz)
                for c in hoja.get("capturas") or [] if c.get("resultado") in CON_ARCHIVO]
    return {
        "esquema": ESQUEMA,
        "hoja": texto_hoja,
        "hoja_sha256": _sha_texto(texto_hoja),
        "capturas": capturas,
    }


def main(argv):
    args = {}
    for a in argv:
        if a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            args[k] = v.strip()
    print("=" * 66)
    print("  GUARISMO — Motor · pieza 5 · el paquete de prueba · SOLO LECTURA")
    print("=" * 66)
    if not args.get("hoja") or not args.get("salida"):
        print("✗ parametros: --hoja=hoja.json --salida=paquete.json")
        return 2
    s3 = cliente_r2()
    if s3 is None:
        print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
        return 2
    bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
    try:
        with open(args["hoja"], "rb") as f:
            texto_hoja = f.read().decode("utf-8")
        paquete = armar_paquete(s3, bucket, texto_hoja, args.get("raiz") or RAIZ_REPO)
    except (OSError, ValueError, KeyError, ErrorPaquete) as e:
        print(f"✗ no sale paquete: {type(e).__name__}: {e}")
        return 1
    except Exception as e:  # R2 caido, credencial vencida: igual de ruidoso
        print(f"✗ no sale paquete (R2): {type(e).__name__}: {e}")
        return 1
    datos = _canon(paquete).encode("utf-8")
    with open(args["salida"], "wb") as f:
        f.write(datos)
    print(f"   hoja: sha256 {paquete['hoja_sha256']}")
    for c in paquete["capturas"]:
        print(f"   · {c['rotulo']}: {c['objeto']['clave']} ({c['objeto']['bytes']} bytes) · "
              f"{len(c['cadena']['pasos'])} anclaje(s) hasta el sello del {c['sello']['dia']} · "
              f"la cadena cierra con la cabeza boveda")
    if not paquete["capturas"]:
        print("   · ninguna captura con archivo: el paquete lleva solo la hoja")
    print(f"   paquete: {len(datos)} bytes en {args['salida']}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
