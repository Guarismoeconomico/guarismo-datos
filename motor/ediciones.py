#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/ediciones.py — LA BUSQUEDA DE LA "HOJA DE VERSIONES CAPTURADAS" (D3).
SOLO LECTURA. Testigo: TABLAVERSIONES.

QUE CONTESTA (consultas 23.116-A a 23.120, 28-dic-2026)
    Para una serie del Excel del INDEC, unos meses seguidos (hasta 36) y dos
    dias de captura: la TABLA de meses por planillas guardadas. Una columna
    por la planilla que traia la primera captura y por cada planilla que
    Guarismo guardo despues, hasta la ultima captura, incluida. En cada celda,
    el valor completo que trae esa planilla para ese mes, o que no figura.

    Dice si cada valor es IGUAL o DISTINTO del de la planilla de la columna
    anterior. No resta un valor de otro ni calcula variaciones (23.117-A).

    Nunca es "todas las versiones que publico el INDEC": Guarismo mira una vez
    por dia, y entre dos capturas pudo haber otra que no vio.

    Esto NO es la hoja: es la busqueda que la alimenta. No redacta nada.
    Imprime el resultado y lo deja en JSON. "Edicion" es nombre interno: en la
    hoja se dice planilla, version, captura (23.120).

COMO BUSCA
    Usa el indice y el lector que ya existen (indice.py, indec.py, asof.py,
    primera.py) y no los toca.

    EL TRAMO. De cada uno de los dos dias (dia en hora argentina) toma la
    ultima captura que sirve, igual que el as-of (regla 23.8-B). Si alguno de
    los dos no tiene una captura que sirva, no hay tabla: SIN_TRAMO. El tramo
    son todas las capturas de la serie desde la primera hasta la ultima, las
    dos incluidas.

    LAS COLUMNAS. boveda_indec.py guarda una planilla solo cuando es distinta
    de la ultima guardada, y en ese caso la planilla y el registro de la
    descarga (el manifiesto) llevan la misma hora y la misma corrida en el
    nombre. Con eso:
      · una captura que sirve y que GUARDO su planilla abre una columna;
      · una captura que sirve y que no guardo se suma a la ultima columna
        abierta, solo si su registro nombra esa misma planilla y esa planilla
        sigue siendo la ultima guardada;
      · la primera captura abre la primera columna. Si no guardo su planilla,
        tiene que haberla guardado una captura anterior que sirva (la hoja la
        nombra), y entre esa captura y la primera no puede haberse guardado
        otra planilla, ni con registro ni sin el. Si no, el tramo no sirve.
    Cada captura que se cuenta se vuelve a bajar y a comprobar entera (el
    registro y la planilla), aparte del indice. Los valores salen de esa
    lectura.

    LO QUE NO SE PUEDE USAR (23.119-B). Va en su lugar, entre las columnas, y
    la columna que le sigue no se compara con la anterior:
      CAPTURA            una captura que no sirve (una fallida, o una con
                         problemas de integridad), o una sola de las del
                         renglon que sigue
      CAPTURAS           varias capturas seguidas (sin una columna nueva en el
                         medio) atadas a una misma planilla que no se puede
                         usar: la guardo una captura que no sirve, o no la
                         guardo ninguna captura del tramo. Las capturas que
                         sirven y nombran esa planilla van aca y no se cuentan.
                         Tambien las que sirven y nombran una columna cuya
                         planilla ya no es la ultima guardada: porque no es la
                         ultima columna, o porque despues de abrirse esa
                         columna una captura que no sirve guardo otra
                         planilla, o pudo guardarse una sin registro, o una
                         captura nombro una planilla que no es columna y que
                         no es, con seguridad, anterior a esa columna
      PLANILLA_ILEGIBLE  una captura del tramo guardo una planilla que no se
                         puede leer para esta serie
      SIN_REGISTRO       un Excel guardado que ningun manifiesto nombra y que
                         pudo guardarse entre la primera y la ultima captura.
                         No se abre. Donde cae se decide como en primera.py,
                         con los mismos dos supuestos de la ventanilla
                         (MAX_CORRIDA y HOLGURA_RELOJ)
    Si la ULTIMA captura queda en algo de esto, el tramo no sirve:
    TRAMO_NO_SIRVE.

    UNA DESCARGA FALLIDA (un HUECO: fallo la descarga o el guardado, y quedo
    el registro del intento) no guardo ninguna planilla: no es algo que no se
    pueda usar (23.123-B, 29-dic-2026). Se anota en "descargas_fallidas" y no
    cambia la tabla, igual que en la hoja de primera version. Si su registro
    tiene problemas de integridad, si va con lo que no se puede usar. Si al
    fallar el guardado quedo una planilla sin registro, esa se cuenta aparte.

    DIAS SIN CAPTURA (23.83-A). Los dias, entre la primera y la ultima
    captura, de los que el archivo no tiene ninguna captura de la serie (o solo
    descargas fallidas) ni una planilla sin registro con esa fecha en el
    nombre. Se informan; no impiden la tabla.

    NO SE ENTREGA NADA (codigo 1) si en el archivo hay una planilla sin
    registro de cuyo nombre no se lee una hora sin duda, o un registro con un
    nombre que el indice no lee: no se sabe donde caen.

    LIMITES CONOCIDOS
      · De una planilla sin registro solo se usa la hora del nombre. Si esa
        hora es anterior a la primera captura pero no alcanza para asegurar
        que ya estaba guardada, va justo despues de la primera columna.
      · Una sola planilla sin registro deja sin contar todas las capturas que
        le siguen hasta la proxima planilla guardada, y tambien las de la
        columna que se abrio hasta 6 horas y cuarto despues de la hora de su
        nombre. Los tramos que empiezan o terminan ahi no dan tabla. No
        miente, pero es caro: se puede aliviar abriendo esa planilla y mirando
        su hora de subida, como hace primera.py.
      · Dos columnas pueden salir las dos sin comparar y sin nada dibujado
        entre ellas, si entre las dos pudo guardarse una planilla sin registro
        que por la hora de su nombre va antes.
      · Un registro completo que no trae este archivo (esa corrida no lo fue a
        buscar) no cuenta: si ese dia no hay otra captura, es un dia sin
        captura.
      · Si la misma planilla se guardo dos veces seguidas, salen dos columnas
        iguales, marcadas con "mismo_contenido_que_la_anterior".
      · No mira nada anterior a quien guardo la planilla de la primera captura.

RESULTADOS POSIBLES
    TABLA           hay tabla. "completa" dice si no hay nada que no se pueda
                    usar entre la primera y la ultima captura
    SIN_TRAMO       uno de los dos dias no tiene una captura que sirva
    TRAMO_NO_SIRVE  la primera o la ultima captura no puede ser punta de tabla

USO
    python motor/ediciones.py --serie=indec_emae_desest --periodo=2026-07 \
        --fecha=2026-09-01 --fecha2=2026-12-21
    ... --periodo=2026-04 --periodo2=2026-10    (varios meses, las dos puntas)
    ... --salida=ediciones.json   ademas, el resultado en JSON

    --serie: solo las indec_* (del Excel del INDEC). --periodo y --periodo2:
    AAAA-MM. Tope: 36 meses (23.118-A). --fecha y --fecha2: AAAA-MM-DD, dia
    de captura en hora argentina; la segunda, posterior a la primera.
    --raiz=carpeta es solo para pruebas.

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  contesto (cualquier resultado: es informacion)
    1  no se pudo leer R2 o armar el indice, o el lector no pudo comprobar una
       captura, o los registros no cierran entre si: falla ruidoso a proposito
       y no entrega ningun numero
    2  parametros invalidos, serie inexistente o faltan variables de entorno
"""

import hashlib
import io
import os
import re
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asof import SERIE, ErrorLector, _canon, _cercanas, _dia, _origen, _usable  # noqa: E402
from indec import SERIES, _hora_nombre, _sin_host, construir_indice_indec  # noqa: E402
from indice import BUCKET_DEFAULT, RAIZ_REPO, _arg, _iso, _utc, cliente_r2  # noqa: E402
from primera import PRIMER_SELLO, _donde_cae, _existe, _ficha, _Lector  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

SERIE_DEFAULT = "indec_emae_desest"
TOPE = 36                           # meses por hoja (23.118-A)
MES = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])$")
DIA = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
# La hora y la corrida que boveda_indec.py pone en el nombre de lo que escribe
CORRIDA = re.compile(r"_(\d{8}T\d{6}Z_[A-Za-z0-9]+)\.[a-z0-9]+$")

M_PRIMERA = ("la planilla de la primera captura no la guardo esa captura ni una "
             "captura anterior que sirva")
M_PRIMERA_2 = ("entre la captura que guardo la planilla de la primera captura y la primera "
               "captura se guardo otra planilla, o pudo guardarse una sin registro")
M_ULTIMA = ("la ultima captura esta atada a algo guardado que no se puede usar, o su planilla "
            "ya no era la ultima guardada")


class _UnaVez:
    """El almacen, bajando cada objeto una sola vez. Cada captura se sigue
    comprobando entera contra su renglon del indice: lo unico que se ahorra es
    volver a traer los mismos bytes de una planilla que nombran muchas."""

    def __init__(self, s3):
        self.s3, self.vistos = s3, {}

    def get_object(self, Bucket, Key):
        k = (Bucket, Key)
        if k not in self.vistos:
            self.vistos[k] = self.s3.get_object(Bucket=Bucket, Key=Key)["Body"].read()
        return {"Body": io.BytesIO(self.vistos[k])}


def _corrida(clave):
    m = CORRIDA.search(clave.rsplit("/", 1)[-1]) if isinstance(clave, str) else None
    return m.group(1) if m else None


def _guardo(c):
    """Esta captura guardo su planilla: la planilla y el registro llevan en el
    nombre la misma hora y la misma corrida."""
    k = _corrida(c["objeto"])
    return k is not None and k == _corrida((c.get("constancia") or {}).get("manifiesto"))


def _guardo_comprobado(c):
    """_guardo(), para una captura que sirve: tiene que cerrar con lo que dice
    su registro ("cambio"). Si no cierra, no se entrega nada."""
    g = _guardo(c)
    if g != (c["constancia"].get("cambio") is True):
        raise ErrorLector(f"captura del {c['capturado_arg']}: el registro y el nombre de la "
                          "planilla no dicen lo mismo sobre si se guardo")
    return g


def _meses(desde, hasta):
    """Los meses de `desde` a `hasta` (AAAA-MM), las dos puntas, como AAAA-MM-01."""
    a, b = (int(x[:4]) * 12 + int(x[5:7]) - 1 for x in (desde, hasta))
    return [f"{m // 12}-{m % 12 + 1:02d}-01" for m in range(a, b + 1)]


def _del_dia(caps, fecha):
    """(posicion de la ultima captura que sirve de ese dia o None, tarjeta)."""
    del_dia = [k for k, c in enumerate(caps) if _dia(c) == fecha]
    buenas = [k for k in del_dia if _usable(caps[k])]
    if buenas:
        return buenas[-1], None
    tarjeta = {"fecha": fecha, "resultado": "HUECO" if del_dia else "SIN_CAPTURA",
               "cercanas": _cercanas(caps, fecha)}
    if del_dia:
        tarjeta["estados_del_dia"] = [_mala(caps[k], "NO_SIRVE") for k in del_dia]
    return None, tarjeta


def _mala(c, por):
    """Una captura que va con lo que no se puede usar, y por que."""
    ok = c["integridad"] == "ok"
    sirve = _usable(c)
    return {"capturado_utc": c["capturado_utc"], "capturado_arg": c["capturado_arg"],
            "objeto": c["objeto"], "sha256_objeto": c["sha256_objeto"],
            "manifiesto": (c.get("constancia") or {}).get("manifiesto"),
            "sha256_manifiesto": (c.get("constancia") or {}).get("sha256_manifiesto"),
            "por": por,
            "estado": c["estado"] if ok else "INTEGRIDAD",
            "motivo": None if sirve else _sin_host((c["motivo"] if ok else c["integridad"])
                                                    or "sin motivo")}


def _dias_sin(caps, desde, hasta):
    """Los dias estrictamente entre dos fechas de los que no hay ninguna
    captura de esta serie, o solo descargas fallidas."""
    con = {_dia(c) for c in caps if _existe(c)}
    d, fin, out = date.fromisoformat(desde) + timedelta(days=1), date.fromisoformat(hasta), []
    while d < fin:
        if d.isoformat() not in con:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _ilegible(c):
    """Guardo una planilla que no se puede leer para esta serie, y es lo unico
    que tiene de malo."""
    return (c["integridad"] == "ok" and c["estado"] == "FALLIDA" and c["n"] == 0
            and _guardo(c))


def _sueltas_de(huerfanos, archivo):
    """[(clave, hora del nombre)] de los Excel de este archivo que ningun
    manifiesto nombra. La hora tiene que leerse sin duda: la que toma el indice
    y la primera del nombre (la que toma la ventanilla) tienen que ser la
    misma. Si no, no se sabe donde cae y no se entrega nada."""
    suyo = re.compile(rf"^boveda/indec/\d{{4}}/\d{{2}}/{re.escape(archivo)}_\d{{8}}T\d{{6}}Z")
    out = []
    for clave in sorted(huerfanos):
        if not suyo.match(clave):
            continue
        hora, m = _hora_nombre(clave), PRIMER_SELLO.search(clave.rsplit("/", 1)[-1])
        if hora is None or not m or f"{hora:%Y%m%dT%H%M%SZ}" != m.group(0):
            raise ErrorLector("hay una planilla guardada sin registro de la descarga y sin una "
                              "hora legible en el nombre: no se sabe donde cae")
        out.append((clave, hora))
    return out


def _entre(sueltas, desde, hasta):
    """[(clave, hora, donde)] de las que pudieron guardarse entre dos capturas
    (las horas de sus descargas): todo lo que no es, con seguridad, de antes o
    de despues. "dudoso": el nombre es anterior a la primera de las dos, pero
    no alcanza para asegurar que ya estaba guardada."""
    out = []
    for clave, hora in sueltas:
        donde = _donde_cae(clave, desde, hasta)
        if donde not in ("antes", "despues"):
            out.append((clave, hora, donde))
    return out


def _comparar(valor, anterior, se_compara):
    if not se_compara:
        return None
    if valor is None:
        return "NO_FIGURA"
    if anterior is None:
        return "ANTERIOR_NO_FIGURA"
    return "IGUAL" if valor == anterior else "DISTINTO"


def tabla(lector, caps, periodos, fecha, fecha2, huerfanos=(), raros=()):
    """La tabla de `periodos` (AAAA-MM-01, en orden) entre las capturas de
    `fecha` y `fecha2`. `caps`: las capturas de la serie, en orden.
    `huerfanos`: los Excel guardados que ningun manifiesto nombra. `raros`:
    los registros con un nombre que el indice no lee.
    Lanza ErrorLector si algo de lo que cuenta no se puede comprobar."""
    serie = lector.serie
    if raros:
        raise ErrorLector(f"hay {len(raros)} registro(s) de descarga con un nombre que el indice "
                          "no lee: no se puede afirmar que capturas hubo")
    sueltas = _sueltas_de(huerfanos, SERIES[serie][0]["archivo"])
    sirven = [k for k, c in enumerate(caps) if _usable(c)]
    base = {"serie": serie, "periodos": list(periodos),
            "pedido": {"fecha": fecha, "fecha2": fecha2},
            "archivo": {"primera_captura": _dia(caps[sirven[0]]) if sirven else None,
                        "ultima_captura": _dia(caps[sirven[-1]]) if sirven else None,
                        "capturas": len(caps), "que_sirven": len(sirven)}}
    (a, ta), (b, tb) = _del_dia(caps, fecha), _del_dia(caps, fecha2)
    if a is None or b is None:
        return {**base, "resultado": "SIN_TRAMO", "dias": [t for t in (ta, tb) if t]}
    if not a < b:
        raise ErrorLector("las dos capturas del tramo no estan en orden")
    primera, ultima = caps[a], caps[b]
    puntas = {"primera": _ficha(lector, primera), "ultima": _ficha(lector, ultima)}
    h_primera, h_ultima = _utc(primera["capturado_utc"]), _utc(ultima["capturado_utc"])

    # Quien guardo cada planilla, entre las capturas que sirven (hasta la ultima)
    guardadas = {}
    for k in sirven:
        if k > b:
            break
        # Lo anterior al tramo solo importa por quien guardo la primera planilla
        if _guardo_comprobado(caps[k]) if k >= a else _guardo(caps[k]):
            if caps[k]["objeto"] in guardadas:
                raise ErrorLector("dos capturas dicen haber guardado la misma planilla")
            guardadas[caps[k]["objeto"]] = k
    k0 = guardadas.get(primera["objeto"])
    if k0 is None or k0 > a:
        return {**base, "resultado": "TRAMO_NO_SIRVE", **puntas, "motivo": M_PRIMERA}
    _guardo_comprobado(caps[k0])
    # La planilla de la primera captura tiene que ser la ultima guardada hasta
    # ese momento: entre quien la guardo y la primera captura, nada mas.
    if k0 < a and (any(_guardo(caps[k]) for k in range(k0 + 1, a))
                   or _entre(sueltas, _utc(caps[k0]["capturado_utc"]), h_primera)):
        return {**base, "resultado": "TRAMO_NO_SIRVE", **puntas, "motivo": M_PRIMERA_2}
    if a == sirven[0] and k0 != a:
        raise ErrorLector("la primera captura del archivo no guardo su planilla")

    # Las capturas del tramo, una por una y en orden
    # sucia: despues de abrirse la ultima columna se guardo (o pudo guardarse)
    # otra planilla que no es columna. Desde ahi, la planilla de esa columna ya
    # no es "la ultima guardada", y las capturas que la nombran no se cuentan.
    # malas: {(clase, tanda): [posicion, ...]}. Una tanda son capturas seguidas
    # del mismo grupo: la corta una columna nueva o una captura de otro grupo
    # (una descarga fallida no la corta: no es una captura).
    columnas, malas, sucia, fallidas = [], {}, False, []
    tanda, previa = 0, None
    for k in range(a, b + 1):
        c = caps[k]
        o = c["objeto"]
        if not _existe(c):                      # una descarga fallida: no guardo nada
            fallidas.append(k)
            continue
        if _usable(c):
            guardo = _guardo_comprobado(c)
            if k == a or guardo:
                columnas.append({"objeto": o, "abre": k, "capturas": [k]})
                sucia, previa = False, None
                continue
            abrio = _utc(caps[columnas[-1]["abre"]]["capturado_utc"])
            if _entre(sueltas, abrio, _utc(c["capturado_utc"])):
                sucia = True                    # una planilla sin registro
            if o == columnas[-1]["objeto"] and not sucia:
                columnas[-1]["capturas"].append(k)
                previa = None
                continue
        elif _guardo(c):
            sucia = True                        # la guardo una captura que no sirve
        # No va a ninguna columna. Se juntan las seguidas que estan atadas a una
        # misma planilla que no es columna ("p") y las seguidas que sirven pero
        # nombran una columna cuya planilla ya no es la ultima guardada ("r").
        # Las demas van solas ("c").
        if isinstance(o, str) and o not in {col["objeto"] for col in columnas}:
            grupo = ("p", o)
            # Una planilla que no es columna y que no es, con seguridad,
            # anterior a la columna abierta: se guardo despues
            if _donde_cae(o, _utc(caps[columnas[-1]["abre"]]["capturado_utc"]),
                          _utc(c["capturado_utc"])) != "antes":
                sucia = True
        elif _usable(c):
            grupo = ("r", o)
        else:
            grupo = ("c", k)
        if grupo != previa:
            tanda += 1
        previa = grupo
        malas.setdefault((grupo[0], tanda), []).append(k)
    if b not in columnas[-1]["capturas"]:
        return {**base, "resultado": "TRAMO_NO_SIRVE", **puntas, "motivo": M_ULTIMA}

    # Lo que entrega cada columna: bajar y comprobar cada captura que cuenta
    items = []
    for col in columnas:
        abre = caps[col["abre"]]
        for k in col["capturas"]:
            leida = lector.comprobada(caps[k])
            if caps[k]["sha256_objeto"] != abre["sha256_objeto"] \
                    or leida["huella"] != abre["sha256_puntos"]:
                raise ErrorLector(f"captura del {caps[k]['capturado_arg']}: nombra la planilla de "
                                  "su columna con otro contenido")
        valores = lector.comprobada(abre)["valores"]
        en_tramo = _guardo(abre)
        item = {"tipo": "PLANILLA", "captura": _ficha(lector, abre),
                "guardada_en_esta_captura": en_tramo,
                "capturas_validas": len(col["capturas"]),
                "valores": {p: valores.get(p) for p in periodos}}
        if not en_tramo:            # solo puede ser la primera columna
            item["guardada_por"] = _ficha(lector, caps[k0])
        items.append((_utc(abre["capturado_utc"]), 2 if col["abre"] > a else 0, col["abre"], item))
    for clave, ks in malas.items():
        clase, grupo = clave[0], [caps[k] for k in ks]
        forma = "PLANILLA_ILEGIBLE" if clase == "p" and _ilegible(grupo[0]) else \
            "CAPTURA" if len(grupo) == 1 else "CAPTURAS"
        por = {"p": "PLANILLA_QUE_NO_SE_USA", "r": "NO_ES_LA_ULTIMA_GUARDADA"}.get(clase)
        items.append((_utc(grupo[0]["capturado_utc"]), 1, ks[0], {
            "tipo": "NO_SE_PUEDE_USAR", "forma": forma,
            "objeto": grupo[0]["objeto"] if clase == "p" else None,
            "capturas": [_mala(c, por if _usable(c) else "NO_SIRVE") for c in grupo]}))
    en_tramo = _entre(sueltas, h_primera, h_ultima)
    for n, (clave, hora, donde) in enumerate(en_tramo):
        # una dudosa va justo despues de la primera columna
        items.append((max(hora, h_primera), 1, n, {
            "tipo": "NO_SE_PUEDE_USAR", "forma": "SIN_REGISTRO", "objeto": clave,
            "nombre_utc": _iso(hora), "nombre_arg": _arg(hora), "donde": donde,
            "capturas": []}))
    # La primera columna va siempre primera: es la primera captura del tramo.
    # A la misma hora, lo que no se puede usar va antes que una columna nueva:
    # ante la duda, no se compara.
    items.sort(key=lambda x: x[:3])
    orden = [x[3] for x in items]
    if orden[0]["tipo"] != "PLANILLA" or orden[0]["captura"]["origen"]["capturado_utc"] \
            != primera["capturado_utc"]:
        raise ErrorLector("la primera columna no es la de la primera captura")

    # Cada columna contra la planilla inmediata anterior de la tabla
    anterior = None
    for i, item in enumerate(orden):
        if item["tipo"] != "PLANILLA":
            continue
        # ...y solo si entre las dos no pudo guardarse una planilla sin registro
        # (una dudosa se dibuja antes de la columna anterior, por su hora)
        if anterior is None:
            por = "PRIMERA_COLUMNA"
        elif orden[i - 1]["tipo"] != "PLANILLA":
            por = "SIGUE_A_ALGO_QUE_NO_SE_PUEDE_USAR"
        elif _entre(sueltas, _utc(anterior["captura"]["origen"]["capturado_utc"]),
                    _utc(item["captura"]["origen"]["capturado_utc"])):
            por = "PUDO_GUARDARSE_UNA_SIN_REGISTRO"
        else:
            por = None
        se_compara = por is None
        item["se_compara"], item["no_se_compara_por"] = se_compara, por
        # Dos columnas seguidas con los mismos bytes: se guardo dos veces
        item["mismo_contenido_que_la_anterior"] = anterior is not None and \
            item["captura"]["origen"]["sha256_objeto"] == anterior["captura"]["origen"]["sha256_objeto"]
        item["comparado"] = {p: _comparar(v, anterior["valores"][p] if anterior else None,
                                          se_compara)
                             for p, v in item["valores"].items()}
        anterior = item

    planillas = [x for x in orden if x["tipo"] == "PLANILLA"]
    no_usable = [x for x in orden if x["tipo"] != "PLANILLA"]
    dias_sueltas = {_arg(h)[:10] for _, h, _ in en_tramo}
    registros = sorted(k for col in columnas for k in col["capturas"])
    return {**base, "resultado": "TABLA", **puntas,
            "meta": puntas["primera"]["meta"],
            "primera_del_archivo": a == sirven[0],
            "columnas": orden,
            "planillas": len(planillas),
            # todo lo que tiene registro en el tramo: capturas y descargas fallidas
            "intentos_del_tramo": b - a + 1,
            "capturas_validas": len(registros),
            # Cada captura que se cuenta, con sus dos pruebas enteras
            "registros": [{**_origen(caps[k]), "guardo": _guardo(caps[k])} for k in registros],
            "completa": not no_usable,
            "descargas_fallidas": [_mala(caps[k], "DESCARGA_FALLIDA") for k in fallidas],
            "dias_sin_captura": [d for d in _dias_sin(caps, _dia(primera), _dia(ultima))
                                 if d not in dias_sueltas]}


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def _cual(x):
    if x["forma"] == "SIN_REGISTRO":
        return f"planilla sin registro · nombre con la hora {x['nombre_arg']}"
    cs = x["capturas"]
    if len(cs) == 1:
        return f"captura del {cs[0]['capturado_arg']} · {cs[0]['estado']}"
    return f"{len(cs)} capturas, del {cs[0]['capturado_arg']} al {cs[-1]['capturado_arg']}"


def _imprimir(r):
    res = r["resultado"]
    print(f"\n▸ {res}")
    if res == "SIN_TRAMO":
        for d in r["dias"]:
            ce = d["cercanas"]
            print(f"   {d['fecha']}: {d['resultado']} · captura que sirve mas cercana: "
                  f"antes {ce['antes'] or '—'} · despues {ce['despues'] or '—'}")
            for e in d.get("estados_del_dia") or []:
                print(f"      {e['capturado_arg']} · {e['estado']} · {e['motivo']}")
        return
    print(f"   primera captura: {r['primera']['origen']['capturado_arg']}")
    print(f"   ultima captura:  {r['ultima']['origen']['capturado_arg']}")
    if res == "TRAMO_NO_SIRVE":
        print(f"   con este tramo no hay tabla: {r['motivo']}")
        return
    print(f"   {r['intentos_del_tramo']} registros de descarga en el tramo · "
          f"{r['capturas_validas']} capturas validas que se cuentan · "
          f"{len(r['descargas_fallidas'])} descargas fallidas · {r['planillas']} planillas · "
          + ("nada que no se pueda usar" if r["completa"] else "HAY ALGO QUE NO SE PUEDE USAR"))
    if r["primera_del_archivo"]:
        print("   la primera captura es la primera que sirve de todo el archivo")
    n = 0
    for x in r["columnas"]:
        if x["tipo"] != "PLANILLA":
            print(f"   [ ] NO SE PUEDE USAR · {x['forma']} · {_cual(x)}")
            if x["objeto"]:
                print(f"        {x['objeto']}")
            continue
        n += 1
        o = x["captura"]["origen"]
        de = x["captura"] if x["guardada_en_esta_captura"] else x["guardada_por"]
        print(f"   [{n}] planilla guardada el {de['origen']['capturado_arg']}"
              + ("" if x["guardada_en_esta_captura"] else " (antes de la primera captura)")
              + f" · {x['capturas_validas']} capturas validas"
              + ("" if x["se_compara"] or n == 1 else " · NO SE COMPARA con la anterior"))
        print(f"        {o['objeto']}")
        print(f"        sha256 {o['sha256_objeto']}")
    print()
    for p in r["periodos"]:
        celdas = []
        for x in r["columnas"]:
            if x["tipo"] != "PLANILLA":
                celdas.append("(no se puede usar)")
                continue
            v = x["valores"][p]
            celdas.append("no figura" if v is None
                          else repr(v) + ("*" if x["comparado"][p] == "DISTINTO" else ""))
        print(f"   {p[:7]}  " + "  |  ".join(celdas))
    print("\n   (*) distinto del valor de la columna anterior")
    for e in r["descargas_fallidas"]:
        print(f"   descarga fallida (no cambia la tabla): {e['capturado_arg']} · {e['motivo']}")
    if r["dias_sin_captura"]:
        print("   dias sin ninguna captura de esta serie: " + ", ".join(r["dias_sin_captura"]))


def _parametros(argv):
    """(args, periodos) o (None, por que)."""
    args, vistos = {"serie": SERIE_DEFAULT}, set()
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--serie", "--periodo", "--periodo2", "--fecha", "--fecha2",
                                  "--salida", "--raiz"):
            return None, "parametro desconocido"
        if k[2:] in vistos:
            return None, f"{k} esta repetido"
        vistos.add(k[2:])
        args[k[2:]] = v.strip()
    if not SERIE.match(args["serie"]) or args["serie"] not in SERIES:
        return None, "la serie tiene que ser una del Excel del INDEC: " + ", ".join(sorted(SERIES))
    desde = args.get("periodo") or ""
    hasta = args.get("periodo2") or desde
    if not (MES.match(desde) and MES.match(hasta)) or hasta < desde:
        return None, "--periodo=AAAA-MM y, si son varios meses, --periodo2=AAAA-MM (posterior)"
    periodos = _meses(desde, hasta)
    if len(periodos) > TOPE:
        return None, f"son {len(periodos)} meses y el tope de una hoja es {TOPE} (23.118-A)"
    for k in ("fecha", "fecha2"):
        f = args.get(k) or ""
        try:
            if not DIA.match(f):
                raise ValueError
            date.fromisoformat(f)
        except ValueError:
            return None, f"--{k}=AAAA-MM-DD"
    if not args["fecha"] < args["fecha2"]:
        return None, "--fecha2 tiene que ser posterior a --fecha"
    return args, periodos


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · versiones capturadas (tabla) · SOLO LECTURA")
    print("=" * 66)
    args, periodos = _parametros(argv)
    if args is None:
        print(f"✗ parametros: {periodos}")
        print("   --serie=indec_... --periodo=AAAA-MM [--periodo2=AAAA-MM] "
              "--fecha=AAAA-MM-DD --fecha2=AAAA-MM-DD [--salida=archivo]")
        return 2
    serie, bucket = args["serie"], os.getenv("R2_BUCKET") or BUCKET_DEFAULT
    raiz = args.get("raiz") or RAIZ_REPO
    # Los errores van sin su texto: puede traer el host de R2, y el log es publico.
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        indice, _, notas = construir_indice_indec(s3, bucket, raiz=raiz)
    except Exception as e:
        print(f"✗ no pude armar el indice: {type(e).__name__}")
        return 1
    caps, huerfanos = indice[serie], notas.get("excel_sin_manifiesto") or ()
    raros = notas.get("manifiestos_con_otro_nombre") or ()
    print(f"   {serie} · {len(caps)} capturas, {sum(1 for c in caps if _usable(c))} que sirven")
    print(f"   Excel guardados que ningun manifiesto nombra: {len(huerfanos)}")
    print(f"   Registros con un nombre que el indice no lee: {len(raros)}")
    try:
        r = tabla(_Lector(_UnaVez(s3), bucket, serie, raiz), caps, periodos,
                  args["fecha"], args["fecha2"], huerfanos, raros)
    except ErrorLector as e:
        print(f"✗ no hay tabla: {e}")
        print("   No se entrega ningun numero. Revisar el archivo antes de seguir.")
        return 1
    except Exception as e:
        print(f"✗ no se pudo volver a leer una captura: {type(e).__name__}. "
              "No se entrega ningun numero.")
        return 1
    _imprimir(r)
    texto = _canon(r)
    print(f"\n   sha256 del resultado: {hashlib.sha256(texto.encode('utf-8')).hexdigest()}")
    if args.get("salida"):
        with open(args["salida"], "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        print(f"   resultado en {args['salida']}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
