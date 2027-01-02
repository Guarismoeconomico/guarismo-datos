#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/paquete_novedades.py — EL PAQUETE DE PRUEBA DE LA "HOJA DE NOVEDADES" (D4).
SOLO LECTURA. Testigo: PAQUETENOVEDADES.

POR QUE ES UN ARCHIVO APARTE
    motor/paquete.py esta en produccion y arma los paquetes de las otras hojas.
    Este usa sus mismas piezas (las importa, no las copia) y no lo toca.

QUE LLEVA (el mismo guarismo.paquete/2: hoja, archivos, sellos)
    La hoja de novedades afirma que las copias que lista son TODAS las que
    Guarismo guardo y tiene selladas en el tramo, y de cada una dice lo que
    anoto su registro de descarga. El paquete trae con que rehacerlo sin entrar
    a la boveda:

    1. LA CADENA DE ANCLAJES ENTERA, una sola vez, desde el primero hasta el
       sello que cubre el anclaje de cierre. De ahi salen las copias del tramo
       (por la fecha de su nombre), su tamano y su huella, la copia anterior
       con ese nombre y los dias sin el registro de una tanda.
    2. LOS SELLOS: el de cada dia que la hoja nombra (el de cada copia y el de
       cada registro) y el del cierre. Entre todos se reparten la cadena, cada
       tramo arrancando donde cerro el anterior (el criterio de la 23.92-A).
       Cada uno viaja con su .ots.
    3. LOS REGISTROS DE DESCARGA de los renglones, enteros: de ahi salen la
       captura, el tipo, la direccion pedida y la ultima modificacion. Van solo
       los de las tandas que guardaron alguna copia del tramo. Las copias NO
       viajan: la hoja no abre ningun archivo.
    4. Con mas de 150 renglones, el archivo novedades.csv, en un campo mas
       del paquete: "dataset" (nombre, sha256 y los bytes en base64). La hoja
       lo nombra con su huella. REGLA: "dataset" esta si y solo si la hoja es
       de novedades con forma "archivo"; las otras hojas de guarismo.paquete/2
       no lo llevan, y la ventanilla publicada, que espera los campos de
       siempre, rechaza un paquete que lo traiga.

ANTES DE ARMARLO, REHACE LA HOJA
    Vuelve a correr la busqueda (motor/novedades.py) sobre el almacen, con el
    tramo que dice la hoja, y vuelve a armar la hoja (motor/hoja_novedades.py).
    Si no sale byte a byte la misma hoja que le dieron, NO sale paquete. Asi,
    todo lo que el paquete lleva es de la misma lectura que la hoja, y una
    hoja vieja, retocada o de otra plantilla no consigue paquete. Cada objeto
    del almacen se baja una sola vez.

    Despues cruza lo que junto: la cadena empieza en el primer anclaje que
    dice la hoja y tiene, hasta el de cierre, la cantidad que dice; cada copia
    y cada registro estan listados, con su huella, en el anclaje y bajo el
    sello que dice su renglon; y cada registro que viaja da la huella que
    lista su anclaje.

    El paquete es publico: ni un anclaje ni un registro puede traer la
    direccion del almacen, el numero de cuenta o sus claves. La busqueda ya
    frena ese caso (caso 2); aca se vuelve a controlar y, si pasa, no sale
    paquete.

LO QUE EL PAQUETE NO PUEDE PROBAR: lo que ningun anclaje lista (23.66); lo que
    la cadena liste despues del sello del cierre (el supuesto de la 23.92-A:
    la busqueda mira la cadena entera y el paquete llega hasta ese sello); y
    que ningun otro registro del tramo, de los que no viajan, nombre una copia.
    Eso y los casos 2 y 5 del papel de textos (un registro del tramo que no se
    lee, o un renglon que nombra un objeto que no esta en la cadena) se
    controlan al emitir, leyendo todos los registros del tramo: el paquete
    lleva solo los de los renglones. En una hoja sin copias no viaja ninguno.
    Los registros viajan ENTEROS, con el texto de los errores que anoto cada
    descarga fallida: antes de publicar un paquete hay que mirar que traen
    (va con la 23.69 y la 23.70).

EL PESO. Cada registro pesa unos 40 a 60 KB y va entero. La cadena crece unos
    15 objetos listados por dia.

QUE NO HACE
    No escribe en R2, ni en Supabase, ni en el repo. Lleva solo R2_* (lectura).
    No publica nada. LA VENTANILLA TODAVIA NO COMPRUEBA ESTE PAQUETE: es de
    prueba y no se entrega a nadie.
    EL LOG ES PUBLICO: imprime cuentas y tamanos, y los nombres, recortados y
    limpios. De un error inesperado, solo el tipo.

USO
    python motor/paquete_novedades.py --hoja=carpeta/hoja.json --salida=carpeta/paquete.json

CODIGOS DE SALIDA
    0  paquete armado
    1  no se pudo leer R2 o la hoja, o algo no cierra: no sale paquete
    2  parametros invalidos, faltan credenciales, o la salida ya existe
"""

import base64
import json
import os
import sys
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hoja import ErrorHoja, canonica  # noqa: E402
from indice import BUCKET_DEFAULT, RAIZ_REPO, _utc, cliente_r2  # noqa: E402
from paquete import (AVISOS, ESQUEMA_INDEC, ErrorPaquete, _canon, _controlar_interno, _sha,  # noqa: E402
                     _sha_texto, anclajes_del_tramo, cadena_entera, encadenar, leer_sellos, sello_y_ots)
import hoja_novedades as H  # noqa: E402
import novedades as N  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

HOJA_NOVEDADES = (H.ESQUEMA, H.PLANTILLA, "novedades")
SIEMPRE = datetime.max.replace(tzinfo=timezone.utc)


class UnaVez:
    """El almacen, leido una sola vez por objeto: la busqueda y el paquete
    usan exactamente los mismos bytes."""

    def __init__(self, s3):
        self.s3, self.cuerpos, self.listas = s3, {}, {}

    def list_objects_v2(self, **k):
        llave = _canon(k)
        if llave not in self.listas:
            self.listas[llave] = self.s3.list_objects_v2(**k)
        return self.listas[llave]

    def get_object(self, Bucket, Key):
        if Key not in self.cuerpos:
            self.cuerpos[Key] = self.s3.get_object(Bucket=Bucket, Key=Key)["Body"].read()
        cuerpo = self.cuerpos[Key]
        return {"Body": type("Cuerpo", (), {"read": lambda _s: cuerpo})()}

    def leer(self, bucket, clave):
        return self.get_object(bucket, clave)["Body"].read()


def _dia(v):
    try:
        if not isinstance(v, str) or len(v) != 10:
            raise ValueError
        return date.fromisoformat(v)
    except ValueError:
        raise ErrorPaquete("el tramo de la hoja no se lee")


def rehacer_hoja(almacen, bucket, hoja, raiz):
    """(resultado de la busqueda, hoja canonica en texto, bytes del archivo o None)."""
    pedido = hoja.get("pedido")
    if not isinstance(pedido, dict):
        raise ErrorPaquete("la hoja no trae su tramo")
    desde, hasta = _dia(pedido.get("desde")), _dia(pedido.get("hasta"))
    try:
        cadena = N.leer_cadena(almacen, bucket, raiz)
        r = N.novedades(lambda clave: almacen.leer(bucket, clave), cadena, desde, hasta,
                        lambda dia: os.path.isfile(os.path.join(raiz, "sellos", f"{dia}.json.ots")))
    except N.SinHoja as e:
        raise ErrorPaquete(f"la busqueda ya no da una lista para ese tramo ({e.resultado})")
    r = json.loads(N._canon(r))              # lo mismo que lee la hoja cuando se arma por pasos
    try:
        rehecha, crudo, _filas = H.armar_hoja(r)
        texto = canonica(rehecha).decode("utf-8")
    except (H.Mal, H.SinTexto, ErrorHoja):
        raise ErrorPaquete("con ese tramo el motor no arma una hoja")
    return r, texto, crudo


def _listado(texto_anclaje):
    try:
        return {o["clave"]: o["sha256"] for o in json.loads(texto_anclaje)["objetos"]}
    except (ValueError, KeyError, TypeError):
        raise ErrorPaquete("un anclaje de la cadena no tiene la forma conocida")


def pruebas(almacen, bucket, r, raiz):
    """(archivos, sellos) del paquete: los registros de los renglones y la
    cadena entera, repartida entre los sellos que la hoja nombra y el de cierre."""
    sellos = leer_sellos(raiz)
    renglones = r["renglones"]
    dias = {x[k] for x in renglones for k in ("sello_copia", "sello_registro")} | {r["cierre"]["sello"]}
    for dia in sorted(dias):
        if dia not in sellos or not sellos[dia][1]:
            raise ErrorPaquete(f"no encuentro sellos/{dia}.json con cabeza boveda")
        if not os.path.isfile(os.path.join(raiz, "sellos", f"{dia}.json.ots")):
            raise ErrorPaquete(f"el sello del {dia} todavia no tiene su .ots")

    del AVISOS[:]
    todos = cadena_entera(anclajes_del_tramo(almacen, bucket, None, SIEMPRE), sellos)

    # Las cadenas, una detras de la otra: cada una arranca donde cerro la anterior.
    usados, previo, previo_t = {}, None, None
    for dia in sorted(dias):
        cab = sellos[dia][1]
        cab_t = _utc(cab["capturado_en"])
        if previo_t is not None and cab_t <= previo_t:
            raise ErrorPaquete(f"el sello del {dia} no sigue al anterior del paquete")
        pasos = [{"clave": clave, "texto": texto} for gen, clave, texto in todos
                 if (previo_t is None or gen > previo_t) and gen <= cab_t]
        for p in pasos:
            _controlar_interno(p["texto"], "un anclaje")
        if encadenar(previo, pasos) != cab["hash_cadena"]:
            raise ErrorPaquete(f"la cadena recalculada no llega a la cabeza boveda del sello del {dia}")
        usados[dia] = {**sello_y_ots(dia, sellos, raiz), "cadena": {"previo": previo, "pasos": pasos}}
        previo, previo_t = cab["hash_cadena"], cab_t

    # La cadena del paquete es la de la hoja: mismo comienzo, mismo cierre, misma cuenta.
    en_orden = [p["clave"] for dia in sorted(usados) for p in usados[dia]["cadena"]["pasos"]]
    cierre = r["cierre"]["anclaje"]
    if not en_orden or en_orden[0] != r["primer_anclaje"]:
        raise ErrorPaquete("la cadena del paquete no empieza en el primer anclaje de la hoja")
    if cierre not in [p["clave"] for p in usados[r["cierre"]["sello"]]["cadena"]["pasos"]] \
            or en_orden.index(cierre) + 1 != r["anclajes_hasta_el_cierre"]:
        raise ErrorPaquete("el anclaje de cierre no esta donde dice la hoja")

    # Cada copia y cada registro, listados con su huella en el anclaje y bajo el sello de su renglon.
    listados = {}

    def listado(dia, anclaje):
        if (dia, anclaje) not in listados:
            paso = next((p for p in usados[dia]["cadena"]["pasos"] if p["clave"] == anclaje), None)
            if paso is None:
                raise ErrorPaquete("un anclaje que nombra un renglon no esta bajo el sello que dice")
            listados[(dia, anclaje)] = _listado(paso["texto"])
        return listados[(dia, anclaje)]

    registros = {}
    for x in renglones:
        if listado(x["sello_copia"], x["anclaje_copia"]).get(x["objeto"]) != x["sha256"]:
            raise ErrorPaquete("el anclaje de un renglon no lista la copia con su huella")
        sha = listado(x["sello_registro"], x["anclaje_registro"]).get(x["registro"])
        if not isinstance(sha, str) or registros.setdefault(x["registro"], sha) != sha:
            raise ErrorPaquete("el anclaje de un renglon no lista su registro de descarga")

    archivos = {}
    for clave, sha in sorted(registros.items()):
        datos = almacen.leer(bucket, clave)
        if _sha(datos) != sha:
            raise ErrorPaquete("un registro de descarga no da la huella que lista su anclaje")
        try:
            _controlar_interno(datos.decode("utf-8"), "un registro de descarga")
        except UnicodeDecodeError:
            raise ErrorPaquete("un registro de descarga no es texto")
        archivos[clave] = base64.b64encode(datos).decode("ascii")
    return archivos, usados


def armar_paquete(s3, bucket, texto_hoja, raiz):
    try:
        hoja = json.loads(texto_hoja)
    except ValueError:
        raise ErrorPaquete("la hoja no se lee")
    if not isinstance(hoja, dict) or (hoja.get("esquema"), hoja.get("plantilla"), hoja.get("tipo")) != HOJA_NOVEDADES:
        raise ErrorPaquete("no es una hoja de novedades de la plantilla que este paquete conoce")
    almacen = UnaVez(s3)
    r, rehecha, crudo = rehacer_hoja(almacen, bucket, hoja, raiz)
    if rehecha != texto_hoja:
        raise ErrorPaquete("la hoja no es la que arma hoy el motor con el almacen para ese tramo")
    archivos, usados = pruebas(almacen, bucket, r, raiz)
    paquete = {"esquema": ESQUEMA_INDEC, "hoja": texto_hoja, "hoja_sha256": _sha_texto(texto_hoja),
               "archivos": archivos, "sellos": usados}
    if crudo is not None:
        if hoja["archivo"] != {"nombre": H.ARCHIVO, "sha256": _sha(crudo), "bytes": len(crudo),
                               "renglones": len(r["renglones"])}:
            raise ErrorPaquete("el archivo de los renglones no es el que anota la hoja")
        paquete["dataset"] = {"nombre": H.ARCHIVO, "sha256": _sha(crudo),
                              "base64": base64.b64encode(crudo).decode("ascii")}
    return paquete, r


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · el paquete de la hoja de novedades · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--hoja", "--salida", "--raiz") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    salida = args.get("salida", "")
    if not args.get("hoja") or not salida:
        print("✗ parametros: --hoja=carpeta/hoja.json --salida=carpeta/paquete.json [--raiz=carpeta]")
        return 2
    if os.path.lexists(salida):
        print("✗ la salida ya existe: el paquete se escribe en un archivo nuevo. No se toco nada.")
        return 2
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
        with open(args["hoja"], "rb") as f:
            texto_hoja = f.read().decode("utf-8")
        paquete, r = armar_paquete(s3, bucket, texto_hoja, args.get("raiz") or RAIZ_REPO)
        datos = _canon(paquete).encode("utf-8")
    except ErrorPaquete as e:       # texto nuestro, con nombres del almacen a lo sumo: recortado y limpio
        print(f"✗ no sale paquete: {N._s(e, 200)}")
        return 1
    except Exception as e:          # R2 caido, credencial vencida, hoja ilegible: solo el tipo
        print(f"✗ no sale paquete: {type(e).__name__}")
        return 1
    try:
        with open(salida, "xb") as f:   # "x": si ya existe, falla; nunca pisa
            f.write(datos)
    except OSError as e:
        print(f"✗ no se pudo escribir el paquete: {type(e).__name__}")
        return 1
    hoja = json.loads(texto_hoja)
    pesos = [len(base64.b64decode(b)) for b in paquete["archivos"].values()]
    anclajes = [p["texto"] for s in paquete["sellos"].values() for p in s["cadena"]["pasos"]]
    print(f"   hoja: sha256 {paquete['hoja_sha256']} · forma {hoja['forma']} · {hoja['copias']} copias")
    print("   la hoja es, byte a byte, la que arma hoy el motor con el almacen para ese tramo")
    print(f"   registros de descarga de los renglones: {len(pesos)} · {sum(pesos)} bytes")
    print(f"   anclajes: {len(anclajes)} (la cadena entera hasta el sello del cierre) · "
          f"{sum(len(a.encode('utf-8')) for a in anclajes)} bytes")
    for aviso in AVISOS:
        print(f"   ⚠ {N._s(aviso, 200)}")
    dias = sorted(paquete["sellos"])
    print(f"   sellos: {len(dias)}, cada uno con su .ots · del {dias[0]} al {dias[-1]} · "
          "cada cadena cierra con la cabeza boveda de su sello")
    print(f"   cierre: {N._s(r['cierre']['anclaje'].rsplit('/', 1)[-1])} · sello {r['cierre']['sello']}")
    if "dataset" in paquete:
        print(f"   {H.ARCHIVO}: {len(base64.b64decode(paquete['dataset']['base64']))} bytes · "
              f"sha256 {paquete['dataset']['sha256']} (la que anota la hoja)")
    if not pesos:
        print("   ninguna copia en el tramo: el paquete lleva la hoja, la cadena y el sello del cierre")
    print(f"   paquete: {len(datos)} bytes en {N._s(salida)}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
