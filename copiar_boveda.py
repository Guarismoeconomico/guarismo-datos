#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copiar_boveda.py - Segunda copia de la boveda, en otro proveedor (consulta 23.59-A).

POR QUE EXISTE
    Hasta el 15-dic-2026 lo que guarda la boveda en R2 tenia una sola copia.
    Los sellos en Bitcoin prueban que esos archivos existieron, pero no los
    devuelven si se pierden. Este script los copia a Backblaze B2.

QUE HACE
    0. Le pregunta a Backblaze hasta donde llega la clave de la copia, y si el
       bucket tiene puesto el candado.
    1. Lista los dos lados y los compara por nombre, tamanio y etag.
    2. Copia lo que falta. Antes de subir controla el archivo contra su
       .sha256 (si tiene); despues lo baja de B2 y compara la huella.
    3. Simulacro: baja de B2 una muestra de lo que ya estaba y la compara con
       su .sha256. Una copia que no se probo recuperar no es un respaldo.

QUE NO HACE NUNCA
    No borra nada, en ningun lado. No escribe en R2. No pisa un archivo que ya
    esta en B2: boveda/, archivo/ y crudo/ se escriben UNA vez, asi que si el
    original es distinto de la copia, o ya no esta, eso es una ALARMA y la
    corrida termina en rojo. La copia buena queda como estaba.
    Si lo que falta es un archivo viejo en la COPIA, se vuelve a copiar, pero
    tambien es una ALARMA: alguien lo borro, y puede ser una clave robada.
    La unica excepcion es _estado/, que se reescribe todos los dias: ahi se
    sube la version nueva (B2 conserva las anteriores).

MODOS
    --seco         no escribe nada: dice que copiaria, cuanto pesa, y las alarmas.
    (sin opcion)   copia.
    --todo         ademas, el simulacro recorre TODOS los archivos, no la muestra.
    --primera      solo para la primera copia (o si se corto): no avisa que falta
                   todo. En cualquier otra corrida, que falte uno viejo es ALARMA.

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET (guarismo-crudo)
    B2_ENDPOINT, B2_KEY_ID, B2_APP_KEY, B2_BUCKET
    La clave de B2 tiene que ser de ese bucket solo: si alcanza a otro, no se
    hace nada. El panel de Backblaze no ofrece una que lea y escriba pero no
    borre (16-dic-2026), y la que ofrece tambien puede cambiar la configuracion
    del bucket (23.72-A). Este programa no borra, y contra un borrado ajeno lo
    que protege es el Object Lock del bucket: compliance, 365 dias (23.73-A;
    nadie puede borrar un archivo antes del plazo, ni el duenio de la cuenta).
    Si se ve que el candado es otro, no se copia nada. La clave del panel no
    tiene permiso para leerlo (corrida 49837465144), pero tampoco para
    cambiarlo: entonces se dice, y se mira en la consola de Backblaze. OJO: desde diciembre de 2027 se destraban los
    primeros archivos; hay que renovar antes.

CODIGO DE SALIDA
    0 todo copiado y controlado · 1 alarma o error · 2 falta configuracion
"""
import base64
import datetime as dt
import hashlib
import json
import os
import random
import re
import sys
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor

FIJOS = ("boveda/", "archivo/", "crudo/")      # se escriben una vez
MOVILES = ("_estado/",)                        # se reescriben
MUESTRA = 25
TOPE_AVISOS = 20
HILOS = 8
PRUEBAS = {"prueba-candado.txt"}      # la prueba del candado del 16-dic-2026, subida a mano
DIAS_ANTES = 1             # lo que ya existia un dia antes de la ultima copia tiene que estar
AUTORIZAR = "https://api.backblazeb2.com/b2api/v4/b2_authorize_account"
NECESITA = {"listFiles", "readFiles", "writeFiles"}
SOBRAN = {"writeKeys", "deleteKeys", "deleteBuckets", "bypassGovernance"}     # con esto se frena
MODO_CANDADO, DIAS_CANDADO = "COMPLIANCE", 365     # 23.73-A: de ahi para arriba
# Lo que conviene saber que la clave puede hacer, con su nombre en Backblaze.
DELICADOS = {"deleteFiles": "borrar archivos", "bypassGovernance": "saltear el candado (governance)",
             "writeFileRetentions": "poner o cambiar el candado de un archivo",
             "writeFileLegalHolds": "poner o sacar retenciones legales",
             "writeBucketRetentions": "cambiar el candado del bucket", "writeBuckets": "cambiar la configuracion del bucket",
             "deleteBuckets": "borrar el bucket", "writeKeys": "crear claves", "deleteKeys": "borrar claves",
             "listAllBucketNames": "ver los nombres de los otros buckets"}


def cliente(endpoint, clave, secreto):
    import boto3
    from botocore.config import Config
    if "://" not in endpoint:
        endpoint = "https://" + endpoint
    # La region va en la firma: en B2 es la del endpoint (s3.<region>.backblazeb2.com)
    # y en R2 es siempre "auto".
    m = re.search(r"//s3\.([a-z0-9-]+)\.backblazeb2\.com", endpoint)
    # B2 no acepta los checksums que boto3 agrega por su cuenta desde la 1.36.
    return boto3.client(
        "s3", endpoint_url=endpoint.rstrip("/"),
        aws_access_key_id=clave, aws_secret_access_key=secreto,
        region_name=m.group(1) if m else "auto",
        config=Config(signature_version="s3v4",
                      request_checksum_calculation="when_required",
                      response_checksum_validation="when_required",
                      max_pool_connections=HILOS + 2,
                      retries={"max_attempts": 5, "mode": "standard"}))


def controlar_clave(kid, clave, bucket):
    """Los permisos si la clave es solo de ese bucket y alcanza para copiar, o
    None. Nunca imprime la respuesta: trae un token y el numero de cuenta."""
    print("▸ Hasta donde llega la clave de la copia")
    firma = base64.b64encode(f"{kid}:{clave}".encode()).decode()
    pedido = urllib.request.Request(AUTORIZAR, headers={"Authorization": "Basic " + firma})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        permiso = json.loads(r.read().decode("utf-8"))["apiInfo"]["storageApi"]["allowed"]
    suyos = permiso.get("buckets")
    if not isinstance(suyos, list) or not suyos:
        print("   ✗ la clave alcanza a TODOS los buckets de la cuenta: no se hace nada")
        return None
    if [b.get("name") for b in suyos] != [bucket]:
        print(f"   ✗ la clave no es solo del bucket de la copia ({len(suyos)} en total): no se hace nada")
        return None
    if permiso.get("namePrefix"):
        print("   ✗ la clave esta limitada a una parte del bucket: no alcanza para copiar todo")
        return None
    puede = set(permiso.get("capabilities") or [])
    if NECESITA - puede:
        print(f"   ✗ a la clave le falta: {', '.join(sorted(NECESITA - puede))}")
        return None
    for k, que in DELICADOS.items():
        print(f"   · {que}: {'SI' if k in puede else 'no'}")
    print(f"   · otros permisos, sin detallar: {len(puede - NECESITA - set(DELICADOS))}")
    if SOBRAN & puede:
        print("   ✗ la clave puede manejar claves, borrar el bucket o saltear el candado: no se hace nada")
        return None
    print("   ✓ solo este bucket, y alcanza para listar, leer y escribir")
    return puede


def controlar_candado(s3, bucket, puede):
    """False si lo que se suba no va a quedar trabado como se decidio (23.73-A).
    Si la clave no puede leerlo, lo dice y sigue: tampoco lo puede cambiar, y
    lo confirma la consola (16-dic-2026: predeterminado, 365 dias)."""
    try:
        regla = (s3.get_object_lock_configuration(Bucket=bucket)["ObjectLockConfiguration"]
                 .get("Rule") or {}).get("DefaultRetention") or {}
    except Exception as e:
        if ((getattr(e, "response", None) or {}).get("Error") or {}).get("Code") == "AccessDenied" and "writeBucketRetentions" not in puede:
            print("   ? la clave no puede leer el candado del bucket (tampoco cambiarlo): mirarlo en la consola")
            return True
        print(f"   ✗ no pude ver el candado del bucket ({motivo(e)})")
        return False
    modo, dias = str(regla.get("Mode") or "").upper(), regla.get("Days") or 365 * (regla.get("Years") or 0)
    if modo != MODO_CANDADO or not isinstance(dias, int) or dias < DIAS_CANDADO:
        print(f"   ✗ el candado del bucket no es el decidido ({MODO_CANDADO.lower()}, {DIAS_CANDADO} dias o mas): "
              + ("no hay uno puesto" if not modo else f"es {re.sub('[^A-Z]', '', modo)[:12].lower()}, {dias if isinstance(dias, int) else '?'} dias"))
        return False
    print(f"   ✓ candado del bucket: {modo.lower()}, {dias} dias para todo lo que se suba")
    return True


def listar(s3, bucket, prefijo):
    """{clave: (bytes, etag, fecha de subida)}"""
    out, token = {}, None
    while True:
        args = {"Bucket": bucket, "Prefix": prefijo}
        if token:
            args["ContinuationToken"] = token
        r = s3.list_objects_v2(**args)
        for o in r.get("Contents") or []:
            out[o["Key"]] = (o["Size"], (o.get("ETag") or "").strip('"').lower(), o.get("LastModified"))
        if not r.get("IsTruncated"):
            return out
        token = r["NextContinuationToken"]


def bajar(s3, bucket, clave):
    r = s3.get_object(Bucket=bucket, Key=clave)
    return r["Body"].read(), r.get("ContentType") or "application/octet-stream", r.get("Metadata") or {}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def es_md5(e):
    return re.fullmatch(r"[0-9a-f]{32}", e) is not None


def iguales(a, b):
    """El etag es el MD5 solo si el archivo se subio entero; con '-' no se compara."""
    if a[0] != b[0]:
        return False
    if es_md5(a[1]) and es_md5(b[1]):
        return a[1] == b[1]
    return True


def huella_declarada(s3, bucket, clave, presentes):
    """El sha256 del archivo .sha256 de al lado, o None si no tiene."""
    lado = clave + ".sha256"
    if clave.endswith(".sha256") or lado not in presentes:
        return None
    partes = bajar(s3, bucket, lado)[0].decode("utf-8", "replace").split()
    return partes[0].lower() if partes else ""


def motivo(e):
    """El tipo y el codigo del servidor, nunca el texto (puede traer el host)."""
    cod = str(((getattr(e, "response", None) or {}).get("Error") or {}).get("Code") or getattr(e, "code", "") or "")
    return f"{type(e).__name__} {re.sub(r'[^A-Za-z0-9]', '', cod)[:40]}".strip()


def mb(n):
    return f"{n / 1e6:.1f} MB"


class Avisos:
    def __init__(self):
        self.n = 0
        self.llave = threading.Lock()

    def __call__(self, texto):
        with self.llave:
            self.n += 1
            if self.n <= TOPE_AVISOS:
                print(f"   ✗ {texto}")
            elif self.n == TOPE_AVISOS + 1:
                print("   ✗ ... hay mas: se cuentan, no se listan")


def correr(origen, borigen, copia, bcopia, seco=False, todo=False, hoy=None, primera=False):
    alarma = Avisos()
    r2, b2 = {}, {}
    print("▸ Comparar los dos lados")
    for p in FIJOS + MOVILES:
        a, b = listar(origen, borigen, p), listar(copia, bcopia, p)
        r2.update(a)
        b2.update(b)
        print(f"   {p:<10} original {len(a):>6} archivos, {mb(sum(x[0] for x in a.values())):>10}"
              f" · copia {len(b):>6}, {mb(sum(x[0] for x in b.values())):>10}")
    otros = {k.split("/")[0] + "/" if re.match(r"[a-z_]{1,20}/", k) else "otro lugar (no se nombra)"
             for k in listar(origen, borigen, "") if not k.startswith(FIJOS + MOVILES)}
    for c in sorted(otros):
        alarma(f"hay algo en el original que este programa NO copia: {c} (sumarlo a FIJOS o a MOVILES)")
    ajenos = sum(1 for k in listar(copia, bcopia, "") if not k.startswith(FIJOS + MOVILES) and k not in PRUEBAS)
    if ajenos:
        alarma(f"hay {ajenos} archivo(s) en la copia que este programa no subio (fuera de sus carpetas)")
    ciegos = [k for k in r2 if k in b2 and not (es_md5(r2[k][1]) and es_md5(b2[k][1]))]
    if ciegos:
        alarma(f"{len(ciegos)} archivos sin etag MD5 en algun lado: se compararon SOLO por tamanio")
    marcas = [k for k in r2 if k.endswith("/") and not r2[k][0]]
    for k in marcas:
        del r2[k]
        b2.pop(k, None)
    if marcas:
        print(f"   {len(marcas)} marcas de carpeta, vacias: no se copian")
    if not any(k.startswith("boveda/") for k in r2):
        alarma("el original no tiene NADA bajo boveda/: no se copia nada")
        return 1

    fijos = [k for k in r2 if k.startswith(FIJOS)]
    faltan = sorted(k for k in fijos if k not in b2)
    for k in sorted(k for k in fijos if k in b2 and not iguales(r2[k], b2[k])):
        alarma(f"ORIGINAL Y COPIA NO COINCIDEN (no se pisa nada): {k} · original {r2[k][0]} bytes, copia {b2[k][0]}")
    for k in sorted(k for k in b2 if k.startswith(FIJOS) and k not in r2):
        alarma(f"DESAPARECIO DEL ORIGINAL (la copia lo tiene): {k}")
    # En la primera copia falta todo, y si se corta falta una parte: para eso
    # esta --primera. Despues, que falte uno viejo es siempre una alarma.
    if not primera:
        # Contra la ultima subida y no contra hoy: si la copia estuvo unos dias
        # sin correr, lo capturado en esos dias es nuevo. Sin nada en la copia,
        # falta todo y se avisa todo.
        ultima = max((b2[k][2] for k in b2 if b2[k][2]), default=None)
        for k in sorted(k for k in r2 if k.startswith(MOVILES) and k not in b2):
            alarma(f"FALTABA EN LA COPIA UN ARCHIVO DE ESTADO (nuevo, o alguien lo borro): {k}")
        for k in faltan:
            if ultima is None or (r2[k][2] and r2[k][2] < ultima - dt.timedelta(days=DIAS_ANTES)):
                alarma(f"FALTABA EN LA COPIA, Y NO ES NUEVO (¿alguien lo borro?): {k}")
    moviles = sorted(k for k in r2 if k.startswith(MOVILES) and (k not in b2 or not iguales(r2[k], b2[k])))
    lista = faltan + moviles
    print(f"▸ Para copiar: {len(faltan)} nuevos y {len(moviles)} de estado · {mb(sum(r2[k][0] for k in lista))}")

    trabados = []

    def copiar(k):
        try:
            datos, tipo, meta = bajar(origen, borigen, k)
            h = sha(datos)
            dice = huella_declarada(origen, borigen, k, r2)
            if dice is not None and dice != h:
                alarma(f"el original no coincide con su .sha256, no se copia: {k}")
                return 0
            # Con Content-MD5 el servidor rechaza una subida que llego daniada.
            copia.put_object(Bucket=bcopia, Key=k, Body=datos, ContentType=tipo,
                             ContentMD5=base64.b64encode(hashlib.md5(datos).digest()).decode(),
                             Metadata={**meta, "sha256": h})
            r = copia.get_object(Bucket=bcopia, Key=k)
            if sha(r["Body"].read()) != h:
                alarma(f"la copia no quedo igual al original: {k}")
                return 0
            if r.get("ObjectLockMode") == MODO_CANDADO:
                trabados.append(k)
            return 1
        except Exception as e:                      # sin el texto: puede traer el host
            alarma(f"no se pudo copiar ({motivo(e)}): {k}")
            return 0

    if seco:
        print("   SECO: no se escribio nada.")
    else:
        with ThreadPoolExecutor(HILOS) as hilos:
            copiados = sum(hilos.map(copiar, lista))
        print(f"   {copiados} de {len(lista)} copiados y controlados uno por uno"
              + ("" if not copiados else f" · con el candado a la vista: {len(trabados)}" if trabados
                 else " · el candado de cada archivo no se ve con esta clave: mirar uno en la consola"))
        if trabados and len(trabados) != copiados:
            alarma(f"{copiados - len(trabados)} archivo(s) recien copiados SIN el candado a la vista")

    con_huella = sorted(k for k in b2 if k.startswith(FIJOS) and not k.endswith(".sha256"))
    if todo:
        if not seco:                                # lo recien copiado tambien cuenta
            despues = {}
            for p in FIJOS:
                despues.update(listar(copia, bcopia, p))
            b2 = despues
            con_huella = sorted(k for k in b2 if not k.endswith(".sha256"))
            sin = [k for k in fijos if k not in b2]
            if sin:
                alarma(f"despues de copiar faltan {len(sin)} archivos en la copia")
        prueba = con_huella
    else:
        azar = random.Random((hoy or dt.date.today()).isoformat())   # cada dia, otros
        prueba = sorted(azar.sample(con_huella, min(MUESTRA, len(con_huella))))

    def recuperar(k):
        try:
            datos, _, meta = bajar(copia, bcopia, k)
            dice = huella_declarada(copia, bcopia, k, b2)      # manifiestos: no tienen .sha256,
            if sha(datos) == (meta.get("sha256") if dice is None else dice):   # vale la que anoto la copia
                return 1
            alarma(f"RECUPERADO DE LA COPIA Y NO COINCIDE: {k}")
        except Exception as e:
            alarma(f"no se pudo recuperar de la copia ({motivo(e)}): {k}")
        return 0

    with ThreadPoolExecutor(HILOS) as hilos:
        buenos = sum(hilos.map(recuperar, prueba))
    print(f"▸ Simulacro de recuperacion: {buenos} de {len(prueba)} bien"
          + ("" if prueba else " (la copia todavia no tiene archivos)"))
    print(f"{'✓ sin alarmas' if not alarma.n else f'⚠ {alarma.n} alarma(s), ver arriba'}")
    return 1 if alarma.n else 0


def main(argv):
    raros = [a for a in argv if a not in ("--seco", "--todo", "--primera")]
    if raros:
        print(f"✗ opcion desconocida: {' '.join(raros)}")
        return 2
    e = os.environ.get
    faltan = [v for v in ("R2_ENDPOINT", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY",
                          "B2_ENDPOINT", "B2_KEY_ID", "B2_APP_KEY", "B2_BUCKET") if not e(v)]
    if faltan:
        print(f"✗ falta configurar: {', '.join(faltan)}")
        return 2
    if not re.fullmatch(r"(https://)?s3\.[a-z0-9-]+\.backblazeb2\.com/?", e("B2_ENDPOINT")):
        print("✗ B2_ENDPOINT no es de Backblaze (s3.<region>.backblazeb2.com): no se hace nada")
        return 2
    seco, todo = "--seco" in argv, "--todo" in argv
    print("GUARISMO · Segunda copia de la boveda · " + ("SECO" if seco else "copia"))
    puede = controlar_clave(e("B2_KEY_ID"), e("B2_APP_KEY"), e("B2_BUCKET"))
    if not puede:
        return 1
    copia = cliente(e("B2_ENDPOINT"), e("B2_KEY_ID"), e("B2_APP_KEY"))
    trabado = controlar_candado(copia, e("B2_BUCKET"), puede)
    if not trabado and not seco:
        print("   sin el candado no se copia nada")
        return 1
    rc = correr(cliente(e("R2_ENDPOINT"), e("R2_ACCESS_KEY_ID"), e("R2_SECRET_ACCESS_KEY")),
                e("R2_BUCKET") or "guarismo-crudo", copia, e("B2_BUCKET"), seco, todo,
                primera="--primera" in argv)
    return rc if trabado else 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as ex:                          # sin el texto: puede traer el host
        print(f"✗ se corto por {motivo(ex)}")
        sys.exit(1)
