#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/eje.py — LA REGLA FIJA DEL EJE de los graficos de lineas (23.81-A y
23.84-C, 23-dic-2026). No lee ni escribe nada: recibe numeros y devuelve un eje.

POR QUE
    En una linea el eje puede no empezar en cero, y donde se corta cambia lo
    que el grafico parece decir. Por eso nadie lo elige: sale siempre de esta
    regla, igual para todos los informes. Los mismos valores dan el mismo eje.

LA REGLA
    1. Entran TODOS los valores que se dibujan, de todas las planillas del
       informe. Si algo se mueve, el eje no.
    2. De 6 a 10 lineas de grilla, en pasos de 1, 2 o 5 (por una potencia de 10).
    3. Si hay corte, entre el arranque del eje y el dato mas bajo queda libre un
       cuarto del alto o mas. Del otro lado, siempre un vigesimo o mas.
    4. PISO: el alto del eje es de 10% del valor mas grande (sin contar el
       signo) o mas. Asi, un movimiento de 1% nunca ocupa mas de un decimo.
    5. Si con eso el eje llega a cero, arranca en cero y no hay corte.
    De los ejes que cumplen va el de menor alto; si empatan, el de menos lineas;
    y arranca lo mas arriba que la regla 3 permite.

    Las reglas 2 y 3 se apoyan en la guia de la oficina de estadistica britanica
    (ONS, "Axes and gridlines"): de 6 a 10 lineas en pantalla de escritorio,
    pasos redondos y un aire de alrededor de un cuarto a un tercio. Son de
    Guarismo: los pasos 1-2-5, medir el aire hasta el dato mas bajo y sin tope,
    el vigesimo del otro lado, el piso y el desempate.

    Con valores negativos: si hay de los dos signos, el cero queda adentro, con
    una linea de cada lado por lo menos, y no hay corte. Si son todos negativos
    o cero, es la misma regla espejada: si hay corte, queda arriba.

    Cuando "cortado" es True, el grafico lleva SIEMPRE la marca de corte y la
    "frase". Las columnas no usan esta regla: van desde cero.

QUIEN DIBUJA NO RECALCULA
    El eje viaja con el informe, tal como sale de aca: los numeros van como
    texto exacto. El mismo calculo en un navegador, con sus numeros comunes, da
    a veces otro eje (medido en la revision del 23-dic-2026: 406 de 66.549).
"""

from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, localcontext

REGLA = "23.84-C"                   # va en el eje: si un dia cambia, se sabe con cual salio
PISO = Decimal("0.10")              # del valor mas grande
AIRE_CORTE = Decimal("0.25")        # del alto, entre el arranque y el dato mas bajo
AIRE = Decimal("0.05")              # del alto, del otro lado
TRAMOS = range(5, 10)               # de 6 a 10 lineas de grilla


class ErrorEje(ValueError):
    """No hay valores, o alguno no es un numero finito."""


def _numero(v):
    # repr() da la forma mas corta que vuelve al mismo double: sin restos binarios
    if isinstance(v, bool) or not isinstance(v, (int, float, Decimal)):
        raise ErrorEje(f"no es un numero: {v!r:.40}")
    d = v if isinstance(v, Decimal) else Decimal(repr(v))
    if not d.is_finite():
        raise ErrorEje(f"no es un numero finito: {v!r:.40}")
    return d


def _abajo(v, paso):
    return (v / paso).to_integral_value(ROUND_FLOOR) * paso


def _arriba(v, paso):
    return (v / paso).to_integral_value(ROUND_CEILING) * paso


def _elegir(lo, hi):
    """(desde, hasta, paso) para valores que no son todos negativos."""
    minimo = max(abs(lo), abs(hi)) * PISO
    cuenta = max(hi - lo, minimo)
    if not cuenta:                              # todos los valores son cero
        return Decimal(0), Decimal(5), Decimal(1)
    e, mejor = cuenta.adjusted(), None
    for k in range(e - 2, e + 2):
        for m in (1, 2, 5):
            paso = Decimal(m).scaleb(k)
            for n in TRAMOS:
                alto = paso * n
                if alto < minimo:
                    continue
                if lo < 0:                      # de los dos signos: el cero, adentro
                    desde = _abajo(lo - alto * AIRE, paso)
                    if desde + alto < paso:
                        continue
                else:
                    desde = max(_abajo(lo - alto * AIRE_CORTE, paso), Decimal(0))
                if desde + alto < hi + alto * AIRE:
                    continue
                if mejor is None or (alto, n) < mejor[0]:
                    mejor = ((alto, n), (desde, desde + alto, paso))
    return mejor[1]


def _texto(d):
    """'144', '0.5', '51000': sin exponente ni ceros de mas."""
    t = format(d, "f")
    t = t.rstrip("0").rstrip(".") if "." in t else t
    return "0" if t in ("-0", "") else t


def rotulo(t):
    """'51000.5' -> '51.000,5' y '1540' -> '1540': coma decimal, y punto de miles
    desde cinco cifras, como la hoja (23.17-A). Para la frase y para la grilla."""
    signo, t = ("-", t[1:]) if t.startswith("-") else ("", t)
    entero, _, dec = t.partition(".")
    grupos = []
    while len(entero) > 3 and (grupos or len(entero) > 4):
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    return signo + ".".join([entero] + grupos) + ("," + dec if dec else "")


def _frase(desde, hasta):
    """La frase que acompania a la marca de corte."""
    if desde.startswith("-"):
        return f"El eje termina en {rotulo(hasta)}, no en cero."
    return f"El eje empieza en {rotulo(desde)}, no en cero."


def eje(valores):
    """{"regla", "desde", "hasta", "paso", "lineas", "cortado", "frase"}: los
    numeros van como texto exacto. `valores`: int, float o Decimal; un valor que
    esta en texto se pasa con Decimal(texto), no con float(). Todos en la misma
    unidad: esto no lo puede controlar. Lanza ErrorEje si no hay valores o
    alguno no es un numero."""
    v = [_numero(x) for x in valores]
    if not v:
        raise ErrorEje("no hay valores para dibujar")
    with localcontext() as c:
        c.prec = 60                             # de sobra: los datos traen muchas menos cifras
        lo, hi = min(v), max(v)
        if hi <= 0 and lo < 0:
            desde, hasta, paso = _elegir(-hi, -lo)
            desde, hasta = -hasta, -desde
        else:
            desde, hasta, paso = _elegir(lo, hi)
        lineas = [desde + paso * i for i in range(int((hasta - desde) / paso) + 1)]
        cortado = not desde <= 0 <= hasta
        return {"regla": REGLA, "desde": _texto(desde), "hasta": _texto(hasta),
                "paso": _texto(paso), "lineas": [_texto(x) for x in lineas],
                "cortado": cortado,
                "frase": _frase(_texto(desde), _texto(hasta)) if cortado else None}
