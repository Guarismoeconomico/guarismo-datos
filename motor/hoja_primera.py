#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/hoja_primera.py — LA HOJA DE "PRIMERA VERSION" (informe R1). SOLO LECTURA.

QUE HACE (23.78-A a 23.86-A, 17 y 23-dic-2026)
    Toma el resultado de la busqueda (el JSON de motor/primera.py) y arma la
    hoja canonica: los numeros, las dos capturas de cada mes con sus pruebas,
    los datos del grafico con su eje, y el texto de plantilla. Es la hermana de
    motor/hoja.py y usa sus mismas piezas: numeros como texto exacto, forma
    canonica, sha256 aparte. Funcion pura de su entrada: no lee R2 ni escribe
    nada, salvo el archivo de salida.

SOLO SERIES DEL EXCEL DEL INDEC (indec_*). Las de datos.gob no tienen planilla ni
    registro y un periodo puede estar "sin valor": necesitan su propia plantilla.

ESTA HOJA NO SE ENTREGA A NADIE hasta que la ventanilla sepa comprobarla: el
    texto dice "Cualquiera puede comprobar esta hoja". Hasta entonces este
    archivo no va a main.

QUE DICE Y QUE NO
    · "No figuraba en la captura del X, figura en la del Y". Nunca "la primera
      que publico el INDEC".
    · Un mes sin primera version demostrada sale sin numero y con el motivo.
    · Si en el medio hubo dias sin ninguna captura valida, los nombra (23.83-A).
    · Si el sello de "no figuraba" no es anterior a la captura en la que el mes
      figura, lo dice (23.86-A). Un sello prueba que algo ya existia, no cuando
      se capturo.
    · Ninguna variacion entre valores (23.80-A).

EL GRAFICO
    La hoja lleva los numeros que se dibujan y el eje ya calculado por
    motor/eje.py (23.84-C). Quien dibuja no recalcula nada.

FALLA RUIDOSO
    Lo que se dice se vuelve a controlar con los datos de la entrada: el orden
    de las capturas, hasta donde llegaba cada planilla, que el valor sea el de
    la linea dibujada, que los dias faltantes cierren, que una misma planilla
    diga lo mismo en todas las capturas que la nombran. Si algo no cierra o
    trae una forma desconocida: codigo 1 y no sale ninguna hoja.

    LIMITES (lo que desde aca no se puede controlar):
    · Los puntos de una linea que no son un valor informado: la hoja los copia
      de la entrada. Que sean los de la planilla lo comprueba la ventanilla.
    · Que un mes no figure en NINGUNA captura valida, y cual es la ultima: lo
      dice la busqueda. Aca solo se controla que no lo traiga ninguna de las
      capturas que la hoja nombra.
    · "Sellada antes" compara la hora en que Guarismo armo el sello diario
      (generado_utc, del sello publicado) con la hora de la captura. Es la hora
      de Guarismo, no la del bloque de Bitcoin.
    · Dos capturas en el mismo minuto se escriben igual (la hoja da la hora sin
      segundos). La diaria sale una vez por dia.
    · "Guardada el...": si la captura que guardo la planilla no esta en la hoja,
      la fecha y la hora son las del comienzo de esa corrida (el mismo limite
      de hoja.py). Desde la 23.132 (31-dic-2026) la hora se dice siempre.

USO
    python motor/hoja_primera.py --entrada=primera.json --salida=hoja.json

CODIGOS DE SALIDA
    0  hoja armada (tambien si ningun mes trae valor: es informacion)
    1  la entrada no se pudo leer o no cierra: no sale ninguna hoja
    2  parametros invalidos
"""

import datetime
import hashlib
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eje import eje  # noqa: E402
from hoja import (FRECUENCIA_INDEC, FUENTE_INDEC, HORA_ARG, MESES, ORIGENES, SERIES_INDEC,  # noqa: E402
                  TEXTO_ALCANCE, TEXTO_COMPROBAR, UNIDADES_INDEC, ErrorHoja, _con_coma, _dia,
                  _dos_pruebas, _entero, _fecha_larga, _hora, _origen_de, _pedir,
                  _periodo_largo, _sha, _valor_texto, canonica, leer_asof)

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

ESQUEMA = "guarismo.hoja/2"
# Cambia con CADA cambio de texto, igual que en hoja.py.
PLANTILLA = "plantilla-primera-2026-12-31a"

# Como se nombra la linea del grafico segun la serie.
LINEA = {"indec_emae_original": "la serie original",
         "indec_emae_desest": "la serie desestacionalizada",
         "indec_emae_tendencia": "la serie tendencia-ciclo"}

# Los motivos de primera.py, uno por uno. Un motivo nuevo no entra a una hoja
# hasta que tenga su frase aca.
M_NINGUNA = "ninguna captura anterior sirve para comprobar que no estaba"
M_ATRAS = "una captura anterior que no se puede usar llega hasta ese periodo"
M_SUELTA = "entre las dos hay un archivo guardado que ningun manifiesto nombra"
M_SUELTA_ANTES = "hay un archivo guardado que ningun manifiesto nombra y que no se puede descartar"
M_MEDIO = "entre las dos hay una captura que no se puede usar"

TXT_TITULO = "GUARISMO · Hoja de primera versión"
TXT_PRESENTA = "Guarismo guarda copias fechadas de datos que publican otros. No produce esos datos."
TXT_DEFINICION = (
    "En esta hoja, la primera versión de un mes es el valor que traía la primera captura válida de "
    "Guarismo en la que ese mes figura, siempre que en la captura válida anterior todavía no "
    "figurara. Si hay algo guardado que no se puede usar para comprobarlo, esta hoja no entrega un "
    "valor. No es una afirmación sobre lo primero que publicó el INDEC: pudo haber otra versión "
    "entre las dos capturas, o en otra publicación.")
TXT_CAPTURA = (
    "Una captura es una bajada de la planilla del INDEC con su fecha y hora. En cada una, Guarismo "
    "dejó un registro de la descarga. Si la planilla era distinta de la última guardada, la guardó; "
    "si no, comprobó que era idéntica.")
TXT_COLUMNAS = ["Mes", "Primera versión capturada", "No figuraba en la captura del",
                "Figura en la captura del"]
TXT_COLUMNAS_SELLOS = ["Captura", "Planilla", "Sello de la planilla (fecha UTC)",
                       "Sello del registro (fecha UTC)"]
TXT_SIN_VALOR = "esta hoja no entrega un valor"
TXT_SIN_SELLO = "todavía sin sello"
TXT_SELLO = "Un sello prueba que lo sellado ya existía cuando se selló. La fecha y la hora de cada " \
            "captura son las que anotó Guarismo en el registro."
TXT_DIBUJO = "El gráfico es una ayuda para leer. Lo que se comprueba son los datos de la hoja, no el dibujo."
ALCANCE = TEXTO_ALCANCE.replace("en cada captura de Guarismo", "en las capturas de Guarismo que nombra")


# ---------------------------------------------------------------------------
# Castellano
# ---------------------------------------------------------------------------

def _mes(p):
    return _periodo_largo(p, FRECUENCIA_INDEC)


def _y(cosas):
    """'a', 'a y b', 'a, b y c'."""
    return cosas[0] if len(cosas) == 1 else f"{', '.join(cosas[:-1])} y {cosas[-1]}"


def _numero_mes(p):
    return int(p[:4]) * 12 + int(p[5:7]) - 1


def _meses(periodos):
    """'junio y julio de 2026', 'diciembre de 2026 y enero de 2027'."""
    por_año = {}
    for p in periodos:
        por_año.setdefault(p[:4], []).append(MESES[int(p[5:7]) - 1])
    partes = [f"{_y(m)} de {a}" for a, m in por_año.items()]
    if len(partes) < 2 or all(len(m) == 1 for m in por_año.values()):
        return _y(partes)
    return f"{'; '.join(partes[:-1])}{';' if len(partes) > 2 else ','} y {partes[-1]}"


def _pedidos(periodos):
    """Los meses del titulo: uno por uno, o el rango si son muchos y corridos."""
    if len(periodos) > 6 and _numero_mes(periodos[-1]) - _numero_mes(periodos[0]) == len(periodos) - 1:
        return f"los {len(periodos)} meses que van de {_mes(periodos[0])} a {_mes(periodos[-1])}"
    return _meses(periodos)


def _mayuscula(t):
    return t[0].upper() + t[1:]


# ---------------------------------------------------------------------------
# Las capturas
# ---------------------------------------------------------------------------

def _utc(texto, que):
    try:
        t = datetime.datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    except ValueError:
        raise ErrorHoja(f"{que}: hora UTC con forma desconocida: {texto!r:.40}")
    if t.utcoffset() != datetime.timedelta(0):
        raise ErrorHoja(f"{que}: hora sin zona UTC: {texto!r:.40}")
    return t


def _captura(f, serie, rotulo):
    """Una captura, con sus dos pruebas controladas, desde la ficha de primera.py."""
    o, m, s = _pedir(f, "origen", rotulo), _pedir(f, "meta", rotulo), _pedir(f, "serie_ese_dia", rotulo)
    dia, hora = _hora(_pedir(o, "capturado_arg", rotulo), _pedir(o, "capturado_utc", rotulo))
    if _origen_de(_pedir(o, "objeto", rotulo)) is not ORIGENES["boveda/indec/"] \
            or _pedir(o, "clase", rotulo) != "A":
        raise ErrorHoja(f"{rotulo}: no es una captura directa de la planilla del INDEC")
    _, columna, encabezado = SERIES_INDEC[serie]
    for campo, esperado in (("fuente", FUENTE_INDEC), ("unidades", UNIDADES_INDEC),
                            ("frecuencia", FRECUENCIA_INDEC), ("id", columna),
                            ("descripcion", encabezado)):
        if _pedir(m, campo, rotulo) != esperado:
            raise ErrorHoja(f"{rotulo}: {campo} es {m[campo]!r:.80} y se esperaba {esperado!r}")
    desde, hasta = _pedir(s, "desde", rotulo), _pedir(s, "hasta", rotulo)
    _mes(desde), _mes(hasta)
    sello, sellado = _pedir(o, "dia_de_sello", rotulo), _pedir(f, "sellado_utc", rotulo)
    if (sello is None) != (sellado is None):
        raise ErrorHoja(f"{rotulo}: el sello y su hora no se corresponden")
    if sello is not None:
        t = _utc(sellado, f"{rotulo}: sello")
        if t.date().isoformat() != sello or t < _utc(o["capturado_utc"], rotulo):
            raise ErrorHoja(f"{rotulo}: la hora del sello no cierra")
    return {"fecha": dia, "hora_arg": hora, "capturado_arg": o["capturado_arg"],
            "capturado_utc": o["capturado_utc"], "objeto": o["objeto"],
            "sha256_objeto": _sha(_pedir(o, "sha256_objeto", rotulo), f"{rotulo}: sha256_objeto"),
            "huella_serie": _sha(_pedir(o, "sha256_puntos", rotulo), f"{rotulo}: sha256_puntos"),
            "puntos_serie": _entero(_pedir(s, "n", rotulo), f"{rotulo}: n", minimo=1),
            "serie_desde": desde, "serie_hasta": hasta,
            "dia_de_sello": sello, "sellado_utc": sellado, **_dos_pruebas(o, rotulo)}


class _Capturas:
    """Las capturas que la hoja nombra, cada una una sola vez y en orden."""

    def __init__(self, serie):
        self.serie, self.todas = serie, {}

    def sumar(self, f, rotulo):
        c = _captura(f, self.serie, rotulo)
        clave = (c["capturado_utc"], c["registro"]["objeto"])
        if self.todas.setdefault(clave, c) != c:
            raise ErrorHoja(f"{rotulo}: la misma captura con datos distintos")
        return clave

    def en_orden(self):
        """(lista, {clave: posicion})"""
        claves = sorted(self.todas)
        return [self.todas[k] for k in claves], {k: i for i, k in enumerate(claves)}


# ---------------------------------------------------------------------------
# Cada mes
# ---------------------------------------------------------------------------

def _dias_entre(a, b):
    """Los dias estrictamente entre dos fechas."""
    d, fin, out = _dia(a) + datetime.timedelta(days=1), _dia(b), []
    while d < fin:
        out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


def _intentos(r, rotulo):
    """Las capturas que no sirven, (dia, hora) de cada una y en orden, sin los
    huecos: de un HUECO no quedo ningun archivo. Son capturas, no dias: puede
    haber mas de una en un dia."""
    out = []
    for e in _pedir(r, "entre", rotulo):
        m = HORA_ARG.match(str(_pedir(e, "capturado_arg", rotulo)))
        if not m:
            raise ErrorHoja(f"{rotulo}: hora de una captura con forma desconocida")
        _dia(m.group(1))
        if _pedir(e, "estado", rotulo) != "HUECO":
            out.append((m.group(1), m.group(2)))
    return sorted(out)


def _del(caps):
    """('la captura del ... a las ...', False) o ('las capturas del ...', True)."""
    def una(c):
        return f"{_fecha_larga(c[0])} a las {c[1]}"
    if len(caps) == 1:
        return f"la captura del {una(caps[0])}", False
    if len(caps) <= 3:
        return "las capturas del " + _y([una(caps[0])] + [f"del {una(c)}" for c in caps[1:]]), True
    return f"{len(caps)} capturas, entre la del {una(caps[0])} y la del {una(caps[-1])}", True


def _motivo(r, rotulo):
    m = _pedir(r, "motivo", rotulo)
    if m == M_NINGUNA:
        return "ninguna captura anterior se puede usar"
    if m in (M_SUELTA, M_SUELTA_ANTES):     # la misma frase: es lo que se puede afirmar
        if not _pedir(r, "sin_manifiesto", rotulo):
            raise ErrorHoja(f"{rotulo}: el motivo no cierra con los archivos")
        return "hay una planilla guardada que no tiene registro de la descarga"
    if m not in (M_ATRAS, M_MEDIO):
        raise ErrorHoja(f"{rotulo}: motivo desconocido {m!r:.80}")
    malas = _intentos(r, rotulo)
    if not malas:
        raise ErrorHoja(f"{rotulo}: el motivo no cierra con las capturas")
    cual, varias = _del(malas)
    if m == M_ATRAS:
        return (f"{cual}, que no se {'pueden' if varias else 'puede'} usar, "
                f"{'llegaban' if varias else 'llegaba'} hasta ese mes o más adelante")
    return (f"{cual}, que {'están' if varias else 'está'} en el medio, "
            f"no se {'pueden' if varias else 'puede'} usar")


def _lugar_de_las_malas(r, rotulo, figura, inicio):
    """Las fechas de un NO_DEMOSTRADA tienen que cerrar con su motivo."""
    malas, motivo = [d for d, _ in _intentos(r, rotulo)], r["motivo"]
    if motivo == M_NINGUNA:
        # Sin ninguna valida antes: la captura en la que figura es la primera del archivo
        if "no_figuraba_el" in r or figura != inicio or any(d > figura for d in malas):
            raise ErrorHoja(f"{rotulo}: las fechas no cierran con el motivo")
        return
    antes = _pedir(r, "no_figuraba_el", rotulo)
    _dia(antes)
    if not inicio <= antes <= figura \
            or (motivo == M_ATRAS and any(d > antes for d in malas)) \
            or (motivo != M_ATRAS and any(not antes <= d <= figura for d in malas)):
        raise ErrorHoja(f"{rotulo}: las fechas no cierran con el motivo")


def _nota_dias(dias):
    """23.83-A. Son siempre dias corridos."""
    if not dias:
        return None
    if len(dias) == 1:
        return (f"Del {_fecha_larga(dias[0])} no hay ninguna captura válida: Guarismo no puede decir "
                f"si ese día ya figuraba.")
    if len(dias) == 2:
        cuales = f"Del {_fecha_larga(dias[0])} y del {_fecha_larga(dias[1])}"
    else:
        cuales = f"Desde el {_fecha_larga(dias[0])} hasta el {_fecha_larga(dias[-1])}, inclusive,"
    return f"{cuales} no hay ninguna captura válida: Guarismo no puede decir si en esos días ya figuraba."


def _primera(r, p, capturas, rotulo):
    """Un mes con primera version. Vuelve a controlar lo que la hoja afirma."""
    a, b = _pedir(r, "anterior", rotulo), _pedir(r, "primera", rotulo)
    if _pedir(a, "periodo", rotulo) != "NO_FIGURABA":
        raise ErrorHoja(f"{rotulo}: en la anterior estaba {a['periodo']!r:.40}")
    ka, kb = capturas.sumar(a, f"{rotulo}, la anterior"), capturas.sumar(b, f"{rotulo}, la primera")
    ca, cb = capturas.todas[ka], capturas.todas[kb]
    if _utc(ca["capturado_utc"], rotulo) >= _utc(cb["capturado_utc"], rotulo):
        raise ErrorHoja(f"{rotulo}: la anterior no es anterior")
    if _cubre(ca, p) or not _cubre(cb, p):
        raise ErrorHoja(f"{rotulo}: hasta donde llegaba cada planilla no cierra")
    if ca["sha256_objeto"] == cb["sha256_objeto"]:
        raise ErrorHoja(f"{rotulo}: las dos capturas son la misma planilla")
    if _intentos(r, rotulo):
        raise ErrorHoja(f"{rotulo}: hay una captura en el medio que no se puede usar")
    # Entre la anterior y la primera no hay ninguna captura valida, por como
    # busca primera.py: los dias del medio son todos. Tienen que ser los mismos
    # que ella informa, sumando los huecos y los dias sin corrida.
    dias = _dias_entre(ca["fecha"], cb["fecha"])
    dichos = set(_pedir(r, "dias_sin_captura", rotulo)) | {e["capturado_arg"][:10] for e in r["entre"]}
    if set(dias) != dichos - {ca["fecha"], cb["fecha"]}:
        raise ErrorHoja(f"{rotulo}: los dias sin captura no cierran")
    antes = ca["sellado_utc"] is not None and \
        _utc(ca["sellado_utc"], rotulo) < _utc(cb["capturado_utc"], rotulo)
    return {"valor": _valor_texto(_pedir(r, "valor", rotulo)), "no_figuraba": ka, "figura": kb,
            "dias_sin_captura": dias, "ausencia_sellada_antes": antes}


def _nota_sello(p, ca, cb):
    """23.86-A: cuando la ausencia no quedo sellada antes de que el mes figure."""
    misma = ca["fecha"] == cb["fecha"]          # dos capturas en un dia: con la hora
    la = f"la captura del {_fecha_larga(ca['fecha'])}" + (f" a las {ca['hora_arg']}" if misma else "")
    dias = {c[k]["dia_de_sello"] for c in (ca, cb) for k in ("planilla", "registro")}
    if ca["dia_de_sello"] is None:
        que = f"{la} todavía no tiene los dos sellos."
    elif len(dias) == 1:
        que = (f"las dos capturas tienen sello del mismo día, el {_fecha_larga(ca['dia_de_sello'])}, "
               f"posterior a ambas.")
    elif ca["dia_de_sello"] == cb["dia_de_sello"]:
        que = (f"los sellos de las dos capturas recién se completaron el "
               f"{_fecha_larga(ca['dia_de_sello'])}, después de ambas.")
    else:
        que = (f"los sellos de {la} recién se completaron el {_fecha_larga(ca['dia_de_sello'])}, "
               f"después de la captura en la que el mes figura.")
    donde = f"en {la}" if misma else f"el {_fecha_larga(ca['fecha'])}"
    return (f"{_mayuscula(_mes(p))}: {que} Que ese mes todavía no figuraba {donde} se apoya en el "
            f"registro de Guarismo, no en un sello anterior a la captura en la que figura.")


def _cubre(c, p):
    return c["serie_desde"] <= p <= c["serie_hasta"]


def _cruces(capturas, meses, primera, ultima, sin_anterior):
    """Lo que tiene que cerrar entre todas las capturas y todos los meses.
    `sin_anterior`: las capturas que no tienen ninguna valida antes."""
    por_objeto, por_sha, por_sello, guardaron = {}, {}, {}, set()
    for c in capturas:
        contenido = (c["sha256_objeto"], c["huella_serie"], c["puntos_serie"],
                     c["serie_desde"], c["serie_hasta"])
        suya = (contenido, {k: v for k, v in c["planilla"].items() if k != "guardada_en_esta_captura"})
        if por_objeto.setdefault(c["objeto"], suya) != suya \
                or por_sha.setdefault(c["sha256_objeto"], contenido) != contenido:
            raise ErrorHoja("una misma planilla con datos distintos en dos capturas")
        if c["planilla"]["guardada_en_esta_captura"]:
            if c["objeto"] in guardaron:
                raise ErrorHoja("dos capturas dicen haber guardado la misma planilla")
            guardaron.add(c["objeto"])
        if c["puntos_serie"] != _numero_mes(c["serie_hasta"]) - _numero_mes(c["serie_desde"]) + 1:
            raise ErrorHoja("la cantidad de meses de una planilla no cierra")
        if c["dia_de_sello"] and por_sello.setdefault(c["dia_de_sello"], c["sellado_utc"]) != c["sellado_utc"]:
            raise ErrorHoja("un mismo sello con dos horas distintas")
        if not primera <= c["fecha"] <= ultima:
            raise ErrorHoja("una captura cae fuera del archivo")
    for m in meses:
        cubren = [i for i, c in enumerate(capturas) if _cubre(c, m["periodo"])]
        # Un mes figura por primera vez en SU captura: ninguna anterior de la hoja
        # lo trae. Y si no figura, no lo trae ninguna.
        if cubren[:1] != ([m["figura"]] if "figura" in m else []):
            raise ErrorHoja(f"{m['periodo']}: no cierra con las demas capturas de la hoja")
        if m["resultado"] == "PRIMERA":
            # Entre la anterior y la primera no hay ninguna captura valida
            a, b = (capturas[m[k]]["capturado_utc"] for k in ("no_figuraba", "figura"))
            if any(_utc(a, "") < _utc(c["capturado_utc"], "") < _utc(b, "") for c in capturas):
                raise ErrorHoja(f"{m['periodo']}: hay otra captura de la hoja entre las dos")
    for i in sin_anterior:
        if capturas[i]["capturado_utc"] != capturas[0]["capturado_utc"]:
            raise ErrorHoja("una captura sin ninguna valida antes no es la primera de la hoja")


# ---------------------------------------------------------------------------
# El grafico
# ---------------------------------------------------------------------------

def _grafico(lineas, meses, capturas):
    """Los numeros que se dibujan y su eje. None si ningun mes trae valor."""
    con = [m for m in meses if m["resultado"] == "PRIMERA"]
    if not con:
        if lineas is not None:
            raise ErrorHoja("hay lineas para dibujar y ningun mes con valor")
        return None
    desde, hasta = _pedir(lineas, "desde", "lineas"), _pedir(lineas, "hasta", "lineas")
    _mes(desde), _mes(hasta)
    if hasta != con[-1]["periodo"] or desde > con[0]["periodo"]:
        raise ErrorHoja("la ventana del grafico no cierra con los meses")
    # La captura en la que se guardo la primera version de cada planilla, en orden
    esperadas = list(dict.fromkeys(capturas[m["figura"]]["sha256_objeto"] for m in con))
    planillas = _pedir(lineas, "planillas", "lineas")
    if [_pedir(x, "sha256_objeto", "lineas") for x in planillas] != esperadas:
        raise ErrorHoja("las lineas no son las de las planillas de la hoja")
    out, valores = [], {}
    for x in planillas:
        c = next(i for i, c in enumerate(capturas) if c["sha256_objeto"] == x["sha256_objeto"]
                 and any(m["figura"] == i for m in con))
        puntos = [[p, _valor_texto(v)] for p, v in _pedir(x, "puntos", "lineas")]
        fin = min(hasta, capturas[c]["serie_hasta"])
        if [_numero_mes(p) for p, _ in puntos] != list(range(_numero_mes(desde), _numero_mes(fin) + 1)):
            raise ErrorHoja("a una linea le faltan o le sobran meses")
        for p, _ in puntos:
            _mes(p)
        valores[x["sha256_objeto"]] = dict(puntos)
        out.append({"captura": c, "puntos": puntos})
    for m in con:
        if valores[capturas[m["figura"]]["sha256_objeto"]].get(m["periodo"]) != m["valor"]:
            raise ErrorHoja(f"{m['periodo']}: el valor no es el de la linea dibujada")
    return {"desde": desde, "hasta": hasta, "lineas": out,
            "eje": eje([Decimal(v) for x in out for _, v in x["puntos"]])}


def _texto_grafico(serie, grafico, meses, capturas):
    if grafico is None:
        return None
    una, con = len(grafico["lineas"]) == 1, [m for m in meses if m["resultado"] == "PRIMERA"]
    sin = [m["periodo"] for m in meses if m["resultado"] != "PRIMERA" and
           any(p == m["periodo"] for x in grafico["lineas"] for p, _ in x["puntos"])]
    out = [("La línea" if una else "Cada línea") + f" es {LINEA[serie]} de una planilla del INDEC, tal "
           "como estaba cuando Guarismo la guardó. "
           + (f"El punto es la primera versión de {_mes(con[0]['periodo'])}." if len(con) == 1
              else "Cada punto es la primera versión de un mes.")]
    # La linea es un recorte de la planilla, y se dice.
    mas = any(capturas[x["captura"]]["serie_desde"] < grafico["desde"]
              or capturas[x["captura"]]["serie_hasta"] > grafico["hasta"] for x in grafico["lineas"])
    out.append(f"El gráfico muestra de {_mes(grafico['desde'])} a {_mes(grafico['hasta'])}"
               + ("." if not mas else "; la planilla trae más meses." if una
                  else "; las planillas traen más meses."))
    if sin:
        out.append(f"{_mayuscula(_pedidos(sin))} {'aparece' if len(sin) == 1 else 'aparecen'} en el "
                   f"gráfico, pero sin punto: esta hoja no entrega su primera versión.")
    if grafico["eje"]["frase"]:
        out.append(grafico["eje"]["frase"])
    return out + [TXT_DIBUJO]


# ---------------------------------------------------------------------------
# Los demas textos
# ---------------------------------------------------------------------------

def _fila(m, capturas):
    """El renglon de la tabla de un mes."""
    p, res = m["periodo"], m["resultado"]
    if res == "PRIMERA":
        a, b = capturas[m["no_figuraba"]], capturas[m["figura"]]
        return {"mes": _mes(p), "valor": _con_coma(m["valor"]),
                "no_figuraba": f"{_fecha_larga(a['fecha'])} a las {a['hora_arg']}",
                "figura": f"{_fecha_larga(b['fecha'])} a las {b['hora_arg']}",
                "nota": _nota_dias(m["dias_sin_captura"])}
    if res == "YA_ESTABA":
        c = capturas[m["figura"]]           # con la hora, si la hoja nombra otra de ese dia
        dia = c["fecha"] + ("" if sum(k["fecha"] == c["fecha"] for k in capturas) == 1 else "T")
        nota = (f"Ya figuraba en la primera captura válida de esta serie que tiene el archivo, la del "
                f"{_fecha_larga(dia[:10])}{' a las ' + c['hora_arg'] if dia.endswith('T') else ''}. No hay una captura anterior en la que no figurara: {TXT_SIN_VALOR}.")
    elif res == "NO_DEMOSTRADA":
        c = capturas[m["figura"]]
        nota = (f"Figura en la captura del {_fecha_larga(c['fecha'])} a las {c['hora_arg']}, pero Guarismo no puede "
                f"demostrar que antes no figuraba: {m['motivo']}. {_mayuscula(TXT_SIN_VALOR)}.")
    else:
        nota = (f"No figura con un valor en ninguna captura válida de Guarismo. La última captura "
                f"válida es la del {_fecha_larga(m['ultima_captura'])}.")
    return {"mes": _mes(p), "valor": None, "no_figuraba": None, "figura": None, "nota": nota}


def _guardada(c, capturas):
    """(dia, hora) en que se guardo la planilla de esta captura: los de la
    captura que la guardo, si esta en la hoja; si no, los del nombre del archivo."""
    for g in capturas:
        if g["objeto"] == c["objeto"] and g["planilla"]["guardada_en_esta_captura"]:
            return g["fecha"], g["hora_arg"]
    return c["planilla"]["guardada_arg"][:10], c["planilla"]["guardada_arg"][11:16]


def _nota_planillas(con, capturas):
    """23.80-A: de que planilla sale cada valor, y por que no hay variaciones."""
    if len(con) < 2:
        return None
    por = {}
    for m in con:
        por.setdefault(capturas[m["figura"]]["sha256_objeto"], []).append(m)
    if len(por) == len(con):
        return "Cada valor sale de una planilla distinta. Por eso esta hoja no calcula variaciones entre ellos."
    if len(por) == 1:
        que = "Todos los valores salen de la misma planilla."
    else:
        # Cada planilla compartida se nombra por cuando se guardo: asi dos grupos
        # no se leen como uno.
        juntos = [g for g in por.values() if len(g) > 1]
        solos = [g[0]["periodo"] for g in por.values() if len(g) == 1]
        cuando = [_guardada(capturas[g[0]["figura"]], capturas) for g in juntos]
        con_hora = len({d for d, _ in cuando}) < len(cuando)
        partes = []
        for g, (d, h) in zip(juntos, cuando):
            el = _fecha_larga(d) + (f" a las {h}" if con_hora else "")
            cuales = _meses([m["periodo"] for m in g])
            partes.append(f"{cuales}, de la guardada el {el}" if partes
                          else f"{cuales} salen de la planilla guardada el {el}")
        if solos:
            partes.append(f"{_mes(solos[0])}, de otra" if len(solos) == 1
                          else "los demás, cada uno de una planilla distinta")
        que = _mayuscula("; ".join(partes)) + "."
    return f"{que} Esta hoja no calcula variaciones entre ellos."


def _nota_decimales(con, capturas):
    """23.68-A."""
    if not con:
        return None
    if len(con) == 1:
        return ("El valor es el número completo que guarda la celda de la planilla. "
                "Al abrirla en Excel, puede verse con menos decimales.")
    varias = len({capturas[m["figura"]]["sha256_objeto"] for m in con}) > 1
    return ("Los valores son los números completos que guardan las celdas de "
            + ("las planillas. Al abrirlas" if varias else "la planilla. Al abrirla")
            + " en Excel, pueden verse con menos decimales.")


def _texto_captura(c, capturas):
    dia, hora = _guardada(c, capturas)
    if c["planilla"]["guardada_en_esta_captura"]:
        planilla = "guardada en esta captura"
    elif dia == c["fecha"]:
        planilla = f"idéntica a la guardada ese mismo día a las {hora}"
    else:
        # 23.132 (31-dic-2026): con la hora, como en el nombre de cada planilla. Puede
        # haber dos guardadas el mismo dia.
        planilla = f"idéntica a la guardada el {_fecha_larga(dia)} a las {hora}"
    sello = {k: _fecha_larga(c[k]["dia_de_sello"]) if c[k]["dia_de_sello"] else TXT_SIN_SELLO
             for k in ("planilla", "registro")}
    return {"captura": f"{_fecha_larga(c['fecha'])} a las {c['hora_arg']}", "planilla": planilla,
            "sello_planilla": sello["planilla"], "sello_registro": sello["registro"]}


def _texto_sellos(capturas):
    falta = any(c[k]["dia_de_sello"] is None for c in capturas for k in ("planilla", "registro"))
    return [("La planilla y el registro están incluidos en el sello diario de Guarismo de la fecha "
             "que muestra la tabla (UTC)" + (f", salvo donde dice «{TXT_SIN_SELLO}»" if falta else "")
             + ". Los sellos se anclan en Bitcoin con OpenTimestamps."), TXT_SELLO]


# ---------------------------------------------------------------------------
# La hoja
# ---------------------------------------------------------------------------

def armar_hoja(r):
    """Del resultado de motor/primera.py a la hoja canonica (dict)."""
    serie = _pedir(r, "serie", "la entrada")
    if serie not in SERIES_INDEC:
        raise ErrorHoja(f"esta hoja es solo para las series del Excel del INDEC, no {serie!r:.40}")
    archivo, resultados = _pedir(r, "archivo", "la entrada"), _pedir(r, "periodos", "la entrada")
    inicio, ultima = _pedir(archivo, "primera_captura", "archivo"), _pedir(archivo, "ultima_captura", "archivo")
    _dia(inicio), _dia(ultima)
    if not isinstance(resultados, list) or not resultados:
        raise ErrorHoja("la entrada no trae ningun periodo")
    periodos = [_pedir(x, "periodo", "un periodo") for x in resultados]
    if periodos != sorted(set(periodos)):
        raise ErrorHoja("los periodos se repiten o no estan en orden")

    juntas, meses, solas = _Capturas(serie), [], []
    for p, x in zip(periodos, resultados):
        _mes(p)
        if _pedir(x, "serie", p) != serie:
            raise ErrorHoja(f"{p}: es de otra serie")
        res = _pedir(x, "resultado", p)
        m = {"periodo": p, "resultado": res}
        if res != "PRIMERA" and "valor" in x:
            raise ErrorHoja(f"{p}: {res} no puede traer un valor")
        if res == "PRIMERA":
            m.update(_primera(x, p, juntas, p))
        elif res in ("YA_ESTABA", "NO_DEMOSTRADA"):
            k = juntas.sumar(_pedir(x, "captura", p), p)
            c = juntas.todas[k]
            if not _cubre(c, p) or c["fecha"] != _pedir(x, "figura_el", p) \
                    or (res == "YA_ESTABA" and c["fecha"] != inicio):
                raise ErrorHoja(f"{p}: la captura en la que figura no cierra")
            m["figura"] = k
            if res == "NO_DEMOSTRADA":
                m["motivo"] = _motivo(x, p)
                _lugar_de_las_malas(x, p, c["fecha"], inicio)
            if res == "YA_ESTABA" or x["motivo"] == M_NINGUNA:
                solas.append(k)
        elif res == "NO_FIGURA":
            m["ultima_captura"] = ultima
        else:
            raise ErrorHoja(f"{p}: resultado desconocido {res!r:.40}")
        meses.append(m)
    capturas, lugar = juntas.en_orden()
    for m in meses:
        for k in ("no_figuraba", "figura"):
            if k in m:
                m[k] = lugar[m[k]]
    _cruces(capturas, meses, inicio, ultima, [lugar[k] for k in solas])
    con = [m for m in meses if m["resultado"] == "PRIMERA"]
    grafico = _grafico(_pedir(r, "lineas", "la entrada"), meses, capturas)

    notas = [f"Las horas son de Argentina (UTC−3). La unidad es {UNIDADES_INDEC}.",
             _nota_planillas(con, capturas), _nota_decimales(con, capturas)]
    origen = ORIGENES["boveda/indec/"]
    texto = {
        "titulo": TXT_TITULO,
        "numero": "Sin número de registro",
        "presentacion": TXT_PRESENTA,
        "pregunta": (f"Primera versión capturada por Guarismo de la serie «{SERIES_INDEC[serie][0]}», "
                     f"para {_pedidos(periodos)}"),
        "definicion": [TXT_DEFINICION, TXT_CAPTURA],
        "columnas": TXT_COLUMNAS,
        "filas": [_fila(m, capturas) for m in meses],
        "grafico": _texto_grafico(serie, grafico, meses, capturas),
        "notas": [n for n in notas if n],
        "origen": [f"Fuente: {FUENTE_INDEC}.",
                   f"Capturada de: {origen['capturada_de']}, {origen['sitio']} ({origen['bucket']}).",
                   (f"Guarismo tomó estos datos directamente del {origen['corto']}, en la fecha y hora "
                    f"de cada captura.")] if capturas else [f"Fuente: {FUENTE_INDEC}."],
        "sellos": _texto_sellos(capturas) if capturas else [],
        "sellos_tardios": [_nota_sello(m["periodo"], capturas[m["no_figuraba"]], capturas[m["figura"]])
                           for m in con if not m["ausencia_sellada_antes"]],
        "columnas_sellos": TXT_COLUMNAS_SELLOS,
        "capturas": [_texto_captura(c, capturas) for c in capturas],
        "comprobar": TEXTO_COMPROBAR,
        "alcance": ALCANCE,
    }
    return {"esquema": ESQUEMA, "plantilla": PLANTILLA, "tipo": "primera_version", "registro": None,
            "pedido": {"serie": serie, "periodos": periodos}, "capturas": capturas, "meses": meses,
            "grafico": grafico, "texto": texto}


def _imprimir(t):
    print(f"   {t['titulo']} · {t['numero']}\n   {t['pregunta']}")
    for f in t["filas"]:
        if f["valor"]:
            print(f"   · {f['mes']}: {f['valor']} · no figuraba el {f['no_figuraba']} · "
                  f"figura el {f['figura']}")
        if f["nota"]:
            print(f"   · {f['mes']}: {f['nota']}")
    for n in (t["grafico"] or []) + t["notas"] + t["sellos_tardios"]:
        print(f"   ({n})")
    for c in t["capturas"]:
        print(f"   ▸ {c['captura']} · planilla {c['planilla']} · sellos: {c['sello_planilla']} / "
              f"{c['sello_registro']}")


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la hoja de primera version · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--entrada", "--salida"):
            args = {}
            break
        args[k[2:]] = v.strip()
    if not args.get("entrada") or not args.get("salida"):
        print("✗ parametros: --entrada=primera.json --salida=hoja.json")
        return 2
    try:
        with open(args["entrada"], encoding="utf-8") as f:
            hoja = armar_hoja(leer_asof(f.read()))
        datos = canonica(hoja)
    except (OSError, ValueError, ErrorHoja, KeyError, TypeError, AttributeError, IndexError) as e:
        print(f"✗ no sale ninguna hoja: {type(e).__name__}: {e}")
        return 1
    sha, salida = hashlib.sha256(datos).hexdigest(), args["salida"]
    with open(salida, "wb") as f:
        f.write(datos)
    with open(salida + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{sha}  {os.path.basename(salida)}\n")
    _imprimir(hoja["texto"])
    print(f"\n   esquema {hoja['esquema']} · {hoja['plantilla']} · {len(datos)} bytes")
    print(f"   sha256 de la hoja: {sha}")
    print(f"   hoja en {salida} · sha256 en {salida}.sha256")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
