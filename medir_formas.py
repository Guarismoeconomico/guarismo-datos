#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
medir_formas.py — Barrido de FORMAS: mira como empieza cada objeto guardado
bajo boveda/ y lo compara con lo que dice su extension. SOLO LECTURA. No
escribe un byte en R2, ni en Supabase, ni en ningun lado. Testigo: FORMOMETRO.

POR QUE EXISTE (28-dic-2026)
    medir_planillas.py encontro dos objetos con extension .xls que son una
    pagina HTML (las capturas del 3-sep-2026 de pib_oferta_demanda y
    pib_oferta_demanda_desest, anteriores a la guardia _es_html de
    boveda_indec.py). Este script busca si hay mas, en todos los modulos y en
    todas las extensiones.

    ES UNA MEDICION, NO UN VEREDICTO. No borra, no mueve ni marca nada: lista.

QUE HACE
    Lista todo lo que hay bajo boveda/. De cada objeto (salvo los .sha256) baja
    SOLO EL COMIENZO (los primeros BYTES_COMIENZO bytes) y decide a que se
    parece: Excel viejo (contenedor OLE2), zip (xlsx, docx, zip), PDF, gzip,
    HTML, XML, JSON, texto, texto UTF-16, vacio o binario sin reconocer.
    Despues lo compara con lo que la extension promete (ver ESPERADO) y lo
    cuenta como:
      · coincide       -> empieza como promete la extension
      · DISTINTO       -> empieza como otra cosa (se lista uno por uno)
      · sin regla      -> la extension no esta en ESPERADO (se cuenta aparte)
    De los .sha256 no baja nada: mira solo que el tamano sea el de una huella
    y que exista el objeto al que acompanan.

LIMITES (leerlos antes de usar un numero)
    · MIRA SOLO EL COMIENZO. "Coincide" quiere decir que el objeto EMPIEZA
      como un archivo de ese tipo; no que este entero ni que se pueda abrir.
      Un Excel cortado por la mitad coincide. Para los .xls, .csv y .txt de
      boveda/indec/ la prueba fuerte es medir_planillas.py, que los abre.
    · No compara el contenido con la huella del .sha256 (eso lo hacen la
      copia diaria y los otros medidores).
    · DISTINTO no quiere decir "roto". Salen como DISTINTO aunque la fuente
      los publique asi: un .xls que es un .xlsx (zip), un .xls que es una
      tabla HTML o un BIFF suelto sin contenedor, un .csv o .txt en UTF-16,
      un .csv o .txt que empieza con "<", "{" o "[" o que trae <html, <head
      o <body en el comienzo, un .xml sin la linea <?xml, y un .pdf con
      bytes antes de %PDF-. Hay que mirarlos uno por uno.
    · "texto" es todo lo que no trae bytes nulos y no empieza como otra cosa
      conocida: una pagina de error en texto plano pasaria por un .csv o
      .txt. No se mira si el texto tiene columnas ni en que codificacion esta.
    · HTML se reconoce por como empieza (<!DOCTYPE html, <html) o por traer
      <!DOCTYPE html, <html, <head o <body dentro del comienzo. Una pagina
      sin ninguna de esas marcas en el comienzo no se reconoce como HTML: si
      empieza con "<" sale como "marcado sin <?xml" y si no, como texto.
    · "xml" y "json" quieren decir solo que empieza con <?xml, o con { o [.
      No se mira que este bien formado ni que diga: un error de la fuente
      devuelto en JSON o en XML, guardado como .json o .xml, coincide.
    · "zip" es solo la firma PK: un .xlsx que fuera otro zip, o un zip vacio,
      coincide.
    · Las paginas guardadas a proposito (.html) no se juzgan por lo que dicen:
      una pagina de error del sitio, guardada como .html, coincide.
    · La extension es lo que viene despues del ultimo punto del nombre
      (.ndjson.gz se juzga como .gz). Lo que no esta en ESPERADO no se juzga.

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  barrido terminado (haya o no objetos distintos: es informacion)
    1  no se pudo listar R2 o no hay ningun objeto
    2  faltan variables de entorno
"""

import os
import re
import sys
from collections import Counter

from medir_revisiones import BUCKET_DEFAULT, SoloLectura, _dia_arg

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

PREFIJO = "boveda/"
BYTES_COMIENZO = 2048
TOPE_LISTA = 5000          # cuantos DISTINTOS se listan como mucho (hoy: todos)
TOPE_SIN_REGLA = 12        # cuantos ejemplos por extension sin regla

# Que formas acepta cada extension (la ultima del nombre, en minusculas).
ESPERADO = {
    "xls": {"ole2"},
    "doc": {"ole2"},
    "xlsx": {"zip"}, "xlsm": {"zip"}, "docx": {"zip"}, "zip": {"zip"},
    "pdf": {"pdf"},
    "gz": {"gzip"},
    "rar": {"rar"},            # boveda_mecanicad.py lo acepta (EXTENSIONES)
    "csv": {"texto"}, "txt": {"texto"},
    "xml": {"xml"},
    "json": {"json"},
    "html": {"html"}, "htm": {"html"},
}

_RE_SELLO = re.compile(r"(\d{8}T\d{6}Z)")
_RE_HTML = re.compile(rb"<\s*(html|head|body)[\s>]|<!doctype\s+html", re.I)


def cliente_r2_parcial():
    """El mismo cliente que cliente_r2() de medir_revisiones.py, con una sola
    diferencia: no valida la huella que el servidor mande junto con la
    respuesta (response_checksum_validation="when_required").

    POR QUE: este script pide solo el COMIENZO de cada objeto. Si el servidor
    acompana esa respuesta parcial con la huella del objeto ENTERO, botocore la
    compara contra los pocos bytes recibidos y da FlexibleChecksumError en
    todas las lecturas (probado el 28-dic-2026 contra un servidor de mentira,
    con botocore 1.44.23: falla sin esta opcion y anda con ella; no se sabe que
    hace R2). Aca no se pierde nada: de 2048 bytes no se puede comprobar la
    huella de un objeto, y este script no la usa."""
    import boto3
    from botocore.config import Config

    endpoint = os.getenv("R2_ENDPOINT")
    key = os.getenv("R2_ACCESS_KEY_ID")
    secret = os.getenv("R2_SECRET_ACCESS_KEY")
    if not (endpoint and key and secret):
        return None
    return boto3.client(
        "s3",
        endpoint_url=endpoint.rstrip("/"),
        aws_access_key_id=key,
        aws_secret_access_key=secret,
        region_name="auto",
        config=Config(signature_version="s3v4",
                      retries={"max_attempts": 5, "mode": "standard"},
                      response_checksum_validation="when_required"),
    )


class SoloComienzo(SoloLectura):
    """Como SoloLectura, mas una lectura del comienzo de un objeto. Sigue
    usando UNICAMENTE listar (list_objects_v2) y leer (get_object)."""

    def comienzo(self, bucket, clave, n):
        return self._leer(Bucket=bucket, Key=clave, Range=f"bytes=0-{n - 1}")["Body"].read()


def forma(b):
    """A que se parece el comienzo de un objeto."""
    if not b:
        return "vacio"
    if b[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "ole2"
    if b[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return "zip"
    if b[:2] == b"\x1f\x8b":
        return "gzip"
    if b[:6] == b"Rar!\x1a\x07":
        return "rar"
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "texto UTF-16"
    t = b[3:] if b[:3] == b"\xef\xbb\xbf" else b
    t = t.lstrip(b" \t\r\n")
    if not t:
        return "solo espacios"
    if t[:5] == b"%PDF-":
        return "pdf"
    bajo = t[:200].lower()
    # HTML se mira ANTES de aceptar un %PDF- que no esta al principio: una
    # pagina que nombra "%PDF-" no puede pasar por PDF.
    if bajo.startswith(b"<!doctype html") or bajo.startswith(b"<html") or _RE_HTML.search(b):
        return "html"
    if b"%PDF-" in b[:1024]:
        return "pdf con bytes antes"
    if b"\x00" in b:
        return "binario sin reconocer"
    if bajo.startswith(b"<?xml"):
        return "xml"
    if t[:1] == b"<":
        return "marcado sin <?xml"
    if t[:1] in (b"{", b"["):
        return "json"
    return "texto"


def _ext(clave):
    nombre = clave.rsplit("/", 1)[-1]
    return nombre.rsplit(".", 1)[-1].lower() if "." in nombre else "(sin extension)"


def _modulo(clave):
    partes = clave.split("/")
    return partes[1] if len(partes) > 2 else "(raiz)"


def _dia(clave, modificado):
    m = _RE_SELLO.search(clave.rsplit("/", 1)[-1])
    if m:
        return _dia_arg(m.group(1))
    try:
        return "modificado " + modificado.strftime("%Y-%m-%d")
    except Exception:
        return "?"


def main(r2=None):
    print("=" * 66)
    print("  GUARISMO — FORMOMETRO · como empieza cada objeto de la boveda")
    print("  SOLO LECTURA")
    print("=" * 66)
    if r2 is None:
        s3 = cliente_r2_parcial()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        r2 = SoloComienzo(s3)
    bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
    try:
        objetos = r2.listar(bucket, PREFIJO)
    except Exception as e:
        print(f"✗ no pude listar {bucket}/{PREFIJO}: {type(e).__name__}: {e}")
        return 1
    if not objetos:
        print(f"✗ no hay nada bajo {bucket}/{PREFIJO}")
        return 1

    sidecars = sorted(c for c in objetos if c.endswith(".sha256"))
    datos = sorted(c for c in objetos if not c.endswith(".sha256"))
    print(f"   bucket {bucket} · {len(datos)} objetos y {len(sidecars)} .sha256 bajo {PREFIJO}"
          f" · se mira el comienzo: {BYTES_COMIENZO} bytes")
    print()

    cuenta = Counter()             # (modulo, ext, resultado) -> n
    formas = Counter()             # (ext, forma) -> n
    distintos, sin_regla, no_leidos = [], {}, []
    for clave in datos:
        peso, modificado = objetos[clave]
        ext, modulo = _ext(clave), _modulo(clave)
        if peso == 0:
            f = "vacio"
        else:
            try:
                f = forma(r2.comienzo(bucket, clave, BYTES_COMIENZO))
            except Exception as e:
                no_leidos.append(f"{clave} ({type(e).__name__})")
                cuenta[(modulo, ext, "no leido")] += 1
                continue
        formas[(ext, f)] += 1
        if ext not in ESPERADO:
            cuenta[(modulo, ext, "sin regla")] += 1
            sin_regla.setdefault(ext, []).append((clave, f))
        elif f in ESPERADO[ext]:
            cuenta[(modulo, ext, "coincide")] += 1
        else:
            cuenta[(modulo, ext, "DISTINTO")] += 1
            distintos.append((clave, peso, _dia(clave, modificado), ext, f))

    # ---- por modulo y extension ----------------------------------------
    print(f"  {'modulo':<14}{'extension':<18}{'coincide':>9}{'DISTINTO':>9}{'sin regla':>10}{'no leido':>9}")
    for modulo, ext in sorted({(m, e) for m, e, _ in cuenta}):
        fila = [cuenta[(modulo, ext, r)] for r in ("coincide", "DISTINTO", "sin regla", "no leido")]
        print(f"  {modulo:<14}{ext:<18}{fila[0]:>9}{fila[1]:>9}{fila[2]:>10}{fila[3]:>9}")
    tot = {r: sum(n for (_, _, rr), n in cuenta.items() if rr == r)
           for r in ("coincide", "DISTINTO", "sin regla", "no leido")}
    print(f"  {'TOTAL':<32}{tot['coincide']:>9}{tot['DISTINTO']:>9}{tot['sin regla']:>10}{tot['no leido']:>9}")
    suma = sum(tot.values())
    print(f"  suma de las cuatro columnas: {suma} · objetos listados: {len(datos)} · "
          + ("cierra" if suma == len(datos) else "⚠ NO CIERRA: no usar estos numeros"))
    print()
    print("  a que se parece cada extension: "
          + " · ".join(f"{e}→{f} {n}" for (e, f), n in sorted(formas.items())))

    # ---- los distintos ---------------------------------------------------
    print()
    print("=" * 66)
    print(f"  DISTINTOS: {len(distintos)} objeto(s) que no empiezan como promete su extension")
    print("=" * 66)
    if not distintos:
        print("   ninguno (de los que se pudieron leer y tienen regla)")
    for clave, peso, dia, ext, f in distintos[:TOPE_LISTA]:
        print(f"   ⚠ {clave}")
        print(f"        dice .{ext} · empieza como {f} · {peso} bytes · {dia}")
    if len(distintos) > TOPE_LISTA:
        print(f"   … y {len(distintos) - TOPE_LISTA} mas")

    # ---- sin regla -------------------------------------------------------
    print()
    print(f"  SIN REGLA: extensiones que este script no sabe juzgar ({tot['sin regla']} objetos)")
    if not sin_regla:
        print("   ninguna")
    for ext in sorted(sin_regla):
        lista = sin_regla[ext]
        como = Counter(f for _, f in lista)
        print(f"   .{ext}: {len(lista)} · empiezan como: " + " · ".join(f"{f} {n}" for f, n in como.most_common()))
        for clave, f in lista[:TOPE_SIN_REGLA]:
            print(f"        {clave} ({f})")
        if len(lista) > TOPE_SIN_REGLA:
            print(f"        … y {len(lista) - TOPE_SIN_REGLA} mas")

    # ---- no leidos y sidecars -------------------------------------------
    print()
    print(f"  NO LEIDOS: {len(no_leidos)} (no son un 'coincide': no se pudo bajar el comienzo)")
    for x in no_leidos[:40]:
        print(f"   ⚠ {x}")
    if len(no_leidos) > 40:
        print(f"   … y {len(no_leidos) - 40} mas")
    raros = [c for c in sidecars if not 64 <= objetos[c][0] <= 512]
    huerfanos = [c for c in sidecars if c[:-len(".sha256")] not in objetos]
    sin_sidecar = Counter(_modulo(c) + (" (manifiestos)" if "manifiestos/" in c else "")
                          for c in datos if c + ".sha256" not in objetos)
    print()
    print(f"  .sha256: {len(sidecars)} · con tamano raro: {len(raros)} · sin su objeto: {len(huerfanos)}")
    for titulo, lista in (("tamano raro", raros), ("sin su objeto", huerfanos)):
        for c in lista[:20]:
            print(f"   ⚠ {titulo}: {c} ({objetos[c][0]} bytes)")
        if len(lista) > 20:
            print(f"   … y {len(lista) - 20} mas con {titulo}")
    print("  objetos sin .sha256 al lado, por modulo: "
          + (" · ".join(f"{m} {n}" for m, n in sorted(sin_sidecar.items())) or "ninguno"))

    print()
    print("  COMO LEERLO")
    print("   · Se miro SOLO EL COMIENZO de cada objeto. 'Coincide' = empieza como un archivo de ese tipo;")
    print("     no prueba que este entero ni que se pueda abrir.")
    print("   · DISTINTO = empieza como otra cosa. Puede ser una captura fallida (una pagina de error guardada")
    print("     con otra extension) o un archivo que la fuente publica asi: hay que mirarlo uno por uno.")
    print("   · 'Sin regla' y 'no leido' no son un 'coincide'.")
    print("   · Lo que este barrido NO ve: una pagina de error en texto plano guardada como .csv o .txt, un error")
    print("     en JSON o XML guardado como .json o .xml, y un archivo cortado. Ver LIMITES en el script.")
    print("  SOLO LECTURA: no se escribio nada en ningun lado.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main())
