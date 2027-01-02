#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/impresa_hojas.py — LA HOJA IMPRESA DE LAS HOJAS guarismo.hoja/2. SOLO LECTURA, SIN ALMACEN.
Testigo: IMPRESAHOJAS.

QUE HACE. Lo mismo que motor/impresa.py para las hojas nuevas: primera version, versiones entre dos
    fechas, novedades, copia de un documento, serie entera y la caratula de un conjunto. Una pagina HTML
    para imprimir en A4, con el QR que abre la ventanilla en ESA hoja. Usa el papel, el logo, el sello, el
    QR y el estilo "tabla" de motor/impresa.py, que no se toca (el estilo lo eligio Ale, 30-dic-2026).

QUE DICE. Todo texto de la hoja sale tal cual de hoja["texto"]. Lo unico propio son rotulos de diseño
    (TXT_*), el QR y la huella. A diferencia de impresa.py, aca NINGUN rotulo sale de otro campo de la hoja:
    no hay cifra grande ni clase que puedan contradecir al texto. La excepcion es el grafico de primera
    version: las lineas, los puntos y el eje salen de hoja.grafico y hoja.meses, como en la ventanilla
    (23.84-C: el eje no se recalcula; 23.85-A; 23.133-A), y debajo van las frases de la hoja.

QUE CONTROLA ANTES DE DIBUJAR
    · que hoja.json este en la forma canonica exacta, y que su tipo y su plantilla sean de las que sabe dibujar;
    · que el PAQUETE (obligatorio) traiga esa misma hoja, con su huella. Los programas que arman el paquete
      rehacen la hoja sobre el almacen y no dan paquete si no sale byte a byte: sin paquete no hay pagina;
    · que no quede ningun campo de hoja["texto"] sin dibujar: un texto nuevo que nadie miro frena la
      pagina. Una excepcion, la misma de la ventanilla: los nombres de las columnas cuando no hay renglones que
      mostrar (novedades con archivo aparte, primera version sin valores).

DETERMINISTA: misma hoja, mismo paquete y misma version de segno, mismos bytes. Las posiciones del grafico se
    calculan con Decimal. Nada de afuera: ni fuentes, ni imagenes, ni scripts (la misma politica de contenido).

USO     python motor/impresa_hojas.py --hoja=hoja.json --paquete=paquete.json --salida=hoja.html
SALIDAS 0 pagina armada · 1 algo no cierra · 2 parametros, la salida ya existe o falta segno
"""

import base64
import hashlib
import json
import os
import sys
from decimal import ROUND_HALF_EVEN, Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conjunto as C  # noqa: E402
import hoja as HS  # noqa: E402
import hoja_documento as HD  # noqa: E402
import hoja_ediciones as HV  # noqa: E402
import hoja_novedades as HN  # noqa: E402
import hoja_primera as HP  # noqa: E402
import hoja_serie as HE  # noqa: E402
import impresa as I  # noqa: E402
from impresa import e  # noqa: E402

VERSION = "impresa-hojas-2027-01-02b"
CONOCIDAS = {("primera_version", HP.PLANTILLA), ("versiones_capturadas", HV.PLANTILLA), ("novedades", HN.PLANTILLA),
             ("documento", HD.PLANTILLA), ("serie", HE.PLANTILLA), ("conjunto", C.PLANTILLA)}
ESQUEMAS = {"conjunto": (C.ESQUEMA_PAQUETE,), "serie": (I.ESQUEMA_PAQUETE, I.ESQUEMA_PAQUETE_INDEC)}

TXT_SECCIONES = ("Lo que muestra la hoja", "De dónde sale", "Cómo comprobarla", "Alcance")
TXT_NOTAS, TXT_CAPTURAS, TXT_GRAFICO = "Notas", "Las capturas y sus sellos", "El gráfico"
TXT_BLOQUE, TXT_BLOQUE_UNA = "Columnas {a} a {b} de {n}", "Columna {a} de {n}"
TXT_BLOQUE_SIGUE = ". La columna anterior a la primera de esta tabla es la última de la tabla de arriba."
TXT_ANCLA = "Los sellos se anclan en"          # no la huella de ESTA hoja: se anclan los sellos de las capturas
# La prueba se entrega en mano (23.182-A; textos de la 23.198-A). Las tres hojas nuevas ya lo dicen en su texto:
# en las otras, este renglon reemplaza al de impresa.py, que manda a escribir la huella (sin la prueba no alcanza).
TXT_PRUEBA = "Para comprobarla hace falta el archivo con la prueba, que se entrega con esta hoja. Se carga en {dir}; el QR abre esa página."
TXT_LECTURA = ("Lo que se comprueba es el archivo con la prueba, no este papel. El papel tiene que decir lo mismo que muestra la página "
               "al cargar el archivo.")
TXT_GUARDAR = "Guardar el archivo con la prueba"
CON_COMPROBAR = ("documento", "serie", "conjunto")
TXT_GUARDAR_NOTA = ("Lleva la prueba de esta hoja: los archivos guardados, los anclajes, la cadena y los sellos. Con ese archivo, "
                    "la hoja se puede comprobar en la ventanilla cuando se quiera.")
TXT_GUARDAR_SIN_CAPTURAS = "Lleva la hoja digital. Esta hoja no nombra ninguna captura, así que no hay archivos para comprobar."
TXT_GUARDAR_NOVEDADES = {
    "lista": "Lleva la prueba de esta hoja: los registros de las descargas, los anclajes, la cadena y los sellos. Las copias no van "
             "adentro. Con ese archivo, la hoja se puede comprobar en la ventanilla cuando se quiera.",
    "archivo": "Lleva la prueba de esta hoja: el archivo «novedades.csv», los registros de las descargas, los anclajes, la cadena y "
               "los sellos. Las copias no van adentro. Con ese archivo, la hoja se puede comprobar en la ventanilla cuando se quiera.",
    "ninguna": "Lleva la prueba de esta hoja: los anclajes, la cadena y el sello. Con ese archivo, la hoja se puede comprobar en la "
               "ventanilla cuando se quiera.",
}
TXT_GUARDAR_NOTA_CONJUNTO = ("Lleva la prueba de cada una de las hojas que nombra esta carátula. Con ese archivo se pueden "
                             "comprobar todas en la ventanilla cuando se quiera.")
TXT_PIE = "{titulo} · huella {sha}"
POR_BLOQUE = 4                  # columnas por tabla: en A4 vertical entran numeros de 18 cifras con su asterisco, sin partirse
MES_CORTO = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
TINTA = {"planilla": "#0E7A6E", "primera": "#8A5A00", "grilla": "#E2D3AE", "rotulo": "#55554F", "fondo": "#FAF1DA"}   # los de la ventanilla al imprimir

ErrorImpresa = I.ErrorImpresa

CSS = """
.c .presenta{font-size:8.2pt;color:var(--tinta2);margin:0 0 2mm}
.c h1+h1{font-size:10.5pt;font-weight:500;margin-top:-1.5mm}
.c .define p,.c .hecho-h{font-size:8.6pt;margin:1.2mm 0}
.c h3.sub{font-size:8.6pt;margin:3mm 0 1mm;font-weight:700}
.c .origen-h p{font-size:8pt;margin:.6mm 0}
.c .c-tabla td.ajusta{white-space:normal;overflow-wrap:anywhere}
.c .c-tabla td:first-child.ajusta{white-space:normal}
.c .c-tabla td.num{white-space:nowrap;overflow-wrap:normal}
.c .c-tabla td:first-child.ajusta{overflow-wrap:break-word}
.c .c-sec,.c h3.sub{break-after:avoid}
.c .c-tabla th.libre{white-space:normal}
.c .c-tabla tr{break-inside:avoid}
.fichas{display:grid;grid-template-columns:repeat(auto-fit,minmax(56mm,1fr));gap:3mm;margin:2mm 0}
.ficha-h{background:var(--papel-fuerte);border:1px solid var(--tinta);border-top:1.4mm solid var(--sello);padding:2mm 3mm;break-inside:avoid}
.ficha-h h3{font-size:9.5pt;margin:0 0 1mm}
.ficha-h dl,.datos-h{margin:0;display:grid;gap:1mm 5mm}
.datos-h{grid-template-columns:1fr 1fr;border-top:1px solid var(--tinta);border-bottom:1px solid var(--regla);padding:2mm 0;margin:2mm 0}
.datos-h .ancho{grid-column:1/-1}
.ficha-h dt,.datos-h dt{font-size:8pt;color:var(--tinta2)}
.ficha-h dd,.datos-h dd{margin:0;font-size:8.6pt;overflow-wrap:anywhere}
.datos-h dd.fijo{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:8pt;word-break:break-all}
.ficha-h dd.valor{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:12pt;font-weight:700;font-variant-numeric:tabular-nums}
.fichas.una .ficha-h dd.valor{font-size:18pt}
.copia-h{border-top:1px solid var(--tinta);padding:2mm 0;break-inside:avoid}
.copia-h .datos-h{border:0;padding:0;margin:0;grid-template-columns:1fr 1fr 1fr}
svg.grafico-h{display:block;width:100%;height:auto;margin:1mm 0}
.c .dibujo{break-inside:avoid}
.c .c-integridad dl{font-size:8pt}
@media screen and (max-width:230mm){.datos-h,.copia-h .datos-h{grid-template-columns:1fr}.c .c-tabla{display:block;overflow-x:auto}}
"""


def leer_hoja(datos):
    try:
        hoja = json.loads(datos.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ErrorImpresa("hoja.json ilegible")
    try:
        if not isinstance(hoja, dict) or HS.canonica(hoja) != datos:
            raise ErrorImpresa("hoja.json no esta en la forma canonica exacta")
    except HS.ErrorHoja:
        raise ErrorImpresa("hoja.json fuera de la forma canonica")
    if hoja.get("esquema") != "guarismo.hoja/2" or (hoja.get("tipo"), hoja.get("plantilla")) not in CONOCIDAS or not isinstance(hoja.get("texto"), dict):
        raise ErrorImpresa("esta pagina no sabe dibujar esa hoja")
    return hoja


# --- piezas ------------------------------------------------------------------

def _p(x, clase=""):
    if not isinstance(x, str) or not x:
        raise ErrorImpresa("un texto de la hoja con forma desconocida")
    return f'<p class="{clase}">{e(x)}</p>' if clase else f"<p>{e(x)}</p>"


def _ps(xs, clase=""):
    if not isinstance(xs, list):
        raise ErrorImpresa("una lista de textos con forma desconocida")
    return "".join(_p(x, clase) for x in xs)


def _sub(x):
    return f'<h3 class="sub">{e(x)}</h3>'


def _tabla(columnas, filas, num=()):
    cab = "".join(f'<th class="{"num libre" if i in num else "libre"}">{e(c)}</th>' for i, c in enumerate(columnas))
    cuerpo = "".join("<tr>" + "".join(f'<td class="{"num" if i in num else "ajusta"}">{e(x)}</td>' for i, x in enumerate(f)) + "</tr>"
                     if len(f) > 1 else f'<tr><td class="ajusta" colspan="{len(columnas)}">{e(f[0])}</td></tr>' for f in filas)
    return f'<table class="c-tabla"><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table>'


def _datos(columnas, celdas, anchas=(), fijas=()):
    if len(columnas) != len(celdas):
        raise ErrorImpresa("los datos no cierran con sus nombres")
    out = []
    for i, (c, v) in enumerate(zip(columnas, celdas)):
        dds = "".join(f'<dd class="{"fijo" if i in fijas else ""}">{e(x)}</dd>' for x in v.split("\n"))
        out.append(f'<div class="{"ancho" if i in anchas else ""}"><dt>{e(c)}</dt>{dds}</div>')
    return f'<dl class="datos-h">{"".join(out)}</dl>'


class _Texto:
    """hoja["texto"], anotando que se uso: al final no puede quedar nada sin dibujar."""

    def __init__(self, t):
        self.t, self.usados = t, set()

    def __call__(self, k):
        self.usados.add(k)
        return self.t[k]

    def cerrar(self):
        sobra = sorted(set(self.t) - self.usados)
        if sobra:
            raise ErrorImpresa("la hoja trae textos que esta pagina no dibuja")


def _selladas(capturas):
    """El sello estampado y su renglon salen solo si TODAS las capturas que nombra la hoja estan selladas."""
    return bool(capturas) and all(c[k]["dia_de_sello"] for c in capturas for k in ("planilla", "registro"))


def _capturas(t):
    filas = [[c["captura"], c["planilla"], c["sello_planilla"], c["sello_registro"]] for c in t("capturas")]
    cols, sellos = t("columnas_sellos"), t("sellos")
    if not filas and not sellos:
        return ""
    return _sub(TXT_CAPTURAS) + (_tabla(cols, filas) if filas else "") + _ps(sellos, "nota")


# --- el grafico de primera version ---------------------------------------------

def _rotulo(t):
    """La misma regla de rotulo() de motor/eje.py y de la ventanilla."""
    signo, t = ("-", t[1:]) if t.startswith("-") else ("", t)
    entero, _, dec = t.partition(".")
    grupos = []
    while len(entero) > 3 and (grupos or len(entero) > 4):
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    return signo + ".".join([entero] + grupos) + ("," + dec if dec else "")


def _mes(p):
    return int(p[:4]) * 12 + int(p[5:7]) - 1


def grafico_svg(hoja):
    """Las mismas reglas de trazarPrimera (ventanilla, IMAGENPRIMERA), con el ancho del papel. Si algo cae
    afuera del dibujo, no hay pagina: nunca se dibuja un punto corrido."""
    g, ancho, alto = hoja["grafico"], 760, 330
    lineas, D = g["eje"]["lineas"], Decimal
    rot = [_rotulo(x) for x in lineas]
    mi, md, ma, mb = max(D(54), D(16) + D("7.2") * max(len(x) for x in rot)), D(18), D(18), D(40)
    x0, x1 = _mes(g["desde"]), _mes(g["hasta"])
    y0, y1, n = D(g["eje"]["desde"]), D(g["eje"]["hasta"]), x1 - x0
    if n < 0 or not y1 > y0 or not g["lineas"] or len(lineas) < 2:
        raise ErrorImpresa("el grafico de la hoja no cierra")

    def f(v):
        return str(v.quantize(D("0.01"), ROUND_HALF_EVEN))

    def dentro(v, lo, hi):
        if not lo - 1 <= v <= hi + 1:
            raise ErrorImpresa("un punto cae afuera del grafico")
        return v

    def xk(k):
        return mi + (D(k - x0) / n if n else D("0.5")) * (ancho - mi - md)

    def X(p):
        return dentro(xk(_mes(p)), mi, ancho - md)

    def Y(v):
        return dentro(alto - mb - (D(v) - y0) / (y1 - y0) * (alto - ma - mb), ma, alto - mb)
    t, out = TINTA, []
    for v, r in zip(lineas, rot):
        out.append(f'<line x1="{f(mi)}" x2="{f(ancho - md)}" y1="{f(Y(v))}" y2="{f(Y(v))}" stroke="{t["grilla"]}"/>'
                   f'<text x="{f(mi - 8)}" y="{f(Y(v) + 4)}" text-anchor="end" font-size="12">{e(r)}</text>')
    if g["eje"]["cortado"]:
        abajo = not g["eje"]["desde"].startswith("-")
        ym = (Y(lineas[0] if abajo else lineas[-1]) + Y(lineas[1] if abajo else lineas[-2])) / 2 - 7
        x = mi + 9
        out.append(f'<path d="M{f(x - 6)} {f(ym + 5)} l12 -5 M{f(x - 6)} {f(ym + 10)} l12 -5" stroke="{t["rotulo"]}" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
    px = (ancho - mi - md) / n if n else D(ancho)
    cada = next((c for c in (1, 2, 3, 6, 12) if c * px >= 34), 12)
    for k in range(x0, x1 + 1):
        x, enero = xk(k), k % 12 == 0
        out.append(f'<line x1="{f(x)}" x2="{f(x)}" y1="{f(alto - mb)}" y2="{f(alto - mb + (7 if enero else 4))}" stroke="{t["rotulo"]}"/>')
        primero, cerca = k == x0 and not enero and n > 0, k != x0 and (k - x0) * px < (64 if x0 % 12 else 30)
        if enero and not (cerca and x0 % 12):
            out.append(f'<text x="{f(x)}" y="{f(alto - mb + 35)}" text-anchor="middle" font-size="12" font-weight="600">{k // 12}</text>')
        if primero:
            out.append(f'<text x="{f(x - 2)}" y="{f(alto - mb + 20)}" font-size="11">{MES_CORTO[k % 12]} {k // 12}</text>')
        elif (k == x0 or (x1 - k) % cada == 0) and not cerca:
            out.append(f'<text x="{f(x)}" y="{f(alto - mb + 20)}" text-anchor="middle" font-size="11">{MES_CORTO[k % 12]}</text>')
    for linea in g["lineas"]:
        xy = [f"{f(X(p))} {f(Y(v))}" for p, v in linea["puntos"]]
        d = "M" + " L".join(xy) + (f" L{xy[0]}" if len(xy) == 1 else "")
        out.append(f'<path class="planilla" d="{d}" fill="none" stroke="{t["planilla"]}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/>')
    for m in hoja["meses"]:
        if m["resultado"] != "PRIMERA":
            continue
        if not any(x["captura"] == m["figura"] for x in g["lineas"]):
            raise ErrorImpresa("un mes sin su linea en el grafico")
        out.append(f'<circle cx="{f(X(m["periodo"]))}" cy="{f(Y(m["valor"]))}" r="4.6" fill="{t["primera"]}" stroke="{t["fondo"]}" stroke-width="1.6"/>')
    return (f'<svg class="grafico-h" viewBox="0 0 {ancho} {alto}" role="img" aria-labelledby="grafico-h" fill="{t["rotulo"]}" '
            f'font-family="system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif">{"".join(out)}</svg>')


# --- cada hoja: (lo que muestra, de donde sale, sellada) --------------------------

def _primera(hoja, t):
    col, notas, fichas = t("columnas"), t("notas"), []
    for x in t("filas"):
        con = [x["valor"], x["no_figuraba"], x["figura"]]
        if x["valor"]:
            dl = "".join(f'<dt>{e(c)}</dt><dd class="{"valor" if i == 0 else ""}">{e(v or "—")}</dd>' for i, (c, v) in enumerate(zip(col[1:], con)))
            cuerpo = f"<dl>{dl}</dl>" + (_p(x["nota"], "nota") if x["nota"] else "")
        else:
            cuerpo = _p(" · ".join(v for v in con + [x["nota"]] if v) or "—", "nota")
        fichas.append(f'<section class="ficha-h"><h3>{e(x["mes"])}</h3>{cuerpo}</section>')
    uno = " una" if len(fichas) == 1 else ""
    muestra = f'<div class="fichas{uno}">{"".join(fichas)}</div>' + _p(notas[0], "nota")
    frases = t("grafico")
    if frases:
        muestra += f'<div class="dibujo"><h3 class="sub" id="grafico-h">{e(TXT_GRAFICO)}</h3>{grafico_svg(hoja)}{_ps(frases, "nota")}</div>'
    resto = notas[1:] + t("sellos_tardios")
    if resto:
        muestra += _sub(TXT_NOTAS) + _ps(resto, "nota")
    return muestra, _ps(t("origen")) + _capturas(t), _selladas(hoja["capturas"])


def _versiones(hoja, t):
    col, filas = t("columnas"), t("filas")
    if filas and "celdas" in filas[0]:
        bloques, n = [], len(col) - 1
        for a in range(0, n, POR_BLOQUE):
            b = min(n, a + POR_BLOQUE)
            rotulo = (TXT_BLOQUE if b > a + 1 else TXT_BLOQUE_UNA).format(a=a + 1, b=b, n=n) + (TXT_BLOQUE_SIGUE if a else "")
            rotulo = _sub(rotulo) if n > POR_BLOQUE else ""
            bloques.append(rotulo + _tabla([col[0]] + col[a + 1:b + 1], [[x["mes"]] + x["celdas"][a:b] for x in filas], num=range(1, b - a + 1)))
        tabla = "".join(bloques)
    else:
        tabla = _tabla(col, [[x["planilla"], x["valor"], x["comparado"]] if x["planilla"] else [x["comparado"]] for x in filas], num=(1,))
    muestra, mala = _p(t("sostiene"), "hecho-h") + tabla + _ps(t("notas_tabla"), "nota"), t("no_se_puede_usar")
    if mala:
        muestra += _sub(mala["titulo"]) + _p(mala["texto"], "nota")
    return muestra + _sub(TXT_NOTAS) + _ps(t("notas"), "nota"), _ps(t("origen")) + _capturas(t), _selladas(hoja["capturas"])


def _novedades(hoja, t):
    col = t("columnas")
    muestra = _p(t("no_incluye"), "hecho-h") + _p(t("sostiene"), "hecho-h")
    if t("dias_sin_registro"):
        muestra += _p(t("dias_sin_registro"), "hecho-h")
    filas = t("filas")
    if len(filas) != (hoja["copias"] if hoja["forma"] not in ("archivo", "ninguna") else 0):
        raise ErrorImpresa("los renglones de novedades no son los que la hoja cuenta")
    for x in filas:                     # en la forma "archivo" van en novedades.csv: la hoja lo dice, y las notas explican sus columnas
        celdas = [x["captura"], x["tipo"], x["direccion"] + (f"\n{x['termino_en']}" if x["termino_en"] else ""), x["copia"], x["tamano"], x["huella"],
                  x["ultima_modificacion"], x["copias_anteriores"], x["sello_copia"], x["sello_registro"]]
        muestra += f'<div class="copia-h">{_datos(col, celdas, anchas=(2, 3, 5, 7), fijas=(2, 3, 5))}</div>'
    notas, horas, origen = t("notas_columnas"), t("horas"), t("origen")      # sin copias no hay columnas que explicar
    muestra += _p(t("no_dice"), "hecho-h") + (_sub(TXT_NOTAS) + _ps(notas, "nota") if notas else "") + (_p(horas, "nota") if horas else "")
    return muestra, (_p(origen) if origen else "") + _ps(t("sellos"), "nota"), bool(hoja["copias"])


def _documento(hoja, t):
    muestra = _p(t("hecho"), "hecho-h") + _p(t("acompana"), "hecho-h") + _datos(t("columnas"), t("celdas"), anchas=(2, 3, 5), fijas=(2, 3, 5))
    return muestra + _sub(TXT_NOTAS) + _ps(t("notas"), "nota"), _p(t("origen")) + _ps(t("sellos"), "nota"), True


def _serie(hoja, t):
    muestra = _p(t("hecho"), "hecho-h") + _p(t("acompana"), "hecho-h") + _datos(t("columnas"), t("celdas"), anchas=(1, 8), fijas=(8,))
    o = t("origen")
    claves = ["fuente", "capturada_de", "clase"] + (["descarga"] if "descarga" in o else []) + ["sello"]
    if set(o) != set(claves):
        raise ErrorImpresa("el origen de la serie con forma desconocida")
    return muestra + _sub(TXT_NOTAS) + _ps(t("notas"), "nota"), _ps([o[k] for k in claves]), bool(hoja["captura"]["dia_de_sello"])


def _conjunto(hoja, t):
    col, muestra = t("columnas"), ""
    for x in t("filas"):
        muestra += f'<div class="copia-h">{_datos(col, x, anchas=(2, 3), fijas=(3,))}</div>'
    return muestra + _sub(TXT_NOTAS) + _ps(t("notas"), "nota"), "", False      # la caratula no esta en ningun sello: no se le estampa


def nota_de_guardar(hoja):
    """Que lleva el paquete: no es lo mismo en todas."""
    if hoja["tipo"] == "conjunto":
        return TXT_GUARDAR_NOTA_CONJUNTO
    if hoja["tipo"] == "novedades":
        return TXT_GUARDAR_NOVEDADES[hoja["forma"]]
    if hoja["tipo"] in ("primera_version", "versiones_capturadas") and not hoja["capturas"]:
        return TXT_GUARDAR_SIN_CAPTURAS
    return TXT_GUARDAR_NOTA


DIBUJAR = {"primera_version": _primera, "versiones_capturadas": _versiones, "novedades": _novedades, "documento": _documento,
           "serie": _serie, "conjunto": _conjunto}


def armar_pagina(hoja, datos_hoja, sha, datos_paquete):
    t = _Texto(hoja["texto"])
    titulo, url = t("titulo"), I.VENTANILLA + "#" + sha
    qr, version_qr = I.qr_svg(url)
    pregunta = t("pregunta")
    h1 = "".join(f"<h1>{e(x)}</h1>" for x in (pregunta if isinstance(pregunta, list) else [pregunta]))
    numero = t("numero") if "numero" in hoja["texto"] else ""
    presenta, define, comprobar, alcance = _p(t("presentacion"), "presenta"), _ps(t("definicion")), _p(t("comprobar")), _p(t("alcance")) if t("alcance") else ""
    if hoja["tipo"] not in CON_COMPROBAR:
        comprobar = f'<p class="qr-txt">{e(I.TXT_QR)}</p>{comprobar}<p>{e(TXT_PRUEBA.format(dir=I.VENTANILLA_VISIBLE))}</p>'
    muestra, origen, sellada = DIBUJAR[hoja["tipo"]](hoja, t)
    t.cerrar()
    s, k = TXT_SECCIONES, 1
    secciones = f'<h2 class="c-sec"><span>{k}</span> · {e(s[0])}</h2><div class="define">{define}</div>{muestra}'
    junto = ""
    if origen:
        k += 1
        bloque = f'<h2 class="c-sec"><span>{k}</span> · {e(s[1])}</h2><div class="origen-h">{origen}</div>'
        # En estas dos, si no entra todo en una pagina, el corte va aca: en una se lee que muestra, y en la otra de donde
        # sale, como se comprueba y el alcance. En las demas el origen puede ser largo (tablas) y sigue corrido.
        if hoja["tipo"] in ("documento", "serie"):
            junto = bloque
        else:
            secciones += bloque
    firma = ""
    if sellada:
        dx, dy, giro = I.calce(sha)
        firma = (f'<div class="firma"><div class="pie-firma">{e(I.TXT_FIRMA)}</div><div class="linea"></div>'
                 f'<div class="estampa" style="transform:translate({dx:.2f}mm,{dy:.2f}mm) rotate({giro:.1f}deg)">{I.sello_estampado(sha)}</div></div>')
    ancla = f'<dt>{e(TXT_ANCLA)}</dt><dd class="proceso">{e(I.TXT_C_ANCLA)}</dd>' if sellada else ""
    cuerpo = f"""<main class="hoja c">
{I.marca_agua_svg(sha)}
<header class="c-cab"><div class="c-marca">{I.logo_svg()}<div class="c-sub">{e(titulo)}</div></div><div class="c-folio">{e(numero)}</div></header>
{I.trama_svg(sha)}
{h1}{presenta}
{secciones}
<div class="cierre">{junto}
<h2 class="c-sec"><span>{k + 1}</span> · {e(s[2])}</h2>
<section class="c-integridad">
<div><dl><dt>{e(I.TXT_C_FILAS[0])}</dt><dd class="bloques">{e(I.mono_sha(sha))}</dd>{ancla}</dl>
{comprobar}</div>
<div class="c-qr">{qr}</div>
</section>
<h2 class="c-sec"><span>{k + 2}</span> · {e(s[3])}</h2>
<div class="final"><div class="c-alcance">{alcance}<p>{e(TXT_LECTURA)}</p></div>{firma}</div>
</div>
</main>"""
    # El pie va adentro de una comilla de CSS: el titulo es un texto fijo de la casa, y se controla igual.
    if not titulo.isprintable() or any(x in titulo for x in '"\\<>'):
        raise ErrorImpresa("un titulo que no puede ir al pie de la pagina")
    pie, pagina = TXT_PIE.format(titulo=titulo, sha=sha), I.TXT_PAGINA.format(n='" counter(page) "', total='" counter(pages) "')
    css = (f'@page{{@bottom-left{{content:"{pie}";font:7pt ui-monospace,Menlo,Consolas,monospace;color:#66625a}}'
           f'@bottom-right{{content:"{pagina}";font:7pt system-ui,sans-serif;color:#66625a}}}}')
    b64, nota = (lambda b: base64.b64encode(b).decode("ascii")), nota_de_guardar(hoja)
    return f"""<!DOCTYPE html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{e(I.CSP)}">
<meta name="referrer" content="no-referrer">
<meta name="generator" content="{e(VERSION)}">
<meta name="guarismo-hoja-sha256" content="{e(sha)}">
<title>{e(titulo)} · {e(sha[:12])}</title>
<style>{I.CSS}{CSS}{css}</style>
</head>
<body>
{cuerpo}
<aside class="digital"><button type="button" id="guardar">{e(TXT_GUARDAR)}</button><p>{e(nota)}</p><p><a href="{e(url)}" rel="noopener noreferrer">{e(I.VENTANILLA_VISIBLE)}</a></p></aside>
<script type="application/octet-stream" id="guarismo-paquete" data-archivo="paquete-{sha[:12]}.json">{b64(datos_paquete)}</script><script>{I.JS}</script>
<script type="application/octet-stream" id="guarismo-hoja" data-sha256="{e(sha)}" data-qr-version="{version_qr}">{b64(datos_hoja)}</script>
</body>
</html>
"""


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la hoja impresa de las hojas nuevas · SIN ALMACEN")
    print("=" * 66)
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--hoja", "--paquete", "--salida") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    if not all(args.get(k) for k in ("hoja", "paquete", "salida")) or os.path.lexists(args["salida"]):
        print("✗ parametros: --hoja=hoja.json --paquete=paquete.json --salida=hoja.html (que no exista)")
        return 2
    try:
        import segno
    except ImportError:
        print("✗ falta segno (version fijada en motor/requirements.txt)")
        return 2
    try:
        with open(args["hoja"], "rb") as f:
            datos_hoja = f.read()
        with open(args["paquete"], "rb") as f:
            datos_paquete = f.read()
        hoja, sha = leer_hoja(datos_hoja), hashlib.sha256(datos_hoja).hexdigest()
        for esquema in ESQUEMAS.get(hoja["tipo"], (I.ESQUEMA_PAQUETE_INDEC,)):
            try:
                I.comprobar_paquete(datos_paquete, datos_hoja, sha, esquema)
                break
            except ErrorImpresa:
                continue        # su texto puede traer pedazos del archivo: el log es publico
        else:
            raise ErrorImpresa("el paquete no es el de esta hoja, o no se puede leer")
        pagina = armar_pagina(hoja, datos_hoja, sha, datos_paquete).encode("utf-8")
        with open(args["salida"], "xb") as f:
            f.write(pagina)
    except (ErrorImpresa, HS.ErrorHoja) as x:
        print(f"✗ no sale ninguna pagina: {x}")
        return 1
    except (OSError, KeyError, TypeError, AttributeError, IndexError, ValueError, ArithmeticError, RecursionError) as x:
        print(f"✗ no sale ninguna pagina: {type(x).__name__}")
        return 1
    print(f"   {hoja['tipo']} · {hoja['plantilla']} · hoja sha256 {sha}")
    print(f"   QR: {I.VENTANILLA}#{sha} (segno {segno.__version__})")
    print(f"   pagina: {len(pagina)} bytes · sha256 {hashlib.sha256(pagina).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
