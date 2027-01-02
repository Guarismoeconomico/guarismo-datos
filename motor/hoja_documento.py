#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/hoja_documento.py — la HOJA CANONICA de "copia de un documento a una fecha" (D5).

Testigo de pegado: HOJADOCUMENTO.

Funcion pura: toma lo que escribio motor/documento.py y arma guarismo.hoja/2,
tipo "documento", con textos fijos. No lee el almacen ni el documento, y no
dice nada de su contenido. NO LLEVA NINGUN TEXTO REDACTADO AL EMITIR.

Controla de nuevo la forma de todo lo que afirma. Los mensajes de error son
frases fijas: nunca llevan un dato de la entrada.

LIMITES (los dice la busqueda y los comprueba la ventanilla con el paquete):
    que la copia sea la del registro, y los sellos.

ESTA HOJA NO SE ENTREGA A NADIE hasta que la ventanilla publicada sepa comprobarla.

USO
    python motor/hoja_documento.py --entrada=documento.json --salida=carpeta/hoja.json

CODIGOS DE SALIDA
    0  hoja armada
    1  la entrada no se pudo leer o no cierra
    2  parametros invalidos, o la salida ya existe
    3  no hay hoja: la busqueda no dio un documento
"""

import hashlib
import json
import os
import sys


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hoja import ErrorHoja, _con_coma, canonica  # noqa: E402
import documento as D  # noqa: E402
import hoja_novedades as H  # noqa: E402
import novedades as N  # noqa: E402

ESQUEMA = "guarismo.hoja/2"
PLANTILLA = "plantilla-documento-2027-01-02c"     # cambia con CADA cambio de texto
Mal, SinTexto = H.Mal, H.SinTexto

D1 = "GUARISMO · Copia de un documento"
D2 = "Documento que Guarismo bajó en la captura del {cuando}."
D3A = ("En esta hoja, el documento es el archivo que entregó el servidor de la fuente cuando Guarismo lo "
       "pidió en esa captura: una planilla, un informe, un calendario o una página web, entre otros. "
       "Cuando guarda una copia, Guarismo no le cambia nada al archivo.")
D3B = ("Una captura es una bajada de un archivo o de una página, con su fecha y hora. No es una afirmación "
       "sobre todo lo que mostró la fuente ese día: antes o después de esa hora pudo mostrar otra cosa. "
       "Ese día puede haber otras capturas del mismo documento, con el mismo contenido o con otro: esta "
       "hoja muestra solo la que nombra.")
D4_GUARDO = ("En esa captura, Guarismo bajó el documento, guardó la copia que acompaña esta hoja y dejó un "
             "registro de la descarga.")
D4_IGUAL = ("En esa captura, Guarismo bajó el documento y dejó un registro de la descarga. Lo que bajó tiene la "
            "misma huella y el mismo tamaño que una copia que Guarismo había guardado en una captura anterior. "
            "Esa es la copia que acompaña esta hoja.")
D5 = ("La copia viaja en el paquete de esta hoja. Su huella permite comprobar que es la misma: si se cambia "
      "algo del archivo, la huella es otra.")
COLUMNAS = ["Captura", "Tipo", "Dirección pedida", "Copia", "Tamaño", "Huella (SHA-256)",
            "Última modificación que declaró el servidor de la fuente", "Sello de la copia (fecha UTC)",
            "Sello del registro (fecha UTC)"]
D6 = ("El nombre de la copia lo pone Guarismo y no prueba qué contiene. Antes de la extensión lleva la fecha y "
      "la hora (UTC) en que empezó la tanda de capturas en la que se guardó, y un número interno. Si la copia "
      "se guardó en una captura anterior, esa fecha es la de aquella tanda.")
D7 = ("Guarismo pidió el documento a la dirección que muestra esta hoja. La fecha y la hora de la captura son las "
      "que Guarismo anotó en el registro de la descarga, antes de empezar a pedirlo.")
D8 = ("La copia y el registro de la descarga están incluidos en los sellos diarios de Guarismo de las "
      "fechas que muestra esta hoja (UTC). Los sellos se anclan en Bitcoin con OpenTimestamps. El "
      "sello siempre es posterior a la captura: sobre el tiempo que pasó entre la captura y el sello, solo está lo "
      "que anotó Guarismo.")
D9 = ("Esta hoja dice qué documento bajó Guarismo en la captura que nombra, de qué dirección y cuándo. No "
      "dice qué contiene, no afirma que su contenido sea correcto, ni dice si la fuente lo cambió antes o "
      "después de esa captura.")

CAMPOS = ("capturado_utc", "tipo_de_documento", "direccion", "direccion_final", "copia", "objeto", "bytes",
          "sha256", "ultima_modificacion_utc", "guardada_en_esta_captura", "sello_copia", "anclaje_copia",
          "registro", "sha256_registro", "sello_registro", "anclaje_registro")


def armar_hoja(r):
    if not isinstance(r, dict) or r.get("tipo") != "documento":
        raise Mal("la entrada no es un resultado de la busqueda de un documento")
    if r.get("resultado") == "SIN_HOJA":
        raise SinTexto("la busqueda no dio un documento")
    if r.get("resultado") != "DOCUMENTO" or any(c not in r for c in CAMPOS):
        raise Mal("la entrada no trae un documento entero")
    dia = H._fecha(r.get("fecha"), "el dia pedido")
    modulo, nombre, objeto = r.get("modulo"), r.get("nombre"), r["objeto"]
    m = N.RE_COPIA.fullmatch(objeto) if isinstance(objeto, str) else None
    if not m or m.group(1) != modulo or m.group(2) != nombre or not N.NUM.fullmatch(m.group(4)) \
            or not D.EXTENSION.fullmatch(m.group(5)) or not D.NOMBRE.fullmatch(nombre) or H.CONTROL.search(objeto) or r["copia"] != objeto.rsplit("/", 1)[-1]:
        raise Mal("la copia no es la del documento pedido")
    reg = N.RE_REGISTRO.fullmatch(r["registro"]) if isinstance(r["registro"], str) else None
    if not reg or reg.group(1) != modulo or not N.NUM.fullmatch(reg.group(3)):
        raise Mal("el registro no es el de una tanda de ese grupo de documentos")
    t_copia, t_reg = H._hora_nombre(m.group(3), "la copia"), H._hora_nombre(reg.group(2), "el registro")
    cap = H._hora(r["capturado_utc"], "la captura")
    if cap.astimezone(N.ARG).date() != dia or t_reg.astimezone(N.ARG).date() != dia:
        raise Mal("la captura no es del dia pedido")
    guardo = r["guardada_en_esta_captura"]
    if not isinstance(guardo, bool) or guardo != (reg.groups()[1:] == (m.group(3), m.group(4))) \
            or (not guardo and not t_copia < t_reg):
        raise Mal("no cierra si la copia se guardo en esa captura")
    tipo = r["tipo_de_documento"]
    if not isinstance(tipo, str) or tipo not in H.N11_TIPO or (modulo == "indec" and tipo != "archivo"):
        raise Mal("el tipo de documento no es uno de los conocidos")
    direccion, final = H._direccion(r["direccion"], "direccion pedida"), r["direccion_final"]
    if not D.OFICIAL.match(direccion):
        raise Mal("la direccion no es de un sitio .gob.ar")
    if final is not None and (N.misma_direccion(direccion, H._direccion(final, "direccion final"))
                              or not D.OFICIAL.match(final)):
        raise Mal("la direccion final no cierra")
    H._entero(r["bytes"], "el tamano", 1)
    for k in ("sha256", "sha256_registro"):
        if not isinstance(r[k], str) or not N.SHA.fullmatch(r[k]):
            raise Mal("una huella no es un sha256")
    um = r["ultima_modificacion_utc"]
    t_um = None if um is None else H._hora(um, "ultima modificacion")
    sellos = {k: H._fecha(r[k], k) for k in ("sello_copia", "sello_registro")}
    if sellos["sello_copia"] < t_copia.date() or sellos["sello_registro"] < cap.date() \
            or sellos["sello_copia"] > sellos["sello_registro"]:
        raise Mal("los sellos no cierran con la captura")
    for k in ("anclaje_copia", "anclaje_registro"):
        H._anclaje(r[k], k)
    cuando = H._cuando(cap)
    texto = {
        "titulo": D1, "presentacion": H.TXT_PRESENTA, "pregunta": D2.format(cuando=cuando),
        "definicion": [D3A, D3B], "hecho": D4_GUARDO if guardo else D4_IGUAL, "acompana": D5,
        "columnas": COLUMNAS,
        "celdas": [cuando, H.N11_TIPO[tipo],
                   direccion if final is None else f"{direccion}\n{H.N11_TERMINO.format(direccion=final)}",
                   r["copia"], H.N11_BYTES.format(n=_con_coma(str(r["bytes"]))), r["sha256"],
                   H.N11_SIN_DATO if t_um is None else H._cuando(t_um),
                   H._larga(sellos["sello_copia"]), H._larga(sellos["sello_registro"])],
        "notas": [H.N12A, D6, H.N12C, H.N12D, H.TXT_HORAS], "origen": D7, "sellos": [D8, H.TXT_SELLO],
        "comprobar": H.TXT_COMPROBAR, "alcance": D9,
    }
    return {"esquema": ESQUEMA, "plantilla": PLANTILLA, "tipo": "documento", "registro": None,
            "pedido": {"documento": f"{modulo}/{nombre}", "fecha": dia.isoformat()},
            "documento": {("registro_de_la_descarga" if c == "registro" else c): r[c] for c in CAMPOS},
            "texto": texto}


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la hoja de la copia de un documento · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for x in argv:
        k, igual, v = x.partition("=")
        if not igual or k not in ("--entrada", "--salida") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    salida = args.get("salida", "")
    if not args.get("entrada") or not salida:
        print("✗ parametros: --entrada=documento.json --salida=carpeta/hoja.json")
        return 2
    if any(os.path.lexists(x) for x in (salida, salida + ".sha256")):
        print("✗ la salida ya existe: no se toco nada.")
        return 2
    try:
        with open(args["entrada"], encoding="utf-8") as f:
            hoja = armar_hoja(json.loads(f.read(), object_pairs_hook=H._sin_repetidas))
        datos = canonica(hoja)
    except SinTexto as e:
        print(f"▸ NO HAY HOJA · {e}")
        return 3
    except Mal as e:
        print(f"✗ no sale ninguna hoja: la entrada no cierra · {e}")
        return 1
    except (OSError, ValueError, ErrorHoja, KeyError, TypeError, AttributeError, RecursionError) as e:
        print(f"✗ no sale ninguna hoja: {type(e).__name__}")
        return 1
    sha, escritos = hashlib.sha256(datos).hexdigest(), []
    try:
        for ruta, contenido in ((salida, datos), (salida + ".sha256", f"{sha}  {os.path.basename(salida)}\n".encode())):
            with open(ruta, "xb") as f:
                escritos.append(ruta)
                f.write(contenido)
    except OSError as e:
        H._borrar(escritos)
        print(f"✗ no se pudo escribir la hoja: {type(e).__name__}")
        return 1
    t = hoja["texto"]
    print(f"   {t['titulo']}\n   {t['pregunta']}\n   {t['hecho']}")
    for c, v in zip(t["columnas"], t["celdas"]):
        print(f"   · {c}: " + " / ".join(N._s(x, 160) for x in v.split("\n")))
    print(f"\n   {hoja['plantilla']} · {len(datos)} bytes · sha256 {sha}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
