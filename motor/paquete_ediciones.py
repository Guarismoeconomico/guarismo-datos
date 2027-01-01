#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/paquete_ediciones.py — EL PAQUETE DE PRUEBA DE LA "HOJA DE VERSIONES
CAPTURADAS" (D3). SOLO LECTURA. Testigo: PAQUETEVERSIONES.

POR QUE ES UN ARCHIVO APARTE
    motor/paquete.py esta en produccion y arma los paquetes de las otras dos
    hojas. Este usa sus mismas piezas (las importa, no las copia) y no lo
    toca: mientras la plantilla nueva este de prueba, lo que ya anda no cambia
    ni una linea. Cuando la ventanilla sepa comprobar esta hoja, se decide si
    se juntan.

QUE LLEVA (el mismo guarismo.paquete/2: hoja, archivos, sellos)
    La hoja de versiones afirma tres cosas, y el paquete trae con que probar
    cada una sin entrar a la boveda:

    1. LOS VALORES. Cada captura que la hoja nombra (la primera, la ultima, las
       que guardaron cada planilla y quien guardo la de la primera columna)
       lleva su planilla y su registro de descarga, como en las otras hojas.

    2. LA CUENTA (T4: "Guarismo hizo N capturas validas... consta en el
       registro de cada descarga"). Viaja el registro de CADA captura que la
       hoja cuenta, entero. Antes de sumarlo se controla que diga lo que la
       hoja dice de el: la misma hora, la planilla de su columna con su
       huella, y si la guardo o no.

    3. QUE NO HAY OTRAS (T3: "cada planilla que Guarismo guardo despues").
       Viaja la cadena de anclajes ENTERA, una sola vez, hasta el sello que
       cierra: el primero que cubre un anclaje que llega hasta 6 horas y 15
       minutos despues de la ultima captura.
       LOS SELLOS (23.124-B, 29-dic-2026; el criterio de la 23.92-A): viajan
       los de las capturas que la hoja NOMBRA (su planilla y su registro) y
       el de cierre, y entre todos se reparten la cadena entera, cada tramo
       arrancando donde cerro el anterior. De los registros de las capturas
       que la hoja solo CUENTA no viaja un sello propio: cada uno tiene que
       estar listado, con su huella, en un anclaje de esa cadena, y entonces
       queda sellado por el sello siguiente del paquete (el de la captura
       nombrada siguiente o el de cierre), no por el de su dia. Si el de
       cierre todavia no viaja, el ultimo sello es el del registro de la
       ultima captura. Los sellos diarios siguen publicados en sellos/ para
       quien quiera mirar uno. Y viajan
       los DEMAS registros de descarga que pueden caer en el tramo y que la
       hoja no cuenta: una descarga fallida, una corrida parcial que no pidio
       este archivo, o una captura que la hoja nombra como algo que no se
       puede usar. Con eso la ventanilla puede ver que en el tramo no hubo
       otra captura ni otra planilla guardada que las que la hoja dice.

    LA REGLA DE "LOS DEMAS REGISTROS" (la ventanilla tiene que usar la misma):
    de los anclajes del paquete, todo objeto con nombre de registro de
    descarga cuya hora de nombre es anterior o igual a la ultima captura y
    cuya subida, mas 15 minutos, no es anterior a la primera captura. Es la
    regla de la prueba de continuidad de "primera version" (pedidos_de_primera
    en motor/paquete.py), con la primera y la ultima captura como puntas.

    Antes de armarlo, el paquete CRUZA esa lista contra la hoja, y si algo no
    cierra no sale. Cada uno de "los demas" tiene que ser una de cuatro cosas:
      a. un registro que la hoja nombra en algo que no se puede usar (T16);
      b. una corrida que no trae entrada de este archivo (no lo fue a buscar);
      c. una descarga cuya hora no cae entre la primera y la ultima captura;
      d. una descarga fallida (entrada con "error") dentro del tramo: tienen
         que ser tantas como dice la hoja (tramo.descargas_fallidas).
    Cualquier otra cosa es una captura del tramo que la hoja no cuenta ni
    nombra. Un registro que no se lee, o cuyas horas no cierran (la de
    adentro no es la del nombre, o la descarga no cae entre el nombre y 6
    horas despues), no tiene una hora en la que confiar: cuenta SIEMPRE como
    de adentro del tramo, y si la hoja no lo nombra el paquete no sale. (El
    indice lo ubica por la hora de su nombre; por eso, en los 15 minutos
    anteriores a la primera captura, un registro asi frena un paquete que la
    busqueda dio por bueno. Es a proposito: se mira a mano.) Y al reves: todo registro que la hoja nombra en T16 tiene que
    estar en esa lista.

    LA REGLA DE LAS PLANILLAS (tambien para la ventanilla): de los anclajes del
    paquete, toda planilla de este archivo (FORMA_PLANILLA) con hora de nombre
    posterior a la de la planilla de la primera columna, y anterior o igual a
    la ultima captura, tiene que ser la planilla de una columna, el objeto de
    algo que la hoja dice que no se puede usar, o la que nombra un registro de
    T16. Y toda planilla que la hoja nombra como algo que no se puede usar
    tiene que estar listada en un anclaje del paquete. De esas viaja el nombre
    y la huella (en el anclaje), no los bytes: la hoja dice que no muestra que
    traian. Por eso con este paquete NO se puede comprobar que una planilla
    "no se puede leer": solo que existe y quien la nombra.

    QUE ES UNA CAPTURA "VALIDA" lo decide la busqueda con el indice del INDEC
    (motor/indec.py, "CONTROLES DE CADA CAPTURA" y "ESTADO DE CADA CAPTURA").
    De esas reglas, el paquete repite sobre cada registro que la hoja cuenta
    las que se ven en el registro solo: tiene una sola entrada del archivo,
    sin error, que nombra la planilla de su columna con su huella; la hora de
    adentro es la del nombre, y la de la descarga cae entre esa y 6 horas
    despues. Lo que depende de abrir la planilla (que se lee, que la serie no
    se achico) lo puede rehacer la ventanilla con las planillas que viajan.

    LO QUE EL PAQUETE NO MIRA, y le queda a la ventanilla: la hoja por dentro.
    Que cada valor de la tabla sea el de su planilla, las cuentas de cada
    columna, los dias sin captura y los textos. El paquete trae con que
    rehacerlo; no lo rehace.

    Lo que no puede viajar no frena el paquete: un registro de los demas que
    trae un dato interno del almacen (el texto de un error, por ejemplo) o que
    no es texto, y el sello que cierra si todavia no tiene su .ots, se dejan
    afuera y se avisa en el log. Un registro de los que la hoja CUENTA si lo
    frena: sin el, la cuenta no se puede probar.

    EL PESO. Cada registro pesa unos 40 a 50 KB (lista los 64 archivos del
    INDEC de esa corrida) y va entero: no se le puede sacar nada sin cambiarle
    la huella. Un tramo de cuatro meses son unos 130 registros.

QUE NO HACE
    No escribe en R2, ni en Supabase, ni en el repo. Lleva solo R2_* (lectura).
    No publica nada. Y LA VENTANILLA PUBLICADA TODAVIA NO COMPRUEBA ESTE
    PAQUETE: es de prueba (lo comprueba la ventanilla de la rama).

USO
    python motor/paquete_ediciones.py --hoja=PRUEBA-hoja.json --salida=PRUEBA-paquete.json

CODIGOS DE SALIDA
    0  paquete armado
    1  no se pudo leer R2 o la hoja, o algo no cierra: no sale paquete
    2  parametros invalidos o faltan credenciales
"""

import base64
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indice import BUCKET_DEFAULT, RAIZ_REPO, _leer, _utc, cliente_r2  # noqa: E402
from paquete import (AVISOS, ESQUEMA_INDEC, FORMA_REGISTRO, HOLGURA, HORA_ARG,  # noqa: E402
                     FORMA_PLANILLA, MAX_CORRIDA, PREFIJO_INDEC, ErrorPaquete, _anclaje_leido, _canon,
                     _controlar_interno, _hora_de_nombre, _sha, _sha_texto, anclajes_del_tramo,
                     cadena_entera, controlar_listado, controlar_registro, encadenar,
                     leer_sellos, objetos_de, sello_y_ots)

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

# La hoja que este paquete conoce (motor/hoja_ediciones.py). Va escrito aca y
# no importado, igual que en paquete.py.
HOJA_VERSIONES = ("guarismo.hoja/2", "plantilla-versiones-2026-12-31a", "versiones_capturadas")
SHA = re.compile(r"^[0-9a-f]{64}$")
ARCHIVO = "emae_mensual"    # el archivo del INDEC de las series que esta hoja conoce


def _rotulo(utc, arg=None):
    """'captura del AAAA-MM-DD HH:MM ART', con la hora cierta: va al log, que es publico."""
    t = _utc(utc) if isinstance(utc, str) else None
    if t is None:
        raise ErrorPaquete("una captura de la hoja no trae bien su fecha y hora")
    suya = (t - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M ART")
    if arg is not None and (not isinstance(arg, str) or not HORA_ARG.match(arg) or arg != suya):
        raise ErrorPaquete("una captura de la hoja no trae bien su fecha y hora")
    return f"captura del {suya}"


def _lugar(n, tope, que):
    if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < tope:
        raise ErrorPaquete(f"la hoja nombra {que} que no esta en su lista")
    return n


def leer_hoja(hoja):
    """(capturas con rotulo, registros que cuentan, primera, ultima, otros).
    `otros`: {clave: sha256 o None} de los registros de lo que no se puede usar."""
    if not isinstance(hoja, dict) or (hoja.get("esquema"), hoja.get("plantilla"),
                                      hoja.get("tipo")) != HOJA_VERSIONES:
        raise ErrorPaquete("la hoja no es una hoja de versiones capturadas que este paquete conozca")
    caps, columnas, tramo = hoja.get("capturas"), hoja.get("columnas"), hoja.get("tramo")
    registros = hoja.get("registros")
    if not all(isinstance(x, list) for x in (caps, columnas, registros)) or not isinstance(tramo, dict):
        raise ErrorPaquete("la hoja no trae sus capturas, sus columnas o sus registros")
    caps = [{**c, "rotulo": _rotulo(c.get("capturado_utc"), c.get("capturado_arg"))}
            if isinstance(c, dict) else None for c in caps]
    if None in caps or len(caps) < 2:
        raise ErrorPaquete("la hoja no trae bien su lista de capturas")
    primera = caps[_lugar(tramo.get("primera"), len(caps), "una primera captura")]
    ultima = caps[_lugar(tramo.get("ultima"), len(caps), "una ultima captura")]
    if not _utc(primera["capturado_utc"]) < _utc(ultima["capturado_utc"]):
        raise ErrorPaquete("la primera captura de la hoja no es anterior a la ultima")
    otros = {}
    for col in columnas:
        if not isinstance(col, dict):
            raise ErrorPaquete("una columna de la hoja con forma desconocida")
        if col.get("tipo") == "planilla":
            for k in ("captura", "guardada_por"):
                _lugar(col.get(k), len(caps), "una captura")
        elif col.get("tipo") != "no_se_puede_usar" or not isinstance(col.get("registros"), list):
            raise ErrorPaquete("una columna de la hoja con forma desconocida")
        else:
            for g in col["registros"]:
                if not isinstance(g, dict) or not isinstance(g.get("registro"), str):
                    raise ErrorPaquete("un registro de algo que no se puede usar con forma desconocida")
                otros[g["registro"]] = g.get("sha256_registro")
    cuentan = []
    for r in registros:
        if not isinstance(r, dict) or set(r) != {"capturado_utc", "registro", "sha256_registro",
                                                 "anclaje_registro", "columna", "guardo"}:
            raise ErrorPaquete("un registro de la hoja con forma desconocida")
        col = columnas[_lugar(r.get("columna"), len(columnas), "una columna")]
        if col.get("tipo") != "planilla":
            raise ErrorPaquete("un registro de la hoja no esta en una columna de planilla")
        clave, sha = r.get("registro"), r.get("sha256_registro")
        if not isinstance(clave, str) or not FORMA_REGISTRO.fullmatch(clave) \
                or not isinstance(sha, str) or not SHA.match(sha) \
                or not isinstance(r.get("guardo"), bool):
            raise ErrorPaquete("un registro de la hoja no trae bien su nombre, su huella o si guardo")
        de_columna = caps[col["captura"]]
        cuentan.append({
            "rotulo": "registro de la " + _rotulo(r.get("capturado_utc")),
            "clave": clave, "sha256": sha, "anclaje": r.get("anclaje_registro"),
            # lo que controlar_registro necesita para ver que dice lo que dice la hoja
            "como_captura": {"rotulo": "registro de la " + _rotulo(r.get("capturado_utc")),
                             "objeto": de_columna.get("objeto"),
                             "sha256_objeto": de_columna.get("sha256_objeto"),
                             "capturado_utc": r["capturado_utc"],
                             "planilla": {"guardada_en_esta_captura": r["guardo"]},
                             "registro": {"url": (de_columna.get("registro") or {}).get("url")}}})
    if len({r["clave"] for r in cuentan}) != len(cuentan) or len(cuentan) < 2 \
            or tramo.get("capturas_validas") != len(cuentan):
        raise ErrorPaquete("los registros de la hoja se repiten o no son los que dice su cuenta")
    # Las dos puntas del tramo salen de los registros: de ellas dependen la
    # ventana de "los demas" y el sello que cierra.
    horas = [_utc(x["como_captura"]["capturado_utc"]) for x in cuentan]
    if horas != sorted(set(horas)) \
            or cuentan[0]["clave"] != (primera.get("registro") or {}).get("objeto") \
            or cuentan[-1]["clave"] != (ultima.get("registro") or {}).get("objeto") \
            or horas[0] != _utc(primera["capturado_utc"]) \
            or horas[-1] != _utc(ultima["capturado_utc"]) \
            or any(_utc(c["capturado_utc"]) > horas[-1] for c in caps):
        raise ErrorPaquete("los registros de la hoja no van, en orden, de su primera a su "
                           "ultima captura")
    for clave in otros:
        if clave in {x["clave"] for x in cuentan}:
            raise ErrorPaquete("la hoja cuenta un registro que tambien nombra como algo que no "
                               "se puede usar")
    return caps, cuentan, primera, ultima, otros


def pedidos_del_tramo(leidos, h_primera, h_ultima, propios):
    """{clave: sha256} de los DEMAS registros de descarga que pueden caer en el
    tramo. La regla esta en el encabezado: la ventanilla usa la misma."""
    pedidos = {}
    for a in leidos:
        for clave, sha, subida in a["objetos"]:
            m = FORMA_REGISTRO.fullmatch(clave)
            hora = _hora_de_nombre(m) if m else None
            if hora is not None and hora <= h_ultima and subida + HOLGURA >= h_primera \
                    and clave not in propios:
                pedidos[clave] = sha
    return pedidos


def _entrada(clave, datos):
    """(que, hora, objeto) de un registro de descarga, leido como lo lee el
    indice del INDEC. que: "no_pidio" (no trae entrada de este archivo),
    "fallida" (la entrada trae un error), "captura", o "roto" (no se lee, o sus
    horas no cierran)."""
    try:
        man = json.loads(datos.decode("utf-8"))
        filas = [e for e in man["entradas"] if e.get("archivo") == ARCHIVO]
        adentro = _utc(man["capturado_utc"])
        nombre = _hora_de_nombre(FORMA_REGISTRO.fullmatch(clave))
        if not filas:
            return "no_pidio", None, None
        hora = _utc(filas[0].get("capturado_utc")) if len(filas) == 1 else None
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError):
        return "roto", None, None
    if hora is None or nombre is None or adentro != nombre \
            or not nombre <= hora <= nombre + MAX_CORRIDA:
        return "roto", None, None
    objeto = filas[0].get("objeto")
    return ("fallida" if filas[0].get("error") else "captura"), hora, \
        (objeto if isinstance(objeto, str) else None)


def pruebas_ediciones(s3, bucket, hoja, sellos, raiz):
    """(archivos, sellos, cuenta) del paquete de la hoja de versiones."""
    caps, cuentan, primera, ultima, otros = leer_hoja(hoja)
    crudos, dias, citados, dichos, ancla = {}, set(), set(), set(), {}

    def traer(clave, sha, dia, anclaje, r):
        if not (isinstance(clave, str) and clave.startswith(PREFIJO_INDEC)):
            raise ErrorPaquete(f"{r}: no es un objeto de la boveda del INDEC")
        if not dia:
            raise ErrorPaquete(f"{r}: todavia no tiene sello (pieza 7: no se emite sin sello)")
        if not isinstance(dia, str):
            raise ErrorPaquete(f"{r}: la hoja no trae bien el dia de su sello")
        if dia not in sellos or not sellos[dia][1]:
            raise ErrorPaquete(f"{r}: no encuentro sellos/{dia}.json con cabeza boveda")
        if not os.path.exists(os.path.join(raiz, "sellos", f"{dia}.json.ots")):
            raise ErrorPaquete(f"{r}: el sello del {dia} todavia no tiene su .ots")
        if not isinstance(anclaje, str):
            raise ErrorPaquete(f"{r}: la hoja no dice que anclaje lo lista")
        if clave not in crudos:
            crudos[clave] = _leer(s3, bucket, clave)
        if _sha(crudos[clave]) != sha:
            raise ErrorPaquete(f"{r}: el objeto de R2 no da el sha de la hoja")
        dias.add(dia)
        citados.add(anclaje)
        dichos.add((anclaje, dia))
        ancla[clave] = anclaje

    # 1. Las capturas que la hoja nombra: planilla y registro
    for cap in caps:
        for que, clave, sha in objetos_de(cap):
            r = f"{cap['rotulo']}, {que}"
            traer(clave, sha, cap[que]["dia_de_sello"], cap[que]["anclaje"], r)
            if que == "registro":
                texto = crudos[clave].decode("utf-8")
                _controlar_interno(texto, r)
                controlar_registro(texto, cap)
    nombrados = set(crudos)
    # 2. El registro de cada captura que la hoja cuenta
    for x in cuentan:
        if x["clave"] in nombrados:      # el de una captura que la hoja nombra: ya esta
            if _sha(crudos[x["clave"]]) != x["sha256"] or ancla[x["clave"]] != x["anclaje"]:
                raise ErrorPaquete(f"{x['rotulo']}: la hoja le da dos huellas o dos anclajes")
        else:                            # 23.124-B: sin sello propio
            if not isinstance(x["anclaje"], str):
                raise ErrorPaquete(f"{x['rotulo']}: la hoja no dice que anclaje lo lista")
            crudos[x["clave"]] = _leer(s3, bucket, x["clave"])
            if _sha(crudos[x["clave"]]) != x["sha256"]:
                raise ErrorPaquete(f"{x['rotulo']}: el objeto de R2 no da el sha de la hoja")
            citados.add(x["anclaje"])
        texto = crudos[x["clave"]].decode("utf-8")
        _controlar_interno(texto, x["rotulo"])
        controlar_registro(texto, x["como_captura"])
        if _entrada(x["clave"], crudos[x["clave"]])[0] != "captura":
            raise ErrorPaquete(f"{x['rotulo']}: el registro no es el de una captura valida "
                               "(trae un error, o sus horas no cierran)")

    # 3. La cadena entera, hasta el sello que cierra (como en "primera version")
    del AVISOS[:]
    todos = cadena_entera(anclajes_del_tramo(s3, bucket, None,
                                             datetime.max.replace(tzinfo=timezone.utc)), sellos)
    lugar = {clave: i for i, (_, clave, _) in enumerate(todos)}
    if any(a not in lugar for a in citados):
        raise ErrorPaquete("la hoja cita un anclaje que no esta en la cadena sellada")
    # El sello que la hoja le da a cada cosa es el PRIMERO que cubre su anclaje
    # (indice.dia_de_sello): ni uno anterior, ni uno posterior.
    con_cabeza = [(f, _utc(sellos[f][1]["capturado_en"])) for f in sorted(sellos) if sellos[f][1]]
    for anclaje, dia in dichos:
        gen = todos[lugar[anclaje]][0]
        if next((f for f, t in con_cabeza if t >= gen), None) != dia:
            raise ErrorPaquete("un sello que dice la hoja no es el primero que cubre su anclaje")
    h_primera, h_ultima = _utc(primera["capturado_utc"]), _utc(ultima["capturado_utc"])
    limite, cerrado = h_ultima + MAX_CORRIDA + HOLGURA, False
    for gen, _, texto in todos[max(lugar[a] for a in citados):]:
        leido = _anclaje_leido(texto)
        if leido and leido["hasta"] >= limite:
            cierra = next((f for f in sorted(sellos) if sellos[f][1]
                           and _utc(sellos[f][1]["capturado_en"]) >= gen), None)
            if cierra and not os.path.exists(os.path.join(raiz, "sellos", f"{cierra}.json.ots")):
                AVISOS.append(f"el sello del {cierra}, que cierra la cadena, todavia no tiene "
                              "su .ots: no viaja")
            elif cierra:
                dias.add(cierra)
                cerrado = True
            break
    if not cerrado:
        AVISOS.append("todavia no hay un sello que cierre la cadena despues de la ultima captura: "
                      "con este paquete no se puede comprobar que no hubo otras")

    usados, previo, previo_t = {}, None, None
    for dia in sorted(dias):
        cab = sellos[dia][1]
        cab_t = _utc(cab["capturado_en"])
        if previo_t is not None and cab_t <= previo_t:
            raise ErrorPaquete(f"el sello del {dia} no sigue al anterior del paquete")
        pasos = [{"clave": clave, "texto": texto} for gen, clave, texto in todos
                 if (previo_t is None or gen > previo_t) and gen <= cab_t]
        for p in pasos:
            _controlar_interno(p["texto"], f"el anclaje {p['clave']}")
        if encadenar(previo, pasos) != cab["hash_cadena"]:
            raise ErrorPaquete("la cadena recalculada no llega a la cabeza boveda del sello "
                               f"del {dia}")
        usados[dia] = {**sello_y_ots(dia, sellos, raiz), "cadena": {"previo": previo, "pasos": pasos}}
        previo, previo_t = cab["hash_cadena"], cab_t
    for cap in caps:
        for que, clave, sha in objetos_de(cap):
            dia = cap[que]["dia_de_sello"]
            controlar_listado(usados[dia]["cadena"]["pasos"], cap[que]["anclaje"], dia, clave, sha,
                              f"{cap['rotulo']}, {que}")
    # Cada registro que la hoja cuenta, listado con su huella en un anclaje de
    # la cadena del paquete (23.124-B)
    de_que_sello = {p["clave"]: dia for dia in usados for p in usados[dia]["cadena"]["pasos"]}
    for x in cuentan:
        dia = de_que_sello.get(x["anclaje"])
        if dia is None:
            raise ErrorPaquete(f"{x['rotulo']}: su anclaje no esta en la cadena del paquete")
        controlar_listado(usados[dia]["cadena"]["pasos"], x["anclaje"], dia, x["clave"],
                          x["sha256"], x["rotulo"])

    # 4. Los demas registros que pueden caer en el tramo
    leidos = [x for x in (_anclaje_leido(p["texto"]) for d in sorted(usados)
                          for p in usados[d]["cadena"]["pasos"]) if x]
    demas, fallidas, de_otros = 0, 0, set()
    pedidos = pedidos_del_tramo(leidos, h_primera, h_ultima, set(crudos))
    if any(clave not in pedidos for clave in otros):
        raise ErrorPaquete("la hoja nombra, en algo que no se puede usar, un registro que ningun "
                           "anclaje del paquete lista en el tramo")
    for clave, sha in sorted(pedidos.items()):
        if otros.get(clave) not in (None, sha):
            raise ErrorPaquete("un registro de algo que no se puede usar no da la huella de la hoja")
        datos = _leer(s3, bucket, clave)
        if _sha(datos) != sha:
            raise ErrorPaquete("un archivo de la boveda no da el sha que lista su anclaje")
        que, hora, objeto = _entrada(clave, datos)
        if clave in otros:                      # a. lo nombra la hoja (T16)
            if objeto:
                de_otros.add(objeto)
        elif que == "no_pidio":                 # b. esa corrida no fue a buscar este archivo
            pass
        elif que != "roto" and not h_primera <= hora <= h_ultima:
            pass                                # c. su descarga cae fuera del tramo
        elif que == "fallida":                  # d. una descarga fallida del tramo
            fallidas += 1
        else:
            raise ErrorPaquete("en el tramo hay un registro de descarga de este archivo que la "
                               f"hoja no cuenta ni nombra: {clave}")
        try:
            _controlar_interno(datos.decode("utf-8"), "un registro de descarga")
        except (ErrorPaquete, UnicodeDecodeError):
            AVISOS.append("un registro del tramo no puede viajar en un paquete publico y queda "
                          f"afuera: {clave}")
            continue
        crudos[clave] = datos
        demas += 1
    if fallidas != hoja["tramo"].get("descargas_fallidas"):
        raise ErrorPaquete(f"en el tramo hay {fallidas} descargas fallidas y la hoja no dice eso")

    # 5. Las planillas guardadas en el tramo (la regla esta en el encabezado)
    planillas = [caps[c["captura"]]["objeto"] for c in hoja["columnas"] if c.get("tipo") == "planilla"]
    sueltas = {c.get("objeto") for c in hoja["columnas"]
               if c.get("tipo") != "planilla" and isinstance(c.get("objeto"), str)}
    m0 = FORMA_PLANILLA.fullmatch(planillas[0]) if planillas else None
    h0 = _hora_de_nombre(m0) if m0 else None
    if h0 is None:
        raise ErrorPaquete("la planilla de la primera columna no tiene la forma conocida")
    listadas = set()
    for a in leidos:
        for clave, _, _ in a["objetos"]:
            m = FORMA_PLANILLA.fullmatch(clave)
            if m:
                listadas.add(clave)
                hora = _hora_de_nombre(m)
                if (hora is None or h0 < hora <= h_ultima) \
                        and clave not in sueltas and clave not in de_otros \
                        and clave not in planillas:
                    raise ErrorPaquete("en el tramo hay una planilla guardada que la hoja no "
                                       f"muestra ni nombra: {clave}")
    if any(clave not in listadas for clave in sueltas):
        raise ErrorPaquete("la hoja nombra, como algo que no se puede usar, una planilla que "
                           "ningun anclaje del paquete lista")
    cuenta = {"nombrados": len(nombrados), "cuentan": len(cuentan), "demas": demas,
              "fallidas": fallidas,
              "nombrados_sin_contar": len({k for k in nombrados if FORMA_REGISTRO.fullmatch(k)}
                                          - {x["clave"] for x in cuentan})}
    return {k: base64.b64encode(b).decode("ascii") for k, b in crudos.items()}, usados, cuenta


def armar_paquete(s3, bucket, texto_hoja, raiz):
    hoja = json.loads(texto_hoja)
    _controlar_interno(texto_hoja, "la hoja")
    archivos, usados, cuenta = pruebas_ediciones(s3, bucket, hoja, leer_sellos(raiz), raiz)
    return {"esquema": ESQUEMA_INDEC, "hoja": texto_hoja, "hoja_sha256": _sha_texto(texto_hoja),
            "archivos": archivos, "sellos": usados}, cuenta


def main(argv):
    args = {}
    for a in argv:
        if a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            args[k] = v.strip()
    print("=" * 66)
    print("  GUARISMO — Motor · el paquete de la hoja de versiones · SOLO LECTURA")
    print("=" * 66)
    if not args.get("hoja") or not args.get("salida"):
        print("✗ parametros: --hoja=PRUEBA-hoja.json --salida=PRUEBA-paquete.json")
        return 2
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
        with open(args["hoja"], "rb") as f:
            texto_hoja = f.read().decode("utf-8")
        paquete, cuenta = armar_paquete(s3, bucket, texto_hoja, args.get("raiz") or RAIZ_REPO)
        datos = _canon(paquete).encode("utf-8")
    except ErrorPaquete as e:  # texto nuestro: sin datos del almacen
        print(f"✗ no sale paquete: {type(e).__name__}: {e}")
        return 1
    except Exception as e:  # R2 caido, credencial vencida, hoja ilegible
        # Solo el tipo: el texto de un error de red trae la direccion del
        # almacen, y el log es publico.
        print(f"✗ no sale paquete: {type(e).__name__}")
        return 1
    with open(args["salida"], "wb") as f:
        f.write(datos)
    peso = {k: len(base64.b64decode(v)) for k, v in paquete["archivos"].items()}
    planillas = [k for k in peso if not FORMA_REGISTRO.fullmatch(k)]
    registros = [k for k in peso if FORMA_REGISTRO.fullmatch(k)]
    anclajes = [p["texto"] for s in paquete["sellos"].values() for p in s["cadena"]["pasos"]]
    print(f"   hoja: sha256 {paquete['hoja_sha256']}")
    print(f"   · planillas: {len(planillas)} · {sum(peso[k] for k in planillas)} bytes")
    for k in sorted(planillas):
        print(f"       {k} ({peso[k]} bytes)")
    print(f"   · registros de descarga: {len(registros)} · {sum(peso[k] for k in registros)} bytes")
    print(f"       de las capturas que la hoja cuenta: {cuenta['cuentan']}")
    print(f"       de capturas que la hoja nombra y no cuenta (quien guardo la primera "
          f"planilla): {cuenta['nombrados_sin_contar']}")
    print(f"       los demas del tramo (fallidas, parciales, lo que no se puede usar): "
          f"{cuenta['demas']} · de ellos, descargas fallidas del tramo: {cuenta['fallidas']}")
    print("       cruzados con la hoja: en el tramo no hay otro registro ni otra planilla "
          "de este archivo")
    print(f"   · anclajes: {len(anclajes)} · {sum(len(a.encode('utf-8')) for a in anclajes)} bytes")
    print(f"   · sellos: {len(paquete['sellos'])}, del {min(paquete['sellos'])} al "
          f"{max(paquete['sellos'])} · cada cadena cierra con la cabeza boveda de su sello")
    for aviso in AVISOS:
        print(f"   ⚠ {aviso}")
    print(f"   paquete: {len(datos)} bytes en {args['salida']}")
    print("   LA VENTANILLA PUBLICADA TODAVIA NO COMPRUEBA ESTE PAQUETE: es de prueba.")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
