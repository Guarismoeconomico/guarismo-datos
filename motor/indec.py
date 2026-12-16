#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/indec.py — EL MOTOR APRENDE A LEER EL EXCEL DEL INDEC (paso 1 de 5).
SOLO LECTURA.

POR QUE (consultas 23.32-A y 23.58-A, 15-dic-2026)
    Hasta aca el motor leia el EMAE de datos.gob.ar, que es una copia fiel del
    INDEC pero llega tarde (la edicion de octubre, 23 dias despues). Para una
    prueba vale la fuente original: el Excel sh_emae_mensual_base2004.xls, que
    boveda_indec.py captura todos los dias con el nombre "emae_mensual".

    Este archivo hace dos cosas:
      1. LEE el .xls y saca la serie, con el numero completo de la celda.
      2. Arma el INDICE de capturas del INDEC, con la misma forma que
         motor/indice.py, para que el as-of lo pueda usar (paso 2).
    No toca motor/indice.py ni ninguna otra pieza: las importa.

LO QUE CAMBIA CONTRA datos.gob: DOS PRUEBAS EN VEZ DE UNA (23.65-A)
    datos.gob deja un snapshot entero por dia. boveda_indec.py no: baja el
    Excel todos los dias, pero lo guarda SOLO SI CAMBIO. Lo que deja en cada
    corrida es el MANIFIESTO, que dice que se bajo, a que hora, que sha256 dio
    y en que objeto esta guardado ese contenido. (Si en una corrida fallan
    TODAS las descargas no queda ni el manifiesto: ese dia no tiene captura.)

    Entonces "que mostraba el Excel el dia D" se prueba con dos objetos:
      · el MANIFIESTO del dia D   -> ese dia el archivo daba este sha256
      · el EXCEL guardado         -> este es el archivo que da ese sha256
    Cada uno con su propio anclaje y su propio dia de sello. La captura los
    lleva por separado: "constancia" (el manifiesto) y "guardado" (el Excel).

    "anclaje", "dia_de_sello" y "sello" de la captura son los del MAS TARDIO
    de los dos, y quedan vacios si a cualquiera le falta: una captura esta
    sellada recien cuando estan selladas sus dos pruebas. Nunca se muestra el
    sello viejo del Excel como si fuera el de la captura.

CONTROLES DE CADA CAPTURA (van en "integridad"; con uno solo mal, no se usa)
    · el Excel da el sha256 de su sidecar, el de su anclaje y el del manifiesto
    · el manifiesto da el sha256 de su anclaje (no tiene sidecar propio)
    · si ya hay un anclaje de mas de 24 horas despues, los dos tienen que
      estar anclados: lo que ningun anclaje lista no tiene quien lo respalde
    · la hora del nombre del manifiesto, la de adentro y la de la descarga
      tienen que cerrar entre si, y el Excel no puede ser posterior
    Un manifiesto que no se puede leer no frena el indice: ese dia queda con
    una captura que no se puede usar, y la corrida sale en rojo.

ESTADO DE CADA CAPTURA (los mismos nombres que indice.py)
    HUECO     el manifiesto registro un error al bajar o al guardar
    FALLIDA   hay captura, pero no sirve: el manifiesto no se puede leer, el
              Excel falta o no tiene la forma conocida, o la serie se achico
              contra las 7 capturas anteriores (la regla de indice.py, con la
              misma funcion)
    OK        todo lo demas
    Un manifiesto parcial (--fuente=...) que no pidio este archivo no es una
    captura ni un hueco: en esa corrida nadie lo fue a buscar.

    LIMITE CONOCIDO, igual que en indice.py: si el INDEC publicara una serie
    mas corta y la dejara puesta, sale FALLIDA hasta que la ventana se llena
    con la forma nueva (7 capturas), y despues OK.

EL LECTOR DEL .xls
    Propio y minimo (contenedor OLE2 + registros BIFF8), sin dependencias
    nuevas. Comparado el 15-dic-2026 contra xlrd sobre la edicion del 24-nov:
    1.941 celdas, cero diferencias. Probado sobre las cuatro ediciones que
    guarda la boveda (corrida 49616760504): las cuatro con la misma forma.

    FALLA RUIDOSO (ErrorXls). Nunca adivina: si el titulo, los encabezados, la
    cantidad de hojas o el orden de los meses no son los conocidos, si hay
    formulas, o si una celda de CUALQUIERA de las series no trae un numero, no
    sale ninguna serie de ese archivo. El dia que el INDEC cambie la planilla (una base
    nueva, por ejemplo) esto se pone en FALLIDA y se adapta a mano, a
    proposito.

USO
    python motor/indec.py                               # detalle del desestacionalizado
    python motor/indec.py --serie=indec_emae_original
    python motor/indec.py --salida=indice_indec.json    # ademas, el indice en JSON

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  indice armado (haya o no huecos: es informacion)
    1  no se pudo leer R2, no hay manifiestos, o algun control no cierra
    2  faltan variables de entorno o el --serie no existe
"""

import hashlib
import json
import math
import os
import re
import struct
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asof import _huella  # noqa: E402
from indice import (BUCKET_DEFAULT, RAIZ_REPO, VENTANA, _arg, _canon,  # noqa: E402
                    _estado, _iso, _leer, _utc, cliente_r2, dia_de_sello,
                    leer_anclajes, leer_sellos, listar)

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

PREFIJO_INDEC = "boveda/indec/"
MANIFIESTO = re.compile(r"^boveda/indec/manifiestos/\d{4}/\d{2}/manifiesto_(\d{8}T\d{6}Z)_[^/]+\.json$")
SELLO_NOMBRE = re.compile(r"_(\d{8}T\d{6}Z)[_.]")
SERIE_DEFAULT = "indec_emae_desest"
MAX_CORRIDA = timedelta(hours=6)        # del manifiesto a la descarga: el tope de un job de GitHub
MAX_SIN_ANCLAR = timedelta(hours=24)    # el anclaje corre todos los dias
HOST_R2 = re.compile(r"(?:https?://)?[\w.-]*r2\.cloudflarestorage\.com")

# Que columna de que archivo es cada serie. El encabezado se controla entero:
# una columna corrida de lugar no puede pasar por otra.
EMAE_MENSUAL = {
    "archivo": "emae_mensual",
    "hojas": ["Tabla"],
    "titulo": ("Estimador Mensual de Actividad Económica. Números índice, "
               "base 2004=100 y variaciones porcentuales"),
    "encabezado": ["Período", "", "Índice Serie Original 2004=100",
                   "Var % respecto a igual período del año anterior",
                   "Índice Serie Desestacionalizada 2004=100",
                   "Var % respecto al mes anterior",
                   "Índice Serie Tendencia-Ciclo 2004=100",
                   "Var % respecto al mes anterior"],
    "desde": "2004-01-01",
}
SERIES = {
    "indec_emae_original": (EMAE_MENSUAL, 2),
    "indec_emae_desest": (EMAE_MENSUAL, 4),
    "indec_emae_tendencia": (EMAE_MENSUAL, 6),
}
FILA_TITULO, FILA_ENCABEZADO, FILA_DATOS = 0, 2, 4      # contando desde 0
COL_ANIO, COL_MES = 0, 1
MESES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre")


class ErrorXls(Exception):
    """El Excel no tiene la forma conocida. Nunca se entrega un numero asi."""


# ---------------------------------------------------------------------------
# El lector del .xls
# ---------------------------------------------------------------------------

FIRMA = bytes.fromhex("d0cf11e0a1b11ae1")
FIN = 0xFFFFFFFA            # de aca para arriba, marcas de la FAT, no sectores


def _libro(b):
    """El flujo 'Workbook' del contenedor OLE2."""
    if b[:8] != FIRMA:
        raise ErrorXls("no es un .xls (firma OLE2)")
    u16 = lambda o: struct.unpack_from("<H", b, o)[0]  # noqa: E731
    u32 = lambda o: struct.unpack_from("<I", b, o)[0]  # noqa: E731
    ss = 1 << u16(30)
    if ss != 512 or u32(72) != 0:
        raise ErrorXls("contenedor con forma no prevista")

    def sector(n):
        s = b[(n + 1) * ss:(n + 2) * ss]
        if len(s) != ss:
            raise ErrorXls("archivo cortado")
        return s

    fat = []
    for i in range(109):
        x = u32(76 + 4 * i)
        if x < FIN:
            fat.extend(struct.unpack("<128I", sector(x)))

    def cadena(s):
        out, vistos = [], set()
        while s < FIN:
            if s in vistos or s >= len(fat):
                raise ErrorXls("cadena de sectores rota")
            vistos.add(s)
            out.append(sector(s))
            s = fat[s]
        return b"".join(out)

    directorio = cadena(u32(48))
    for i in range(0, len(directorio), 128):
        largo = struct.unpack_from("<H", directorio, i + 64)[0]
        nombre = directorio[i:i + max(0, largo - 2)].decode("utf-16-le", "replace")
        if nombre == "Workbook":
            ini, tam = struct.unpack_from("<II", directorio, i + 116)
            if tam < u32(56):
                raise ErrorXls("libro en el flujo chico: no previsto")
            datos = cadena(ini)[:tam]
            if len(datos) != tam:
                raise ErrorXls("libro cortado")
            return datos
    raise ErrorXls("no hay flujo Workbook")


def _rk(v):
    """Un numero RK: entero de 30 bits o la mitad alta de un double, /100 opcional."""
    x = float(struct.unpack("<i", struct.pack("<I", v))[0] >> 2) if v & 2 else \
        struct.unpack("<d", b"\0\0\0\0" + struct.pack("<I", v & 0xFFFFFFFC))[0]
    return x / 100 if v & 1 else x


def _textos(r):
    """La tabla de textos (SST). Solo si entra en un registro."""
    out, total, q = [], struct.unpack_from("<I", r, 4)[0], 8
    for _ in range(total):
        if q + 3 > len(r):
            raise ErrorXls("tabla de textos partida: no prevista")
        k, f = struct.unpack_from("<HB", r, q)
        q += 3
        corridas = ext = 0
        if f & 8:
            corridas = struct.unpack_from("<H", r, q)[0]
            q += 2
        if f & 4:
            ext = struct.unpack_from("<I", r, q)[0]
            q += 4
        ancho = 2 if f & 1 else 1
        crudo = r[q:q + k * ancho]
        if len(crudo) != k * ancho:
            raise ErrorXls("tabla de textos partida: no prevista")
        out.append(crudo.decode("utf-16-le" if ancho == 2 else "latin-1"))
        q += k * ancho + corridas * 4 + ext
    return out


def _leer_xls(b):
    wb, p, hojas, textos, celdas, formulas, bofs, fines = _libro(b), 0, [], [], {}, 0, 0, 0

    def poner(f, c, v):
        if (f, c) in celdas:
            raise ErrorXls(f"fila {f + 1}, columna {c + 1}: la celda viene dos veces")
        celdas[(f, c)] = v

    while p + 4 <= len(wb):
        t, n = struct.unpack_from("<HH", wb, p)
        r = wb[p + 4:p + 4 + n]
        if len(r) != n:
            raise ErrorXls("registro cortado")
        p += 4 + n
        if t == 0x809:                                  # BOF: libro + hoja, nada mas
            bofs += 1
            if bofs > 2:
                raise ErrorXls("hay mas de una hoja, o un grafico incrustado: no previsto")
            if struct.unpack_from("<H", r)[0] != 0x0600:
                raise ErrorXls("no es BIFF8")
        elif t == 0x0A:                                 # EOF: uno por parte
            fines += 1
        elif t == 0x2F:
            raise ErrorXls("libro cifrado")
        elif t == 0x85:                                 # BOUNDSHEET
            k, ancho = r[6], 2 if r[7] & 1 else 1
            hojas.append(r[8:8 + k * ancho].decode("utf-16-le" if ancho == 2 else "latin-1"))
        elif t == 0xFC:
            textos = _textos(r)
        elif t == 0x203:                                # NUMBER
            poner(*struct.unpack_from("<HH", r), struct.unpack_from("<d", r, 6)[0])
        elif t == 0x27E:                                # RK
            poner(*struct.unpack_from("<HH", r), _rk(struct.unpack_from("<I", r, 6)[0]))
        elif t == 0xBD:                                 # MULRK
            f, c = struct.unpack_from("<HH", r)
            for k in range((len(r) - 6) // 6):
                poner(f, c + k, _rk(struct.unpack_from("<I", r, 6 + 6 * k)[0]))
        elif t == 0xFD:                                 # LABELSST
            poner(*struct.unpack_from("<HH", r), textos[struct.unpack_from("<I", r, 6)[0]])
        elif t == 0x06:
            formulas += 1
    if bofs != 2 or fines != 2:
        raise ErrorXls("el libro o la hoja no estan completos")
    return hojas, celdas, formulas


def leer_xls(b):
    """(hojas, {(fila, columna): numero o texto}, formulas). Lanza ErrorXls."""
    try:
        return _leer_xls(b)
    except (struct.error, IndexError, UnicodeDecodeError) as e:
        raise ErrorXls(f"archivo con forma no prevista ({type(e).__name__})") from e


def _plano(v):
    return " ".join(str("" if v is None else v).split())


def controlar_forma(hojas, celdas, formulas, forma):
    """La planilla tiene que ser la conocida, entera. Si no, ErrorXls."""
    if hojas != forma["hojas"]:
        raise ErrorXls(f"las hojas son {hojas} y se esperaba {forma['hojas']}")
    titulo = _plano(celdas.get((FILA_TITULO, 0)))
    if titulo != forma["titulo"]:
        raise ErrorXls(f"el titulo cambio: {titulo!r:.160}")
    for c, esperado in enumerate(forma["encabezado"]):
        dice = _plano(celdas.get((FILA_ENCABEZADO, c)))
        if dice != esperado:
            raise ErrorXls(f"el encabezado de la columna {c + 1} cambio: {dice!r:.80}")
    ancho = len(forma["encabezado"])
    if any(c >= ancho for _, c in celdas):
        raise ErrorXls("hay columnas de mas")
    if formulas:
        raise ErrorXls(f"hay {formulas} formulas y se esperaba ninguna")


def puntos_de_hoja(celdas, col, ancho):
    """[[AAAA-MM-01, numero], ...]: el anio viene solo en enero y los meses
    tienen que ser corridos. La misma forma de punto que usa datos.gob."""
    ultima = max(f for f, _ in celdas)
    anio, espera, out = None, None, []
    for f in range(FILA_DATOS, ultima + 1):
        mes = _plano(celdas.get((f, COL_MES)))
        if mes not in MESES:
            # Una nota al pie va en la primera columna. Cualquier otra cosa en
            # una fila sin mes es un dato que no se sabe de cuando es.
            if any((f, c) in celdas for c in range(COL_MES, ancho)):
                raise ErrorXls(f"fila {f + 1}: hay datos pero el mes no se reconoce: {mes!r:.40}")
            continue
        a = celdas.get((f, COL_ANIO))
        if a is not None:
            if not isinstance(a, float) or not math.isfinite(a) or a != int(a):
                raise ErrorXls(f"fila {f + 1}: el anio no es un numero entero: {a!r:.40}")
            anio = int(a)
        if anio is None:
            raise ErrorXls(f"fila {f + 1}: mes sin anio")
        m = MESES.index(mes) + 1
        if espera and (anio, m) != espera:
            raise ErrorXls(f"fila {f + 1}: se esperaba {espera[0]}-{espera[1]:02d} "
                           f"y dice {anio}-{m:02d}")
        espera = (anio + 1, 1) if m == 12 else (anio, m + 1)
        v = celdas.get((f, col))
        if not isinstance(v, float) or not math.isfinite(v):
            raise ErrorXls(f"fila {f + 1}: la columna {col + 1} no trae un numero")
        out.append([f"{anio:04d}-{m:02d}-01", v])
    if not out:
        raise ErrorXls("no se encontro ningun mes")
    return out


def series_de_archivo(datos, forma):
    """{serie: puntos} de TODAS las series de ese Excel, o ErrorXls: si una
    columna no cierra, no sale ninguna."""
    hojas, celdas, formulas = leer_xls(datos)
    controlar_forma(hojas, celdas, formulas, forma)
    out = {}
    for serie, (f, col) in SERIES.items():
        if f is forma:
            out[serie] = puntos_de_hoja(celdas, col, len(forma["encabezado"]))
            if out[serie][0][0] != forma["desde"]:
                raise ErrorXls(f"la serie empieza en {out[serie][0][0]} y se esperaba {forma['desde']}")
    return out


def puntos_de_serie(datos, serie):
    """Los puntos de `serie` en los bytes de ese Excel. Lanza ErrorXls."""
    return series_de_archivo(datos, SERIES[serie][0])[serie]


# ---------------------------------------------------------------------------
# El indice
# ---------------------------------------------------------------------------

def _hora_nombre(clave):
    """La hora UTC que lleva el nombre de un objeto de boveda_indec.py, o None."""
    m = SELLO_NOMBRE.search(clave.rsplit("/", 1)[-1])
    try:
        return datetime.strptime(m.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc) if m else None
    except ValueError:              # una fecha que no existe
        return None


def _es_manifiesto(clave):
    return bool(MANIFIESTO.match(clave)) and _hora_nombre(clave) is not None


class _Boveda:
    """Los objetos de boveda/indec con sus anclajes y sellos. Cada Excel se
    baja, se controla y se lee una sola vez."""

    def __init__(self, s3, bucket, raiz):
        self.s3, self.bucket = s3, bucket
        self.claves = set(listar(s3, bucket, PREFIJO_INDEC))
        self.anclado, self.anclajes = leer_anclajes(s3, bucket)
        self.sellos = leer_sellos(raiz)
        self.ultimo_anclaje = max((a[1] for a in self.anclajes if a[1]), default=None)
        self.vistos, self.leidos = {}, {}

    def prueba(self, clave, sha):
        """(generado_utc, {anclaje, dia_de_sello, sello}, [problemas]) de un objeto."""
        anc, problemas = self.anclado.get(clave), []
        if anc is None:
            hora = _hora_nombre(clave)
            if self.ultimo_anclaje and (hora is None or self.ultimo_anclaje > hora + MAX_SIN_ANCLAR):
                problemas.append("ningun anclaje lo lista")
        elif anc.get("sha256") != sha:
            problemas.append("anclaje distinto")
        dia = dia_de_sello(anc["generado_utc"], self.sellos) if anc else None
        return (anc["generado_utc"] if anc else None,
                {"anclaje": anc["anclaje"] if anc else None, "dia_de_sello": dia,
                 "sello": f"sellos/{dia}.json" if dia else None}, problemas)

    def excel(self, clave):
        """(bytes, sha256, generado_utc, prueba, [problemas])"""
        if clave not in self.vistos:
            datos = _leer(self.s3, self.bucket, clave)
            sha = hashlib.sha256(datos).hexdigest()
            gen, prueba, problemas = self.prueba(clave, sha)
            if clave + ".sha256" in self.claves:
                txt = _leer(self.s3, self.bucket, clave + ".sha256").decode("utf-8", "replace").split()
                if not txt or txt[0] != sha:
                    problemas.append("sidecar distinto")
            else:
                problemas.append("sin sidecar")
            self.vistos[clave] = (datos, sha, gen, prueba, problemas)
        return self.vistos[clave]

    def series(self, clave, forma):
        """({serie: puntos}, None) o ({}, motivo)"""
        k = (clave, forma["archivo"])
        if k not in self.leidos:
            try:
                self.leidos[k] = (series_de_archivo(self.excel(clave)[0], forma), None)
            except ErrorXls as e:
                self.leidos[k] = ({}, str(e))
        return self.leidos[k]


def _leer_manifiesto(clave, crudo):
    """(entradas por archivo, parcial, [problemas]). Nunca lanza: un manifiesto
    raro no puede tapar los demas dias."""
    try:
        man = json.loads(crudo.decode("utf-8"))
        filas = man["entradas"]
        if not isinstance(filas, list) or not all(isinstance(e, dict) for e in filas):
            raise ValueError
        adentro = _utc(man["capturado_utc"])
        parcial = man.get("seleccion_parcial") is not None
        entradas = {}
        for e in filas:
            entradas.setdefault(e.get("archivo"), []).append(e)
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError,
            OverflowError) as e:
        return None, False, [f"el manifiesto no se puede leer ({type(e).__name__})"]
    if adentro != _hora_nombre(clave):
        return entradas, parcial, ["la hora del manifiesto no es la de su nombre"]
    return entradas, parcial, []


def _controlar_fila(filas, hora_man):
    """(fila, hora de la descarga, [problemas]) de la entrada de un archivo."""
    if len(filas) != 1:
        return {}, hora_man, [f"el manifiesto trae {len(filas)} entradas de este archivo"]
    fila = filas[0]
    try:
        hora = _utc(fila.get("capturado_utc"))
    except (ValueError, OverflowError):
        hora = None
    if hora is None:
        return fila, hora_man, ["la captura no dice su hora"]
    if not hora_man <= hora <= hora_man + MAX_CORRIDA:
        return fila, hora_man, ["la hora de la captura no cierra con la del manifiesto"]
    return fila, hora, []


def _sin_host(texto):
    """El motivo va a un log y a un adjunto publicos: sin el host de R2."""
    return HOST_R2.sub("(R2)", str(texto))


def _mas_tardia(a, b):
    """La prueba que cierra a las dos. Si falta una, la captura no esta sellada."""
    (gen_a, pa), (gen_b, pb) = a, b
    if gen_a is None or gen_b is None:
        return {"anclaje": None, "dia_de_sello": None, "sello": None}
    return pb if gen_b > gen_a else pa


def construir_indice_indec(s3, bucket, raiz=RAIZ_REPO, con_puntos=False):
    """(indice, integridad, notas), con la misma forma que construir_indice().

    indice: {serie: [captura, ...]} en orden de captura. integridad:
    {clave: [problemas]} de los manifiestos y de los Excel que se usaron.
    Con con_puntos=True, las capturas OK y sin problemas llevan "puntos".
    """
    bov = _Boveda(s3, bucket, raiz)
    manifiestos, integridad = [], {}
    for clave in sorted(c for c in bov.claves if _es_manifiesto(c)):
        crudo = _leer(s3, bucket, clave)
        sha = hashlib.sha256(crudo).hexdigest()
        gen, prueba, problemas = bov.prueba(clave, sha)
        entradas, parcial, p = _leer_manifiesto(clave, crudo)
        integridad[clave] = problemas + p
        manifiestos.append((clave, sha, gen, prueba, entradas, parcial))

    indice = {s: [] for s in SERIES}
    formas = {f["archivo"]: f for f, _ in SERIES.values()}
    sin_pedir, sin_entrada, nombrados = {a: [] for a in formas}, {a: [] for a in formas}, set()
    for archivo, forma in sorted(formas.items()):
        intentos = []
        for man in manifiestos:
            clave, entradas, parcial = man[0], man[4], man[5]
            if entradas is not None and archivo not in entradas:
                (sin_pedir if parcial else sin_entrada)[archivo].append(clave)
                continue
            fila, hora, p = ({}, _hora_nombre(clave), []) if entradas is None else \
                _controlar_fila(entradas[archivo], _hora_nombre(clave))
            intentos.append((hora, clave, fila, p, man))
        intentos.sort(key=lambda x: x[:2])

        ventanas = {s: [] for s in SERIES if SERIES[s][0] is forma}
        for hora, clave, fila, p, (_, sha_man, gen_man, prueba_man, entradas, _) in intentos:
            problemas = [f"manifiesto: {x}" for x in integridad[clave]] + p
            objeto, error = fila.get("objeto"), fila.get("error")
            sha, gen, series = None, None, {}
            guardado = {"anclaje": None, "dia_de_sello": None, "sello": None}
            if error:
                estado, motivo = "HUECO", _sin_host(error)
            elif not isinstance(objeto, str) or objeto not in bov.claves:
                estado, motivo = "FALLIDA", "no hay un Excel guardado que respalde esta captura"
                problemas = problemas or ["el objeto del manifiesto no esta en la boveda"]
            else:
                nombrados.add(objeto)
                _, sha, gen, guardado, px = bov.excel(objeto)
                integridad[objeto] = px
                problemas += px
                if sha != fila.get("sha256"):
                    problemas.append("el manifiesto dice otro sha256")
                hora_excel = _hora_nombre(objeto)
                if hora_excel is None or hora_excel > hora:
                    problemas.append("el Excel guardado es posterior a la captura")
                series, motivo = bov.series(objeto, forma)
                estado = "FALLIDA"
            for serie, ventana in ventanas.items():
                puntos = series.get(serie)
                d = {"n": len(puntos or []), "puntos": puntos or [],
                     "desde": puntos[0][0] if puntos else None,
                     "hasta": puntos[-1][0] if puntos else None}
                est, mot = _estado(d, ventana[-VENTANA:]) if puntos else (estado, motivo)
                if puntos and not problemas:
                    # una captura con problemas no puede ser la vara de las demas
                    ventana.append({"n": d["n"], "desde": d["desde"], "hasta": d["hasta"],
                                    "vacios": 0})
                cap = {
                    "capturado_utc": _iso(hora),
                    "capturado_arg": _arg(hora),
                    "objeto": objeto,
                    "sha256_objeto": sha,
                    "integridad": " · ".join(problemas) or "ok",
                    "clase": "A",
                    "estado": est,
                    "motivo": mot,
                    "n": d["n"],
                    "desde": d["desde"],
                    "hasta": d["hasta"],
                    "vacios": 0 if puntos else None,
                    "sha256_puntos": _huella(puntos) if puntos else None,
                    **_mas_tardia((gen_man, prueba_man), (gen, guardado)),
                    "guardado": guardado,
                    "constancia": {"manifiesto": clave, "sha256_manifiesto": sha_man, **prueba_man,
                                   "cambio": fila.get("cambio"), "url": fila.get("url"),
                                   "last_modified": fila.get("last_modified"),
                                   "http_date": fila.get("http_date")},
                }
                if con_puntos and est == "OK" and not problemas:
                    cap["puntos"] = puntos
                indice[serie].append(cap)

    guardados = {c for c in bov.claves if c.endswith(".xls") and any(
        re.match(rf"^boveda/indec/\d{{4}}/\d{{2}}/{a}_\d{{8}}T\d{{6}}Z", c) for a in formas)}
    notas = {"manifiestos": len(manifiestos), "anclajes": len(bov.anclajes),
             "sellos_con_boveda": len(bov.sellos),
             "excel_guardados": len(guardados),
             "excel_sin_manifiesto": sorted(guardados - nombrados),
             "manifiestos_sin_pedirlo": sin_pedir,
             "manifiestos_completos_sin_entrada": sin_entrada,
             "manifiestos_con_otro_nombre": sorted(
                 c for c in bov.claves if c.startswith(PREFIJO_INDEC + "manifiestos/")
                 and not _es_manifiesto(c)),
             "primero": manifiestos[0][0] if manifiestos else None,
             "ultimo": manifiestos[-1][0] if manifiestos else None}
    return indice, integridad, notas


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def _tramos(caps):
    """Capturas consecutivas con el mismo estado, Excel y motivo."""
    tramos = []
    for c in caps:
        clave = (c["estado"], c["objeto"], c["motivo"], c["integridad"])
        if tramos and tramos[-1][0] == clave:
            tramos[-1][1].append(c)
        else:
            tramos.append((clave, [c]))
    return [t for _, t in tramos]


def main(argv):
    serie, salida = SERIE_DEFAULT, None
    for a in argv:
        if a.startswith("--serie="):
            serie = a.split("=", 1)[1].strip()
        elif a.startswith("--salida="):
            salida = a.split("=", 1)[1].strip()
    print("=" * 66)
    print("  GUARISMO — Motor · el Excel del INDEC: lector e indice · SOLO LECTURA")
    print("=" * 66)
    if serie not in SERIES:
        print(f"✗ la serie '{serie[:40]}' no existe. Hay: {', '.join(sorted(SERIES))}")
        return 2
    bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        indice, integridad, notas = construir_indice_indec(s3, bucket)
    except Exception as e:      # sin el texto: puede traer el host de R2, y el log es publico
        print(f"✗ no pude armar el indice: {type(e).__name__}")
        return 1
    if not notas["manifiestos"]:
        print(f"✗ no hay manifiestos bajo {bucket}/{PREFIJO_INDEC}")
        return 1

    # Los problemas se miran en las CAPTURAS: un manifiesto que nombra un
    # objeto que no esta, o con otro sha, no es culpa de ningun archivo solo.
    malas = [c for c in indice[serie] if c["integridad"] != "ok"]
    rotos = {k: p for k, p in integridad.items() if p}
    print(f"   {notas['manifiestos']} manifiestos · {notas['anclajes']} anclajes · "
          f"{notas['sellos_con_boveda']} sellos con cabeza boveda")
    print(f"   integridad de los archivos: {len(integridad) - len(rotos)}/{len(integridad)} · "
          f"capturas con problema: {len(malas)}")
    for k, p in rotos.items():
        print(f"      ⚠ {k.rsplit('/', 1)[-1]}: {' · '.join(p)}")
    for c in malas:
        print(f"      ⚠ captura del {c['capturado_arg']}: {c['integridad']}")
    print(f"   Excel guardados: {notas['excel_guardados']} · que ningun manifiesto nombra: "
          f"{len(notas['excel_sin_manifiesto'])}"
          + "".join(f"\n      ⚠ {c}" for c in notas["excel_sin_manifiesto"]))
    for archivo in sorted(notas["manifiestos_sin_pedirlo"]):
        print(f"   {archivo}: {len(notas['manifiestos_sin_pedirlo'][archivo])} manifiestos parciales no "
              f"lo pidieron · {len(notas['manifiestos_completos_sin_entrada'][archivo])} completos sin el")
    for c in notas["manifiestos_con_otro_nombre"]:
        print(f"      ⚠ archivo con otro nombre entre los manifiestos: {c}")
    dias = sorted({c["capturado_arg"][:10] for c in indice[serie]})
    sin_sello = [c for c in indice[serie] if c["sha256_objeto"] and not c["dia_de_sello"]]
    print(f"   capturas sin sello todavia: {len(sin_sello)}"
          + (f" ({', '.join(c['capturado_arg'] for c in sin_sello[:5])})" if sin_sello else ""))

    print("\n▸ RESUMEN POR SERIE (capturas por estado)")
    for s in sorted(indice):
        caps = indice[s]
        print(f"   {s:<22} {len(caps):>3} capturas · " + " · ".join(
            f"{e} {sum(1 for c in caps if c['estado'] == e)}" for e in ("OK", "FALLIDA", "HUECO"))
            + f" · usables {sum(1 for c in caps if c['estado'] == 'OK' and c['integridad'] == 'ok')}")
    if dias:
        print(f"   {len(dias)} dias con captura, del {dias[0]} al {dias[-1]}")

    print(f"\n▸ DETALLE · {serie} (tramos del mismo Excel, hora argentina)")
    for t in _tramos(indice[serie]):
        a, z = t[0], t[-1]
        rango = a["capturado_arg"][:10] + (f" … {z['capturado_arg'][:10]}" if len(t) > 1 else "")
        print(f"   {rango:<25} {a['estado']:<8} {len(t)} captura(s)"
              + (f" · {a['motivo']}" if a["motivo"] else ""))
        if a["sha256_objeto"]:
            print(f"   {'':<25} Excel {a['sha256_objeto'][:12]}… · {a['objeto'].rsplit('/', 1)[-1]} · "
                  f"su sello: {a['guardado']['dia_de_sello'] or 'todavia no'}")
        if a["n"]:
            print(f"   {'':<25} {a['n']} meses, {a['desde'][:7]} → {a['hasta'][:7]} · "
                  f"huella {a['sha256_puntos'][:12]}…")
        # un hueco no tiene Excel: lo unico que se sella es su manifiesto
        que, de = ("capturas selladas", lambda c: c["dia_de_sello"]) if a["sha256_objeto"] else \
            ("manifiestos sellados", lambda c: c["constancia"]["dia_de_sello"])
        print(f"   {'':<25} {que}: {de(a) or 'todavia no'}"
              + (f" … {de(z) or 'todavia no'}" if len(t) > 1 else ""))

    texto = _canon({"indice": indice, "notas": notas})
    print(f"\n   sha256 del indice: {hashlib.sha256(texto.encode('utf-8')).hexdigest()}")
    if salida:
        with open(salida, "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        print(f"   indice completo en {salida} ({len(texto) / 1024:.0f} KB)")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    print("=" * 66)
    return 1 if malas or rotos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
