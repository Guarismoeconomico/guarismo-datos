#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/hoja.py — PIEZA 4 DEL MOTOR: la hoja canonica. SOLO LECTURA.

QUE HACE (Plan del motor, 14-oct · consultas 21.9-A, 23.8-B, 23.9-A, 23.14-A)
    Toma el resultado del as-of (el asof.json que escribe motor/asof.py) y
    arma la HOJA CANONICA: un JSON con los numeros, su origen completo, la
    clase, el sello y el texto de plantilla, en orden fijo, con su sha256.
    Es LO QUE SE COMPRUEBA (21.9-A). La hoja impresa (pieza 6) y la sala de
    Informes son formas de leerla; el diseño viste el contenido y no lo cambia.

    No lee R2, no lee Supabase, no escribe en ningun lado salvo el archivo de
    salida. Es una funcion pura del asof.json: mismos datos, misma hoja,
    mismo sha256. Por eso NO lleva hora de emision, numero de corrida ni
    commit: eso va al registro de emision (pieza 7, enero), no a la hoja.

LOS NUMEROS VAN COMO TEXTO, TAL COMO ESTAN EN EL ARCHIVO
    El asof.json se lee con parse_float=str: el valor queda como el texto
    exacto que guardo la boveda (la huella de la serie, ya comprobada por el
    lector, garantiza que ese texto es el capturado). Nunca se convierte a
    numero, nunca se redondea (23.9-A). Medido el 13-dic-2026 contra la API
    de datos.gob para emae_desest: la API manda hasta 17 cifras y el texto
    del archivo es identico al de la API (hipotesis para el resto de la
    historia: un caso medido). JSON estandar (RFC 8259, seccion 6) advierte
    sobre numeros de mas de 15 a 17 cifras: por eso el valor es texto.

    QUE TEXTO ES "EL DEL ARCHIVO" (auditoria 13-dic): la boveda guarda el
    repr() del double que dio requests (el texto mas corto que vuelve al
    mismo double), no el texto crudo de la API. asof.py vuelve a pasar por
    float y json.dumps, y como repr es idempotente el texto llega igual
    (medido: 900.022 doubles, cero diferencias). Si la API mandara un texto
    que no es el mas corto ("0.10000000000000001", "1.5E2"), el archivo ya
    guardo "0.1" / "150.0": eso es lo que la hoja muestra, y es lo capturado.

    parse_float marca los numeros con una clase propia: un "valor" que en el
    asof.json venga como string JSON (y no como numero) no entra.

    En el TEXTO de la hoja el valor se muestra con coma decimal y, desde
    cinco cifras enteras, punto de miles (locale argentino, 23.17-A); en el
    campo "valor" queda el texto original, con punto decimal y sin miles.

LA COMPARACION
    IGUAL o DISTINTO, por valor exacto (Decimal sobre el texto), y se
    controla contra el veredicto del as-of: si no coinciden, la hoja no sale
    (el motor no puede contradecirse). Ninguna diferencia calculada (22.4).
    23.9-A: si los dos valores tienen la misma parte entera y coinciden por
    lo menos en el primer decimal, el texto dice desde que decimal difieren.
    Ubicar el primer digito distinto es comparar dos textos, no una cuenta.

FORMA CANONICA Y HASH
    json.dumps(sort_keys=True, ensure_ascii=False, separators=(",", ":")),
    UTF-8, sin salto de linea al final. La hoja solo usa texto, enteros
    chicos (|n| < 2^53), booleanos y null, y todas sus claves son ASCII
    fijas: con esas condiciones la serializacion coincide con la de RFC 8785
    (JCS). Las dos condiciones se controlan en canonica(). El sha256 se
    calcula sobre esos bytes exactos y va en un archivo aparte
    (hoja.json.sha256), nunca adentro de la hoja.

    MISMOS PARAMETROS, MISMA HOJA... CON EL MISMO ARCHIVO: la hoja es funcion
    del asof.json, y el asof.json cambia si cambia el archivo (una captura
    sin sello que despues se sella, una "cercana despues" que aparece, una
    segunda captura OK del mismo dia). Para la misma pregunta hecha en dos
    momentos, el sha puede cambiar; cada hoja dice que vio.

FALLA RUIDOSO
    Si el asof.json no tiene la forma conocida, si una fecha no existe en el
    calendario, si la frecuencia de la serie no se reconoce o el periodo no
    cae al principio de su mes/trimestre/semestre/año, si el origen del
    objeto no es una boveda conocida, si la hora UTC no cierra con la hora
    argentina, si la serie cambio de id o de frecuencia entre las dos
    capturas, o si el veredicto o la huella no cierran con el as-of:
    ErrorHoja, codigo 1, y no sale ninguna hoja. Nunca adivina.

LAS SERIES DEL EXCEL DEL INDEC (23.67-A y 23.68-A, 16-dic-2026)
    Las series indec_* tienen su propia plantilla (PLANTILLA_INDEC); la de
    datos.gob no cambia, y sus hojas dan el mismo sha256 que antes.
    Cada captura se apoya en dos objetos: la planilla guardada y el registro
    de la descarga de ese dia (el manifiesto). La hoja lleva los dos, con su
    sello cada uno, y lo dice en el texto. Ademas de los controles de siempre:
      · la direccion de la descarga es exactamente la conocida
      · "la guardo en esta captura" solo si el manifiesto lo dice Y el nombre
        de la planilla es de esa misma corrida; si una dice si y la otra no,
        ErrorHoja
      · el sello de la captura es el mas tardio de los dos, o ninguno si a
        cualquiera le falta
      · sin valores vacios: el lector no deja pasar una planilla asi

USO
    python motor/hoja.py --entrada=asof.json --salida=hoja.json

CODIGOS DE SALIDA
    0  hoja armada (tambien la de hueco: es informacion)
    1  el asof.json no se pudo leer o no cierra: no sale ninguna hoja
    2  parametros invalidos
"""

import datetime
import hashlib
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

ESQUEMA = "guarismo.hoja/1"
# Cambia con CADA cambio de texto: el mismo asof.json con otra plantilla da
# otra hoja, y el campo lo tiene que decir.
PLANTILLA = "plantilla-2026-12-13d"
PLANTILLA_INDEC = "plantilla-indec-2026-12-16a"     # series del Excel del INDEC

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")
TRIMESTRES = {1: "primer", 4: "segundo", 7: "tercer", 10: "cuarto"}
SEMESTRES = {1: "primer", 7: "segundo"}

# De que boveda sale cada objeto, y como se nombra hacia afuera. Una boveda
# que no esta aca no entra a una hoja hasta que se la agregue a mano.
ORIGENES = {
    "boveda/datosgob/": {"capturada_de": "API de series de datos.gob.ar",
                         "sitio": "un sitio que reúne series de varios organismos",
                         "corto": "datos.gob.ar",
                         "bucket": "agregador"},
    "boveda/indec/": {"capturada_de": "planilla de Excel «sh_emae_mensual_base2004.xls»",
                      "sitio": "publicada en el sitio del INDEC, indec.gob.ar",
                      "corto": "sitio del INDEC",
                      "bucket": "oficial"},
}
# Las series del Excel del INDEC: nombre para la hoja, columna (id) y su
# encabezado. Lo demas es igual en las tres. El texto de la hoja es fijo, asi
# que lo que trae el as-of tiene que ser exactamente esto.
SERIES_INDEC = {
    "indec_emae_original": ("Estimador Mensual de Actividad Económica (EMAE), serie original",
                            "emae_mensual:C", "Índice Serie Original 2004=100"),
    "indec_emae_desest": ("Estimador Mensual de Actividad Económica (EMAE), serie desestacionalizada",
                          "emae_mensual:E", "Índice Serie Desestacionalizada 2004=100"),
    "indec_emae_tendencia": ("Estimador Mensual de Actividad Económica (EMAE), serie tendencia-ciclo",
                             "emae_mensual:G", "Índice Serie Tendencia-Ciclo 2004=100"),
}
FUENTE_INDEC = "Instituto Nacional de Estadística y Censos (INDEC)"
UNIDADES_INDEC = "Índice 2004=100"
MAX_CORRIDA = datetime.timedelta(hours=6)       # la misma que motor/indec.py
URL_INDEC = "https://www.indec.gob.ar/ftp/cuadros/economia/sh_emae_mensual_base2004.xls"
FRECUENCIA_INDEC = "R/P1M"

ORIGENES_SITIO = {o["capturada_de"]: o["sitio"] for o in ORIGENES.values()}
ORIGENES_CORTO = {o["capturada_de"]: o["corto"] for o in ORIGENES.values()}

# Auditoria 2 (13-dic): la clase nombra DE DONDE se tomo el dato, no "la
# fuente". En la hoja, la linea de arriba dice "Fuente declarada en la serie:
# INDEC": "tomo este dato directamente de la fuente" se leia "del INDEC", y
# se tomo de datos.gob (regla 11). Todo datos.gob es Clase A (indice.py).
CLASES = {
    "A": "Clase A: Guarismo tomó este dato directamente de {corto}, en la fecha y hora de la captura.",
    "B": "Clase B: Guarismo recuperó este dato más tarde, de un archivo de {corto}.",
}
# Caracteres que no pueden ir en un texto que se lee (saltos de linea,
# tabulaciones, controles): un metadato asi rompe la hoja impresa.
CONTROL = re.compile("[\x00-\x1f\x7f-\x9f\u2028\u2029]")

RESULTADOS_CON_CAPTURA = ("VALOR", "VACIO", "PERIODO_FUERA")
RESULTADOS_SIN_CAPTURA = ("HUECO", "SIN_CAPTURA")

FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HORA_ARG = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) ART$")
PLANILLA = re.compile(r"^boveda/indec/\d{4}/\d{2}/emae_mensual_(\d{8}T\d{6}Z_[A-Za-z0-9]+)\.xls$")
MANIFIESTO = re.compile(r"^boveda/indec/manifiestos/\d{4}/\d{2}/manifiesto_(\d{8}T\d{6}Z_[A-Za-z0-9]+)\.json$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
NUMERO_JSON = re.compile(r"^-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?$")
# Frecuencias ISO 8601 que manda datos.gob, y en que meses puede caer el periodo
FRECUENCIAS = {"R/P1D": None, "R/P1M": range(1, 13), "R/P3M": TRIMESTRES,
               "R/P6M": SEMESTRES, "R/P1Y": (1,)}
ART = datetime.timezone(datetime.timedelta(hours=-3))
ENTERO_JCS = 2 ** 53

# 23.17-A (13-dic-2026): "El QR abre..." va solo en la hoja impresa (pieza 6);
# la canonica no tiene QR. El alcance sigue siendo BORRADOR para el abogado.
TEXTO_COMPROBAR = ("Cualquiera puede comprobar esta hoja en la ventanilla pública de "
                   "Guarismo, sin ser cliente y sin crear una cuenta.")
TEXTO_ALCANCE = ("Esta hoja dice qué mostraba la serie en cada captura de Guarismo. "
                 "No afirma que los valores sean correctos ni explica por qué pueden ser "
                 "distintos entre una captura y otra.")


class ErrorHoja(Exception):
    """El asof.json no cierra. No sale ninguna hoja."""


# ---------------------------------------------------------------------------
# Fechas, periodos y numeros en castellano
# ---------------------------------------------------------------------------

def _dia(iso, que="fecha"):
    """Una fecha AAAA-MM-DD que existe en el calendario (no el 31 de febrero)."""
    if not isinstance(iso, str) or not FECHA.match(iso):
        raise ErrorHoja(f"{que} con forma desconocida: {iso!r:.40}")
    try:
        return datetime.date.fromisoformat(iso)
    except ValueError:
        raise ErrorHoja(f"{que} que no existe en el calendario: {iso}")


def _fecha_larga(iso):
    d = _dia(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _periodo_largo(periodo, frecuencia):
    """El periodo como lo diria una persona, segun la frecuencia declarada.
    Para la diaria lleva articulo ("el 15 de marzo de 2026"), como los demas
    ("el segundo trimestre de 2026"); el mes no ("julio de 2026")."""
    d = _dia(periodo, "periodo")
    if frecuencia is None:
        return f"el período {periodo}"
    f = str(frecuencia)
    if f not in FRECUENCIAS:
        raise ErrorHoja(f"frecuencia {frecuencia!r}: no se como nombrar sus periodos")
    if f == "R/P1D":
        return f"el {_fecha_larga(periodo)}"
    # Un periodo mensual o mas largo empieza el dia 1 de su primer mes: el
    # 2026-07-15 de una serie mensual NO es julio (seria afirmar algo falso).
    if d.day != 1 or d.month not in FRECUENCIAS[f]:
        raise ErrorHoja(f"periodo {periodo} no es el comienzo de un periodo {f}")
    if f == "R/P1M":
        return f"{MESES[d.month - 1]} de {d.year}"
    if f == "R/P3M":
        return f"el {TRIMESTRES[d.month]} trimestre de {d.year}"
    if f == "R/P6M":
        return f"el {SEMESTRES[d.month]} semestre de {d.year}"
    return f"el año {d.year}"


def _de(txt):
    """'de' + periodo, con la contraccion del castellano: del, no 'de el'."""
    return f"del {txt[3:]}" if txt.startswith("el ") else f"de {txt}"


def _a(txt):
    """'a' + periodo, con la contraccion del castellano: al, no 'a el'."""
    return f"al {txt[3:]}" if txt.startswith("el ") else f"a {txt}"


def _hora(capturado_arg, capturado_utc):
    """Dia y hora argentinos, controlados contra la hora UTC de la misma
    captura: el texto dice "UTC−3" y eso tiene que ser cierto."""
    m = HORA_ARG.match(capturado_arg if isinstance(capturado_arg, str) else "")
    if not m:
        raise ErrorHoja(f"hora de captura con forma desconocida: {capturado_arg!r:.40}")
    try:
        utc = datetime.datetime.fromisoformat(str(capturado_utc).replace("Z", "+00:00"))
    except ValueError:
        raise ErrorHoja(f"hora UTC con forma desconocida: {capturado_utc!r:.40}")
    if utc.tzinfo is None or utc.utcoffset() != datetime.timedelta(0):
        raise ErrorHoja(f"hora UTC sin zona UTC: {capturado_utc!r:.40}")
    if utc.astimezone(ART).strftime("%Y-%m-%d %H:%M") != f"{m.group(1)} {m.group(2)}":
        raise ErrorHoja(f"{capturado_utc} no es {capturado_arg} en UTC−3: no cierra")
    _dia(m.group(1))
    return m.group(1), m.group(2)


class _NumeroJSON(str):
    """Un numero del asof.json, guardado como su texto exacto. Se distingue de
    un string JSON comun: solo esto (o un entero JSON) puede ser un valor."""


def _valor_texto(v):
    """El valor como texto exacto. leer_asof ya dejo los decimales como
    _NumeroJSON; un entero JSON llega como int y se pasa a texto sin tocarlo."""
    if isinstance(v, bool) or not isinstance(v, (_NumeroJSON, int)):
        raise ErrorHoja(f"valor con forma desconocida: {v!r:.40}")
    t = str(v)
    if not NUMERO_JSON.match(t):
        raise ErrorHoja(f"valor que no es numero JSON: {t!r:.40}")
    try:
        d = Decimal(t)
    except InvalidOperation:
        raise ErrorHoja(f"valor que no es numero: {t!r:.40}")
    if not d.is_finite():
        raise ErrorHoja(f"valor no finito: {t}")
    return t


def _entero(v, que, minimo=0):
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v < ENTERO_JCS:
        raise ErrorHoja(f"{que} no es un entero valido: {v!r:.40}")
    return v


def _sha(v, que):
    if not isinstance(v, str) or not SHA256.match(v):
        raise ErrorHoja(f"{que} no es un sha256: {v!r:.40}")
    return v


def _texto_o_nada(v, que):
    if v is not None and not isinstance(v, str):
        raise ErrorHoja(f"{que} con forma desconocida: {v!r:.40}")
    return v


def _texto_visible(v, que):
    """Un metadato que va al texto de la hoja: tal como se capturo, pero sin
    caracteres de control (un salto de linea en la unidad rompe la hoja)."""
    v = _texto_o_nada(v, que)
    if v is not None and CONTROL.search(v):
        raise ErrorHoja(f"{que} con caracteres de control: {v!r:.60}")
    return v


def _hay(v):
    """Un metadato que se puede mostrar. En blanco cuenta como no declarado,
    igual que "" en la boveda (_campo de boveda_datosgob.py)."""
    return isinstance(v, str) and v.strip() != ""


def _con_coma(t):
    """Para el texto de la hoja: notacion fija, coma decimal y, desde cinco
    cifras enteras, punto de miles (locale argentino; 23.17-A). Agrupar no es
    redondear: los decimales no se tocan ni se agrupan."""
    plano = format(Decimal(t), "f")
    signo = "-" if plano.startswith("-") else ""
    entera, _, decimales = plano.lstrip("-").partition(".")
    if len(entera) >= 5:
        grupos = []
        while entera:
            grupos.insert(0, entera[-3:])
            entera = entera[:-3]
        entera = ".".join(grupos)
    return signo + entera + ("," + decimales if decimales else "")


def _decimal_desde(a, b):
    """23.9-A: desde que decimal difieren dos valores con la misma parte entera.
    None si la parte entera (o el signo) ya es distinta, o si son iguales."""
    da, db = Decimal(a), Decimal(b)
    # is_signed y no "< 0": "-0.0" se muestra "-0,0", y su parte entera
    # escrita ("-0") no es la de "0,001" ("0").
    if da == db or da.is_signed() != db.is_signed():
        return None
    ea, eb = format(abs(da), "f"), format(abs(db), "f")
    ia, _, fa = ea.partition(".")
    ib, _, fb = eb.partition(".")
    if ia != ib:
        return None
    largo = max(len(fa), len(fb))
    fa, fb = fa.ljust(largo, "0"), fb.ljust(largo, "0")
    for i in range(largo):
        if fa[i] != fb[i]:
            return i + 1
    return None


# ---------------------------------------------------------------------------
# Las capturas
# ---------------------------------------------------------------------------

def _pedir(d, clave, donde):
    if not isinstance(d, dict) or clave not in d:
        raise ErrorHoja(f"falta '{clave}' en {donde}")
    return d[clave]


def _origen_de(objeto):
    for prefijo, o in ORIGENES.items():
        if isinstance(objeto, str) and objeto.startswith(prefijo):
            return o
    raise ErrorHoja(f"objeto de una boveda que la hoja no conoce: {objeto!r:.60}")


def _prueba(p, que):
    """Anclaje, dia de sello y ruta del sello de una de las dos pruebas. Puede
    haber anclaje sin sello (el de esta noche), nunca sello sin anclaje."""
    dia, sello = _pedir(p, "dia_de_sello", que), _texto_o_nada(_pedir(p, "sello", que), f"{que}: sello")
    anclaje = _texto_o_nada(_pedir(p, "anclaje", que), f"{que}: anclaje")
    if dia is not None:
        _dia(dia, f"dia de sello de {que}")
    if sello != (f"sellos/{dia}.json" if dia else None) or (dia and not anclaje):
        raise ErrorHoja(f"{que}: el sello no cierra")
    return {"anclaje": anclaje, "dia_de_sello": dia, "sello": sello}


def _hora_nombre(sello, rotulo):
    try:
        return datetime.datetime.strptime(sello[:16], "%Y%m%dT%H%M%SZ").replace(
            tzinfo=datetime.timezone.utc)
    except ValueError:
        raise ErrorHoja(f"{rotulo}: un nombre con una fecha que no existe: {sello[:16]}")


def _dos_pruebas(o, rotulo):
    """Lo que una captura del Excel del INDEC lleva de mas: la planilla
    guardada y el registro de la descarga, controlados entre si."""
    k = _pedir(o, "constancia", rotulo)
    planilla, registro = _prueba(_pedir(o, "guardado", rotulo), f"{rotulo}: la planilla"), \
        _prueba(k, f"{rotulo}: el registro")
    man = _pedir(k, "manifiesto", rotulo)
    mp, mr = PLANILLA.match(o["objeto"]), MANIFIESTO.match(man if isinstance(man, str) else "")
    if not mp or not mr:
        raise ErrorHoja(f"{rotulo}: nombre de planilla o de registro desconocido")
    if _pedir(k, "url", rotulo) != URL_INDEC:
        raise ErrorHoja(f"{rotulo}: la planilla se bajo de otra direccion: {k['url']!r:.120}")
    nueva = _pedir(k, "cambio", rotulo)
    if not isinstance(nueva, bool) or nueva != (mp.group(1) == mr.group(1)):
        raise ErrorHoja(f"{rotulo}: no cierra si la planilla se guardo en esta captura")
    # El sello de la captura es el de una de las dos pruebas, entero: el mas
    # tardio. Y ninguno si a cualquiera le falta.
    suyo = {c: o[c] for c in ("anclaje", "dia_de_sello", "sello")}
    dias = [planilla["dia_de_sello"], registro["dia_de_sello"]]
    if all(dias):
        if suyo not in (planilla, registro) or suyo["dia_de_sello"] != max(dias):
            raise ErrorHoja(f"{rotulo}: el sello de la captura no es el mas tardio de los dos")
    elif suyo["dia_de_sello"] is not None or suyo["sello"] is not None:
        raise ErrorHoja(f"{rotulo}: la captura no puede tener sello si a una prueba le falta")
    captura = datetime.datetime.fromisoformat(o["capturado_utc"].replace("Z", "+00:00"))
    guardada, bajada = _hora_nombre(mp.group(1), rotulo), _hora_nombre(mr.group(1), rotulo)
    if not guardada <= captura:
        raise ErrorHoja(f"{rotulo}: la planilla es posterior a la captura")
    if not bajada <= captura <= bajada + MAX_CORRIDA:
        raise ErrorHoja(f"{rotulo}: el registro no es el de esta captura")
    for dia, hora in zip(dias, (guardada, bajada)):
        if dia is not None and dia < hora.strftime("%Y-%m-%d"):
            raise ErrorHoja(f"{rotulo}: hay un sello anterior a lo que sella")
    # LIMITE: la fecha de "la guardo el..." es la del comienzo de esa corrida.
    # Solo difiere de la de la descarga si la corrida cruza la medianoche
    # argentina (la diaria sale 19:15).
    guardada = guardada.astimezone(ART)
    return {"planilla": {**planilla, "guardada_arg": guardada.strftime("%Y-%m-%d %H:%M ART"),
                         "guardada_en_esta_captura": nueva},
            "registro": {**registro, "objeto": man, "url": k["url"],
                         "sha256_objeto": _sha(_pedir(k, "sha256_manifiesto", rotulo),
                                               f"{rotulo}: sha256 del registro")}}


def _captura(r, rotulo):
    """Una captura de la hoja, desde un resultado de as_of()."""
    res = _pedir(r, "resultado", rotulo)
    fecha = _pedir(r, "fecha", rotulo)
    _dia(fecha)
    cap = {"rotulo": rotulo, "fecha": fecha, "resultado": res,
           "capturas_del_dia": _entero(_pedir(r, "capturas_del_dia", rotulo),
                                       f"{rotulo}: capturas_del_dia")}
    if res in RESULTADOS_CON_CAPTURA:
        o = _pedir(r, "origen", rotulo)
        m = _pedir(r, "meta", rotulo)
        se = _pedir(r, "serie_ese_dia", rotulo)
        if not isinstance(m, dict):
            raise ErrorHoja(f"{rotulo}: meta con forma desconocida")
        dia, hora = _hora(_pedir(o, "capturado_arg", rotulo), _pedir(o, "capturado_utc", rotulo))
        if dia != fecha:
            raise ErrorHoja(f"{rotulo}: la captura es del {dia} y se pidio el {fecha}")
        clase = _pedir(o, "clase", rotulo)
        if clase not in CLASES:
            raise ErrorHoja(f"{rotulo}: clase desconocida {clase!r}")
        donde = _origen_de(_pedir(o, "objeto", rotulo))
        valor = None
        if res == "VALOR":
            valor = _valor_texto(_pedir(r, "valor", rotulo))
        sello = _pedir(o, "dia_de_sello", rotulo)
        if sello is not None:
            _dia(sello, "dia de sello")
        desde, hasta = _pedir(se, "desde", rotulo), _pedir(se, "hasta", rotulo)
        _dia(desde, "comienzo de la serie"), _dia(hasta, "fin de la serie")
        cap.update({
            "valor": valor,
            "capturado_arg": o["capturado_arg"],
            "capturado_utc": o["capturado_utc"],
            "hora_arg": hora,
            "clase": clase,
            "objeto": o["objeto"],
            "sha256_objeto": _sha(_pedir(o, "sha256_objeto", rotulo), f"{rotulo}: sha256_objeto"),
            "huella_serie": _sha(_pedir(o, "sha256_puntos", rotulo), f"{rotulo}: sha256_puntos"),
            "puntos_serie": _entero(_pedir(se, "n", rotulo), f"{rotulo}: n", minimo=1),
            "serie_desde": desde,
            "serie_hasta": hasta,
            "anclaje": _texto_o_nada(_pedir(o, "anclaje", rotulo), f"{rotulo}: anclaje"),
            "dia_de_sello": sello,
            "sello": _texto_o_nada(_pedir(o, "sello", rotulo), f"{rotulo}: sello"),
            "capturada_de": donde["capturada_de"],
            "bucket": donde["bucket"],
            "fuente_declarada": _texto_visible(m.get("fuente"), f"{rotulo}: fuente"),
            "descripcion": _texto_visible(m.get("descripcion"), f"{rotulo}: descripcion"),
            "unidades": _texto_visible(m.get("unidades"), f"{rotulo}: unidades"),
            "frecuencia": _texto_o_nada(m.get("frecuencia"), f"{rotulo}: frecuencia"),
            "id_serie": _texto_o_nada(m.get("id"), f"{rotulo}: id"),
        })
        es_indec = _pedir(r, "serie", rotulo) in SERIES_INDEC
        if es_indec != (donde is ORIGENES["boveda/indec/"]):
            raise ErrorHoja(f"{rotulo}: la serie y su boveda no se corresponden")
        if es_indec:
            _, columna, encabezado = SERIES_INDEC[r["serie"]]
            if res == "VACIO" or clase != "A":
                raise ErrorHoja(f"{rotulo}: una planilla del INDEC no puede dar esto")
            for campo, esperado in (("fuente_declarada", FUENTE_INDEC), ("unidades", UNIDADES_INDEC),
                                    ("frecuencia", FRECUENCIA_INDEC), ("id_serie", columna),
                                    ("descripcion", encabezado)):
                if cap[campo] != esperado:
                    raise ErrorHoja(f"{rotulo}: {campo} es {cap[campo]!r:.80} y se esperaba {esperado!r}")
            cap.update(_dos_pruebas(o, rotulo))
    elif res in RESULTADOS_SIN_CAPTURA:
        ce = _pedir(r, "cercanas", rotulo)
        antes, despues = _pedir(ce, "antes", rotulo), _pedir(ce, "despues", rotulo)
        for x in (antes, despues):
            if x is not None:
                _dia(x, "captura cercana")
        cap["cercanas"] = {"antes": antes, "despues": despues}
        if res == "HUECO":
            estados = _pedir(r, "estados_del_dia", rotulo)
            if not isinstance(estados, list) or not estados:
                raise ErrorHoja(f"{rotulo}: HUECO sin estados del dia")
            cap["estados_del_dia"] = [
                {k: _texto_o_nada(_pedir(e, k, rotulo), f"{rotulo}: {k}")
                 for k in ("capturado_arg", "objeto", "estado", "motivo")}
                for e in estados]
    else:
        raise ErrorHoja(f"{rotulo}: resultado desconocido {res!r}")
    return cap


# ---------------------------------------------------------------------------
# El texto de plantilla (aprobado el 13-dic-2026)
# ---------------------------------------------------------------------------

def _hecho(cap, periodo, periodo_txt, misma):
    serie = "la misma serie" if misma else "la serie"
    res = cap["resultado"]
    if res in RESULTADOS_CON_CAPTURA:
        cuando = (f"En la captura del {_fecha_larga(cap['fecha'])} a las {cap['hora_arg']} "
                  f"(hora de Argentina, UTC−3)")
        if res == "VALOR":
            unidad = f" ({cap['unidades']})" if _hay(cap.get("unidades")) else ""
            return (f"{cuando}, {serie} mostraba para {periodo_txt} el valor "
                    f"{_con_coma(cap['valor'])}{unidad}.")
        if res == "VACIO":
            return f"{cuando}, {serie} incluía {periodo_txt}, pero sin valor."
        desde = _periodo_largo(cap["serie_desde"], cap["frecuencia"])
        hasta = _periodo_largo(cap["serie_hasta"], cap["frecuencia"])
        if cap["serie_desde"] < periodo < cap["serie_hasta"]:
            # Auditoria 2: el periodo cae DENTRO del rango pero falta (un hueco
            # interno). "no incluia X: iba de A a B" con X entre A y B se lee
            # como una contradiccion. Fechas ISO: comparar textos alcanza.
            return (f"{cuando}, {serie} iba {_de(desde)} {_a(hasta)}, "
                    f"pero no incluía {periodo_txt}.")
        return f"{cuando}, {serie} no incluía {periodo_txt}: iba {_de(desde)} {_a(hasta)}."
    if res == "HUECO":
        return (f"Del {_fecha_larga(cap['fecha'])} no hay una captura válida de esta serie, "
                f"así que Guarismo no entrega un valor para ese día.")
    return (f"Del {_fecha_larga(cap['fecha'])} no hay ninguna captura de esta serie, "
            f"así que Guarismo no entrega un valor para ese día.")


def _nota_cercanas(cap):
    """Dato aparte (23.8-B), nunca respuesta. Dice a que dia se refiere: en una
    comparacion con dos huecos hay dos notas y tienen que poder distinguirse."""
    if cap["resultado"] not in RESULTADOS_SIN_CAPTURA:
        return None
    ce = cap["cercanas"]
    antes = _fecha_larga(ce["antes"]) if ce["antes"] else "ninguna"
    despues = _fecha_larga(ce["despues"]) if ce["despues"] else "ninguna"
    return (f"Capturas válidas más cercanas al {_fecha_larga(cap['fecha'])}: "
            f"antes, {antes}; después, {despues}.")


def _origen_texto(cap):
    if cap["resultado"] not in RESULTADOS_CON_CAPTURA:
        return None
    fuente = cap["fuente_declarada"] if _hay(cap["fuente_declarada"]) else "no declarada"
    # La hoja NO comprueba la prueba de Bitcoin (eso es la pieza 5): el dia de
    # sello es el NOMBRE del sello diario (sellos/AAAA-MM-DD.json, fecha UTC),
    # y su .ots puede estar todavia pendiente. Se dice lo que se sabe.
    sello = (f"Incluida en el sello diario de Guarismo del {_fecha_larga(cap['dia_de_sello'])} "
             f"(fecha UTC), que se ancla en Bitcoin con OpenTimestamps."
             if cap["dia_de_sello"] else "Todavía sin sello diario de Guarismo.")
    return {"fuente": f"Fuente declarada en la serie: {fuente}.",
            "capturada_de": (f"Capturada de: {cap['capturada_de']}, "
                             f"{ORIGENES_SITIO[cap['capturada_de']]} ({cap['bucket']})."),
            "clase": CLASES[cap["clase"]].format(corto=ORIGENES_CORTO[cap["capturada_de"]]),
            "sello": sello}


def _origen_texto_indec(cap):
    """23.67-A: las dos pruebas a la vista."""
    if cap["resultado"] not in RESULTADOS_CON_CAPTURA:
        return None
    p, g = cap["planilla"], cap["registro"]
    if p["guardada_en_esta_captura"]:
        bajo = "la guardó"
    elif p["guardada_arg"][:10] == cap["fecha"]:
        bajo = f"comprobó que era idéntica a la que guardó ese mismo día a las {p['guardada_arg'][11:16]}"
    else:
        bajo = f"comprobó que era idéntica a la que guardó el {_fecha_larga(p['guardada_arg'][:10])}"
    descarga = (f"En esta captura, Guarismo bajó la planilla, {bajo} "
                f"y dejó un registro de la descarga.")
    dp, dg = p["dia_de_sello"], g["dia_de_sello"]
    uno = "(fecha UTC), que se ancla en Bitcoin con OpenTimestamps."
    if not dp and not dg:
        sello = "Todavía sin sello diario de Guarismo."
    elif not dg:
        sello = (f"La planilla está incluida en el sello diario de Guarismo del {_fecha_larga(dp)} "
                 f"{uno} El registro de la descarga todavía no tiene sello.")
    elif not dp:
        sello = (f"El registro de la descarga está incluido en el sello diario de Guarismo del "
                 f"{_fecha_larga(dg)} {uno} La planilla todavía no tiene sello.")
    elif dp == dg:
        sello = (f"La planilla y el registro de la descarga están incluidos en el sello diario "
                 f"de Guarismo del {_fecha_larga(dp)} {uno}")
    else:
        sello = (f"La planilla está incluida en el sello diario de Guarismo del {_fecha_larga(dp)}, "
                 f"y el registro de la descarga, en el del {_fecha_larga(dg)} (fechas UTC). "
                 f"Los dos se anclan en Bitcoin con OpenTimestamps.")
    return {"fuente": f"Fuente: {cap['fuente_declarada']}.",
            "capturada_de": (f"Capturada de: {cap['capturada_de']}, "
                             f"{ORIGENES_SITIO[cap['capturada_de']]} ({cap['bucket']})."),
            "clase": (f"Clase A: Guarismo tomó este dato directamente del "
                      f"{ORIGENES_CORTO[cap['capturada_de']]}, en la fecha y hora de la captura."),
            "descarga": descarga,
            "sello": sello}


def _nota_decimales(caps):
    """23.68-A: la celda guarda mas decimales que los que se ven en Excel."""
    n = sum(1 for c in caps if c["resultado"] == "VALOR")
    if n == 1:
        return ("El valor es el número completo que guarda la celda de la planilla. "
                "Al abrirla en Excel, puede verse con menos decimales.")
    if n:
        return ("Los valores son los números completos que guardan las celdas de la planilla. "
                "Al abrirla en Excel, pueden verse con menos decimales.")
    return None


def _comparar(c1, c2, cmp_asof):
    if c1["resultado"] == "VALOR" and c2["resultado"] == "VALOR":
        igual = Decimal(c1["valor"]) == Decimal(c2["valor"])
        veredicto = "IGUAL" if igual else "DISTINTO"
        misma_huella = c1["huella_serie"] == c2["huella_serie"]
        desde = None if igual else _decimal_desde(c1["valor"], c2["valor"])
    else:
        veredicto, misma_huella, desde = "NO_COMPARABLE", None, None
    veredicto_asof = _pedir(cmp_asof, "veredicto", "comparacion")
    huella_asof = _pedir(cmp_asof, "misma_huella", "comparacion")
    if veredicto != veredicto_asof:
        raise ErrorHoja(f"el as-of dice {veredicto_asof} y la hoja da {veredicto}: no cierra")
    if misma_huella is not huella_asof:
        raise ErrorHoja(f"el as-of dice misma_huella={huella_asof!r} y la hoja "
                        f"{misma_huella!r}: no cierra")
    return {"veredicto": veredicto, "misma_huella": misma_huella, "decimal_desde": desde}


def _texto_resultado(cmp_):
    v = cmp_["veredicto"]
    if v == "IGUAL":
        return "Los dos valores son iguales."
    if v == "DISTINTO":
        n = cmp_["decimal_desde"]
        if n is not None and n >= 2:
            en = "el primer decimal" if n == 2 else f"los primeros {n - 1} decimales"
            return (f"Los dos valores son distintos. Coinciden en la parte entera y en "
                    f"{en}; difieren desde el decimal {n}.")
        return "Los dos valores son distintos."
    # Vale tambien cuando una de las dos fechas no tiene captura (HUECO, SIN_CAPTURA)
    return "No se pueden comparar: por lo menos en una de las dos fechas no hay un valor."


# ---------------------------------------------------------------------------
# La hoja
# ---------------------------------------------------------------------------

def armar_hoja(resultado):
    """De lo que escribio motor/asof.py a la hoja canonica (dict)."""
    if not isinstance(resultado, dict):
        raise ErrorHoja("el asof.json no es un objeto")
    if set(resultado) == {"as_of"}:
        tipo, rs, cmp_asof = "as_of", [resultado["as_of"]], None
    elif set(resultado) == {"fecha_1", "fecha_2", "comparacion"}:
        tipo = "comparacion"
        rs = [resultado["fecha_1"], resultado["fecha_2"]]
        cmp_asof = resultado["comparacion"]
    else:
        raise ErrorHoja("el asof.json no tiene la forma conocida (as_of, o fecha_1/fecha_2/comparacion)")

    serie, periodo = _pedir(rs[0], "serie", "fecha 1"), _pedir(rs[0], "periodo", "fecha 1")
    es_indec = serie in SERIES_INDEC
    if str(serie).startswith("indec_") and not es_indec:
        raise ErrorHoja(f"la hoja no conoce esa serie del Excel del INDEC ({serie!r:.40})")
    for r in rs[1:]:
        if _pedir(r, "serie", "fecha 2") != serie or _pedir(r, "periodo", "fecha 2") != periodo:
            raise ErrorHoja("las dos fechas no piden la misma serie y el mismo periodo")

    caps = [_captura(r, f"captura {i + 1}") for i, r in enumerate(rs)]
    if tipo == "comparacion" and not caps[0]["fecha"] < caps[1]["fecha"]:
        # Una pregunta, una hoja: con las fechas iguales no hay dos capturas,
        # y con el orden invertido la misma pregunta daria otro sha256.
        raise ErrorHoja(f"las fechas tienen que ser distintas y en orden: "
                        f"{caps[0]['fecha']} y {caps[1]['fecha']}")
    con_meta = [c for c in caps if c["resultado"] in RESULTADOS_CON_CAPTURA]
    for campo, que in (("id_serie", "id"), ("frecuencia", "frecuencia")):
        if len({c[campo] for c in con_meta}) > 1:
            # "la misma serie" y el nombre del periodo dependen de esto
            raise ErrorHoja(f"la serie cambio de {que} entre las dos capturas: "
                            f"{' / '.join(str(c[campo]) for c in con_meta)}")
    frecuencia = con_meta[-1]["frecuencia"] if con_meta else None
    # La ultima descripcion que se puede mostrar (no la clave interna si la
    # segunda captura no trae descripcion y la primera si).
    descs = [c["descripcion"] for c in con_meta if _hay(c["descripcion"])]
    nombre = descs[-1] if descs else serie
    if es_indec:
        # Sin captura no hay metadatos, pero la serie es conocida y es mensual.
        frecuencia, nombre = FRECUENCIA_INDEC, SERIES_INDEC[serie][0]
    periodo_txt = _periodo_largo(periodo, frecuencia)

    cmp_ = _comparar(caps[0], caps[1], cmp_asof) if tipo == "comparacion" else None

    cuantas = "dos capturas" if tipo == "comparacion" else "una captura"
    hechos = [_hecho(c, periodo, periodo_txt, misma=(i > 0 and caps[0]["resultado"] in RESULTADOS_CON_CAPTURA))
              for i, c in enumerate(caps)]
    notas = [n for n in (_nota_cercanas(c) for c in caps) if n]
    if es_indec and _nota_decimales(caps):
        notas.append(_nota_decimales(caps))
    con_desc = [c for c in con_meta if _hay(c["descripcion"])]
    if len({c["descripcion"] for c in con_desc}) > 1:
        # Dos hechos con fecha, sin sujeto que actue (reglas 4 y 5): no "la
        # fuente cambio", sino que mostraba cada captura.
        notas.append("La descripción de la serie no era la misma en las dos capturas: "
                     + " y ".join(f"«{c['descripcion']}» en la del {_fecha_larga(c['fecha'])}"
                                  for c in con_desc) + ".")
    con_unidad = [c for c in con_meta if _hay(c["unidades"])]
    if len({c["unidades"] for c in con_unidad}) > 1:
        # Auditoria 2: si la unidad cambia, "los dos valores son iguales" (o
        # "coinciden en ... decimales") compara numeros en unidades distintas.
        # Mismo formato que la nota de la descripcion: dos hechos con fecha.
        notas.append("La unidad de la serie no era la misma en las dos capturas: "
                     + " y ".join(f"«{c['unidades']}» en la del {_fecha_larga(c['fecha'])}"
                                  for c in con_unidad) + ".")

    texto = {
        "titulo": "GUARISMO · Hoja de archivo",
        "numero": "Sin número de registro",
        "pregunta": f"Qué mostraba la serie «{nombre}» para {periodo_txt}, en {cuantas} de Guarismo",
        "hechos": hechos,
        "resultado": _texto_resultado(cmp_) if cmp_ else None,
        "notas": notas,
        "origen": [(_origen_texto_indec if es_indec else _origen_texto)(c) for c in caps],
        "comprobar": TEXTO_COMPROBAR,
        "alcance": TEXTO_ALCANCE,
    }
    return {
        "esquema": ESQUEMA,
        "plantilla": PLANTILLA_INDEC if es_indec else PLANTILLA,
        "tipo": tipo,
        "registro": None,
        "pedido": {"serie": serie, "periodo": periodo, "fechas": [c["fecha"] for c in caps]},
        "capturas": caps,
        "comparacion": cmp_,
        "texto": texto,
    }


def _dentro_de_jcs(v, donde="hoja"):
    """Las condiciones con las que json.dumps coincide con RFC 8785 (JCS)."""
    if v is None or isinstance(v, (bool, str)):
        return
    if isinstance(v, int):
        if abs(v) >= ENTERO_JCS:
            raise ErrorHoja(f"{donde}: entero fuera del rango de JCS")
        return
    if isinstance(v, list):
        for x in v:
            _dentro_de_jcs(x, donde)
        return
    if isinstance(v, dict):
        for k, x in v.items():
            if not (isinstance(k, str) and k.isascii()):
                raise ErrorHoja(f"{donde}: clave no ASCII {k!r:.40}")
            _dentro_de_jcs(x, f"{donde}.{k}")
        return
    raise ErrorHoja(f"{donde}: tipo {type(v).__name__} fuera de la forma canonica")


def canonica(hoja):
    """Los bytes exactos que se comprueban."""
    _dentro_de_jcs(hoja)
    return json.dumps(hoja, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def leer_asof(texto):
    """Los decimales quedan como el texto exacto del archivo, marcados como
    numero (no se confunden con un string JSON)."""
    return json.loads(texto, parse_float=_NumeroJSON)


def main(argv):
    args = {}
    for a in argv:
        if a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            args[k] = v.strip()
    entrada, salida = args.get("entrada"), args.get("salida")
    print("=" * 66)
    print("  GUARISMO — Motor · pieza 4 · la hoja canonica · SOLO LECTURA")
    print("=" * 66)
    if not entrada or not salida:
        print("✗ parametros: --entrada=asof.json --salida=hoja.json")
        return 2
    try:
        with open(entrada, encoding="utf-8") as f:
            hoja = armar_hoja(leer_asof(f.read()))
        datos = canonica(hoja)
    except (OSError, ValueError, ErrorHoja) as e:
        print(f"✗ no sale ninguna hoja: {type(e).__name__}: {e}")
        return 1
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        # Una forma que nadie previo: igual de ruidoso, mismo codigo, sin hoja.
        print(f"✗ no sale ninguna hoja (forma no prevista): {type(e).__name__}: {e}")
        return 1
    sha = hashlib.sha256(datos).hexdigest()
    with open(salida, "wb") as f:
        f.write(datos)
    with open(salida + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{sha}  {os.path.basename(salida)}\n")
    t = hoja["texto"]
    print(f"   {t['titulo']} · {t['numero']}")
    print(f"   {t['pregunta']}")
    for h in t["hechos"]:
        print(f"   · {h}")
    if t["resultado"]:
        print(f"   ▸ {t['resultado']}")
    for n in t["notas"]:
        print(f"   ({n})")
    print()
    print(f"   esquema {hoja['esquema']} · {hoja['plantilla']} · {len(datos)} bytes")
    print(f"   sha256 de la hoja: {sha}")
    print(f"   hoja en {salida} · sha256 en {salida}.sha256")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
