#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/impresa.py — PIEZA 6 DEL MOTOR: la hoja impresa. SOLO LECTURA.

QUE HACE (Plan del motor, 14-oct · consultas 21.9-A, 23.17-A, 23.19-A)
    Toma la hoja canonica (hoja.json, pieza 4) y la dibuja como una pagina
    HTML lista para imprimir en A4, con el codigo QR que abre la ventanilla
    publica con ESA hoja: https://guarismo.com.ar/verificar/#<sha256>.

    Lo que se comprueba es la hoja canonica (21.9-A). Esta pagina es una
    forma de leerla: el diseño viste el contenido y no lo cambia. Todo texto
    de la hoja sale tal cual de hoja["texto"] (la plantilla de hoja.py); lo
    unico que esta pagina agrega son rotulos de diseño, el QR y la huella.

    LA HOJA DIGITAL LLEVA SU PRUEBA ADENTRO (23.19-A, "listo y con moño"):
    si se le pasa el paquete de prueba (motor/paquete.py), la pagina lo trae
    embebido, byte por byte, y en pantalla ofrece guardarlo. En la impresion
    no aparece. La hoja canonica tambien va embebida, byte por byte, para
    que el archivo HTML sea la hoja entera y no solo su dibujo.

QUE CONTROLA ANTES DE DIBUJAR (falla ruidoso, nunca adivina)
    · que hoja.json este en la forma canonica exacta (volver a serializarla
      da los mismos bytes) y con el esquema guarismo.hoja/1;
    · que su plantilla sea una que esta pagina sabe dibujar;
    · que motor/hoja.py, con el asof.json, arme EXACTAMENTE esa hoja. El
      --asof es OBLIGATORIO (auditoria 6, 13-dic): los rotulos de diseño
      (cifra grande, clase, reloj) salen de hoja["capturas"], y solo esta
      comprobacion garantiza que dicen lo mismo que hoja["texto"]. Sin ella,
      una hoja canonica armada a mano dibujaba "999,1 · Clase B" al lado de
      un texto que decia 149,64... y Clase A. La pagina nunca dibuja una
      hoja que el motor no armo;
    · con --paquete: que el paquete traiga esa misma hoja y su huella.
    Si algo no cierra: codigo 1 y no sale ninguna pagina.

QUE NO AFIRMA EL DIBUJO (auditoria 6)
    La hoja canonica no sabe si el sello ya esta confirmado en Bitcoin (eso
    lo dice la ventanilla, y puede estar pendiente cuando se imprime). Por
    eso la cadena termina en "se ancla en Bitcoin", con el ultimo nudo hueco,
    igual que el texto de la hoja; la clase no lleva el lacre del sello; y
    el sello dibujado solo aparece si todas las capturas de la hoja estan en
    un sello diario (si alguna dice "Todavia sin sello", no se dibuja).

DETERMINISTA
    Misma hoja, mismo paquete y misma version de segno: mismos bytes de
    salida. Sin hora de emision, sin numero de corrida, sin recursos de
    afuera (ni fuentes, ni imagenes, ni scripts): la pagina se abre igual
    sin internet y no le avisa a nadie que alguien la abrio. Una politica
    de contenido (CSP) en la pagina lo hace cumplir: el navegador no carga
    nada de afuera y solo corre el script del boton (por su hash).
    OJO: el paquete trae el .ots del sello, que se completa horas despues
    de la captura; la misma hoja impresa otro dia lleva otro paquete y da
    otra pagina (la hoja canonica y su huella no cambian).

EL QR
    segno (pura Python, sin dependencias), version fijada con hash en el
    workflow. Correccion de errores M, sin "boost": el codigo depende solo
    del texto. La direccion es la decidida en la 23.19-A; la pagina de la
    ventanilla en guarismo.com.ar se integra en el repo app (paso aparte).

USO
    python motor/impresa.py --hoja=hoja.json --asof=asof.json
                            [--paquete=paquete.json] [--estilo=archivo|tabla]
                            --salida=hoja.html

CODIGOS DE SALIDA
    0  pagina armada
    1  la hoja, el asof o el paquete no cierran: no sale ninguna pagina
    2  parametros invalidos (falta --hoja, --asof o --salida) o falta segno
"""

import base64
import math
import hashlib
import html
import json
import os
import sys

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoja as motor_hoja  # noqa: E402  (motor/hoja.py: la misma plantilla y los mismos formatos)

VENTANILLA = "https://guarismo.com.ar/verificar/"
VENTANILLA_VISIBLE = "guarismo.com.ar/verificar"
ESQUEMA_PAQUETE = "guarismo.paquete/1"
ESQUEMA_PAQUETE_INDEC = "guarismo.paquete/2"
# Plantillas de hoja.py que esta pagina sabe dibujar. Una plantilla nueva
# entra aca a mano, despues de mirar la hoja impresa (regla: la ventanilla y
# la impresa suman la version nueva y conservan las viejas).
PLANTILLAS = ("plantilla-2026-12-13d", motor_hoja.PLANTILLA_INDEC)
VERSION = "impresa-2026-12-13e"
# Las hojas del Excel del INDEC (23.67-A) muestran las dos pruebas: un renglon
# mas en el origen y una linea por prueba en la cadena. Llevan su version
# aparte para que las de datos.gob sigan dando la misma pagina, byte por byte.
VERSION_INDEC = "impresa-indec-2026-12-16a"
# Dos estilos para que el socio comercial elija (13-dic): "archivo" (membrete
# sobrio) y "tabla" (el del boceto de julio, con los textos de hoy).
ESTILOS = ("archivo", "tabla")
MAX_PAQUETE = 64 * 1024 * 1024

# Textos propios de la hoja impresa (no estan en la hoja canonica).
# "El QR abre..." esta aprobado (plantilla, 13-dic, y 23.17-A); los demas
# los aprobo el dueño en la 23.21-A (13-dic, propuesta de la auditoria 6).
TXT_QR = "El QR abre la ventanilla pública de Guarismo."
# Es cierto porque la ventanilla tiene el campo "Buscar una hoja por su
# huella", que acepta los espacios con que se imprime (23.21-A). La ventanilla
# de 0be733e no lo tenia: la huella iba despues de "#", sin espacios. Si un
# dia se saca el campo, esta linea se saca con el.
TXT_DIRECCION = "Sin el QR, se puede entrar a {dir} y escribir la huella de la hoja."
TXT_LECTURA = ("Esta página reproduce la hoja digital que tiene esta huella. "
               "Lo que se comprueba es la hoja digital, no esta copia.")
TXT_GUARDAR = "Guardar el paquete de prueba"
# Antes decia "sin depender de Guarismo": no es cierto. La ventanilla exige
# que el sello sea el publicado en el repositorio de Guarismo (paso 5,
# obligatorio: es lo que dice que el sello es de Guarismo).
TXT_GUARDAR_NOTA = ("Lleva la prueba de esta hoja: el archivo capturado, los anclajes, la "
                    "cadena y el sello. Con ese archivo, la hoja se puede comprobar en la "
                    "ventanilla cuando se quiera.")
TXT_GUARDAR_NOTA_INDEC = ("Lleva la prueba de esta hoja: {planilla} del INDEC y {registro}, con sus "
                          "anclajes y sus sellos. Con ese archivo, la hoja se puede comprobar en la "
                          "ventanilla cuando se quiera.")
TXT_GUARDAR_NOTA_SIN = ("Lleva la hoja digital. {dia} hay una captura válida, así que no hay "
                        "archivos para comprobar.")
# Pie de cada pagina impresa: si la hoja ocupa dos paginas y se separan,
# cada una dice de que hoja es.
TXT_PIE = "GUARISMO · Hoja de archivo · huella {sha}"
TXT_PAGINA = "página {n} de {total}"
# 23.23-A (13-dic): sello estampado, sobre la linea del cierre.
TXT_FIRMA = "Marca de Guarismo"  # 23.24-A: no "sello", que es la palabra de la prueba real
# Rotulos de la version "tabla" (esperan el OK del dueño y de Ale).
TXT_C_SECCIONES = ("Lo que mostraba la serie", "De dónde sale cada valor",
                   "Cómo comprobarla", "Alcance")
# Auditoria 7: el sello diario va POR CAPTURA, en una columna de la tabla (como
# la columna "observado y sellado" del boceto de julio), y la captura sin sello
# lo dice. Antes el bloque oscuro listaba solo las fechas de sello: con una
# captura sellada y otra no (comparar con la captura de hoy, antes del sello de
# la noche) decia "Sello diario: 21 de octubre" y "Se ancla en: Bitcoin" sin
# avisar que la otra captura no estaba sellada (regla 6).
TXT_C_COLUMNAS = ("Captura", "Hora de Argentina", "Valor", "Clase", "Sello diario")
TXT_C_FILAS = ("Huella de la hoja (sha256)", "Se ancla en")
TXT_C_ANCLA = "Bitcoin, con OpenTimestamps"
TXT_C_SIN_SELLO = "Todavía sin sello diario"
# En la cadena de la version "archivo", la captura sin sello tambien se dibuja.
TXT_CADENA_SIN_SELLO = "todavía sin sello diario"

# El logo: la G de la app (verde #25C7B0 sobre petroleo #0C1417). Contorno de
# la G de Liberation Sans Bold (licencia SIL OFL 1.1), la misma forma que el
# icono publicado en guarismo.com.ar. Pendiente: reemplazarlo por el SVG
# original de la marca (branding/guarismo-logo.svg).
G_BOUNDS = (84, -20, 1466, 1430)
G_PATH = ("M806 211Q921 211 1029 244.5Q1137 278 1196 330V525H852V743H1466V225Q1354 110 1174.5 45Q995 -20 798 -20Q454 -20 269 170.5Q84 361 84 711Q84 1059 270 1244.5Q456 1430 805 1430Q1301 1430 1436 1063L1164 981Q1120 1088 1026 1143Q932 1198 805 1198Q597 1198 489 1072Q381 946 381 711Q381 472 492.5 341.5Q604 211 806 211Z")
TINTA_SELLO = "#0E7A6E"  # el verde de la tarjeta del dolar de la app (23.23-A)
# 23.25 (13-dic): papel ocre de archivo, con una franja y una roseta de adorno.
# Es papel de Guarismo: no copia ningun papel oficial ni notarial (ni colores,
# ni escudos, ni folios). La tinta, el sello y los titulos siguen en el verde.
OCRE = "#b87a28"

RESULTADOS_CON = motor_hoja.RESULTADOS_CON_CAPTURA


class ErrorImpresa(Exception):
    """La hoja, el asof o el paquete no cierran. No sale ninguna pagina."""


def e(t):
    """Todo texto que entra a la pagina pasa por aca (descripciones y
    unidades vienen de la fuente: nunca se confia en que no traigan <)."""
    return html.escape("" if t is None else str(t), quote=True)


def mono_sha(sha):
    """La huella en bloques de 8 para leerla en voz alta sin perderse."""
    return " ".join(sha[i:i + 8] for i in range(0, len(sha), 8))


# ---------------------------------------------------------------------------
# Controles
# ---------------------------------------------------------------------------

def leer_hoja(datos):
    try:
        texto = datos.decode("utf-8")
        hoja = json.loads(texto)
    except (UnicodeDecodeError, ValueError) as x:
        raise ErrorImpresa(f"hoja.json ilegible: {x}")
    if not isinstance(hoja, dict) or hoja.get("esquema") != motor_hoja.ESQUEMA:
        raise ErrorImpresa("no es una hoja guarismo.hoja/1")
    try:
        if motor_hoja.canonica(hoja) != datos:
            raise ErrorImpresa("hoja.json no esta en la forma canonica exacta")
    except motor_hoja.ErrorHoja as x:
        raise ErrorImpresa(f"hoja.json fuera de la forma canonica: {x}")
    if hoja.get("plantilla") not in PLANTILLAS:
        raise ErrorImpresa(f"esta pagina no sabe dibujar la plantilla {hoja.get('plantilla')!r:.60}")
    t = hoja.get("texto")
    caps = hoja.get("capturas")
    if not isinstance(t, dict) or not isinstance(caps, list) or not caps:
        raise ErrorImpresa("hoja sin texto o sin capturas")
    for k in ("titulo", "numero", "pregunta", "comprobar", "alcance"):
        if not isinstance(t.get(k), str):
            raise ErrorImpresa(f"texto.{k} con forma desconocida")
    if not isinstance(t.get("hechos"), list) or len(t["hechos"]) != len(caps):
        raise ErrorImpresa("un hecho por captura")
    if not isinstance(t.get("origen"), list) or len(t["origen"]) != len(caps):
        raise ErrorImpresa("un origen por captura")
    if not isinstance(t.get("notas"), list):
        raise ErrorImpresa("texto.notas con forma desconocida")
    return hoja


def comprobar_contra_asof(datos_hoja, datos_asof):
    try:
        armada = motor_hoja.canonica(motor_hoja.armar_hoja(
            motor_hoja.leer_asof(datos_asof.decode("utf-8"))))
    except (motor_hoja.ErrorHoja, ValueError, KeyError, TypeError, AttributeError, IndexError, ArithmeticError) as x:
        raise ErrorImpresa(f"motor/hoja.py no arma una hoja con ese asof.json: {type(x).__name__}: {x}")
    if armada != datos_hoja:
        raise ErrorImpresa("la hoja no es la que motor/hoja.py arma con ese asof.json")


def es_indec(hoja):
    return hoja.get("plantilla") == motor_hoja.PLANTILLA_INDEC


def nota_guardar(hoja):
    """Que lleva el paquete de ESTA hoja, para el boton de guardar."""
    if not es_indec(hoja):
        return TXT_GUARDAR_NOTA
    con = [c for c in hoja["capturas"] if c.get("resultado") in RESULTADOS_CON]
    if not con:
        return TXT_GUARDAR_NOTA_SIN.format(
            dia="Ese día no" if len(hoja["capturas"]) == 1 else "En ninguno de los dos días")
    return TXT_GUARDAR_NOTA_INDEC.format(
        planilla="la planilla" if len({c["objeto"] for c in con}) == 1 else "las dos planillas",
        registro=("el registro de la descarga" if len({c["registro"]["objeto"] for c in con}) == 1
                  else "los registros de las dos descargas"))


def comprobar_paquete(datos_paquete, datos_hoja, sha, esquema=ESQUEMA_PAQUETE):
    if len(datos_paquete) > MAX_PAQUETE:
        raise ErrorImpresa("paquete demasiado grande")
    try:
        p = json.loads(datos_paquete.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as x:
        raise ErrorImpresa(f"paquete ilegible: {x}")
    if not isinstance(p, dict) or p.get("esquema") != esquema:
        raise ErrorImpresa(f"no es un paquete {esquema}")
    if not isinstance(p.get("hoja"), str) or p["hoja"].encode("utf-8") != datos_hoja:
        raise ErrorImpresa("el paquete trae otra hoja")
    if p.get("hoja_sha256") != sha:
        raise ErrorImpresa("el paquete trae otra huella de hoja")


# ---------------------------------------------------------------------------
# El dibujo
# ---------------------------------------------------------------------------

def qr_svg(url):
    try:
        import segno
    except ImportError:
        raise SystemExit(2)
    q = segno.make_qr(url, error="m", boost_error=False)
    svg = q.svg_inline(scale=1, border=4, dark="#1b1b1b", omitsize=True)
    return svg.replace('class="segno"',
                       'class="qr" role="img" aria-label="Código QR de la ventanilla" '
                       'shape-rendering="crispEdges"', 1), q.version


def tarjeta_captura(cap, hecho):
    """Un rotulo por captura: cuando (reloj con zona), la clase y el valor."""
    res = cap.get("resultado")
    fecha = motor_hoja._fecha_larga(cap["fecha"])
    if res in RESULTADOS_CON:
        hora = cap.get("hora_arg", "")
        cabeza = (f'<div class="cab-cap"><span class="cuando">Captura del {e(fecha)}</span>'
                  f'<span class="reloj">{e(hora)} · hora de Argentina (UTC−3)</span></div>')
        if res == "VALOR":
            unidad = cap.get("unidades")
            unidad = f'<span class="unidad">{e(unidad)}</span>' if motor_hoja._hay(unidad) else ""
            cifra = f'<div class="cifra">{e(motor_hoja._con_coma(cap["valor"]))}{unidad}</div>'
        else:
            cifra = '<div class="cifra sin">Sin valor</div>' if res == "VACIO" else \
                    '<div class="cifra sin">No incluía el período</div>'
        # Sin lacre: la clase dice de donde se tomo el dato, no si esta
        # sellado (el acento "sello" queda para lo que de verdad es sello).
        clase = f'<span class="clase">Clase {e(cap.get("clase"))}</span>'
        return (f'<section class="captura">{cabeza}{cifra}<p class="hecho">{e(hecho)}</p>'
                f'<div class="pie-cap">{clase}</div></section>')
    # HUECO: hubo capturas ese dia pero ninguna valida. SIN_CAPTURA: no hubo
    # ninguna ("sin captura valida" sugeria que hubo una invalida).
    falta = "sin captura válida" if res == "HUECO" else "sin captura"
    cabeza = (f'<div class="cab-cap"><span class="cuando">{e(fecha)}</span>'
              f'<span class="reloj">{e(falta)}</span></div>')
    return f'<section class="captura hueco">{cabeza}<p class="hecho">{e(hecho)}</p></section>'


def bloque_origen_indec(cap, origen):
    """Los cinco renglones de la hoja y, en letra chica, las dos pruebas."""
    if origen is None:
        return ""
    lineas = "".join(f"<p>{e(origen[k])}</p>"
                     for k in ("fuente", "capturada_de", "clase", "descarga", "sello"))
    p, g = cap["planilla"], cap["registro"]
    datos = (("Planilla", cap["objeto"]), ("Huella de la planilla", cap["sha256_objeto"]),
             ("Anclaje de la planilla", p["anclaje"] or "—"),
             ("Registro de la descarga", g["objeto"]), ("Huella del registro", g["sha256_objeto"]),
             ("Anclaje del registro", g["anclaje"] or "—"),
             ("Huella de la serie", cap["huella_serie"]))
    chica = '<dl class="chica">' + "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in datos) + "</dl>"
    fecha = motor_hoja._fecha_larga(cap["fecha"])
    return f'<div class="origen"><h3>Captura del {e(fecha)}</h3>{lineas}{chica}</div>'


def bloque_origen(cap, origen):
    if origen is None:
        return ""
    lineas = "".join(f"<p>{e(origen[k])}</p>" for k in ("fuente", "capturada_de", "clase", "sello"))
    chica = (f'<dl class="chica">'
             f'<dt>Archivo</dt><dd>{e(cap.get("objeto"))}</dd>'
             f'<dt>Huella del archivo</dt><dd>{e(cap.get("sha256_objeto"))}</dd>'
             f'<dt>Huella de la serie</dt><dd>{e(cap.get("huella_serie"))}</dd>'
             f'<dt>Anclaje</dt><dd>{e(cap.get("anclaje") or "—")}</dd></dl>')
    fecha = motor_hoja._fecha_larga(cap["fecha"])
    return f'<div class="origen"><h3>Captura del {e(fecha)}</h3>{lineas}{chica}</div>'


def cadena_svg(hoja):
    """Captura → sello diario → se ancla en Bitcoin, con las fechas que dice
    la hoja. En las hojas del Excel del INDEC, una linea por la planilla (dia en
    que se guardo) y otra por el registro de la descarga. Los dos primeros tramos son hechos de la hoja (fecha de captura
    y dia de sello). El ultimo NO: la hoja no sabe si el .ots ya esta
    confirmado (puede estar pendiente al imprimir; la corrida 49111095043
    dio PENDIENTE para la captura 2). Por eso va punteado, con el nudo hueco
    y en gris, y dice lo mismo que el texto de la hoja: "se ancla en Bitcoin"."""
    pasos, dibujadas = [], set()
    for cap in hoja["capturas"]:
        if cap.get("resultado") in RESULTADOS_CON and not es_indec(hoja):
            pasos.append(("captura", cap["fecha"], cap.get("dia_de_sello")))
        elif cap.get("resultado") in RESULTADOS_CON:
            # Una linea por prueba, cada una con su sello. La misma planilla
            # en las dos capturas se dibuja una sola vez.
            if cap["objeto"] not in dibujadas:
                dibujadas.add(cap["objeto"])
                pasos.append(("planilla", cap["planilla"]["guardada_arg"][:10],
                              cap["planilla"]["dia_de_sello"]))
            pasos.append(("registro", cap["fecha"], cap["registro"]["dia_de_sello"]))
    # Sin ninguna captura sellada no hay cadena que dibujar (el origen ya dice
    # "Todavia sin sello diario de Guarismo").
    if not any(sello for _, _, sello in pasos):
        return ""

    def corta(iso):
        d = motor_hoja._dia(iso)
        return f"{d.day} {motor_hoja.MESES[d.month - 1][:3]} {d.year}"

    filas = []
    y = 8
    for que, captura, sello in pasos:
        if not sello:
            # Auditoria 7: la captura sin sello no desaparece de la cadena.
            filas.append(
                f'<line x1="6" y1="{y}" x2="150" y2="{y}" class="hilo-btc"/>'
                f'<circle cx="6" cy="{y}" r="3.5" class="nudo"/>'
                f'<circle cx="150" cy="{y}" r="3.5" class="hueco"/>'
                f'<text x="2" y="{y + 12}">{que} {e(corta(captura))}</text>'
                f'<text x="150" y="{y + 12}" text-anchor="middle">{e(TXT_CADENA_SIN_SELLO)}</text>')
            y += 26
            continue
        filas.append(
            f'<line x1="6" y1="{y}" x2="150" y2="{y}" class="hilo"/>'
            f'<line x1="150" y1="{y}" x2="310" y2="{y}" class="hilo-btc"/>'
            f'<circle cx="6" cy="{y}" r="3.5" class="nudo"/>'
            f'<circle cx="150" cy="{y}" r="3.5" class="nudo"/>'
            f'<circle cx="316" cy="{y}" r="5" class="hueco"/>'
            f'<text x="2" y="{y + 12}">{que} {e(corta(captura))}</text>'
            f'<text x="150" y="{y + 12}" text-anchor="middle">sello {e(corta(sello))} (UTC)</text>'
            f'<text x="322" y="{y + 12}" text-anchor="end">se ancla en Bitcoin</text>')
        y += 26
    return f'<svg class="cadena" viewBox="0 0 330 {y - 8}" aria-hidden="true">{"".join(filas)}</svg>\n'


def hoja_sellada(hoja):
    """El sello dibujado solo si TODA captura de la hoja esta en un sello
    diario (regla 6: sellado o no sellado visible; un sello dibujado al lado
    de "Todavia sin sello diario de Guarismo" se contradice)."""
    con = [c for c in hoja["capturas"] if c.get("resultado") in RESULTADOS_CON]
    return bool(con) and all(c.get("dia_de_sello") for c in con)


def g_glifo(cx, cy, alto, color):
    """La G de la marca como contorno (no depende de las fuentes instaladas)."""
    xmin, ymin, xmax, ymax = G_BOUNDS
    sc = alto / (ymax - ymin)
    w = (xmax - xmin) * sc
    tx = cx - w / 2 - xmin * sc
    ty = cy + alto / 2 + ymin * sc
    return (f'<path fill="{color}" transform="translate({tx:.3f} {ty:.3f}) '
            f'scale({sc:.6f} {-sc:.6f})" d="{G_PATH}"/>')


def logo_svg():
    xmin, ymin, xmax, ymax = G_BOUNDS
    return ('<svg class="logo" viewBox="0 0 100 100" aria-hidden="true">'
            '<rect width="100" height="100" rx="20" fill="#0C1417"/>'
            f'{g_glifo(50, 50, 52, "#25C7B0")}</svg>')


def _bytes_sello(sha):
    return hashlib.sha256(bytes.fromhex(sha)).digest()


def sello_estampado(sha):
    """Sello de goma: una sola tinta, bordes comidos, carga despareja y poros
    (filtros SVG con ruido). La semilla del ruido sale de la huella: es muy
    raro que dos hojas den el mismo sello (97 semillas por filtro). Dice
    "GUARISMO · HOJA DE ARCHIVO" y la huella corta;
    nunca "certificado" ni "valido" (regla 10: lo define el abogado)."""
    b = _bytes_sello(sha)
    s1, s2, s3 = 1 + b[0] % 97, 1 + b[1] % 97, 1 + b[2] % 97
    t = TINTA_SELLO
    f = "'Arial Black','Helvetica Neue',Arial,system-ui,sans-serif"
    g_tinta = g_glifo(60, 55.5, 27, t).replace("<path ", '<path stroke="none" ', 1)
    estrellas = "".join(
        f'<path stroke="none" d="M{x:.2f} 57 L{x + 0.9:.2f} 59.1 L{x + 3:.2f} 60 L{x + 0.9:.2f} 60.9 '
        f'L{x:.2f} 63 L{x - 0.9:.2f} 60.9 L{x - 3:.2f} 60 L{x - 0.9:.2f} 59.1 Z"/>' for x in (15.7, 104.3))
    return (
        '<svg viewBox="0 0 120 120" aria-hidden="true"><defs>'
        '<filter id="tinta" x="-8%" y="-8%" width="116%" height="116%" primitiveUnits="userSpaceOnUse" '
        'color-interpolation-filters="sRGB">'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves="2" seed="{s1}" result="grano"/>'
        '<feDisplacementMap in="SourceGraphic" in2="grano" scale="1.0" xChannelSelector="R" yChannelSelector="G" result="borde"/>'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="3" seed="{s2}" result="carga"/>'
        '<feColorMatrix in="carga" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.7 1.95" result="mcarga"/>'
        f'<feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="1" seed="{s3}" result="poros"/>'
        '<feColorMatrix in="poros" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -11 8.1" result="mporos"/>'
        '<feComposite in="borde" in2="mcarga" operator="in" result="t1"/>'
        '<feComposite in="t1" in2="mporos" operator="in"/></filter>'
        '<path id="arco-sup" d="M 18.5 60 A 41.5 41.5 0 0 1 101.5 60" fill="none"/>'
        '<path id="arco-inf" d="M 12.8 60 A 47.2 47.2 0 0 0 107.2 60" fill="none"/></defs>'
        f'<g filter="url(#tinta)" fill="{t}" stroke="{t}">'
        '<circle cx="60" cy="60" r="56.2" fill="none" stroke-width="3.4"/>'
        '<circle cx="60" cy="60" r="51.4" fill="none" stroke-width="0.9"/>'
        '<circle cx="60" cy="60" r="33.6" fill="none" stroke-width="1.6"/>'
        f'<text stroke="none" font-family="{f}" font-size="10.4" font-weight="900" letter-spacing="3.1">'
        '<textPath href="#arco-sup" startOffset="50%" text-anchor="middle">GUARISMO</textPath></text>'
        f'<text stroke="none" font-family="{f}" font-size="6.7" font-weight="800" letter-spacing="2.1">'
        '<textPath href="#arco-inf" startOffset="50%" text-anchor="middle">HOJA DE ARCHIVO</textPath></text>'
        f'{estrellas}{g_tinta}'
        '<rect x="37" y="74.2" width="46" height="0.9" stroke="none"/>'
        '<text x="60" y="82.2" text-anchor="middle" stroke="none" font-family="ui-monospace,Menlo,Consolas,monospace" '
        f'font-size="7.4" font-weight="800" letter-spacing="0.7">{sha[:4]} {sha[4:8]}</text>'
        '</g></svg>')


def calce(sha):
    """Donde cae el sello, como estampado a mano (23.23-A): queda mas arriba
    que la linea, que lo cruza entre el 62 y el 80 por ciento de su alto;
    corrido 2 a 6 mm a un costado; girado entre -10 y -18 grados ("defecto de
    pulso"). Sale de la huella: determinista, distinto en cada hoja."""
    b = _bytes_sello(sha)
    cruce = 0.62 + 0.18 * (b[6] / 255)
    dy = -(cruce - 0.5) * 30
    dx = (1 if b[5] % 2 else -1) * (2 + 4 * (b[8] / 255))
    giro = -10 - 8 * (b[7] / 255)
    return dx, dy, giro


def bloque_firma(hoja, sha):
    """La linea de "Marca de Guarismo" con el sello encima. Sin sello diario en
    alguna captura no hay sello que estampar (regla 6): solo queda el espacio."""
    if not hoja_sellada(hoja):
        return "<div></div>"
    dx, dy, giro = calce(sha)
    return (f'<div class="firma"><div class="pie-firma">{e(TXT_FIRMA)}</div><div class="linea"></div>'
            f'<div class="estampa" style="transform:translate({dx:.2f}mm,{dy:.2f}mm) rotate({giro:.1f}deg)">'
            f'{sello_estampado(sha)}</div></div>')


_PI, _TAU = math.pi, math.tau


def _sen(x):
    """Seno con sumas y productos (IEEE 754, iguales en toda plataforma). Auditoria 8:
    con math.sin la pagina dependia de la libm (Linux, Windows y Mac pueden diferir en
    el ultimo bit, y 1 de cada 9 hojas tiene alguna coordenada a menos de 1 ulp de un
    redondeo de :.2f). math.fmod es exacto por norma (C99 F.9.7.1)."""
    x = math.fmod(x, _TAU)
    if x > _PI:
        x -= _TAU
    elif x < -_PI:
        x += _TAU
    x2, termino, suma = x * x, x, x
    for k in range(1, 15):
        termino = -termino * x2 / ((2 * k) * (2 * k + 1))
        suma += termino
    return suma


def _cos(x):
    return _sen(x + _PI / 2)


def trama_svg(sha):
    """Franja de adorno bajo el encabezado: ondas finas cruzadas, con fases
    sacadas de la huella (cada hoja, su trama). No prueba nada."""
    b = _bytes_sello(sha) + bytes.fromhex(sha)   # 64 bytes: 14 ondas x 3 parametros
    lineas = []
    for k in range(14):
        fase = b[k] / 255 * math.tau
        amp = 4.2 + (b[k + 14] % 5) * 0.55
        frec = 5 + b[k + 28] % 4
        color = OCRE
        op = "0.62" if k % 2 == 0 else "0.34"
        pts = " ".join(f"{x:.1f},{12 + amp * _sen(x / 1000 * math.tau * frec + fase):.2f}" for x in range(0, 1001, 5))
        lineas.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-opacity="{op}" stroke-width="0.35"/>')
    return ('<svg class="trama" viewBox="0 0 1000 24" preserveAspectRatio="none" aria-hidden="true">'
            + "".join(lineas) + "</svg>")


def marca_agua_svg(sha):
    """Roseta de guilloche muy tenue detras del contenido (marca de agua)."""
    b = _bytes_sello(sha)
    out = []
    k = 9 + b[3] % 8
    m = 2 + b[4] % 3
    fase = b[9] / 255 * math.tau
    for j in range(10):
        off = j / 10 * math.tau / k
        pts = []
        for n in range(361):
            t = n / 360 * math.tau
            r = 60 + 34 * _sen(k * (t + off) + fase) * (0.72 + 0.28 * _cos(m * k * t + fase))
            pts.append(f"{100 + r * _cos(t):.2f},{100 + r * _sen(t):.2f}")
        out.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="{OCRE}" stroke-width="0.25"/>')
    return ('<svg class="agua" viewBox="0 0 200 200" aria-hidden="true">' + "".join(out) + "</svg>")


CSS = """
:root{--papel-hoja:#faf1da;--papel-fuerte:#f2e4c4;--papel:#efede6;--blanco:#fff;--tinta:#1b1b1b;--tinta2:#55554f;--mut:#66625a;--regla:#c9c5b8;--sello:#0e7a6e;--sello-texto:#0b6a5f;--sello-suave:#e3efec}
*{box-sizing:border-box}
html{background:var(--papel)}
body{margin:0;color:var(--tinta);font:10.5pt/1.45 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.mono,.chica dd,.huella,.reloj,.folio{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.hoja{position:relative;background:var(--papel-hoja);width:210mm;min-height:297mm;margin:12mm auto;padding:10mm 14mm 8mm;border:1px solid var(--tinta);box-shadow:6px 6px 0 #e4e1d8}
.cab{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2px solid #0c1417;padding-bottom:2.5mm;margin-bottom:4mm}
.marca{display:flex;align-items:center;gap:3mm;font-weight:700;letter-spacing:.06em;font-size:12pt}
svg.logo{width:10mm;height:10mm;display:block;flex:none}
.folio{font-size:9pt;color:var(--tinta2);text-align:right}
h1{font-size:13.5pt;line-height:1.25;margin:0 0 3.5mm;font-weight:650;letter-spacing:-.01em}
h2{font-size:8.5pt;text-transform:uppercase;letter-spacing:.08em;color:var(--sello-texto);margin:3.8mm 0 1.8mm;font-weight:650}
h3{font-size:9pt;margin:0 0 1mm;font-weight:650}
.capturas{display:grid;grid-template-columns:repeat(auto-fit,minmax(70mm,1fr));gap:4mm}
.captura{position:relative;background:var(--papel-fuerte);border:1px solid var(--tinta);border-top:1.4mm solid var(--sello);padding:2.5mm 4mm 2mm;break-inside:avoid}
.captura.hueco{border-style:dashed;border-color:var(--tinta2)}
.cab-cap{display:flex;flex-direction:column;gap:.3mm;border-bottom:1px solid var(--regla);padding-bottom:1.5mm;margin-bottom:2mm}
.cuando{font-weight:650}
.reloj{font-size:8.5pt;color:var(--tinta2)}
.cifra{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:16pt;font-weight:600;letter-spacing:-.02em;font-variant-numeric:tabular-nums;word-break:break-all}
.cifra.sin{font-family:inherit;font-size:12pt;color:var(--tinta2)}
.unidad{display:block;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;font-size:8.5pt;font-weight:400;color:var(--tinta2);letter-spacing:0;word-break:normal;overflow-wrap:anywhere}
.hecho{margin:1.2mm 0 .8mm;font-size:8.8pt}
.pie-cap{display:flex;justify-content:flex-end}
.clase{font-size:8.5pt;font-weight:600;color:var(--tinta);border:1px solid var(--tinta);padding:.2mm 1.6mm}
.resultado{font-size:12pt;font-weight:700;margin:3mm 0 1mm;background:var(--papel-fuerte);border-left:1.4mm solid var(--sello);padding:1.5mm 3mm}
.nota{font-size:8.5pt;color:var(--tinta2);margin:1mm 0}
.origenes{display:grid;grid-template-columns:repeat(auto-fit,minmax(70mm,1fr));gap:4mm}
.origen p{margin:.3mm 0;font-size:7.9pt;line-height:1.34}
.chica{display:grid;grid-template-columns:auto 1fr;gap:.3mm 2.5mm;margin:1.4mm 0 0;font-size:6.5pt;color:var(--mut)}
.chica dt{white-space:nowrap}
.chica dd{margin:0;word-break:break-all}
.comprobar{display:grid;grid-template-columns:32mm 1fr;gap:5mm;align-items:center;border-top:2px solid #0c1417;margin-top:3.5mm;padding-top:3mm;break-inside:avoid}
svg.qr{display:block;width:32mm;height:32mm}
.comprobar p{margin:0 0 1.2mm;font-size:9pt}
.comprobar .qr-txt{font-weight:650}
.huella{font-size:7.4pt;color:var(--tinta2);line-height:1.5;margin-top:2mm}
.huella b{font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;font-weight:600;color:var(--tinta)}
svg.cadena{display:block;width:84mm;max-width:100%;margin:2mm 0 0}
svg.cadena .hilo{stroke:var(--sello);stroke-width:.9}
svg.cadena .hilo-btc{stroke:var(--mut);stroke-width:.7;stroke-dasharray:2 3}
svg.cadena .nudo{fill:var(--sello)}
svg.cadena .hueco{fill:var(--blanco);stroke:var(--mut);stroke-width:.9}
svg.cadena text{font:6.5px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:var(--mut)}
.cierre{break-inside:avoid}
.alcance{font-size:7.8pt;color:var(--tinta2)}
.final{display:grid;grid-template-columns:1fr 64mm;gap:8mm;align-items:end;margin-top:3.5mm;padding-top:2mm;border-top:1px solid var(--regla)}
.firma{position:relative;height:17mm}
.linea{position:absolute;left:22mm;right:0;bottom:14.5mm;border-top:.3mm solid var(--tinta)}
.pie-firma{position:absolute;left:0;width:21mm;bottom:15.2mm;font-size:7pt;color:var(--tinta2);letter-spacing:.04em;line-height:1.2}
.estampa{position:absolute;left:calc(22mm + (100% - 22mm)/2);bottom:14.5mm;width:30mm;height:30mm;margin:0 0 -15mm -15mm;mix-blend-mode:multiply;transform-origin:50% 50%}
.estampa svg{width:100%;height:100%;display:block}
svg.trama{display:block;width:100%;height:4mm;margin:-1.5mm 0 2.5mm}
svg.agua{position:absolute;left:50%;top:92mm;width:150mm;height:150mm;margin-left:-75mm;opacity:.07;z-index:0;pointer-events:none}
.hoja>*:not(svg.agua){position:relative;z-index:1}
/* estilo "tabla" (boceto de julio) */
.c .c-cab{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2px solid #0c1417;padding-bottom:3mm;margin-bottom:4.5mm}
.c-marca{display:flex;align-items:center;gap:3mm}
.c-punto{display:inline-block;width:2.2mm;height:2.2mm;border-radius:50%;background:#25c7b0;margin-left:1.2mm;vertical-align:.6mm}
.c-sub{font-size:12pt;font-weight:700;letter-spacing:.04em;color:var(--tinta)}
.c-folio{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:11pt;font-weight:700;text-align:right}
.c-sec{display:flex;gap:2mm;align-items:baseline;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:7.6pt;letter-spacing:.12em;text-transform:uppercase;color:var(--tinta);border-bottom:1px solid #c9b88a;padding-bottom:1mm;margin:4.5mm 0 2mm}
.c-sec span{color:var(--sello-texto);font-weight:700}
table.c-tabla{width:100%;border-collapse:collapse;font-size:9pt}
.c-tabla th{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:6.8pt;letter-spacing:.1em;text-transform:uppercase;color:var(--tinta2);font-weight:600;text-align:left;padding:1mm 1.5mm;border-bottom:1px solid var(--tinta)}
.c-tabla th.num{text-align:right}
.c-tabla td{padding:1.6mm 1.5mm;border-bottom:1px solid var(--regla);vertical-align:top}
.c-tabla td.num{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-weight:700;text-align:right;overflow-wrap:anywhere}
.c-tabla td.num small{display:block;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;font-weight:400;font-size:7.4pt;color:var(--tinta2)}
.c-tabla td.clase-c{white-space:nowrap}
.c-tabla td.sello-c{font-size:8pt;color:var(--tinta2)}
.c-tabla .mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:8.4pt}
.c-hechos p{font-size:8.6pt;margin:1.4mm 0}
.c-resultado{background:#0c1417;color:#fff;font-weight:700;font-size:10.5pt;padding:2.2mm 3mm;margin:2.5mm 0 1mm}
.c-integridad{display:grid;grid-template-columns:1fr 32mm;gap:5mm;background:#0c1417;color:#e9f2f0;padding:3.5mm 4mm;break-inside:avoid}
.c-integridad dl{display:grid;grid-template-columns:auto 1fr;gap:1mm 3mm;margin:0 0 2mm;font-size:7.6pt}
.c-integridad dt{color:#8fa39f}
.c-integridad dd{margin:0;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;color:#25c7b0;word-break:break-all}
.c-integridad dd.proceso{color:#8fa39f}
.c-integridad dd.bloques{word-break:normal;overflow-wrap:anywhere}
.c-integridad p{margin:0 0 1mm;font-size:8.2pt}
.c-integridad .qr-txt{font-weight:650;color:#fff}
.c-qr{background:#fff;padding:2mm;align-self:start}
.c-qr svg.qr{width:32mm;height:32mm}
.c-alcance{border-left:1mm solid #0c1417;padding:1mm 0 1mm 3mm;font-size:7.8pt;color:var(--tinta2)}
.c-alcance p{margin:.6mm 0}
.c .final{border-top:0;padding-top:0;margin-top:0;min-height:31mm}
.c h1{font-size:13pt;margin-bottom:2.5mm}
.c svg.trama{height:3mm;margin:-1.5mm 0 2mm}
.c .c-sec{margin:3.6mm 0 1.6mm}
.c .origen p{font-size:7.8pt;line-height:1.32}
.c .chica{font-size:6.4pt;margin-top:1.2mm}
.c .c-hechos p{font-size:8.2pt;margin:1mm 0}
.c .c-tabla td{padding:1.1mm 1.5mm}
.c table.c-tabla{font-size:8.4pt}
.c .c-tabla th{white-space:nowrap;letter-spacing:.06em}
.c .c-tabla td:first-child,.c .c-tabla td.mono{white-space:nowrap}
.c .c-tabla td.sello-c{font-size:7.4pt}
.c .c-integridad{padding:3mm 3.5mm;gap:4mm;grid-template-columns:1fr 36mm}
.c .c-qr svg.qr{width:32mm;height:32mm}
.c .c-integridad p{font-size:7.8pt}
.alcance p{margin:.6mm 0}
.digital{width:210mm;margin:0 auto 14mm;padding:5mm 6mm;border:1px dashed var(--sello);background:var(--sello-suave);font-size:9.5pt}
.digital button{font:inherit;font-weight:650;color:#fff;background:var(--sello);border:0;padding:2mm 4mm;cursor:pointer}
.digital button:focus-visible{outline:2px solid var(--tinta);outline-offset:2px}
.digital p{margin:1.5mm 0 0;color:var(--tinta2)}
.digital a{color:var(--tinta);font-weight:600}
@page{size:A4;margin:10mm 14mm 11mm;background:#faf1da}
@media print{html,body{background:var(--papel-hoja)}.hoja{margin:0;padding:0;border:0;box-shadow:none;width:auto;min-height:0}.digital{display:none}}
@media screen and (max-width:230mm){.hoja,.digital{width:auto;margin:3mm;padding:6mm 5mm}.hoja{overflow:hidden}.comprobar,.c-integridad{grid-template-columns:30mm 1fr}.final{grid-template-columns:1fr}}
"""

JS = """
(function(){
  var b=document.getElementById('guardar'); if(!b) return;
  b.addEventListener('click',function(){
    var s=document.getElementById('guarismo-paquete'); var bin=atob(s.textContent.trim());
    var u=new Uint8Array(bin.length); for(var i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
    var a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([u],{type:'application/json'}));
    a.download=s.getAttribute('data-archivo'); document.body.appendChild(a); a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href); a.remove();},1000);
  });
})();
"""

# La pagina no carga nada de afuera y solo corre el script del boton (por su
# hash, que es fijo: mismo JS, misma politica, mismos bytes). Los bloques
# application/octet-stream son datos, no scripts: no los afecta.
CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; "
       "script-src 'sha256-" + base64.b64encode(hashlib.sha256(JS.encode("utf-8")).digest()).decode("ascii") + "'; "
       "base-uri 'none'; form-action 'none'")


def filas_tabla(hoja):
    """La tabla de la version "tabla": una fila por captura, con los mismos
    datos que las tarjetas de la version "archivo"."""
    filas = []
    for cap in hoja["capturas"]:
        res = cap.get("resultado")
        fecha = motor_hoja._fecha_larga(cap["fecha"])
        if res in RESULTADOS_CON:
            hora = f'{cap.get("hora_arg", "")} (UTC−3)'
            if res == "VALOR":
                unidad = cap.get("unidades")
                chica = f'<small>{e(unidad)}</small>' if motor_hoja._hay(unidad) else ""
                valor = f'{e(motor_hoja._con_coma(cap["valor"]))}{chica}'
            else:
                valor = "Sin valor" if res == "VACIO" else "No incluía el período"
            clase = f'Clase {e(cap.get("clase"))}'
            sello = (f'{e(motor_hoja._fecha_larga(cap["dia_de_sello"]))} (fecha UTC)' if cap.get("dia_de_sello")
                     else e(TXT_C_SIN_SELLO))
        else:
            hora = "—"
            valor = "sin captura válida" if res == "HUECO" else "sin captura"
            clase = sello = "—"
        filas.append(f'<tr><td>{e(fecha)}</td><td class="mono">{e(hora)}</td>'
                     f'<td class="num">{valor}</td><td class="clase-c">{clase}</td><td class="sello-c">{sello}</td></tr>')
    return "".join(filas)


def integridad_tabla(hoja, sha):
    """El bloque oscuro de la version "tabla": solo hechos de la hoja.
    El sello diario de cada captura esta en la tabla (columna "Sello diario").
    "Se ancla en" solo si alguna captura esta en un sello diario."""
    alguno = any(c.get("resultado") in RESULTADOS_CON and c.get("dia_de_sello") for c in hoja["capturas"])
    f_huella, f_ancla = TXT_C_FILAS
    # La huella se corta entre bloques de 8, nunca dentro de uno (se lee en voz alta).
    filas = [f'<dt>{e(f_huella)}</dt><dd class="bloques">{e(mono_sha(sha))}</dd>']
    if alguno:
        # Mismo criterio que la cadena (auditoria 6): la hoja no sabe si el
        # .ots ya esta confirmado. Va en gris, no en el color de los hechos.
        filas.append(f'<dt>{e(f_ancla)}</dt><dd class="proceso">{e(TXT_C_ANCLA)}</dd>')
    return "<dl>" + "".join(filas) + "</dl>"


def armar_pagina(hoja, datos_hoja, sha, datos_paquete=None, estilo="archivo"):
    if estilo not in ESTILOS:
        raise ErrorImpresa(f"estilo desconocido: {estilo!r:.40}")
    if not motor_hoja.SHA256.match(sha):
        raise ErrorImpresa("huella con forma desconocida")
    t = hoja["texto"]
    url = VENTANILLA + "#" + sha
    qr, version_qr = qr_svg(url)
    resultado_txt = t.get("resultado")
    notas = "".join(f'<p class="nota">{e(n)}</p>' for n in t["notas"])
    origen_de = bloque_origen_indec if es_indec(hoja) else bloque_origen
    origenes = "".join(origen_de(c, o) for c, o in zip(hoja["capturas"], t["origen"]))
    firma = bloque_firma(hoja, sha)
    # Pie de cada pagina impresa (CSS Paged Media, margin boxes). Solo texto
    # fijo y hex: nada que escapar dentro de las comillas de CSS.
    pie = TXT_PIE.format(sha=sha)
    pagina = TXT_PAGINA.format(n='" counter(page) "', total='" counter(pages) "')
    css_pagina = (f'@page{{@bottom-left{{content:"{pie}";font:6.5pt ui-monospace,Menlo,Consolas,monospace;color:#66625a}}'
                  f'@bottom-right{{content:"{pagina}";font:6.5pt system-ui,sans-serif;color:#66625a}}}}')
    if estilo == "archivo":
        tarjetas = "".join(tarjeta_captura(c, h) for c, h in zip(hoja["capturas"], t["hechos"]))
        resultado = f'<p class="resultado">{e(resultado_txt)}</p>' if resultado_txt else ""
        seccion_origen = (f'<h2>De dónde sale cada valor</h2><div class="origenes">{origenes}</div>'
                          if origenes else "")
        cuerpo = f"""<main class="hoja">
{marca_agua_svg(sha)}
<header class="cab"><div class="marca">{logo_svg()}{e(t["titulo"])}</div><div class="folio">{e(t["numero"])}</div></header>
{trama_svg(sha)}
<h1>{e(t["pregunta"])}</h1>
<div class="capturas">{tarjetas}</div>
{resultado}{notas}
{seccion_origen}
<div class="cierre">
<section class="comprobar">
{qr}
<div>
<h2 style="margin-top:0">Cómo comprobarla</h2>
<p class="qr-txt">{e(TXT_QR)}</p>
<p>{e(t["comprobar"])}</p>
<p>{e(TXT_DIRECCION.format(dir=VENTANILLA_VISIBLE))}</p>
<div class="huella"><b>Huella de la hoja (sha256)</b><br>{e(mono_sha(sha))}</div>
{cadena_svg(hoja)}
</div>
</section>
<div class="final"><footer class="alcance"><p><b>Alcance.</b> {e(t["alcance"])}</p><p>{e(TXT_LECTURA)}</p></footer>{firma}</div>
</div>
</main>"""
    else:
        s1, s2, s3, s4 = TXT_C_SECCIONES
        cols = TXT_C_COLUMNAS
        hechos = "".join(f'<p>{e(h)}</p>' for h in t["hechos"])
        resultado = f'<div class="c-resultado">{e(resultado_txt)}</div>' if resultado_txt else ""
        seccion_origen = (f'<h2 class="c-sec"><span>2</span> · {e(s2)}</h2><div class="origenes">{origenes}</div>'
                          if origenes else "")
        cuerpo = f"""<main class="hoja c">
{marca_agua_svg(sha)}
<header class="c-cab"><div class="c-marca">{logo_svg()}<div class="c-sub">{e(t["titulo"])}</div></div><div class="c-folio">{e(t["numero"])}</div></header>
{trama_svg(sha)}
<h1>{e(t["pregunta"])}</h1>
<h2 class="c-sec"><span>1</span> · {e(s1)}</h2>
<table class="c-tabla"><thead><tr><th>{e(cols[0])}</th><th>{e(cols[1])}</th><th class="num">{e(cols[2])}</th><th>{e(cols[3])}</th><th>{e(cols[4])}</th></tr></thead>
<tbody>{filas_tabla(hoja)}</tbody></table>
<div class="c-hechos">{hechos}</div>
{resultado}{notas}
{seccion_origen}
<div class="cierre">
<h2 class="c-sec"><span>3</span> · {e(s3)}</h2>
<section class="c-integridad">
<div>{integridad_tabla(hoja, sha)}
<p class="qr-txt">{e(TXT_QR)}</p>
<p>{e(t["comprobar"])}</p>
<p>{e(TXT_DIRECCION.format(dir=VENTANILLA_VISIBLE))}</p></div>
<div class="c-qr">{qr}</div>
</section>
<h2 class="c-sec"><span>4</span> · {e(s4)}</h2>
<div class="final"><div class="c-alcance"><p>{e(t["alcance"])}</p><p>{e(TXT_LECTURA)}</p></div>{firma}</div>
</div>
</main>"""
    embebida = base64.b64encode(datos_hoja).decode("ascii")
    digital = ""
    if datos_paquete is not None:
        b64 = base64.b64encode(datos_paquete).decode("ascii")
        archivo = f"paquete-{sha[:12]}.json"
        digital = (f'<aside class="digital"><button type="button" id="guardar">{e(TXT_GUARDAR)}</button>'
                   f'<p>{e(nota_guardar(hoja))}</p>'
                   f'<p><a href="{e(url)}" rel="noopener noreferrer">{e(VENTANILLA_VISIBLE)}</a></p></aside>'
                   f'<script type="application/octet-stream" id="guarismo-paquete" '
                   f'data-archivo="{e(archivo)}">{b64}</script><script>{JS}</script>')
    return f"""<!DOCTYPE html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{e(CSP)}">
<meta name="referrer" content="no-referrer">
<meta name="generator" content="{e(VERSION_INDEC if es_indec(hoja) else VERSION)} · {e(estilo)}">
<meta name="guarismo-hoja-sha256" content="{e(sha)}">
<title>Guarismo · Hoja de archivo · {e(sha[:12])}</title>
<style>{CSS}{css_pagina}</style>
</head>
<body>
{cuerpo}
{digital}
<script type="application/octet-stream" id="guarismo-hoja" data-sha256="{e(sha)}" data-qr-version="{version_qr}">{embebida}</script>
</body>
</html>
"""


def main(argv):
    args = {}
    for a in argv:
        if a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            args[k] = v.strip()
    print("=" * 66)
    print("  GUARISMO — Motor · pieza 6 · la hoja impresa · SOLO LECTURA")
    print("=" * 66)
    if not args.get("hoja") or not args.get("asof") or not args.get("salida"):
        print("✗ parametros: --hoja=hoja.json --asof=asof.json [--paquete=paquete.json] --salida=hoja.html")
        print("  (el --asof es obligatorio: la pagina solo dibuja una hoja que motor/hoja.py arma con ese asof)")
        return 2
    estilo = args.get("estilo", "archivo")
    if estilo not in ESTILOS:
        print(f"✗ --estilo: {' o '.join(ESTILOS)}")
        return 2
    try:
        import segno
    except ImportError:
        print("✗ falta segno (pip install segno, version fijada en el workflow)")
        return 2
    try:
        with open(args["hoja"], "rb") as f:
            datos_hoja = f.read()
        sha = hashlib.sha256(datos_hoja).hexdigest()
        hoja = leer_hoja(datos_hoja)
        with open(args["asof"], "rb") as f:
            comprobar_contra_asof(datos_hoja, f.read())
        datos_paquete = None
        if args.get("paquete"):
            with open(args["paquete"], "rb") as f:
                datos_paquete = f.read()
            comprobar_paquete(datos_paquete, datos_hoja, sha,
                              ESQUEMA_PAQUETE_INDEC if es_indec(hoja) else ESQUEMA_PAQUETE)
        pagina = armar_pagina(hoja, datos_hoja, sha, datos_paquete, estilo).encode("utf-8")
        with open(args["salida"], "wb") as f:
            f.write(pagina)
    except (OSError, ErrorImpresa, motor_hoja.ErrorHoja) as x:
        print(f"✗ no sale ninguna pagina: {type(x).__name__}: {x}")
        return 1
    except (KeyError, TypeError, AttributeError, IndexError, ValueError, ArithmeticError) as x:
        print(f"✗ no sale ninguna pagina (forma no prevista): {type(x).__name__}: {x}")
        return 1
    print(f"   hoja: sha256 {sha} · {hoja['plantilla']}")
    print(f"   QR: {VENTANILLA}#{sha} (segno {segno.__version__})")
    print(f"   estilo: {estilo}")
    print(f"   con control contra el asof.json · "
          f"{'con paquete embebido' if args.get('paquete') else 'sin paquete'}")
    print(f"   pagina: {len(pagina)} bytes en {args['salida']} · sha256 {hashlib.sha256(pagina).hexdigest()}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
