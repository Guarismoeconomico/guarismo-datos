#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/hoja_ediciones.py — LA "HOJA DE VERSIONES CAPTURADAS" (D3). SOLO LECTURA.
Testigo: HOJAVERSIONES.

QUE HACE (23.116-A a 23.120 y 23.123-B, 28 y 29-dic-2026)
    Toma el resultado de la busqueda (el JSON de motor/ediciones.py) y arma la
    hoja canonica: la tabla de meses por planillas guardadas, las capturas que
    nombra con sus dos pruebas, el registro de cada captura que cuenta, y el
    texto de plantilla. Es hermana de motor/hoja_primera.py y usa sus mismas
    piezas: numeros como texto exacto, forma canonica, sha256 aparte. Funcion
    pura de su entrada: no lee R2 ni escribe nada, salvo la hoja y su sha256.

    Los textos son los del papel "Textos de la hoja de versiones capturadas"
    (T1 a T17d), palabra por palabra. Aca no se redacta nada. En la hoja no
    aparece "edicion": se dice planilla, version, captura.

DOS FORMAS, UNA PLANTILLA (23.116-A)
    un_mes   se pidio un solo mes: una fila por planilla, con el valor y como
             queda comparado con el de la fila anterior (T10, T11 y las tres
             frases de la 23.9-A que ya escribe motor/hoja.py).
    tabla    varios meses: una fila por mes y una columna por planilla, con un
             asterisco en cada valor distinto del de la columna anterior (T7 a
             T9).

QUE DICE Y QUE NO
    · Muestra los valores completos y dice si son iguales o distintos. No
      resta ni calcula variaciones (23.117-A). El unico numero propio es desde
      que decimal difieren dos valores, en la forma de un mes (23.9-A).
    · Cuenta las capturas validas del tramo (T4) y lleva el registro de cada
      una: es lo que sostiene el "cada planilla que Guarismo guardo".
    · Si hay algo guardado que no se puede usar, lo nombra en su lugar, no
      compara la planilla que le sigue y dice que las versiones pueden no ser
      todas (T15 a T17d, 23.119-B).
    · Los dias sin ninguna captura se informan (T14).

CUANDO NO SALE NINGUNA HOJA (codigo 1)
    · La busqueda no dio una tabla (SIN_TRAMO o TRAMO_NO_SIRVE).
    · Tres casos que todavia NO TIENEN TEXTO APROBADO. No se inventa una
      frase: la hoja no sale y dice cual de los tres es.
        1. capturas que sirven pero no se cuentan, porque su planilla ya no
           era la ultima guardada (T16 diria "no muestra que traia", y de esas
           si lo muestra);
        2. una planilla que no se compara con la anterior sin que haya nada
           dibujado entre las dos (pudo guardarse una sin registro);
        3. la misma planilla guardada dos veces seguidas, sin que en el medio
           se haya guardado otra: una sin registro que cae en el medio, o una
           cuyo nombre lleva una hora posterior (contradice T3).
    · Algo de la entrada no cierra o trae una forma desconocida.

FALLA RUIDOSO
    Lo que se dice se vuelve a controlar con los datos de la entrada: cada
    captura con sus dos pruebas; que los valores de cada planilla cierren con
    hasta donde llegaba; cada IGUAL y cada DISTINTO, recalculados; que los
    registros esten en orden, uno por captura, y nombren la planilla de su
    columna; que la cuenta de capturas sea la de los registros; que los dias
    sin captura sean exactamente los que no tienen nada.

    LIMITES (lo que desde aca no se puede controlar):
    · Que los valores sean los de la planilla, y que cada registro diga lo que
      la hoja dice de el: lo comprueba la ventanilla con el paquete.
    · Que no haya otras capturas en el tramo que las que la entrada trae: lo
      dice la busqueda.
    · Dos capturas en el mismo minuto se escriben igual (la hoja da la hora
      sin segundos). La diaria sale una vez por dia.
    · Los textos dicen "mes": hoy todas las series son mensuales.
    · T13 ("en todas las capturas validas... la planilla era identica") sale
      solo si no hay nada que no se pueda usar: T12 tiene una variante para
      ese caso y T13 no.
    · El encabezado de algo que no se puede usar (T17c) va con mayuscula
      inicial, como en T17b (23.132, 31-dic-2026).
    · La tabla "Las capturas y sus sellos" lleva las capturas que la hoja
      nombra (la primera, la ultima y las que guardaron cada planilla). Las
      demas capturas validas van, una por una, en "registros".

ESTA HOJA NO SE ENTREGA A NADIE hasta que la ventanilla sepa comprobarla: el
    texto dice "Cualquiera puede comprobar esta hoja".

USO
    python motor/hoja_ediciones.py --entrada=ediciones.json --salida=hoja.json

CODIGOS DE SALIDA
    0  hoja armada
    1  la entrada no se pudo leer, no cierra, no dio tabla o cae en un caso
       sin texto aprobado, o la hoja no se pudo escribir: no sale ninguna hoja
    2  parametros invalidos
"""

import datetime
import hashlib
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hoja import (FUENTE_INDEC, ORIGENES, PLANILLA, SERIES_INDEC, TEXTO_COMPROBAR,  # noqa: E402
                  UNIDADES_INDEC, ErrorHoja, _con_coma, _decimal_desde, _dia, _dos_pruebas,
                  _fecha_larga, _hora, _hora_nombre, _pedir, _sha, _texto_resultado, _valor_texto, canonica,
                  leer_asof)
from hoja_primera import (ALCANCE, TXT_CAPTURA, TXT_COLUMNAS_SELLOS, TXT_PRESENTA,  # noqa: E402
                          _captura, _Capturas, _cubre, _mayuscula, _mes, _numero_mes,
                          _texto_captura, _texto_sellos, _utc)

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

ESQUEMA = "guarismo.hoja/2"
# Cambia con CADA cambio de texto, igual que en hoja.py.
# 29b (23.124-B): los registros de las capturas que cuentan ya no llevan el dia
# de su sello. La hoja no lo imprime y el paquete no trae ese sello: la
# ventanilla consulta los sellos de las capturas que la hoja nombra y el de
# cierre, y de los demas registros comprueba que estan en la cadena.
PLANTILLA = "plantilla-versiones-2026-12-31a"
TOPE = 36                           # meses por hoja (23.118-A)

T1 = "GUARISMO · Hoja de versiones capturadas"
T3 = ("En esta hoja, una versión de un mes es el valor que traía para ese mes una planilla "
      "guardada por Guarismo.",
      "La hoja muestra la planilla que traía la primera captura que nombra y cada planilla que "
      "Guarismo guardó después, hasta la última captura que nombra, incluida.",
      "Guarismo guarda una planilla cuando es distinta de la última guardada, aunque los valores "
      "de esta serie sean iguales.",
      "No es una afirmación sobre todo lo que publicó el INDEC: pudo haber otra versión entre "
      "dos capturas, o en otra publicación.")
T3C = ("La primera captura que nombra esta hoja es la primera captura válida de esta serie que "
       "tiene el archivo.")
T5 = ("Esta hoja no dice cuál fue la primera versión de un mes. El primer valor que muestra para "
      "un mes no es, por eso solo, su primera versión.")
T6 = ("Esta hoja compara los valores cifra por cifra y dice si son iguales o distintos. No resta "
      "un valor de otro ni calcula variaciones.")
T8 = "no figura"
T8_NOTA = "«no figura»: esa planilla no trae un valor para ese mes."
T9 = ("El asterisco marca un valor distinto del que trae, para ese mes, la planilla de la columna "
      "anterior. Sin asterisco, el valor es igual al de la columna anterior, o en la columna "
      "anterior el mes no figura. En la primera columna no hay asteriscos: no hay una planilla "
      "anterior en esta hoja.")
T10 = ["Planilla guardada en la captura del", "Valor", "Comparado con el valor de la fila anterior"]
T11_PRIMERA = "No hay en esta hoja una planilla anterior."
T11_ANTERIOR = "En la planilla anterior el mes no figura."
T11_ESTA = "El mes no figura en esta planilla."
T15 = ("La hoja muestra la planilla que traía la primera captura que nombra y cada planilla que "
       "Guarismo guardó después, hasta la última captura que nombra, incluida, si se puede usar. "
       "Pueden no ser todas las versiones: ver la nota «Algo guardado que no se puede usar».")
T16_TITULO = "Algo guardado que no se puede usar"
T17 = "No se compara: entre esta planilla y la anterior hay algo guardado que no se puede usar."
T17C_CELDA = "no se puede usar"
T17C_SIGUE = " (no se compara con la anterior)"
T17D = ("Tampoco hay asteriscos en la columna que sigue a algo que no se puede usar: esos valores "
        "no se comparan.")

SIN_TEXTO = "todavia no hay texto aprobado para este caso"
FORMAS = ("CAPTURA", "CAPTURAS", "PLANILLA_ILEGIBLE", "SIN_REGISTRO")
POR = ("NO_SIRVE", "PLANILLA_QUE_NO_SE_USA", "NO_ES_LA_ULTIMA_GUARDADA")
COMPARADO = ("IGUAL", "DISTINTO", "ANTERIOR_NO_FIGURA", "NO_FIGURA")
NO_SE_COMPARA = ("PRIMERA_COLUMNA", "SIGUE_A_ALGO_QUE_NO_SE_PUEDE_USAR",
                 "PUDO_GUARDARSE_UNA_SIN_REGISTRO")


# ---------------------------------------------------------------------------
# Castellano
# ---------------------------------------------------------------------------

def _cuando(dia, hora):
    """El {dia y hora} de los textos."""
    return f"{_fecha_larga(dia)} a las {hora}"


def _de_captura(c):
    return _cuando(c["fecha"], c["hora_arg"])


def _periodo_pedido(periodos):
    """T2: "junio de 2026" o "abril de 2026 a octubre de 2026"."""
    return _mes(periodos[0]) if len(periodos) == 1 else f"{_mes(periodos[0])} a {_mes(periodos[-1])}"


def _dias_texto(dias):
    """T14: "{dia}" o "del {dia} al {dia}", con la fecha completa, unidos con "; "."""
    tramos, d = [], [_dia(x) for x in dias]
    for x in d:
        if tramos and x - tramos[-1][1] == datetime.timedelta(days=1):
            tramos[-1][1] = x
        else:
            tramos.append([x, x])
    return "; ".join(_fecha_larga(a.isoformat()) if a == b
                     else f"del {_fecha_larga(a.isoformat())} al {_fecha_larga(b.isoformat())}"
                     for a, b in tramos)


def _cual(x):
    """Una de las cuatro formas cerradas de T16."""
    if x["forma"] == "SIN_REGISTRO":
        return ("una planilla sin registro de la descarga; su nombre lleva la fecha "
                f"{_cuando(*x['desde'])}")
    if x["forma"] == "PLANILLA_ILEGIBLE":
        return (f"la planilla guardada en la captura del {_cuando(*x['desde'])}, que no se puede "
                "leer para esta serie")
    if x["forma"] == "CAPTURA":
        return f"la captura del {_cuando(*x['desde'])}"
    return (f"las {x['capturas']} capturas hechas desde el {_cuando(*x['desde'])} hasta el "
            f"{_cuando(*x['hasta'])}")


# ---------------------------------------------------------------------------
# La entrada, controlada
# ---------------------------------------------------------------------------

def _logico(v, que):
    if not isinstance(v, bool):
        raise ErrorHoja(f"{que} no es si o no: {v!r:.40}")
    return v


def _lista(v, que):
    if not isinstance(v, list):
        raise ErrorHoja(f"{que} no es una lista")
    return v


def _periodos(r):
    periodos = _lista(_pedir(r, "periodos", "la entrada"), "periodos")
    if not 1 <= len(periodos) <= TOPE:
        raise ErrorHoja(f"la hoja lleva de 1 a {TOPE} meses y la entrada trae {len(periodos)}")
    for p in periodos:
        _mes(p)                     # tiene que ser el comienzo de un mes
    numeros = [_numero_mes(p) for p in periodos]
    if numeros != list(range(numeros[0], numeros[0] + len(numeros))):
        raise ErrorHoja("los meses no son seguidos o no estan en orden")
    return periodos


def _valores(x, periodos, rotulo):
    """{periodo: texto exacto o None} de una planilla."""
    v = _pedir(x, "valores", rotulo)
    if not isinstance(v, dict) or sorted(v) != periodos:
        raise ErrorHoja(f"{rotulo}: los valores no son los de los meses pedidos")
    return {p: None if v[p] is None else _valor_texto(v[p]) for p in periodos}


def _comparar(valor, anterior, se_compara):
    """El mismo codigo que motor/ediciones.py, recalculado con Decimal."""
    if not se_compara:
        return None
    if valor is None:
        return "NO_FIGURA"
    if anterior is None:
        return "ANTERIOR_NO_FIGURA"
    return "IGUAL" if Decimal(valor) == Decimal(anterior) else "DISTINTO"


def _mala(x, rotulo, primera, ultima):
    """Algo que no se puede usar: su forma, de cuando a cuando, y sus capturas."""
    forma = _pedir(x, "forma", rotulo)
    if forma not in FORMAS:
        raise ErrorHoja(f"{rotulo}: forma desconocida {forma!r:.40}")
    caps = _lista(_pedir(x, "capturas", rotulo), f"{rotulo}: capturas")
    if forma == "SIN_REGISTRO":
        if caps:
            raise ErrorHoja(f"{rotulo}: una planilla sin registro no tiene capturas")
        objeto = _pedir(x, "objeto", rotulo)
        if not isinstance(objeto, str) or not objeto.startswith("boveda/indec/"):
            raise ErrorHoja(f"{rotulo}: objeto desconocido")
        donde = _pedir(x, "donde", rotulo)
        if donde not in ("medio", "dudoso"):
            raise ErrorHoja(f"{rotulo}: no se sabe donde cae")
        utc = _pedir(x, "nombre_utc", rotulo)
        dia, hora = _hora(_pedir(x, "nombre_arg", rotulo), utc)
        if _utc(utc, rotulo) > ultima:
            raise ErrorHoja(f"{rotulo}: es posterior a la ultima captura")
        return {"forma": forma, "desde": [dia, hora], "hasta": [dia, hora], "capturas": 0,
                "objeto": objeto, "utc": utc, "dias": [dia], "registros": [], "donde": donde}
    if not caps or (forma == "CAPTURA" and len(caps) != 1) or (forma == "CAPTURAS" and len(caps) < 2):
        raise ErrorHoja(f"{rotulo}: la forma no cierra con la cantidad de capturas")
    horas, dias, registros = [], [], []
    for c in caps:
        utc, por = _pedir(c, "capturado_utc", rotulo), _pedir(c, "por", rotulo)
        dia, hora = _hora(_pedir(c, "capturado_arg", rotulo), utc)
        if por not in POR:
            raise ErrorHoja(f"{rotulo}: motivo desconocido {por!r:.40}")
        if por == "NO_ES_LA_ULTIMA_GUARDADA":
            raise ErrorHoja(f"{SIN_TEXTO}: desde el {_cuando(dia, hora)} hay capturas que sirven "
                            "pero no se cuentan, porque su planilla ya no era la ultima guardada")
        if not primera < _utc(utc, rotulo) < ultima:
            raise ErrorHoja(f"{rotulo}: una captura cae fuera del tramo")
        horas.append((_utc(utc, rotulo), dia, hora))
        dias.append(dia)
        man, sha = _pedir(c, "manifiesto", rotulo), _pedir(c, "sha256_manifiesto", rotulo)
        registros.append({"capturado_utc": utc, "registro": man,
                          "sha256_registro": None if sha is None else _sha(sha, rotulo)})
    if horas != sorted(horas) or len({h[0] for h in horas}) != len(horas):
        raise ErrorHoja(f"{rotulo}: las capturas no estan en orden")
    objeto = _pedir(x, "objeto", rotulo)
    if objeto is not None and not isinstance(objeto, str):
        raise ErrorHoja(f"{rotulo}: objeto desconocido")
    if objeto is not None and any(_pedir(c, "objeto", rotulo) != objeto for c in caps):
        raise ErrorHoja(f"{rotulo}: el objeto no es el de sus capturas")
    return {"forma": forma, "desde": list(horas[0][1:]), "hasta": list(horas[-1][1:]),
            "capturas": len(caps), "objeto": objeto, "utc": caps[0]["capturado_utc"],
            "dias": dias, "registros": registros}


def _posterior(mala, anterior, rotulo):
    """Lo que no se puede usar trae una planilla que se guardo despues de la
    de la columna anterior: una sin registro que cae en el medio, o una cuyo
    nombre lleva una hora posterior a la del nombre de esa planilla. Una sin
    registro "dudosa" (su nombre es anterior) no alcanza: ante la duda, no."""
    if mala["forma"] == "SIN_REGISTRO" and mala["donde"] == "medio":
        return True
    suya, de_antes = (PLANILLA.match(o or "") for o in (mala["objeto"], anterior["objeto"]))
    return bool(suya and de_antes) and \
        _hora_nombre(suya.group(1), rotulo) > _hora_nombre(de_antes.group(1), rotulo)


def _registro(o, rotulo):
    """Una captura que cuenta: su registro y la planilla que nombra, controlados."""
    dia, hora = _hora(_pedir(o, "capturado_arg", rotulo), _pedir(o, "capturado_utc", rotulo))
    if _pedir(o, "clase", rotulo) != "A" or not str(_pedir(o, "objeto", rotulo)).startswith(
            "boveda/indec/"):
        raise ErrorHoja(f"{rotulo}: no es una captura directa de la planilla del INDEC")
    dos = _dos_pruebas(o, rotulo)
    if _logico(_pedir(o, "guardo", rotulo), f"{rotulo}: guardo") \
            != dos["planilla"]["guardada_en_esta_captura"]:
        raise ErrorHoja(f"{rotulo}: no cierra si guardo su planilla")
    return {"fecha": dia, "capturado_utc": o["capturado_utc"], "objeto": o["objeto"],
            "sha256_objeto": _sha(_pedir(o, "sha256_objeto", rotulo), rotulo),
            "huella_serie": _sha(_pedir(o, "sha256_puntos", rotulo), rotulo),
            "guardo": o["guardo"], "registro": dos["registro"]["objeto"],
            "sha256_registro": dos["registro"]["sha256_objeto"],
            "anclaje_registro": dos["registro"]["anclaje"],
            "sello_registro": dos["registro"]["dia_de_sello"]}


def _coherentes(capturas, inicio, fin):
    """Lo que tiene que cerrar entre las capturas que la hoja nombra (lo mismo
    que controla hoja_primera._cruces): una planilla dice lo mismo en todas las
    capturas que la nombran, y la guardo una sola."""
    por_objeto, por_sha, por_sello, guardaron = {}, {}, {}, set()
    for c in capturas:
        contenido = (c["sha256_objeto"], c["huella_serie"], c["puntos_serie"],
                     c["serie_desde"], c["serie_hasta"])
        suya = (contenido, {k: v for k, v in c["planilla"].items()
                            if k != "guardada_en_esta_captura"})
        if por_objeto.setdefault(c["objeto"], suya) != suya \
                or por_sha.setdefault(c["sha256_objeto"], contenido) != contenido:
            raise ErrorHoja("una misma planilla con datos distintos en dos capturas")
        if c["planilla"]["guardada_en_esta_captura"]:
            if c["objeto"] in guardaron:
                raise ErrorHoja("dos capturas dicen haber guardado la misma planilla")
            guardaron.add(c["objeto"])
        if c["puntos_serie"] != _numero_mes(c["serie_hasta"]) - _numero_mes(c["serie_desde"]) + 1:
            raise ErrorHoja("la cantidad de meses de una planilla no cierra")
        if c["dia_de_sello"] and por_sello.setdefault(c["dia_de_sello"], c["sellado_utc"]) \
                != c["sellado_utc"]:
            raise ErrorHoja("un mismo sello con dos horas distintas")
        if not inicio <= c["fecha"] <= fin:
            raise ErrorHoja("una captura cae fuera del archivo")


# ---------------------------------------------------------------------------
# La hoja
# ---------------------------------------------------------------------------

def armar_hoja(r):
    """Del resultado de motor/ediciones.py a la hoja canonica (dict)."""
    serie = _pedir(r, "serie", "la entrada")
    if serie not in SERIES_INDEC:
        raise ErrorHoja(f"esta hoja es solo para las series del Excel del INDEC, no {serie!r:.40}")
    resultado = _pedir(r, "resultado", "la entrada")
    if resultado != "TABLA":
        raise ErrorHoja(f"la busqueda no dio una tabla ({resultado!r:.40}"
                        + (f": {r['motivo']}" if isinstance(r.get("motivo"), str) else "") + ")")
    periodos = _periodos(r)
    pedido, archivo = _pedir(r, "pedido", "la entrada"), _pedir(r, "archivo", "la entrada")
    fecha, fecha2 = _pedir(pedido, "fecha", "pedido"), _pedir(pedido, "fecha2", "pedido")
    inicio = _pedir(archivo, "primera_captura", "archivo")
    if not _dia(inicio) <= _dia(fecha) < _dia(fecha2) <= _dia(_pedir(archivo, "ultima_captura",
                                                                    "archivo")):
        raise ErrorHoja("los dos dias del tramo no cierran con el archivo")

    # Las capturas que la hoja nombra
    juntas = _Capturas(serie)
    k_primera = juntas.sumar(_pedir(r, "primera", "la entrada"), "la primera captura")
    k_ultima = juntas.sumar(_pedir(r, "ultima", "la entrada"), "la ultima captura")
    h_primera, h_ultima = (_utc(k[0], "tramo") for k in (k_primera, k_ultima))
    if not h_primera < h_ultima or juntas.todas[k_primera]["fecha"] != fecha \
            or juntas.todas[k_ultima]["fecha"] != fecha2:
        raise ErrorHoja("la primera y la ultima captura no son las de los dias pedidos")

    # Las columnas, en el orden de la entrada
    items = _lista(_pedir(r, "columnas", "la entrada"), "columnas")
    # otra_en_el_medio: desde la ultima columna, lo que no se puede usar trae
    # una planilla guardada despues (la ultima guardada ya no es la de esa columna)
    columnas, anterior, previo, vistas, otra_en_el_medio = [], None, None, {}, False
    for i, x in enumerate(items):
        rotulo, tipo = f"columna {i + 1}", _pedir(x, "tipo", f"columna {i + 1}")
        if tipo == "NO_SE_PUEDE_USAR":
            if anterior is None:
                raise ErrorHoja("la primera columna no es la de la primera captura")
            columnas.append({"tipo": "no_se_puede_usar", **_mala(x, rotulo, h_primera, h_ultima)})
            previo = "mala"
            otra_en_el_medio = otra_en_el_medio or _posterior(columnas[-1], anterior, rotulo)
            continue
        if tipo != "PLANILLA":
            raise ErrorHoja(f"{rotulo}: tipo desconocido {tipo!r:.40}")
        k = juntas.sumar(_pedir(x, "captura", rotulo), rotulo)
        c = juntas.todas[k]
        en_esta = _logico(_pedir(x, "guardada_en_esta_captura", rotulo), rotulo)
        if en_esta != c["planilla"]["guardada_en_esta_captura"]:
            raise ErrorHoja(f"{rotulo}: no cierra si la planilla se guardo en esa captura")
        kg = k
        if not en_esta:
            if anterior is not None:
                raise ErrorHoja(f"{rotulo}: solo la primera columna puede venir de antes")
            kg = juntas.sumar(_pedir(x, "guardada_por", rotulo), f"{rotulo}, quien la guardo")
            g = juntas.todas[kg]
            if not g["planilla"]["guardada_en_esta_captura"] or g["objeto"] != c["objeto"] \
                    or not _utc(g["capturado_utc"], rotulo) < _utc(c["capturado_utc"], rotulo):
                raise ErrorHoja(f"{rotulo}: quien guardo la planilla no cierra")
        elif "guardada_por" in x:
            raise ErrorHoja(f"{rotulo}: sobra quien la guardo")
        if c["objeto"] in vistas:
            raise ErrorHoja(f"{rotulo}: la misma planilla en dos columnas")
        if _logico(_pedir(x, "mismo_contenido_que_la_anterior", rotulo), rotulo) != (
                anterior is not None and anterior["sha256"] == c["sha256_objeto"]):
            raise ErrorHoja(f"{rotulo}: no cierra si es el mismo contenido que la anterior")
        if x["mismo_contenido_que_la_anterior"] and not otra_en_el_medio:
            raise ErrorHoja(f"{SIN_TEXTO}: la planilla guardada el {_de_captura(c)} tiene el "
                            "mismo contenido que la anterior (se guardo dos veces)")
        vistas[c["objeto"]] = c["sha256_objeto"]
        valores = _valores(x, periodos, rotulo)
        for p, v in valores.items():
            if (v is not None) != _cubre(c, p):
                raise ErrorHoja(f"{rotulo}: {p} no cierra con hasta donde llegaba la planilla")
        por = _pedir(x, "no_se_compara_por", rotulo)
        # Si sigue a otra planilla, o se compara o pudo guardarse una sin
        # registro entre las dos (eso lo sabe la busqueda; aca no sale hoja)
        esperado = "PRIMERA_COLUMNA" if anterior is None else \
            "SIGUE_A_ALGO_QUE_NO_SE_PUEDE_USAR" if previo == "mala" else \
            "PUDO_GUARDARSE_UNA_SIN_REGISTRO" if por == "PUDO_GUARDARSE_UNA_SIN_REGISTRO" else None
        if por != esperado or por not in NO_SE_COMPARA + (None,) \
                or _logico(_pedir(x, "se_compara", rotulo), rotulo) != (por is None):
            raise ErrorHoja(f"{rotulo}: no cierra por que se compara o no")
        if por == "PUDO_GUARDARSE_UNA_SIN_REGISTRO":
            raise ErrorHoja(f"{SIN_TEXTO}: la planilla guardada el {_de_captura(c)} no se compara "
                            "con la anterior y entre las dos no hay nada dibujado (pudo guardarse "
                            "una planilla sin registro)")
        comparado = {p: _comparar(v, anterior["valores"][p] if anterior else None, por is None)
                     for p, v in valores.items()}
        if _pedir(x, "comparado", rotulo) != comparado:
            raise ErrorHoja(f"{rotulo}: la comparacion con la planilla anterior no cierra")
        n = _pedir(x, "capturas_validas", rotulo)
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ErrorHoja(f"{rotulo}: cantidad de capturas desconocida")
        col = {"tipo": "planilla", "captura": k, "guardada_por": kg, "capturas_validas": n,
               "se_compara": por is None, "valores": valores, "comparado": comparado,
               "sha256": c["sha256_objeto"], "objeto": c["objeto"]}
        if len(periodos) == 1:
            p = periodos[0]
            col["decimal_desde"] = _decimal_desde(valores[p], anterior["valores"][p]) \
                if comparado[p] == "DISTINTO" else None
        columnas.append(col)
        anterior, previo, otra_en_el_medio = col, "planilla", False
    planillas = [c for c in columnas if c["tipo"] == "planilla"]
    malas = [c for c in columnas if c["tipo"] != "planilla"]
    if not planillas or columnas[0]["tipo"] != "planilla" or planillas[0]["captura"] != k_primera:
        raise ErrorHoja("la primera columna no es la de la primera captura")
    if _pedir(r, "planillas", "la entrada") != len(planillas) \
            or _logico(_pedir(r, "completa", "la entrada"), "completa") != (not malas):
        raise ErrorHoja("la cantidad de planillas o 'completa' no cierra con las columnas")
    # El orden: cada cosa en su lugar. Una planilla sin registro dudosa lleva
    # una hora anterior a la primera captura, pero va despues de la primera columna.
    horas = [max(_utc(juntas.todas[c["captura"]]["capturado_utc"] if c["tipo"] == "planilla"
                      else c["utc"], "orden"), h_primera) for c in columnas]
    if horas != sorted(horas):
        raise ErrorHoja("las columnas no estan en orden")
    primera_del_archivo = _logico(_pedir(r, "primera_del_archivo", "la entrada"), "primera")
    if primera_del_archivo and (planillas[0]["guardada_por"] != k_primera or fecha != inicio):
        raise ErrorHoja("la primera captura del archivo tiene que haber guardado su planilla")

    # Los registros: una captura por renglon, en orden, cada una en su columna
    registros = [_registro(o, f"registro {i + 1}") for i, o in
                 enumerate(_lista(_pedir(r, "registros", "la entrada"), "registros"))]
    n = _pedir(r, "capturas_validas", "la entrada")
    if isinstance(n, bool) or n != len(registros) or n < 2 \
            or n != sum(c["capturas_validas"] for c in planillas):
        raise ErrorHoja("la cantidad de capturas validas no es la de los registros")
    tiempos = [_utc(x["capturado_utc"], "registros") for x in registros]
    if any(a >= b for a, b in zip(tiempos, tiempos[1:])) \
            or len({x["registro"] for x in registros}) != n:
        raise ErrorHoja("los registros no estan en orden o se repiten")
    if registros[0]["capturado_utc"] != k_primera[0] or registros[-1]["capturado_utc"] != k_ultima[0]:
        raise ErrorHoja("los registros no empiezan en la primera captura o no terminan en la ultima")
    # Cada registro nombra la planilla de la columna abierta. El que abre una
    # columna es la captura de esa columna, y salvo el primero, guardo su
    # planilla; los demas no guardaron. Ninguna columna se saltea ni se repite.
    lugares = [j for j, c in enumerate(columnas) if c["tipo"] == "planilla"]
    nombradas = {c["capturado_utc"]: c for c in juntas.todas.values()}
    cuenta, abierta = {}, -1        # abierta: posicion en `lugares`
    for i, x in enumerate(registros):
        # Una captura que la hoja nombra dice lo mismo en su registro
        c = nombradas.get(x["capturado_utc"])
        if c is not None and (x["objeto"], x["sha256_objeto"], x["huella_serie"], x["registro"],
                              x["sha256_registro"], x["anclaje_registro"], x["sello_registro"],
                              x["guardo"]) != (
                c["objeto"], c["sha256_objeto"], c["huella_serie"], c["registro"]["objeto"],
                c["registro"]["sha256_objeto"], c["registro"]["anclaje"],
                c["registro"]["dia_de_sello"], c["planilla"]["guardada_en_esta_captura"]):
            raise ErrorHoja(f"registro {i + 1}: no dice lo mismo que la captura que la hoja nombra")
        abre = i == 0 or x["guardo"]
        if abre:
            abierta += 1
        if abierta >= len(lugares):
            raise ErrorHoja(f"registro {i + 1}: guardo una planilla que no es columna")
        j = lugares[abierta]
        c = columnas[j]
        if x["objeto"] != c["objeto"] or x["sha256_objeto"] != c["sha256"] \
                or x["huella_serie"] != juntas.todas[c["captura"]]["huella_serie"]:
            raise ErrorHoja(f"registro {i + 1}: no nombra la planilla de la columna abierta")
        if abre and (x["capturado_utc"], x["registro"]) != c["captura"]:
            raise ErrorHoja(f"registro {i + 1}: abre una columna y no es la captura de esa columna")
        cuenta[j] = cuenta.get(j, 0) + 1
        x["columna"] = j
    if any(cuenta.get(j) != columnas[j]["capturas_validas"] for j in lugares):
        raise ErrorHoja("las capturas de cada columna no son las de los registros")
    # Lo que no se puede usar no cuenta: ninguna de sus capturas esta en los registros
    de_registros = {x["capturado_utc"] for x in registros}
    if any(g["capturado_utc"] in de_registros for m in malas for g in m["registros"]):
        raise ErrorHoja("una captura que no se puede usar figura entre las que cuentan")

    # Los dias sin captura: exactamente los del medio que no tienen nada
    dias = _lista(_pedir(r, "dias_sin_captura", "la entrada"), "dias sin captura")
    con = {x["fecha"] for x in registros} | {d for m in malas for d in m["dias"]}
    d, sin = _dia(fecha) + datetime.timedelta(days=1), []
    while d < _dia(fecha2):
        if d.isoformat() not in con:
            sin.append(d.isoformat())
        d += datetime.timedelta(days=1)
    if dias != sin:
        raise ErrorHoja("los dias sin captura no cierran con los registros")
    fallidas = _lista(_pedir(r, "descargas_fallidas", "la entrada"), "descargas fallidas")
    for e in fallidas:
        t = _utc(_pedir(e, "capturado_utc", "descarga fallida"), "descarga fallida")
        if _pedir(e, "estado", "descarga fallida") != "HUECO" or not h_primera < t < h_ultima \
                or e["capturado_utc"] in de_registros:
            raise ErrorHoja("una descarga fallida no cierra")
    if _pedir(r, "intentos_del_tramo", "la entrada") != n + len(fallidas) + sum(
            m["capturas"] for m in malas):
        raise ErrorHoja("la cuenta de registros del tramo no cierra")

    capturas, lugar = juntas.en_orden()
    _coherentes(capturas, inicio, archivo["ultima_captura"])
    en_el_tramo = {x["capturado_utc"] for x in registros}
    if any(c["capturado_utc"] not in en_el_tramo and i != lugar[planillas[0]["guardada_por"]]
           for i, c in enumerate(capturas)):
        raise ErrorHoja("la hoja nombra una captura que no esta entre sus registros")
    for c in planillas:
        c["captura"], c["guardada_por"] = lugar[c["captura"]], lugar[c["guardada_por"]]
        del c["sha256"], c["objeto"]
    for m in malas:
        del m["utc"], m["dias"]
        m.pop("donde", None)
    if lugar[k_primera] != (1 if planillas[0]["guardada_por"] != planillas[0]["captura"] else 0) \
            or lugar[k_ultima] != len(capturas) - 1:
        raise ErrorHoja("hay capturas de la hoja fuera del tramo")
    tramo = {"primera": lugar[k_primera], "ultima": lugar[k_ultima], "capturas_validas": n,
             "primera_del_archivo": primera_del_archivo, "completa": not malas,
             "dias_sin_captura": dias, "descargas_fallidas": len(fallidas)}
    forma = "un_mes" if len(periodos) == 1 else "tabla"
    return {"esquema": ESQUEMA, "plantilla": PLANTILLA, "tipo": "versiones_capturadas",
            "registro": None, "forma": forma,
            "pedido": {"serie": serie, "periodos": periodos, "fecha": fecha, "fecha2": fecha2},
            "capturas": capturas, "tramo": tramo, "columnas": columnas,
            "registros": [{k: x[k] for k in ("capturado_utc", "registro", "sha256_registro",
                                              "anclaje_registro", "columna", "guardo")}
                          for x in registros],
            "texto": _texto(serie, periodos, forma, capturas, tramo, columnas)}


def _guardada(c, capturas):
    return _de_captura(capturas[c["guardada_por"]])


def _texto(serie, periodos, forma, capturas, tramo, columnas):
    planillas = [c for c in columnas if c["tipo"] == "planilla"]
    malas = [c for c in columnas if c["tipo"] != "planilla"]
    primera, ultima = capturas[tramo["primera"]], capturas[tramo["ultima"]]
    definicion = [" ".join((T3[0], T15 if malas else T3[1], T3[2], T3[3])), TXT_CAPTURA]
    if planillas[0]["guardada_por"] != planillas[0]["captura"]:
        definicion.append("La planilla de la primera captura es la que Guarismo había guardado "
                          f"el {_guardada(planillas[0], capturas)}.")
    elif tramo["primera_del_archivo"]:
        definicion.append(T3C)

    if forma == "un_mes":
        p, filas, previo = periodos[0], [], None
        for c in columnas:
            if c["tipo"] != "planilla":
                filas.append({"planilla": None, "valor": None,
                              "comparado": f"{_mayuscula(_cual(c))}: no se puede usar. No se compara."})
                previo = "mala"
                continue
            v, cmp_ = c["valores"][p], c["comparado"][p]
            if v is None:
                dicho = T11_ESTA
            elif previo is None:
                dicho = T11_PRIMERA
            elif previo == "mala":
                dicho = T17
            elif cmp_ == "ANTERIOR_NO_FIGURA":
                dicho = T11_ANTERIOR
            elif cmp_ in ("IGUAL", "DISTINTO"):
                dicho = _texto_resultado({"veredicto": cmp_, "decimal_desde": c["decimal_desde"]})
            else:
                raise ErrorHoja("una fila sin frase para su comparacion")
            filas.append({"planilla": _guardada(c, capturas),
                          "valor": T8 if v is None else _con_coma(v), "comparado": dicho})
            previo = "planilla"
        encabezados, notas_tabla = T10, []
    else:
        encabezados, previo = ["Mes"], None
        for c in columnas:
            if c["tipo"] != "planilla":
                encabezados.append(_mayuscula(_cual(c)))        # 23.132: como en T17b
            else:
                encabezados.append(f"Planilla guardada el {_guardada(c, capturas)}"
                                   + (T17C_SIGUE if previo == "mala" else ""))
            previo = "mala" if c["tipo"] != "planilla" else "planilla"
        filas = [{"mes": _mes(p),
                  "celdas": [T17C_CELDA if c["tipo"] != "planilla" else
                             T8 if c["valores"][p] is None else
                             _con_coma(c["valores"][p]) + ("*" if c["comparado"][p] == "DISTINTO" else "")
                             for c in columnas]} for p in periodos]
        notas_tabla = [T9 + (" " + T17D if malas else "")]
        if any(c["valores"][p] is None for c in planillas for p in periodos):
            notas_tabla.append(T8_NOTA)
    for p in periodos:
        if all(c["valores"][p] is None for c in planillas):
            notas_tabla.append(f"{_mayuscula(_mes(p))} no figura en ninguna de las planillas "
                               + ("que esta hoja pudo usar." if malas else "de esta hoja."))
    if len(planillas) == 1 and not malas:
        notas_tabla.append("En todas las capturas válidas de esta hoja la planilla era idéntica a "
                           f"la guardada el {_guardada(planillas[0], capturas)}.")

    con_valor = [c for c in planillas if any(v is not None for v in c["valores"].values())]
    cuantos = sum(v is not None for c in planillas for v in c["valores"].values())
    if cuantos == 1:
        decimales = ("El valor es el número completo que guarda la celda de la planilla. "
                     "Al abrirla en Excel, puede verse con menos decimales.")
    elif cuantos:
        decimales = ("Los valores son los números completos que guardan las celdas de "
                     + ("las planillas. Al abrirlas" if len(con_valor) > 1 else "la planilla. Al abrirla")
                     + " en Excel, pueden verse con menos decimales.")
    else:
        decimales = None
    notas = [f"Las horas son de Argentina (UTC−3). La unidad es {UNIDADES_INDEC}.", T5, T6, decimales]
    if tramo["dias_sin_captura"]:
        notas.append("Entre la primera y la última captura que nombra esta hoja hay días de los "
                     "que el archivo no tiene ninguna captura de esta serie: "
                     f"{_dias_texto(tramo['dias_sin_captura'])}.")
    origen = ORIGENES["boveda/indec/"]
    return {
        "titulo": T1,
        "numero": "Sin número de registro",
        "presentacion": TXT_PRESENTA,
        "pregunta": [f"Versiones capturadas por Guarismo de la serie «{SERIES_INDEC[serie][0]}», "
                     f"para {_periodo_pedido(periodos)}.",
                     f"Desde la captura del {_de_captura(primera)} hasta la del "
                     f"{_de_captura(ultima)}, las dos incluidas."],
        "definicion": definicion,
        "sostiene": ("Desde la primera hasta la última captura que nombra, las dos incluidas, "
                     f"Guarismo hizo {tramo['capturas_validas']} capturas válidas de esta serie. "
                     "En las que no guardaron planilla, Guarismo comprobó que la planilla era "
                     "idéntica a la última guardada hasta ese momento; consta en el registro de "
                     "cada descarga."),
        "columnas": encabezados,
        "filas": filas,
        "notas_tabla": notas_tabla,
        "no_se_puede_usar": None if not malas else {
            "titulo": T16_TITULO,
            "texto": ("Entre la primera y la última captura que nombra esta hoja hay algo guardado "
                      f"que no se puede usar: {'; '.join(_cual(m) for m in malas)}. Esta hoja no "
                      "muestra qué traía; pudo traer otra versión. Por eso no afirma que las "
                      "versiones que muestra sean todas las que Guarismo capturó entre esas dos "
                      "capturas. Por ese motivo, la ventanilla de Guarismo dice de esta hoja "
                      "«Comprobada en parte».")},
        "notas": [x for x in notas if x],
        "origen": [f"Fuente: {FUENTE_INDEC}.",
                   f"Capturada de: {origen['capturada_de']}, {origen['sitio']} ({origen['bucket']}).",
                   (f"Guarismo tomó estos datos directamente del {origen['corto']}, en la fecha y "
                    "hora de cada captura.")],
        "sellos": _texto_sellos(capturas),
        "columnas_sellos": TXT_COLUMNAS_SELLOS,
        "capturas": [_texto_captura(c, capturas) for c in capturas],
        "comprobar": TEXTO_COMPROBAR,
        "alcance": ALCANCE,
    }


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def _imprimir(h):
    t = h["texto"]
    print(f"   {t['titulo']} · {t['numero']}")
    for x in t["pregunta"] + t["definicion"] + [t["sostiene"]]:
        print(f"   {x}")
    print("\n   " + " | ".join(t["columnas"]))
    for f in t["filas"]:
        if h["forma"] == "un_mes":
            print("   " + (f["comparado"] if f["planilla"] is None
                           else f"{f['planilla']} | {f['valor']} | {f['comparado']}"))
        else:
            print(f"   {f['mes']} | " + " | ".join(f["celdas"]))
    print()
    if t["no_se_puede_usar"]:
        print(f"   [{t['no_se_puede_usar']['titulo']}] {t['no_se_puede_usar']['texto']}")
    for x in t["notas_tabla"] + t["notas"]:
        print(f"   ({x})")
    for c in t["capturas"]:
        print(f"   ▸ {c['captura']} · planilla {c['planilla']} · sellos: {c['sello_planilla']} / "
              f"{c['sello_registro']}")
    print(f"   registros de las capturas que cuentan: {len(h['registros'])}")


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la hoja de versiones capturadas · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--entrada", "--salida") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    if not args.get("entrada") or not args.get("salida"):
        print("✗ parametros: --entrada=ediciones.json --salida=hoja.json")
        return 2
    try:
        with open(args["entrada"], encoding="utf-8") as f:
            hoja = armar_hoja(leer_asof(f.read()))
        datos = canonica(hoja)
    except (OSError, ValueError, ErrorHoja, KeyError, TypeError, AttributeError, IndexError,
            ArithmeticError) as e:
        print(f"✗ no sale ninguna hoja: {type(e).__name__}: {e}")
        return 1
    sha, salida = hashlib.sha256(datos).hexdigest(), args["salida"]
    try:
        with open(salida, "wb") as f:
            f.write(datos)
        with open(salida + ".sha256", "w", encoding="utf-8") as f:
            f.write(f"{sha}  {os.path.basename(salida)}\n")
    except OSError as e:
        for resto in (salida, salida + ".sha256"):     # nunca una hoja sin su sha256
            try:
                os.remove(resto)
            except OSError:
                pass
        print(f"✗ no se pudo escribir la hoja: {type(e).__name__}")
        return 1
    _imprimir(hoja)
    print(f"\n   esquema {hoja['esquema']} · {hoja['plantilla']} · {len(datos)} bytes")
    print(f"   sha256 de la hoja: {sha}")
    print(f"   hoja en {salida} · sha256 en {salida}.sha256")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
