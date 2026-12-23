#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/paquete.py — PIEZA 5 DEL MOTOR (1 de 2): el paquete de prueba. SOLO LECTURA.

POR QUE EXISTE (consulta 23.19 -> A, ajustada por Fredjug: "listo y con moño")
    La ventanilla publica tiene que poder comprobar una hoja SIN entrar a la
    boveda: guarismo-crudo NO es de lectura publica (23.3-A, verificado el
    21-nov-2026) y asi tiene que seguir. Entonces la prueba viaja con la hoja.

    El paquete junta, para cada captura de la hoja que trae un valor:
      · el archivo capturado, entero (los bytes del .ndjson.gz de R2)
      · el anclaje que lo lista, y los anclajes que siguen hasta el sello
        (el texto exacto que esta en R2)
      · el hash_cadena previo, para recalcular la cadena boveda
      · el sello del dia (sellos/AAAA-MM-DD.json) y su .ots, tal como estan
        en el repo
    Con eso, cualquiera recalcula todo en su propia compu (motor/ventanilla/):
    el sha del archivo, el valor adentro, el anclaje, la cadena hasta la
    cabeza "boveda" del sello, y el sello en Bitcoin. No hace falta confiar en
    Guarismo ni en ningun servidor nuestro.

LA CADENA, TAL COMO LA ESCRIBE anclar_boveda.py (verificado en el codigo)
    texto_anclaje  = _canon(anclaje) + "\\n"            (los bytes de R2)
    sha256_anclaje = sha256(texto_anclaje)
    contenido      = _canon({guarismo: "anclaje de la bóveda", tipo, anclaje
                             (la clave), sha256_anclaje, n_objetos,
                             bytes_total, desde, hasta, run_id, commit})
    hash_contenido = sha256(contenido)
    hash_cadena    = sha256((hash_cadena_previo or "") + hash_contenido)
    La fila usa generado_utc del anclaje como capturado_en, y el sello copia
    ese capturado_en en su cabeza "boveda". Todos los campos del contenido
    salen del anclaje mismo: la fila se reconstruye sin leer Supabase.

    El sello de la hoja es el PRIMERO cuya cabeza boveda es de ese anclaje o
    posterior (indice.dia_de_sello). Puede haber mas de un anclaje entre el
    sello anterior y ese: el paquete lleva todos, en orden. Si la cadena
    recalculada no llega a la cabeza del sello, NO sale paquete.

LAS SERIES DEL EXCEL DEL INDEC: guarismo.paquete/2 (23.65-A, 16-dic-2026)
    Ahi cada captura se prueba con dos objetos, la planilla guardada y el
    registro de la descarga de ese dia (el manifiesto), y cada uno tiene su
    anclaje y su sello. El paquete/2 lleva:
      archivos  {clave: los bytes de cada planilla y de cada registro, base64}
      sellos    {dia: el sello, su .ots y la cadena de anclajes que llega a el}
    Que planilla, que registro y que sellos usa cada captura lo dice la hoja,
    y solo la hoja: el paquete no lo repite, para que no pueda decir otra cosa.
    Tampoco va nada repetido ni de mas: dos capturas con la misma planilla, o
    dos objetos con el mismo sello, los comparten, y no hay archivo ni sello
    que ninguna captura use. El registro va entero: no se le puede sacar
    nada sin cambiarle la huella. Por eso, antes de armar el paquete, se
    controla que ni el registro ni los anclajes traigan la direccion del
    almacen, el numero de cuenta o sus claves (medido el 16-dic: los 126 registros y los 64
    anclajes que habia estaban limpios).
    Las series de datos.gob siguen en guarismo.paquete/1, sin ningun cambio.

LA HOJA DE "PRIMERA VERSION" (guarismo.hoja/2, 23-dic-2026)
    Tambien viaja en un guarismo.paquete/2, armado igual: todas las capturas
    que la hoja nombra llevan su planilla y su registro. Esa hoja no trae
    "resultado" ni "rotulo" por captura: aca cada una se nombra por su fecha y
    hora. Sin capturas (ningun mes figura), el paquete lleva solo la hoja.
    LA PRUEBA DE CONTINUIDAD (23.88-A; 23.92-A, 23-dic-2026). Para que la
    ventanilla pueda comprobar que entre la captura anterior y la primera no
    hubo otra, y que el mes no figuraba antes, el paquete de esta hoja trae:
      · la cadena de anclajes ENTERA, una sola vez: los sellos van en orden y
        la cadena de cada uno arranca donde cerro la del anterior del paquete
        (el primero, desde el principio: previo null). Son los sellos de las
        capturas mas, si ya existe, el que cierra: el primero que cubre un
        anclaje que llega hasta 6 horas y 15 minutos despues de la ultima
        captura (una corrida que arranco antes pudo subir su registro despues).
      · por cada mes con primera version, las planillas de la serie guardadas
        antes de la captura anterior, y los registros de descarga que pueden
        caer entre las dos capturas. La regla es la misma que usa la ventanilla
        (pedidosDeMes en verificar.mjs), y la ventanilla rechaza lo que sobre.
    Por eso, para esta hoja, si viajan un sello y archivos que ninguna captura
    usa: los comprueba la prueba de continuidad.
    El paquete crece con el archivo: unos 15 objetos listados por dia y una
    planilla por edicion (medido el 23-dic-2026: unos 3 MB por año).
    Un anclaje que quedo escrito en la boveda pero no entro en la cadena
    (anclar_boveda.py: "el anclaje quedo en R2 pero la fila NO se inserto") se
    deja afuera: en cada tramo entre dos sellos publicados se busca la cadena
    que llega a la cabeza, sacando de a un anclaje si con todos no llega.
    Lo que no puede viajar no frena el paquete: un registro del medio que trae
    un dato interno del almacen (el texto de un error, por ejemplo) o que no
    es texto, y el sello que cierra si todavia no tiene su .ots, se dejan
    afuera y se avisa en el log. La ventanilla dice entonces que esa parte no
    se puede comprobar con el paquete.
    LO QUE EL PAQUETE NO PUEDE PROBAR: lo que ningun anclaje lista (23.66), y
    la captura "que no se puede usar" de un mes sin primera version demostrada.
    DIFERENCIA CONOCIDA CON LA VENTANILLA: una planilla guardada sin registro,
    anterior a la captura anterior, que ya traia el mes. motor/primera.py no la
    mira y emite la hoja; la ventanilla la lee y da NO_COMPROBADA (este
    workflow sale en rojo). Falta alinear primera.py.

QUE NO HACE
    No escribe en R2, ni en Supabase, ni en el repo. Lleva solo R2_* (lectura).
    No publica el paquete: eso es la pieza 7 (enero, con SI explicito), en un
    deposito publico aparte que guarda solo paquetes de hojas emitidas.

USO
    python motor/paquete.py --hoja=hoja.json --salida=paquete.json

CODIGOS DE SALIDA
    0  paquete armado
    1  no se pudo leer R2 o la hoja, o algo no cierra: no sale paquete
    2  parametros invalidos o faltan credenciales
"""

import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indice import (BUCKET_DEFAULT, PREFIJO_ANCLAJES, RAIZ_REPO,  # noqa: E402
                    _leer, _utc, cliente_r2, listar)
from hoja import PLANTILLA_INDEC  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

ESQUEMA = "guarismo.paquete/1"
ESQUEMA_INDEC = "guarismo.paquete/2"
INTERNO = re.compile(r"cloudflarestorage|x-amz-|awsaccesskeyid", re.IGNORECASE)
CON_ARCHIVO = ("VALOR", "VACIO", "PERIODO_FUERA")
# La hoja de "primera version" (motor/hoja_primera.py). Van escritos aca y no
# importados: este archivo tiene que andar aunque ese no este.
HOJA_PRIMERA = ("guarismo.hoja/2", "plantilla-primera-2026-12-23a")
# La prueba de continuidad. Los mismos numeros y las mismas formas que
# motor/ventanilla/verificar.mjs (MAX_CORRIDA_MS, SUBIDA_ANTES_MS,
# FORMA_REGISTRO, FORMA_PLANILLA): si cambian aca, cambian alla.
MAX_CORRIDA = timedelta(hours=6)
HOLGURA = timedelta(minutes=15)
FORMA_REGISTRO = re.compile(r"boveda/indec/manifiestos/\d{4}/\d{2}/manifiesto_(\d{8}T\d{6}Z)_[^/]+\.json", re.ASCII)
FORMA_PLANILLA = re.compile(r"boveda/indec/\d{4}/\d{2}/emae_mensual_(\d{8}T\d{6}Z)[^/]*\.xls", re.ASCII)
HORA_ANCLAJE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\+00:00|Z)", re.ASCII)
AVISOS = []     # lo que el paquete de "primera version" dejo afuera, para el log
HORA_ARG = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} ART$")
PREFIJO_INDEC = "boveda/indec/"


class ErrorPaquete(Exception):
    """Algo no cierra. No sale paquete."""


def _canon(obj):
    """Identico a anclar_boveda._canon y al sellador."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str)


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _sha_texto(s):
    return _sha(s.encode("utf-8"))


def contenido_de_fila(clave, texto_anclaje):
    """La fila de guarismo_historico que anclar_boveda.py inserta por este
    anclaje, reconstruida desde el anclaje (mismo codigo, mismos campos)."""
    a = json.loads(texto_anclaje)
    return _canon({
        "guarismo": "anclaje de la bóveda",
        "tipo": a["tipo"],
        "anclaje": clave,
        "sha256_anclaje": _sha_texto(texto_anclaje),
        "n_objetos": a["n_objetos"],
        "bytes_total": a["bytes_total"],
        "desde": a["desde"],
        "hasta": a["hasta"],
        "run_id": a["run_id"],
        "commit": a["commit"],
    })


def encadenar(previo, pasos):
    """hash_cadena despues de aplicar, en orden, los anclajes de `pasos`."""
    h = previo
    for p in pasos:
        h = _sha_texto((h or "") + _sha_texto(contenido_de_fila(p["clave"], p["texto"])))
    return h


def leer_sellos(raiz):
    """{fecha: (texto, cabeza_boveda)} de sellos/AAAA-MM-DD.json."""
    carpeta = os.path.join(raiz, "sellos")
    out = {}
    for nombre in sorted(os.listdir(carpeta)):
        if len(nombre) != 15 or not nombre.endswith(".json"):
            continue
        with open(os.path.join(carpeta, nombre), "rb") as f:
            crudo = f.read()
        s = json.loads(crudo.decode("utf-8"))
        out[nombre[:10]] = (crudo, (s.get("cabezas") or {}).get("boveda"))
    return out


def anclajes_del_tramo(s3, bucket, desde, hasta, memo=None):
    """[(generado_utc, clave, texto)] de los anclajes con generado_utc en
    (desde, hasta], en orden. desde=None: desde el principio.
    `memo` (un dict vacio la primera vez): para bajar los anclajes de R2 una
    sola vez cuando un paquete arma varias cadenas."""
    memo = {} if memo is None else memo
    if "anclajes" not in memo:
        todos = []
        for clave in sorted(c for c in listar(s3, bucket, PREFIJO_ANCLAJES) if c.endswith(".json")):
            texto = _leer(s3, bucket, clave).decode("utf-8")
            gen = _utc(json.loads(texto).get("generado_utc"))
            if gen is None:
                raise ErrorPaquete(f"anclaje sin generado_utc: {clave}")
            todos.append((gen, clave, texto))
        memo["anclajes"] = todos
    tramo = [a for a in memo["anclajes"] if (desde is None or a[0] > desde) and a[0] <= hasta]
    tramo.sort()
    return tramo


def cadena_del_sello(s3, bucket, dia, sellos, rot, memo=None):
    """(previo, pasos) de la cadena boveda que llega a la cabeza del sello de
    `dia`. Si la cadena recalculada no llega, ErrorPaquete."""
    if dia not in sellos or not sellos[dia][1]:
        raise ErrorPaquete(f"{rot}: no encuentro sellos/{dia}.json con cabeza boveda")
    cab = sellos[dia][1]
    cab_t = _utc(cab["capturado_en"])

    # El sello anterior con una cabeza boveda MAS VIEJA da el hash_cadena previo.
    previo, previo_t = None, None
    for fecha in sorted(f for f in sellos if f < dia):
        c = sellos[fecha][1]
        if c and _utc(c["capturado_en"]) < cab_t:
            previo, previo_t = c["hash_cadena"], _utc(c["capturado_en"])

    tramo = anclajes_del_tramo(s3, bucket, previo_t, cab_t, memo)
    pasos = [{"clave": clave, "texto": texto} for _, clave, texto in tramo]
    if encadenar(previo, pasos) != cab["hash_cadena"]:
        raise ErrorPaquete(f"{rot}: la cadena recalculada no llega a la cabeza boveda "
                           f"del sello del {dia}")
    return previo, pasos


def controlar_listado(pasos, anclaje, dia, clave, sha, rot):
    """El anclaje esta en la cadena de ese sello y lista el objeto con su sha."""
    anc = next((p for p in pasos if p["clave"] == anclaje), None)
    if anc is None:
        raise ErrorPaquete(f"{rot}: el anclaje {anclaje} no esta entre el sello "
                           f"anterior y el del {dia}")
    listado = {o.get("clave"): o.get("sha256") for o in json.loads(anc["texto"]).get("objetos") or []}
    if listado.get(clave) != sha:
        raise ErrorPaquete(f"{rot}: el anclaje no lista el objeto con su sha")


def sello_y_ots(dia, sellos, raiz):
    with open(os.path.join(raiz, "sellos", f"{dia}.json.ots"), "rb") as f:
        ots = f.read()
    return {"dia": dia, "archivo": f"sellos/{dia}.json",
            "json": sellos[dia][0].decode("utf-8"),
            "ots_base64": base64.b64encode(ots).decode("ascii")}


def prueba_de_captura(s3, bucket, cap, sellos, raiz):
    """Todo lo que hace falta para comprobar UNA captura de la hoja."""
    rot = cap["rotulo"]
    datos = _leer(s3, bucket, cap["objeto"])
    if _sha(datos) != cap["sha256_objeto"]:
        raise ErrorPaquete(f"{rot}: el objeto de R2 no da el sha de la hoja")
    dia = cap.get("dia_de_sello")
    if not dia:
        raise ErrorPaquete(f"{rot}: la captura todavia no tiene sello (pieza 7: no se emite sin sello)")
    previo, pasos = cadena_del_sello(s3, bucket, dia, sellos, rot)
    controlar_listado(pasos, cap["anclaje"], dia, cap["objeto"], cap["sha256_objeto"], rot)
    return {
        "rotulo": rot,
        "objeto": {"clave": cap["objeto"], "sha256": cap["sha256_objeto"],
                   "bytes": len(datos), "gz_base64": base64.b64encode(datos).decode("ascii")},
        "cadena": {"previo": previo, "pasos": pasos},
        "sello": sello_y_ots(dia, sellos, raiz),
    }


def _controlar_interno(texto, que):
    """El paquete es publico: ni la direccion del almacen, ni el numero de
    cuenta, ni las claves pueden viajar adentro. (El nombre del bucket y los
    etag si: los anclajes los traen desde siempre.)"""
    host = urlsplit(os.getenv("R2_ENDPOINT") or "").hostname or ""
    propios = [host, host.split(".")[0] if host.endswith(".cloudflarestorage.com") else None,
               os.getenv("R2_ACCESS_KEY_ID"), os.getenv("R2_SECRET_ACCESS_KEY")]
    if INTERNO.search(texto) or any(p and p.lower() in texto.lower() for p in propios):
        raise ErrorPaquete(f"{que} trae un dato interno del almacen: no puede ir en un paquete publico")


def controlar_registro(texto, cap):
    """El registro dice, de esa planilla, lo mismo que la hoja."""
    rot, p, g = cap["rotulo"], cap["planilla"], cap["registro"]
    # El nombre de la planilla es "<archivo>_<sello>_<corrida>.xls".
    archivo = cap["objeto"].rsplit("/", 1)[-1].rsplit("_", 2)[0]
    filas = [e for e in json.loads(texto)["entradas"] if e.get("archivo") == archivo]
    if len(filas) != 1:
        raise ErrorPaquete(f"{rot}: el registro trae {len(filas)} entradas de {archivo}")
    f = filas[0]
    if (f.get("objeto"), f.get("sha256"), f.get("url"), f.get("cambio")) != (
            cap["objeto"], cap["sha256_objeto"], g["url"], p["guardada_en_esta_captura"]):
        raise ErrorPaquete(f"{rot}: el registro no dice lo mismo que la hoja")
    if _utc(f.get("capturado_utc")) != _utc(cap["capturado_utc"]):
        raise ErrorPaquete(f"{rot}: el registro dice otra hora de captura")


def objetos_de(cap):
    """[(que, clave, sha256)] de los dos objetos que prueban una captura."""
    return [("planilla", cap["objeto"], cap["sha256_objeto"]),
            ("registro", cap["registro"]["objeto"], cap["registro"]["sha256_objeto"])]


def capturas_con_prueba(hoja):
    """Las capturas de la hoja que llevan planilla y registro, con su rotulo."""
    if hoja.get("esquema") == HOJA_PRIMERA[0]:
        caps = hoja.get("capturas")
        if not isinstance(caps, list):
            raise ErrorPaquete("la hoja no trae su lista de capturas")
        out = []
        for c in caps:
            # El rotulo va al log, que es publico: solo una fecha y hora, y la cierta.
            arg = c.get("capturado_arg") if isinstance(c, dict) else None
            utc = c.get("capturado_utc") if isinstance(c, dict) else None
            t = _utc(utc) if isinstance(utc, str) and isinstance(arg, str) and HORA_ARG.match(arg) else None
            if t is None or (t - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M ART") != arg:
                raise ErrorPaquete("una captura de la hoja no trae bien su fecha y hora")
            out.append({**c, "rotulo": f"captura del {arg}"})
        # Los meses y las lineas del grafico nombran capturas por su lugar en la lista
        g = hoja.get("grafico") or {}
        lugares = [m.get(k) for m in hoja.get("meses") or [] for k in ("no_figuraba", "figura")
                   if isinstance(m, dict) and k in m]
        lugares += [x.get("captura") for x in (g.get("lineas") if isinstance(g, dict) else None) or []
                    if isinstance(x, dict)]
        if any(isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < len(out) for n in lugares):
            raise ErrorPaquete("la hoja nombra una captura que no esta en su lista")
        return out
    return [c for c in hoja["capturas"] if c.get("resultado") in CON_ARCHIVO]


def pruebas_indec(s3, bucket, caps, sellos, raiz):
    """(archivos, sellos) del paquete/2."""
    crudos, usados, memo = {}, {}, {}
    for cap in caps:
        for que, clave, sha in objetos_de(cap):
            prueba, r = cap[que], f"{cap['rotulo']}, {que}"
            if not (isinstance(clave, str) and clave.startswith(PREFIJO_INDEC)):
                raise ErrorPaquete(f"{r}: no es un objeto de la boveda del INDEC")
            dia = prueba["dia_de_sello"]
            if not dia:
                raise ErrorPaquete(f"{r}: todavia no tiene sello (pieza 7: no se emite sin sello)")
            if clave not in crudos:
                crudos[clave] = _leer(s3, bucket, clave)
            if _sha(crudos[clave]) != sha:
                raise ErrorPaquete(f"{r}: el objeto de R2 no da el sha de la hoja")
            if que == "registro":
                texto = crudos[clave].decode("utf-8")
                _controlar_interno(texto, r)
                controlar_registro(texto, cap)
            if dia not in usados:
                previo, pasos = cadena_del_sello(s3, bucket, dia, sellos, r, memo)
                for p in pasos:
                    _controlar_interno(p["texto"], f"el anclaje {p['clave']}")
                usados[dia] = {**sello_y_ots(dia, sellos, raiz),
                               "cadena": {"previo": previo, "pasos": pasos}}
            controlar_listado(usados[dia]["cadena"]["pasos"], prueba["anclaje"], dia, clave, sha, r)
    return {k: base64.b64encode(b).decode("ascii") for k, b in crudos.items()}, usados


def _hora_anclaje(t):
    """Una hora de un anclaje, con la forma exacta en que las escribe
    anclar_boveda.py. None si es otra cosa (como msDeAnclaje en la ventanilla)."""
    if not isinstance(t, str) or not HORA_ANCLAJE.fullmatch(t):
        return None
    try:
        return _utc(t)
    except ValueError:
        return None


def _hora_de_nombre(m):
    try:
        return datetime.strptime(m.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _anclaje_leido(texto):
    """{"hasta", "objetos": [(clave, sha256, subida)]} de un anclaje, o None si
    no tiene la forma conocida (como anclajeLeido en la ventanilla)."""
    try:
        j = json.loads(texto)
        objetos, hasta = j["objetos"], _hora_anclaje(j["hasta"])
        if (not isinstance(objetos, list) or isinstance(j["n_objetos"], bool) or len(objetos) != j["n_objetos"]
                or hasta is None or _hora_anclaje(j["generado_utc"]) is None
                or (j["desde"] is not None and _hora_anclaje(j["desde"]) is None)):
            return None
        out = []
        for o in objetos:
            subida = _hora_anclaje(o["last_modified"])
            if not isinstance(o["clave"], str) or not isinstance(o["sha256"], str) or subida is None:
                return None
            out.append((o["clave"], o["sha256"], subida))
        return {"hasta": hasta, "objetos": out}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def pedidos_de_primera(hoja, caps, leidos):
    """{clave: sha256} de lo que hay que traer ademas de las capturas, por cada
    mes con primera version. LA MISMA REGLA que pedidosDeMes en la ventanilla:
      · las planillas de la serie que arrancaron a guardarse antes de la
        captura anterior (para ver que el mes no figuraba en ninguna);
      · los registros de descarga que pueden caer entre las dos capturas (para
        ver si fueron otra captura, una descarga fallida o una corrida parcial).
    Solo nombres con la forma conocida, y solo de los anclajes del paquete."""
    pedidos = {}
    for m in hoja.get("meses") or []:
        if not isinstance(m, dict) or m.get("resultado") != "PRIMERA":
            continue
        h_a, h_b = (_utc(caps[m[k]]["capturado_utc"]) for k in ("no_figuraba", "figura"))
        for a in leidos:
            for clave, sha, subida in a["objetos"]:
                mp, mr = FORMA_PLANILLA.fullmatch(clave), FORMA_REGISTRO.fullmatch(clave)
                hora = _hora_de_nombre(mp or mr) if (mp or mr) else None
                if hora is None:
                    continue
                if (hora <= h_a) if mp else (hora <= h_b and subida + HOLGURA >= h_a):
                    pedidos[clave] = sha
    propios = {clave for c in caps for _, clave, _ in objetos_de(c)}
    return {k: v for k, v in pedidos.items() if k not in propios}


def cadena_entera(todos, sellos):
    """[(generado, clave, texto)] de los anclajes que ESTAN en la cadena, en
    orden, hasta la cabeza del ultimo sello publicado. `todos`: lo que hay en
    boveda/anclajes/. En cada tramo entre dos sellos, si con todos los
    anclajes no se llega a la cabeza, se prueba sacando de a uno: un anclaje
    escrito en la boveda cuya fila no entro en la cadena queda afuera."""
    cadena, previo, previo_t = [], None, None
    for fecha in sorted(sellos):
        cab = sellos[fecha][1]
        if not cab or cab["hash_cadena"] == previo:
            continue
        cab_t = _utc(cab["capturado_en"])
        if previo_t is not None and cab_t <= previo_t:
            raise ErrorPaquete(f"el sello del {fecha} no sigue al anterior")
        tramo = [a for a in todos if (previo_t is None or a[0] > previo_t) and a[0] <= cab_t]
        for sin in [None] + list(range(len(tramo))):
            elegidos = [a for i, a in enumerate(tramo) if i != sin]
            if encadenar(previo, [{"clave": c, "texto": t} for _, c, t in elegidos]) == cab["hash_cadena"]:
                if sin is not None:
                    AVISOS.append(f"un anclaje de la boveda no esta en la cadena y queda afuera: {tramo[sin][1]}")
                break
        else:
            raise ErrorPaquete(f"la cadena recalculada no llega a la cabeza boveda del sello del {fecha}")
        cadena.extend(elegidos)
        previo, previo_t = cab["hash_cadena"], cab_t
    return cadena


def pruebas_primera(s3, bucket, hoja, caps, sellos, raiz):
    """(archivos, sellos) del paquete de la hoja de "primera version": las
    capturas, como siempre, mas la cadena de anclajes entera y lo que pide la
    prueba de continuidad."""
    crudos, dias, citados = {}, set(), set()
    for cap in caps:
        for que, clave, sha in objetos_de(cap):
            prueba, r = cap[que], f"{cap['rotulo']}, {que}"
            if not (isinstance(clave, str) and clave.startswith(PREFIJO_INDEC)):
                raise ErrorPaquete(f"{r}: no es un objeto de la boveda del INDEC")
            dia = prueba["dia_de_sello"]
            if not dia:
                raise ErrorPaquete(f"{r}: todavia no tiene sello (pieza 7: no se emite sin sello)")
            if dia not in sellos or not sellos[dia][1]:
                raise ErrorPaquete(f"{r}: no encuentro sellos/{dia}.json con cabeza boveda")
            if clave not in crudos:
                crudos[clave] = _leer(s3, bucket, clave)
            if _sha(crudos[clave]) != sha:
                raise ErrorPaquete(f"{r}: el objeto de R2 no da el sha de la hoja")
            if que == "registro":
                texto = crudos[clave].decode("utf-8")
                _controlar_interno(texto, r)
                controlar_registro(texto, cap)
            dias.add(dia)
            citados.add(prueba["anclaje"])
    if not caps:
        return {}, {}

    # Todos los anclajes, en orden. El que cierra: el primero, del ultimo citado
    # en adelante, que llega hasta 6 h 15 min despues de la ultima captura.
    del AVISOS[:]
    todos = cadena_entera(anclajes_del_tramo(s3, bucket, None, datetime.max.replace(tzinfo=timezone.utc)), sellos)
    lugar = {clave: i for i, (_, clave, _) in enumerate(todos)}
    if any(a not in lugar for a in citados):
        raise ErrorPaquete("la hoja cita un anclaje que no esta en la cadena sellada")
    limite = max(_utc(c["capturado_utc"]) for c in caps) + MAX_CORRIDA + HOLGURA
    for gen, _, texto in todos[max(lugar[a] for a in citados):]:
        leido = _anclaje_leido(texto)
        if leido and leido["hasta"] >= limite:
            cierra = next((f for f in sorted(sellos) if sellos[f][1]
                           and _utc(sellos[f][1]["capturado_en"]) >= gen), None)
            if cierra and not os.path.exists(os.path.join(raiz, "sellos", f"{cierra}.json.ots")):
                AVISOS.append(f"el sello del {cierra}, que cierra la cadena, todavia no tiene su .ots: no viaja")
            elif cierra:
                dias.add(cierra)
            break

    # Las cadenas, una detras de la otra: cada una arranca donde cerro la anterior.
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
            raise ErrorPaquete(f"la cadena recalculada no llega a la cabeza boveda del sello del {dia}")
        usados[dia] = {**sello_y_ots(dia, sellos, raiz), "cadena": {"previo": previo, "pasos": pasos}}
        previo, previo_t = cab["hash_cadena"], cab_t
    for cap in caps:
        for que, clave, sha in objetos_de(cap):
            dia = cap[que]["dia_de_sello"]
            controlar_listado(usados[dia]["cadena"]["pasos"], cap[que]["anclaje"], dia, clave, sha,
                              f"{cap['rotulo']}, {que}")

    # Lo que pide la prueba de continuidad, con la huella que le da su anclaje.
    leidos = [x for x in (_anclaje_leido(p["texto"]) for d in sorted(usados)
                          for p in usados[d]["cadena"]["pasos"]) if x]
    for clave, sha in sorted(pedidos_de_primera(hoja, caps, leidos).items()):
        datos = _leer(s3, bucket, clave)
        if _sha(datos) != sha:
            raise ErrorPaquete("un archivo de la boveda no da el sha que lista su anclaje")
        if FORMA_REGISTRO.fullmatch(clave):
            # El paquete es publico. Un registro que no puede viajar no frena el
            # paquete: sin el, la ventanilla dice que esa parte no se puede comprobar.
            try:
                _controlar_interno(datos.decode("utf-8"), "un registro de descarga")
            except (ErrorPaquete, UnicodeDecodeError):
                AVISOS.append(f"un registro del medio no puede viajar en un paquete publico y queda afuera: {clave}")
                continue
        crudos[clave] = datos
    return {k: base64.b64encode(b).decode("ascii") for k, b in crudos.items()}, usados


def armar_paquete(s3, bucket, texto_hoja, raiz):
    hoja = json.loads(texto_hoja)
    if not isinstance(hoja, dict):
        raise ErrorPaquete("la hoja no tiene el esquema guarismo.hoja/1")
    primera = (hoja.get("esquema"), hoja.get("plantilla")) == HOJA_PRIMERA
    if hoja.get("esquema") != "guarismo.hoja/1" and not primera:
        raise ErrorPaquete("la hoja no tiene un esquema y una plantilla que el paquete conozca")
    sellos = leer_sellos(raiz)
    if primera:
        archivos, usados = pruebas_primera(s3, bucket, hoja, capturas_con_prueba(hoja), sellos, raiz)
        return {"esquema": ESQUEMA_INDEC, "hoja": texto_hoja, "hoja_sha256": _sha_texto(texto_hoja),
                "archivos": archivos, "sellos": usados}
    if hoja.get("plantilla") == PLANTILLA_INDEC:
        archivos, usados = pruebas_indec(s3, bucket, capturas_con_prueba(hoja), sellos, raiz)
        return {"esquema": ESQUEMA_INDEC, "hoja": texto_hoja, "hoja_sha256": _sha_texto(texto_hoja),
                "archivos": archivos, "sellos": usados}
    capturas = [prueba_de_captura(s3, bucket, c, sellos, raiz)
                for c in hoja.get("capturas") or [] if c.get("resultado") in CON_ARCHIVO]
    return {
        "esquema": ESQUEMA,
        "hoja": texto_hoja,
        "hoja_sha256": _sha_texto(texto_hoja),
        "capturas": capturas,
    }


def main(argv):
    args = {}
    for a in argv:
        if a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            args[k] = v.strip()
    print("=" * 66)
    print("  GUARISMO — Motor · pieza 5 · el paquete de prueba · SOLO LECTURA")
    print("=" * 66)
    if not args.get("hoja") or not args.get("salida"):
        print("✗ parametros: --hoja=hoja.json --salida=paquete.json")
        return 2
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
        with open(args["hoja"], "rb") as f:
            texto_hoja = f.read().decode("utf-8")
        paquete = armar_paquete(s3, bucket, texto_hoja, args.get("raiz") or RAIZ_REPO)
    except ErrorPaquete as e:  # texto nuestro: sin datos del almacen
        print(f"✗ no sale paquete: {type(e).__name__}: {e}")
        return 1
    except Exception as e:  # R2 caido, credencial vencida, hoja ilegible
        # Solo el tipo: el texto de un error de red trae la direccion del
        # almacen (hay cortes que son OSError o ValueError), y el log es publico.
        print(f"✗ no sale paquete: {type(e).__name__}")
        return 1
    datos = _canon(paquete).encode("utf-8")
    with open(args["salida"], "wb") as f:
        f.write(datos)
    print(f"   hoja: sha256 {paquete['hoja_sha256']}")
    if paquete["esquema"] == ESQUEMA_INDEC:
        propios = set()
        for c in capturas_con_prueba(json.loads(texto_hoja)):
            for que, clave, _ in objetos_de(c):
                propios.add(clave)
                print(f"   · {c['rotulo']}, {que}: {clave} "
                      f"({len(base64.b64decode(paquete['archivos'][clave]))} bytes) · "
                      f"sello del {c[que]['dia_de_sello']}")
        for clave in sorted(set(paquete["archivos"]) - propios):
            print(f"   · para la prueba de continuidad: {clave} "
                  f"({len(base64.b64decode(paquete['archivos'][clave]))} bytes)")
        anclajes = [p["texto"] for s in paquete["sellos"].values() for p in s["cadena"]["pasos"]]
        if anclajes:
            print(f"   · anclajes: {len(anclajes)} · {sum(len(a.encode('utf-8')) for a in anclajes)} bytes")
        for aviso in AVISOS:
            print(f"   ⚠ {aviso}")
        for dia, s in sorted(paquete["sellos"].items()):
            print(f"   · sello del {dia}: {len(s['cadena']['pasos'])} anclaje(s) · "
                  f"la cadena cierra con la cabeza boveda")
    for c in paquete["capturas"] if paquete["esquema"] == ESQUEMA else []:
        print(f"   · {c['rotulo']}: {c['objeto']['clave']} ({c['objeto']['bytes']} bytes) · "
              f"{len(c['cadena']['pasos'])} anclaje(s) hasta el sello del {c['sello']['dia']} · "
              f"la cadena cierra con la cabeza boveda")
    if not (paquete["archivos"] if paquete["esquema"] == ESQUEMA_INDEC else paquete["capturas"]):
        print("   · ninguna captura con archivo: el paquete lleva solo la hoja")
    print(f"   paquete: {len(datos)} bytes en {args['salida']}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
