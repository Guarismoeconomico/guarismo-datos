#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/conjunto.py — LA CARATULA: varias hojas que se entregan juntas. Testigo: CARATULACONJUNTO.

PARA QUE (23.176-A). Dos informes del catalogo son hojas que YA EXISTEN, puestas juntas:
    cruce       "Cruce de series" (23.96-A): de 2 a 4 series, cada una en su hoja, sin cuentas entre ellas
                y sin texto que las relacione. Entran: serie entera, primera version, valor a una fecha.
    documentos  "Documentos antes y despues de un cambio de base o de metodo" (23.102-A, 23.105-A, 23.174-A):
                de 2 a 20 hojas de documento y de novedades; por lo menos dos de documento.
                Las dos pueden nombrar la MISMA copia (se bajo dos dias y no habia cambiado): la caratula no
                dice cuantas copias distintas hay ni si cambiaron (23.177-A).

QUE ES: una hoja mas (guarismo.hoja/2, tipo "conjunto") que lista las otras por su huella. No afirma NADA
    nuevo: cada renglon sale de la hoja que nombra. Su paquete lleva adentro el paquete entero de cada una,
    sin tocarlos, y la ventanilla comprueba uno por uno con las piezas de siempre.

NO LEE EL ALMACEN NI LLEVA CREDENCIALES: junta carpetas que ya armaron los otros programas.

USO     python motor/conjunto.py --clase=cruce --hojas=carpeta1,carpeta2[,...] --salida=carpeta
        cada carpeta trae hoja.json y paquete.json; en la de salida quedan hoja.json, hoja.json.sha256 y paquete.json
SALIDAS 0 armado · 1 algo no cierra o no se pudo leer · 2 parametros, o la salida ya existe
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoja as HS  # noqa: E402
import hoja_documento as HD  # noqa: E402
import hoja_novedades as H  # noqa: E402
import hoja_primera as HP  # noqa: E402
import hoja_serie as HE  # noqa: E402
from paquete import ESQUEMA, ESQUEMA_INDEC, _canon, _sha_texto  # noqa: E402

ESQUEMA_HOJA = "guarismo.hoja/2"
ESQUEMA_PAQUETE = "guarismo.paquete/3"        # un paquete de paquetes
PLANTILLA = "plantilla-conjunto-2027-01-02b"  # cambia con CADA cambio de texto
MAX_BYTES = 64 * 1024 * 1024
Mal = H.Mal

# (esquema, plantilla, tipo) de cada hoja que puede ir adentro: solo las que se emiten hoy.
CONOCIDAS = {
    "as_of": {("guarismo.hoja/1", HS.PLANTILLA), ("guarismo.hoja/1", HS.PLANTILLA_INDEC)},
    "primera_version": {("guarismo.hoja/2", HP.PLANTILLA)},
    "serie": {(HE.ESQUEMA, HE.PLANTILLA)},
    "documento": {(HD.ESQUEMA, HD.PLANTILLA)},
    "novedades": {("guarismo.hoja/2", H.PLANTILLA)},
}
CLASES = {"cruce": (("serie", "primera_version", "as_of"), 2, 4), "documentos": (("documento", "novedades"), 2, 20)}

J1 = {"cruce": "GUARISMO · Cruce de series", "documentos": "GUARISMO · Documentos y novedades"}
J1_SIN_NOV = "GUARISMO · Documentos"
J2 = {"cruce": "{n} hojas que van juntas, con {m} series.", "documentos": "{n} hojas que van juntas: {m} de documentos{y}."}
J2_NOV = {0: "", 1: " y una de novedades", 2: " y {k} de novedades"}
J3 = ("Esta hoja es una carátula: nombra las hojas que van juntas y la huella de cada una. Lo que afirma cada hoja lo "
      "dice ella misma, y se comprueba por separado.")
J4 = {"cruce": ("Cada serie va en su hoja, con su unidad y sus fechas. Esta carátula no hace cuentas entre las series, no las "
                "compara y no afirma que una tenga relación con otra."),
      "documentos": ("Esta carátula no compara los documentos, no afirma que entre ellos haya un cambio de base o de método, ni "
                     "dice si son distintos, en qué o por qué.")}
COLUMNAS = ["Hoja", "Qué es", "Qué muestra", "Huella de la hoja (SHA-256)"]
J5 = "El orden de las hojas no indica importancia ni relación entre ellas."
J6 = ("El paquete de esta carátula lleva adentro el paquete de prueba de cada hoja, entero. Al comprobarla en la ventanilla "
      "se comprueban todas, una por una.")
J7 = ("Esta carátula dice qué hojas van juntas. No agrega ningún dato a los de esas hojas, ni afirma que sean todas las que "
      "Guarismo podría armar.")
NUMEROS = dict(enumerate(("Dos Tres Cuatro Cinco Seis Siete Ocho Nueve Diez Once Doce Trece Catorce Quince Dieciséis Diecisiete "
                          "Dieciocho Diecinueve Veinte").split(), 2))


def _cuantas(n):
    return NUMEROS.get(n, str(n))


def serie_de(hoja):
    return hoja["pedido"]["serie"]


def armar(clase, textos):
    """De la clase y el texto exacto de cada hoja, la hoja de la caratula (dict). Lanza Mal si no cierra."""
    if clase not in CLASES:
        raise Mal("una clase de conjunto que no existe")
    tipos, minimo, maximo = CLASES[clase]
    if not minimo <= len(textos) <= maximo:
        raise Mal(f"un conjunto de esa clase lleva de {minimo} a {maximo} hojas")
    hojas, filas, vistas = [], [], set()
    for i, texto in enumerate(textos):
        h = json.loads(texto)
        if not isinstance(h, dict) or HS.canonica(h).decode("utf-8") != texto:
            raise Mal(f"la hoja {i + 1} no esta en su forma canonica")
        tipo = h.get("tipo")
        if tipo not in tipos or (h.get("esquema"), h.get("plantilla")) not in CONOCIDAS[tipo]:
            raise Mal(f"la hoja {i + 1} no es de un tipo y una plantilla que puedan ir en ese conjunto")
        sha, t = _sha_texto(texto), h["texto"]
        if sha in vistas:
            raise Mal("la misma hoja esta dos veces")
        vistas.add(sha)
        titulo = t["titulo"]
        if not isinstance(titulo, str) or not titulo.startswith("GUARISMO · ") or not isinstance(t["pregunta"], str):
            raise Mal(f"la hoja {i + 1} no trae su titulo o lo que muestra")
        hojas.append((tipo, h, sha))
        filas.append([str(i + 1), titulo[len("GUARISMO · "):], t["pregunta"], sha])
    n = len(hojas)
    if clase == "cruce":
        m = len({serie_de(h) for _, h, _ in hojas})
        if m < 2:
            raise Mal("un cruce lleva por lo menos dos series distintas")
        pregunta = J2[clase].format(n=_cuantas(n), m=_cuantas(m).lower())
    else:
        m, k = (sum(1 for t, _, _ in hojas if t == x) for x in ("documento", "novedades"))
        if m < 2:
            raise Mal("un conjunto de documentos lleva por lo menos dos hojas de documento")
        pregunta = J2[clase].format(n=_cuantas(n), m=_cuantas(m).lower(), y=J2_NOV[min(k, 2)].format(k=_cuantas(k).lower()))
    titulo = J1_SIN_NOV if clase == "documentos" and not k else J1[clase]
    texto = {"titulo": titulo, "presentacion": H.TXT_PRESENTA, "pregunta": pregunta, "definicion": [J3, J4[clase]],
             "columnas": COLUMNAS, "filas": filas, "notas": [J5, J6], "comprobar": H.TXT_COMPROBAR, "alcance": J7}
    return {"esquema": ESQUEMA_HOJA, "plantilla": PLANTILLA, "tipo": "conjunto", "registro": None, "pedido": {"clase": clase},
            "hojas": [{"tipo": t, "sha256": s} for t, _, s in hojas], "texto": texto}


def empaquetar(hoja, paquetes):
    """El paquete de la caratula: los de las hojas, enteros y en el mismo orden."""
    texto = HS.canonica(hoja).decode("utf-8")
    if len(paquetes) != len(hoja["hojas"]):
        raise Mal("faltan o sobran paquetes")
    for i, (p, x) in enumerate(zip(paquetes, hoja["hojas"])):
        if not isinstance(p, dict) or p.get("esquema") not in (ESQUEMA, ESQUEMA_INDEC) or not isinstance(p.get("hoja"), str) \
                or p.get("hoja_sha256") != x["sha256"] or _sha_texto(p["hoja"]) != x["sha256"]:
            raise Mal(f"el paquete {i + 1} no es el de la hoja {i + 1}")
    return {"esquema": ESQUEMA_PAQUETE, "hoja": texto, "hoja_sha256": _sha_texto(texto), "paquetes": paquetes}


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la caratula de un conjunto de hojas · SIN ALMACEN")
    print("=" * 66)
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--clase", "--hojas", "--salida") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    carpetas, salida = [x for x in args.get("hojas", "").split(",") if x], args.get("salida", "")
    if args.get("clase") not in CLASES or not carpetas or not salida:
        print("✗ parametros: --clase=cruce|documentos --hojas=carpeta1,carpeta2[,...] --salida=carpeta")
        return 2
    rutas = [os.path.join(salida, x) for x in ("hoja.json", "hoja.json.sha256", "paquete.json")]
    if any(os.path.lexists(x) for x in rutas):
        print("✗ la salida ya existe: no se toco nada.")
        return 2
    try:
        textos, paquetes = [], []
        for c in carpetas:
            with open(os.path.join(c, "hoja.json"), "rb") as f:
                textos.append(f.read().decode("utf-8"))
            with open(os.path.join(c, "paquete.json"), "rb") as f:
                paquetes.append(json.loads(f.read().decode("utf-8")))
        hoja = armar(args["clase"], textos)
        paquete = empaquetar(hoja, paquetes)
        datos = _canon(paquete).encode("utf-8")
        if len(datos) > MAX_BYTES:
            raise Mal("el paquete queda demasiado grande")
    except Mal as e:
        print(f"✗ no sale la caratula: {e}")
        return 1
    except (OSError, ValueError, HS.ErrorHoja, KeyError, TypeError, AttributeError, RecursionError) as e:
        print(f"✗ no sale la caratula: {type(e).__name__}")
        return 1
    escritos = []
    try:
        for ruta, b in zip(rutas, (paquete["hoja"].encode("utf-8"), f"{paquete['hoja_sha256']}  hoja.json\n".encode(), datos)):
            with open(ruta, "xb") as f:
                escritos.append(ruta)
                f.write(b)
    except OSError as e:
        H._borrar(escritos)
        print(f"✗ no se pudo escribir: {type(e).__name__}")
        return 1
    t = hoja["texto"]
    print(f"   {t['titulo']}\n   {t['pregunta']}")
    for f in t["filas"]:
        print(f"   · {f[0]}. {f[1]} — {f[2][:160]} · {f[3]}")
    print(f"\n   {hoja['plantilla']} · paquete {len(datos)} bytes · hoja sha256 {paquete['hoja_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
