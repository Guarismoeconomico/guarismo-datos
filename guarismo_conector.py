#!/usr/bin/env python3
"""
Guarismo — Conector integral de datos (todo lo que se puede bajar gratis).

Cada fuente está etiquetada por "bucket" según su situación legal:

  🟢 OFICIAL       Datos públicos y redistribuibles sin fricción.
                   BCRA (monetarias + cambiarias) e INDEC (IPC).
  🟡 AGREGADOR     APIs libres que consolidan/derivan datos. Gratis de usar;
                   para uso COMERCIAL conviene revisar sus términos, porque el
                   MEP/CCL sale de precios de mercado.
                   dolarapi.com, argentinadatos.com.
  🔴 MERCADO       Gratis de BAJAR, pero es market data LICENCIADA: su
                   redistribución comercial requiere licencia (BYMA/A3/NYSE/CME).
                   Sirve para prototipo/uso propio; para el producto pago hay
                   que licenciar. yfinance (Merval, metales), CoinGecko.

Salida: guarismo_datos.json

Uso:
    pip install requests
    pip install yfinance        # opcional (bloque 🔴 mercado/metales)
    python guarismo_conector.py

Ninguna fuente pide API key.

NOTA SOBRE EL RELOJ (13 jul 2026)
    El cron de GitHub Actions NO es confiable: descarta corridas en silencio y
    las demora hasta 6 horas. El reloj real vive en cron-job.org, que dispara
    los workflows vía la API de GitHub (workflow_dispatch). El bloque schedule:
    de los YAML queda como respaldo, pero no se cuenta con él.

    El job intradía corre 24/7 (*/30 * * * *): cripto y commodities operan casi
    sin pausa, y con la ventana vieja (10-18, lun-vie) quedaban congelados toda
    la noche y el fin de semana. El dólar de noche reescribe el mismo cierre,
    que es lo correcto (la lógica de mercado abierto/cerrado ya lo maneja).
"""

import json, os, sys, datetime as dt
import requests

# TLS del BCRA — resuelto el 2-sep-2026, sacado el 3-sep-2026.
#
# Durante meses acá vivió VERIFY_BCRA = False, por una cadena de certificados
# del BCRA historicamente mal armada, mas urllib3.disable_warnings() para que
# no gritara. Se diagnostico desde el runner: el BCRA VERIFICA BIEN con
# certifi por defecto. No falta el intermedio, no hay cadena rota, no hace
# falta escalera. La bandera no tenia justificacion.
#
# Ahora los pedidos al BCRA van con la verificacion por defecto de requests,
# igual que todas las demas fuentes. Si algun dia la verificacion falla, la
# tarea devuelve {"error": ...} y la app no muestra el dato — que es la
# conducta correcta. Un producto cuyo diferencial es la confianza no puede
# hablar con su fuente principal por un canal no autenticado.
#
# Certificado observado el 2-sep-2026: Sectigo Public Server Authentication
# CA OV R36, vigente hasta el 25-feb-2027. Al renovarse cambia la huella, y
# la boveda lo registra sola.
TIMEOUT = 20
UA = {"User-Agent": "Guarismo/1.0"}

# Espejo del crudo: cada respuesta original, tal como la devolvió la fuente,
# se acumula acá durante la corrida y se vuelca a guarismo_crudo al final.
# Protege ante cambios de formato de la fuente y permite reprocesar.
_ESPEJO = []

def _registrar_crudo(r):
    """Guarda la respuesta HTTP cruda. Nunca puede romper el pipeline."""
    try:
        cuerpo = r.text
        _ESPEJO.append({
            "url": r.url.split("?")[0],          # sin querystring (puede traer claves)
            "status": r.status_code,
            "fuente_date": r.headers.get("Date"),
            "cuerpo": cuerpo,
            "bytes": len(cuerpo.encode("utf-8")),
        })
    except Exception:
        pass

def get(url, **kw):
    kw.setdefault("headers", UA); kw.setdefault("timeout", TIMEOUT)
    r = requests.get(url, **kw); r.raise_for_status()
    _registrar_crudo(r)
    return r.json()


def get_full(url, **kw):
    """Como get(), pero devuelve (json, fecha_servidor). El header 'Date' es una
    atestación de tiempo de un TERCERO independiente: si el reloj del runner de
    GitHub se corriera, el desfasaje quedaría documentado (ISO/IEC 18014-4)."""
    kw.setdefault("headers", UA); kw.setdefault("timeout", TIMEOUT)
    r = requests.get(url, **kw); r.raise_for_status()
    _registrar_crudo(r)
    return r.json(), r.headers.get("Date")


# ===========================================================================
# 🟢 OFICIAL — Inflación (IPC INDEC) vía argentinadatos (dato oficial, limpio)
# ===========================================================================
AD_IND = "https://api.argentinadatos.com/v1/finanzas/indices"
AD_COT = "https://api.argentinadatos.com/v1/cotizaciones"   # dólar histórico por casa

def inflacion():
    mens = get(f"{AD_IND}/inflacion")              # mensual %: [{fecha, valor}]
    try:
        inter = get(f"{AD_IND}/inflacionInteranual")
    except Exception:
        inter = []
    if not mens:
        return {"error": "sin datos de inflación (argentinadatos)"}
    ult = mens[-1]
    ultimo_mes = ult["fecha"][:7]
    anio = ultimo_mes[:4]
    factor = 1.0
    for r in mens:                                  # acumulado del año (compuesto)
        if r["fecha"][:4] == anio and isinstance(r.get("valor"), (int, float)):
            factor *= 1 + r["valor"] / 100
    return {"ultimo_mes": ultimo_mes,
            "mensual": ult.get("valor"),
            "interanual": inter[-1].get("valor") if inter else None,
            "acum_anio": round((factor - 1) * 100, 1),
            "fuente": "INDEC vía argentinadatos"}


# ===========================================================================
# 🟢 OFICIAL — BCRA (reservas, base monetaria, tasas y dólar oficial)
# ===========================================================================
BCRA_MON = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"
BCRA_FX  = "https://api.bcra.gob.ar/estadisticascambiarias/v1.0/Cotizaciones"

BCRA_MATCH = {
    "reservas_musd":   ["reservas", "internacionales"],
    "base_monetaria":  ["base", "monetaria"],
    "tasa_badlar":     ["badlar"],
    "tasa_plazo_fijo": ["depósitos", "30 días"],
    "tasa_tamar":      ["tamar"],
    "tasa_prestamos":  ["préstamos", "personales"],
    "cer":             ["coeficiente", "estabilización"],
    "uva":             ["valor", "adquisitivo"],
    # ICL — Índice para Contratos de Locación (BCRA, id 40, base 30.6.20=1).
    # No se muestra en la app: entra para que el ARCHIVO lo empiece a sellar.
    # Serie diaria, completa desde su origen (1-jul-2020) y redistribuible.
    "icl":             ["contratos", "locación"],
}

def bcra_monetarias():
    variables = get(BCRA_MON).get("results", [])
    prev = _prev("oficial").get("bcra_monetarias") or {}
    out = {}
    for clave, palabras in BCRA_MATCH.items():
        match = next(
            ({"valor": v.get("ultValorInformado"), "fecha": v.get("ultFechaInformada"),
              "desc": v.get("descripcion")}
             for v in variables
             if all(p in v.get("descripcion","").lower() for p in palabras)),
            None)
        if match:
            pv = (prev.get(clave) or {}).get("valor")
            pf = (prev.get(clave) or {}).get("fecha")
            v  = match.get("valor")
            # Solo hay variación si el BCRA publicó una FECHA NUEVA.
            #
            # Antes comparábamos valor contra valor: si el dato no se había
            # actualizado (mismo día, o el pipeline caído), el número era
            # idéntico → 0%, y la app afirmaba "las reservas no cambiaron"
            # cuando la verdad era "todavía no hay dato nuevo". Es el mismo
            # error conceptual que el del dólar el fin de semana.
            #
            # Sin fecha nueva → d = None → la app no muestra variación.
            nueva = bool(pf and match.get("fecha") and match["fecha"] != pf)
            match["d"] = round((v/pv - 1)*100, 1) if (pv and v and nueva) else None
        out[clave] = match
    return out

def bcra_dolar_oficial():
    d = get(BCRA_FX)["results"]
    fecha = d.get("fecha")
    usd = next((x for x in d.get("detalle", [])
                if x.get("codigoMoneda") == "USD"), None)
    if not usd:
        return None
    return {"fecha": fecha, "tipo_cotizacion": usd.get("tipoCotizacion")}


# ===========================================================================
# 🟡 AGREGADOR — dolarapi (blue/MEP/CCL/cripto/tarjeta) + argentinadatos
# ===========================================================================
CASAS = {"oficial":"Oficial","blue":"Blue","bolsa":"MEP","contadoconliqui":"CCL",
         "mayorista":"Mayorista","tarjeta":"Tarjeta","cripto":"Cripto"}

def _prev(bucket):
    """Lee el snapshot anterior de un bucket desde Supabase (para calcular variación)."""
    import os
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
    if not (url and key):
        return {}
    try:
        j = get(f"{url}/rest/v1/guarismo_latest?id=eq.{bucket}&select=data",
                headers={"apikey": key, "Authorization": f"Bearer {key}"})
        return (j[0]["data"] if j else {}) or {}
    except Exception:
        return {}

# --- Cierre anterior y estado del mercado ------------------------------------
# Problema que resuelve: un sábado, dolarapi devuelve el cierre del viernes.
# Antes comparábamos ese valor contra "el snapshot de hace 30 min" (que era el
# mismo número) → 0%, y la app afirmaba "el dólar no se movió" cuando la verdad
# era "el mercado está cerrado". Dos cosas muy distintas.
#
# Ahora: la variación se calcula SIEMPRE contra el cierre del último día hábil.
#   · mercado abierto              → valor de ahora vs. cierre anterior
#   · cerrado, pero hoy SÍ operó   → cierre de hoy vs. cierre anterior
#   · cerrado y hoy no operó       → último cierre vs. cierre previo
#
# argentinadatos rellena los días no hábiles repitiendo el valor del último día
# con operatoria. Eso nos deja detectar los cierres reales SIN mantener un
# calendario de feriados: los feriados dan el mismo número que la rueda anterior.

HORA_AR = -3                              # Argentina = UTC-3 (Actions corre en UTC)
TZ_AR = dt.timezone(dt.timedelta(hours=HORA_AR))   # zona real (Argentina no tiene DST)
MERCADO_DESDE, MERCADO_HASTA = 10, 18     # horario aproximado de operatoria

def _ahora_ar():
    """Ahora en hora argentina, CON zona (offset -03:00).

    Antes corría la hora a mano dejando tzinfo=UTC: los valores de reloj eran
    correctos pero el objeto mentía sobre su zona, así que cualquiera que lo
    serializara con isoformat() escribía '+00:00' sobre una hora argentina.
    Los usos existentes (.date(), .hour, .weekday(), strftime) no cambian:
    el reloj de pared es idéntico."""
    return dt.datetime.now(TZ_AR)

def _es_finde(f):
    try:
        return dt.date.fromisoformat(f[:10]).weekday() >= 5
    except Exception:
        return False

def _cierres_habiles(rows, hasta=None, n=2, cripto=False):
    """Los últimos n cierres: [{valor, fecha}, ...] (el más nuevo primero).

    Excluimos sábados y domingos por CALENDARIO, no por repetición de valores.
    (Intentar deducir los días hábiles viendo qué valores se repiten falla
    cuando el dólar simplemente no se movió: no se puede distinguir "no operó"
    de "operó y quedó igual".)

    Los feriados quedan dentro de la lista, pero no molestan: la fuente los
    rellena repitiendo el valor del último día con rueda, así que comparar
    contra un feriado da el mismo número que comparar contra la rueda anterior.

    cripto=True → USDT opera 24/7: no tiene fin de semana ni cierre."""
    pts = [r for r in rows if r.get("venta") is not None and r.get("fecha")]
    if hasta:
        pts = [r for r in pts if r["fecha"] < hasta]
    if not cripto:
        pts = [r for r in pts if not _es_finde(r["fecha"])]
    return [{"valor": r["venta"], "fecha": r["fecha"]} for r in pts[-n:]][::-1]

_CACHE = {}

def _dolarapi():
    """Bajada única de dolarapi, reusada por dolares() y mercado_estado()."""
    if "dolarapi" not in _CACHE:
        _CACHE["dolarapi"] = get("https://dolarapi.com/v1/dolares")
    return _CACHE["dolarapi"]

def mercado_estado():
    """¿El mercado local está operando ahora? Tres chequeos:
      1. Día hábil (lun-vie)      → atrapa fines de semana.
      2. Horario de operatoria.
      3. La fecha del dato de dolarapi es de hoy → atrapa FERIADOS, que no
         podemos deducir de un calendario. Si el dato es de ayer, no operó.
    Cripto (USDT) opera 24/7: la app no le aplica este estado."""
    ahora = _ahora_ar()
    hoy = ahora.date().isoformat()
    habil = ahora.weekday() < 5
    en_horario = MERCADO_DESDE <= ahora.hour < MERCADO_HASTA
    dato_de_hoy = None
    try:
        f = next((d.get("fechaActualizacion") for d in _dolarapi()
                  if d.get("casa") == "blue"), None)
        if f:
            dato_de_hoy = (f[:10] == hoy)
    except Exception:
        pass
    abierto = bool(habil and en_horario and (dato_de_hoy is not False))
    return {"abierto": abierto, "hoy": hoy, "habil": habil,
            "en_horario": en_horario, "dato_de_hoy": dato_de_hoy,
            "hora_ar": ahora.strftime("%H:%M")}

def dolares():
    """Cotizaciones + variación contra el cierre del último día hábil.
    Por casa: venta, compra, d (%), y la fecha/valor del cierre de referencia.
    Si no se puede calcular la variación, d queda en None → la app no muestra
    nada (nunca un 0% inventado)."""
    est = mercado_estado()
    hoy = est["hoy"]
    # ¿Hoy fue un día de rueda que ya cerró? (lun-vie, fuera de horario, con
    # dato de hoy). En ese caso el "último cierre" es el de HOY, no el del
    # viernes pasado: los valores que mostramos son los de hoy.
    cerro_hoy = bool(est["habil"] and est["dato_de_hoy"] and not est["abierto"])
    out = {}
    for d in _dolarapi():
        casa = d.get("casa")
        if casa not in CASAS:
            continue
        venta = d.get("venta")
        delta = ref = None
        es24 = (casa == "cripto")          # USDT opera 24/7: nunca "cierra"
        try:
            cs = _cierres_habiles(get(f"{AD_COT}/dolares/{casa}"),
                                  hasta=hoy, n=2, cripto=es24)
            if (est["abierto"] or es24) and cs and venta and cs[0]["valor"]:
                # Mercado abierto → cuánto se movió HOY respecto del cierre anterior.
                delta = round((venta / cs[0]["valor"] - 1) * 100, 2)
                ref = cs[0]
            elif cerro_hoy and cs and venta and cs[0]["valor"]:
                # Cerró hoy → el último cierre es el de HOY. Comparamos ese
                # cierre contra el de la rueda anterior.
                #
                # Antes este caso caía en la rama de abajo y reportaba el cierre
                # del VIERNES, mientras la app mostraba los valores de hoy:
                # "Mercado cerrado · valores del cierre del 10 jul" con los
                # números del 13. El valor y su fecha decían cosas distintas.
                delta = round((venta / cs[0]["valor"] - 1) * 100, 2)
                ref = {"fecha": hoy, "valor": venta}
            elif len(cs) >= 2 and cs[1]["valor"]:
                # Cerrado y hoy no operó (finde o feriado) → cómo cerró el
                # último día hábil.
                delta = round((cs[0]["valor"] / cs[1]["valor"] - 1) * 100, 2)
                ref = cs[0]
        except Exception as e:
            print(f"   [cierre {casa}] {e}")
        out[casa] = {"nombre": CASAS[casa], "compra": d.get("compra"),
                     "venta": venta, "fecha": d.get("fechaActualizacion"),
                     "d": delta,
                     "cierre_fecha": (ref or {}).get("fecha"),
                     "cierre_valor": (ref or {}).get("valor")}
    return out

def riesgo_pais():
    """Riesgo país + variación contra el último valor distinto de la serie
    (mismo criterio que el dólar: los días sin rueda repiten el valor)."""
    d = get("https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais/ultimo")
    v, f = d.get("valor"), d.get("fecha")
    delta = None
    try:
        rows = get(f"{AD_IND}/riesgo-pais")
        pts = [r for r in rows if r.get("valor") is not None and r.get("fecha")]
        prev = next((r["valor"] for r in reversed(pts)
                     if r["fecha"] < (f or "9999") and r["valor"] != v), None)
        if prev and v:
            delta = round((v / prev - 1) * 100, 2)
    except Exception as e:
        print(f"   [riesgo prev] {e}")
    return {"valor": v, "fecha": f, "d": delta}

def plazos_fijos():
    try:
        data = get("https://api.argentinadatos.com/v1/finanzas/tasas/plazoFijo")
        tasas = [x.get("tnaClientes") for x in data if x.get("tnaClientes")]
        if tasas:
            return {"promedio_tna": round(sum(tasas)/len(tasas)*100, 2),
                    "max_tna": round(max(tasas)*100, 2), "bancos": len(tasas)}
    except Exception as e:
        return {"error": str(e)}
    return None


# ===========================================================================
# 🔴 MERCADO — CoinGecko (cripto) + yfinance (Merval, metales, petróleo)
# ===========================================================================
def cripto():
    d = get("https://api.coingecko.com/api/v3/simple/price",
            params={"ids": "bitcoin,ethereum", "vs_currencies": "usd",
                    "include_24hr_change": "true"})
    return {k.upper(): {"usd": v["usd"], "var_24h": round(v.get("usd_24h_change", 0), 2)}
            for k, v in {"btc": d["bitcoin"], "eth": d["ethereum"]}.items()}

# --- Tickers de Yahoo Finance -----------------------------------------------
# SOLO lo que la app muestra hoy. Antes se bajaban 20 tickers (2 índices, 11
# ADRs, 4 metales/oil, 3 granos) y la app usaba 4: los otros 16 se bajaban y se
# tiraban. Con el intradía ahora corriendo 24/7, eso triplicaba las llamadas a
# Yahoo sin ningún beneficio — y Yahoo limita por IP.
#
# Los apagados quedan acá comentados: cuando entre IOL (acciones/bonos) o se
# active el bloque de granos, se descomentan y listo.
YF = {
    "indices":     {"Merval": "^MERV"},
    "metales_oil": {"Oro": "GC=F", "Plata": "SI=F", "Brent": "BZ=F"},
    # "adrs":       {"YPF":"YPF","GGAL":"GGAL","PAM":"PAM","BMA":"BMA","CEPU":"CEPU",
    #                "TGS":"TGS","EDN":"EDN","LOMA":"LOMA","CRESY":"CRESY",
    #                "SUPV":"SUPV","BBAR":"BBAR"},          # v1.1 — hoy la app no los muestra
    # "granos_cme": {"Soja":"ZS=F","Maíz":"ZC=F","Trigo":"ZW=F"},  # commoditiesLocales=false
    # "indices":    {"S&P 500": "^GSPC"},                   # no se muestra
    # "metales_oil":{"WTI": "CL=F"},                        # no se muestra
}

# --- BYMA local (acciones + bonos) vía data912 — gratis, sin credenciales ----
# OJO: data912 se describe como dato "educativo/hobby", NO real-time (~2h de
# caché). Ideal para arrancar; para producción con suscriptores → feed licenciado.
DATA912 = "https://data912.com/live"

def mercado_local():
    def panel(path):
        rows = get(f"{DATA912}/{path}")
        out = {}
        for r in rows:
            sym = r.get("symbol") or r.get("ticker")
            if not sym:
                continue
            # Los nombres de campo pueden variar; confirmalos en la 1ª corrida.
            out[sym] = {"precio": r.get("c", r.get("last", r.get("px_ask"))),
                        "var_pct": r.get("pct_change", r.get("v"))}
        return out
    return {"acciones": panel("arg_stocks"), "bonos": panel("arg_bonds")}

def mercado_yf():
    """Precio y variación contra el CIERRE DE LA SESIÓN ANTERIOR.

    🔴 BUG QUE ESTO ARREGLA (13-14 jul 2026)
    Antes la variación se calculaba contra la APERTURA del día:
        var = (close / open - 1) * 100
    y el comentario decía "como lo muestran Google/Yahoo". Está al revés: Google,
    Yahoo y cualquier terminal muestran la variación contra el CIERRE ANTERIOR.

    Con mercados casi-24h el error es grave. El Brent abre ~19:00 (hora AR) y
    cierra ~18:00 del día siguiente: su "día" de trading no es el día calendario.
    El 13 de julio el Brent subió 9% (76,0 → 83,1) — todo en el gap entre
    sesiones. Con close/open, ese 9% se borraba entero: la app mostró primero el
    precio de AYER (creyendo que era de hoy) y después el de hoy con un ▼0,2%.
    Un número creíble, fresco a la vista, y falso.

    Ahora: close[-1] / close[-2]. Si hay una sola sesión, no hay variación
    (var_pct = None) → la app no muestra nada. Nunca un porcentaje inventado.

    Se agrega 'fecha': la fecha de la barra que estamos mostrando. Sirve para
    detectar desde afuera si Yahoo nos está devolviendo un dato viejo."""
    try:
        import yfinance as yf
    except ImportError:
        return {"_nota": "instalá 'yfinance' para el bloque de mercado (pip install yfinance)"}
    out = {}
    for grupo, mapa in YF.items():
        out[grupo] = {}
        for nombre, ticker in mapa.items():
            try:
                hist = yf.Ticker(ticker).history(period="5d")[["Open", "Close"]].dropna()
                if len(hist) >= 2:
                    ult  = float(hist["Close"].iloc[-1])   # sesión en curso (o la última)
                    prev = float(hist["Close"].iloc[-2])   # cierre de la sesión anterior
                    var = (ult / prev - 1) * 100 if prev else None
                    out[grupo][nombre] = {
                        "precio": round(ult, 2),
                        "var_pct": round(var, 2) if var is not None else None,
                        "fecha": str(hist.index[-1].date()),
                        "cierre_prev": round(prev, 2)}
                elif len(hist) == 1:
                    # Una sola sesión: no hay contra qué comparar. Preferimos no
                    # mostrar variación antes que mostrar una inventada.
                    ult = float(hist["Close"].iloc[-1])
                    out[grupo][nombre] = {
                        "precio": round(ult, 2), "var_pct": None,
                        "fecha": str(hist.index[-1].date())}
            except Exception as e:
                out[grupo][nombre] = None
                print(f"   [yf {nombre}] {e}")
    return out


# ===========================================================================
# Orquestador
# ===========================================================================
def bloque(nombre, fn):
    print(f"→ {nombre} ...")
    try:
        return fn()
    except Exception as e:
        print(f"   [error] {e}")
        return {"error": str(e)}


def to_supabase(datos):
    """Upsert de cada bucket como una fila en la tabla 'guarismo_latest'.
    Requiere las variables de entorno SUPABASE_URL y SUPABASE_KEY (service role).
    Si no están, no hace nada (solo queda el JSON local)."""
    import os
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
    if not (url and key):
        print("   [supabase] sin SUPABASE_URL/KEY; se omite la escritura.")
        return
    filas = [{"id": k, "data": v, "updated_at": datos["actualizado"]}
             for k, v in datos.items() if isinstance(v, dict)]
    r = requests.post(
        f"{url}/rest/v1/guarismo_latest",
        headers={"apikey": key, "Authorization": f"Bearer {key}",
                 "Content-Type": "application/json",
                 "Prefer": "resolution=merge-duplicates"},
        json=filas, timeout=TIMEOUT)
    r.raise_for_status()
    print(f"   [supabase] {len(filas)} filas escritas.")


# ===========================================================================
# ARCHIVO SELLADO (guarismo_historico) — registro append-only con cadena de hashes
# ===========================================================================
# Qué hace: guarda una copia de cada bucket CADA VEZ QUE SU CONTENIDO CAMBIA,
# encadenada criptográficamente a la captura anterior del mismo bucket.
#
# Reglas de diseño (NO cambiar sin re-generar toda la cadena):
#   1. Solo se archivan los buckets 🟢 oficial y 🟡 agregador. El 🔴 mercado es
#      market data licenciada: no se archiva para redistribuir.
#   2. El contenido se guarda como TEXTO canónico, no como jsonb. Postgres
#      normaliza jsonb (reordena claves, toca decimales) y eso rompería el hash.
#   3. Canonicalización: sort_keys=True, separators=(",",":"), ensure_ascii=False.
#      El verificador público depende de esta definición exacta.
#   4. Deduplicación por hash: si el contenido no cambió, no se inserta fila.
#   5. Nunca puede romper el pipeline: todo error se traga y se loguea.

BUCKETS_ARCHIVO = ("oficial", "agregador")

# Claves que NO se archivan: no son dato publicado por una fuente, sino estado
# que Guarismo deriva del reloj en cada corrida. Si se archivaran, generarían
# una captura nueva cada 30 min aunque ningún dato haya cambiado, y la tabla es
# append-only (no se puede limpiar después).
#   agregador.mercado → abierto/cerrado, recalculado en cada ejecución.
CLAVES_VOLATILES = {
    "agregador": ("mercado",),
}

# Metadatos de captura (no dato observado): cambian en cada corrida y NO deben
# entrar al hash, o romperían la deduplicación. Se eliminan a cualquier nivel.
META_CAPTURA = ("_fuente_date", "_traza")

def _limpiar_meta(obj):
    """Quita recursivamente los metadatos de captura antes de hashear."""
    if isinstance(obj, dict):
        return {k: _limpiar_meta(v) for k, v in obj.items()
                if k not in META_CAPTURA}
    if isinstance(obj, list):
        return [_limpiar_meta(x) for x in obj]
    return obj

def _sin_volatiles(bucket, cont):
    """Devuelve el contenido sin las claves derivadas del momento de captura:
    las volátiles de primer nivel (ej. 'mercado') y los metadatos de captura
    (_fuente_date, _traza) a cualquier profundidad."""
    excl = CLAVES_VOLATILES.get(bucket, ())
    base = {k: v for k, v in cont.items() if k not in excl} if excl else cont
    return _limpiar_meta(base)

def _canon(obj):
    """Serialización canónica y determinista. Base de todo el sellado."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str)

def _sha(s):
    import hashlib
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def to_crudo(datos):
    """Guarda el espejo de respuestas crudas de esta corrida.

    DESTINO PRIMARIO: Cloudflare R2 (un objeto NDJSON.gz por corrida).
    RED DE SEGURIDAD: si R2 falla por lo que sea (red, credenciales, boto3
    ausente), las filas van a guarismo_crudo como antes y respaldo_s3.py las
    levanta en la corrida siguiente. Nunca se pierde una captura.

    En operacion normal la tabla guarismo_crudo queda VACIA: ese es el punto
    de todo este cambio. Supabase crecia ~17 MB/dia contra un limite de 500 MB.

    Como siempre: nunca puede romper el pipeline.
    """
    if not _ESPEJO:
        print("   [crudo] nada que guardar.")
        return

    cuando = datos["actualizado"]
    traza = datos.get("_traza") or {}
    commit = traza.get("commit", "local")
    job = traza.get("workflow", "local")

    try:
        import crudo_r2
        clave, sha, comp = crudo_r2.subir(_ESPEJO, cuando, commit, job)
        print(f"   [crudo] R2 OK: {len(_ESPEJO)} respuestas -> {clave} "
              f"({comp/1024:.0f} KB gz, sha {sha[:12]}...)")
        return
    except Exception as e:
        print(f"   [crudo] R2 fallo ({e}) — cae a Supabase (red de seguridad).")

    _crudo_a_supabase(cuando, commit)


def _crudo_a_supabase(cuando, commit):
    """Red de seguridad: el comportamiento viejo, solo cuando R2 no responde."""
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
    if not (url and key):
        print("   [crudo] sin SUPABASE_URL/KEY; se pierde el espejo de esta corrida.")
        return
    H = {"apikey": key, "Authorization": f"Bearer {key}",
         "Content-Type": "application/json"}
    filas = [{
        "capturado_en": cuando,
        "commit_sha": commit,
        "url": e["url"],
        "status": e["status"],
        "fuente_date": e["fuente_date"],
        "cuerpo": e["cuerpo"],
        "bytes": e["bytes"],
    } for e in _ESPEJO]
    try:
        w = requests.post(f"{url}/rest/v1/guarismo_crudo",
                          headers=H, json=filas, timeout=TIMEOUT)
        w.raise_for_status()
        total = sum(f["bytes"] for f in filas)
        print(f"   [crudo] Supabase (respaldo): {len(filas)} respuestas ({total/1024:.0f} KB)")
    except Exception as e:
        print(f"   [crudo] error ({e}) — el pipeline sigue.")


def to_historico(datos):
    """Inserta en guarismo_historico una fila por bucket que haya cambiado."""
    import os
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
    if not (url and key):
        print("   [archivo] sin SUPABASE_URL/KEY; se omite.")
        return
    H = {"apikey": key, "Authorization": f"Bearer {key}",
         "Content-Type": "application/json"}

    for bucket in BUCKETS_ARCHIVO:
        cont = datos.get(bucket)
        if not isinstance(cont, dict):
            continue
        try:
            canon = _canon(_sin_volatiles(bucket, cont))
            h_cont = _sha(canon)

            # última fila de ESTE bucket (cadena por bucket, no global:
            # evita colisiones entre el job diario y el intradía)
            q = requests.get(
                f"{url}/rest/v1/guarismo_historico"
                f"?bucket=eq.{bucket}&select=hash_contenido,hash_cadena"
                f"&order=id.desc&limit=1",
                headers=H, timeout=TIMEOUT)
            q.raise_for_status()
            prev = (q.json() or [None])[0]

            if prev and prev["hash_contenido"] == h_cont:
                print(f"   [archivo] {bucket}: sin cambios.")
                continue

            h_prev = prev["hash_cadena"] if prev else None
            h_cad = _sha((h_prev or "") + h_cont)

            w = requests.post(
                f"{url}/rest/v1/guarismo_historico",
                headers=H,
                json={"bucket": bucket,
                      "capturado_en": datos["actualizado"],
                      "contenido": canon,
                      "hash_contenido": h_cont,
                      "hash_previo": h_prev,
                      "hash_cadena": h_cad},
                timeout=TIMEOUT)
            w.raise_for_status()
            print(f"   [archivo] {bucket}: NUEVA captura · {h_cad[:12]}…")
        except Exception as e:
            print(f"   [archivo] {bucket}: error ({e}) — el pipeline sigue.")


# ===========================================================================
# 🟢 OFICIAL — API Series de Tiempo (datos.gob.ar)
# ===========================================================================
# Más de 30.000 series de la Administración Pública Nacional, licencia
# Creative Commons Attribution 4.0 (redistribuible citando la fuente).
#
# Por qué estas y no otras: salen del cruce entre lo MÁS CONSULTADO de la API
# pública (17,9 millones de pedidos analizados, 2018-2021) y lo que MÁS SE
# REVISA. Archivar una serie que nunca se corrige no agrega nada: si alguien
# la necesita, la baja de la fuente. El valor del archivo está en las que
# cambian después de publicadas — y el EMAE es la que más se revisa del país.
#
# El TCRM es la serie más consultada de Argentina (10,7% del tráfico) y el
# BCRA NO la expone en su API v4.0: solo está acá.
#
# Las descripciones NO se hardcodean: se leen de la API en cada corrida. Si el
# INDEC cambia el nombre, la unidad o la base de una serie, el archivo lo
# registra. Un cambio de metadata también es una revisión.

DG_API = "https://apis.datos.gob.ar/series/api/series"

SERIES_DATOSGOB = {
    # --- huecos del top del ranking que Guarismo no cubría ---
    "tcrm":             "116.4_TCRZE_2015_D_36_4",
    "saldo_comercial":  "74.3_ISC_0_M_19",
    "emae_var_mensual": "143.3_ICE_SER_VM_2004_A_34",
    # --- sectores del EMAE (alta demanda sostenida + alta revisión) ---
    "emae_transporte":  "11.3_EMC_2004_M_25",
    "emae_admin_pub":   "11.3_C_2004_M_60",
    "emae_salud":       "11.3_HR_2004_M_24",
    "emae_inmobiliario": "11.3_SEGA_2004_M_48",
    "emae_minas":       "11.3_ISD_2004_M_26",
    "emae_sector_39":   "11.3_ISOM_2004_M_39",
    # --- crecimiento: niveles que se revisan (tanda 20-jul) ---
    "emae_desest":        "143.3_NO_PR_2004_A_31",
    "emae_tendencia":     "143.3_NO_PR_2004_A_28",
    # --- actividad de alta frecuencia y fiscal ---
    "demanda_elec_total": "367.3_DEMANDA_TOTAL__13",
    "demanda_elec_resid": "367.3_DEMANDA_REIAL__19",
    "recaudacion_total":  "172.3_TL_RECAION_M_0_0_17",
    "ripte":              "158.1_REPTE_0_0_5",
    "desocupacion":       "42.3_EPH_PUNTUATAL_0_M_30",
}


def _dg_campo(d, *rutas):
    """La API anida en 'field' y 'dataset'. Tolera que cambien los nombres."""
    for ruta in rutas:
        v = d
        for tramo in ruta.split("."):
            if not isinstance(v, dict):
                v = None
                break
            v = v.get(tramo)
        if v not in (None, ""):
            return v
    return None


def _dg_una(sid):
    """Último valor publicado de una serie, con su metadata oficial."""
    j, fuente_date = get_full(DG_API, params={"ids": sid, "limit": 1,
                              "sort": "desc", "metadata": "full",
                              "format": "json"})
    datos = j.get("data") or []
    if not datos or len(datos[0]) < 2:
        return {"id": sid, "error": "sin datos"}

    fecha, valor = datos[0][0], datos[0][1]
    meta = next((m for m in (j.get("meta") or [])
                 if isinstance(m, dict) and (m.get("field") or m.get("dataset"))),
                {})
    return {
        "id": sid,
        "valor": valor,
        "fecha": fecha,
        "descripcion": _dg_campo(meta, "field.description", "dataset.title"),
        "unidades": _dg_campo(meta, "field.units"),
        "frecuencia": _dg_campo(meta, "field.frequency", "distribution.frequency"),
        "fuente": _dg_campo(meta, "dataset.source", "dataset.publisher.name"),
        "_fuente_date": fuente_date,
    }


def datosgob():
    """Baja las series curadas. Si una falla, las demás igual entran:
    perder una serie no puede costar las otras ocho."""
    out = {"_fuente": "apis.datos.gob.ar · Series de Tiempo APN",
           "_licencia": "Creative Commons Attribution 4.0"}
    for clave, sid in SERIES_DATOSGOB.items():
        try:
            out[clave] = _dg_una(sid)
        except Exception as e:
            out[clave] = {"id": sid, "error": str(e)}
            print(f"   [datosgob] {clave}: {e}")
    ok = sum(1 for k, v in out.items()
             if not k.startswith("_") and "error" not in v)
    print(f"   [datosgob] {ok}/{len(SERIES_DATOSGOB)} series OK")
    return out


# Qué buckets corre cada job (por cadencia):
#   diario   → oficial      (BCRA diario, INDEC mensual)
#   intradia → agregador + mercado (dólar/riesgo/cripto/commodities)
#   todo     → todo (default)
BLOQUES = {
    "oficial":   ("🟢 datos oficiales, redistribuibles", [
        ("inflacion", "INDEC · IPC", "inflacion"),
        ("bcra_monetarias", "BCRA · reservas/base/tasas", "bcra_monetarias"),
        ("dolar_oficial", "BCRA · dólar oficial", "bcra_dolar_oficial"),
        ("datosgob", "datos.gob.ar · EMAE, TCRM, saldo comercial", "datosgob")]),
    "agregador": ("🟡 API libre; revisar términos para uso comercial", [
        ("dolares", "dolarapi · dólar", "dolares"),
        ("mercado", "estado del mercado (abierto/cerrado)", "mercado_estado"),
        ("riesgo_pais", "argentinadatos · riesgo país", "riesgo_pais"),
        ("plazos_fijos", "argentinadatos · plazos fijos", "plazos_fijos")]),
    "mercado":   ("🔴 gratis de bajar, LICENCIADO para redistribución comercial", [
        ("local_data912", "data912 · acciones/bonos BYMA", "mercado_local"),
        ("cripto", "CoinGecko · BTC/ETH", "cripto"),
        ("yfinance", "yfinance · Merval/metales", "mercado_yf")]),
}
JOBS = {"diario": ["oficial"], "intradia": ["agregador", "mercado"],
        "todo": ["oficial", "agregador", "mercado"]}


# ===========================================================================
# 🟢 REM — Expectativas de mercado (BCRA). Alimenta el "esperado" y el sendero
#    proyectado de inflación, tasa (TAMAR) y dólar (TCN mayorista).
#
#    El REM se publica como INFORME mensual (PDF/Excel), no como API de sendero.
#    Por eso acá va transcripto: es el número OFICIAL publicado, con su fecha y
#    fuente — no un estimado propio. Se actualiza 1 vez al mes cuando sale el
#    informe (~día 6), copiando las medianas del cuadro. Toma 2 minutos.
#
#    Para automatizarlo más adelante: parsear el .xlsx de resultados del BCRA
#    (reemplazá rem() por esa lógica; el resto del pipeline no cambia).
#    Si el REM falta o queda desactualizado, la app muestra SOLO el dato oficial
#    (sin proyección). Nunca datos inventados.
# ===========================================================================
REM_FALLBACK = {
    "fecha_rem": "2026-07-06",                      # fecha de publicación del informe
    "fuente": "REM · BCRA (informe jul-2026)",
    # esperado = mediana del REM por mes (clave "YYYY-MM").
    "inflacion": {"esperado": {
        "2026-06": 2.0, "2026-07": 2.0, "2026-08": 1.8,
        "2026-09": 1.8, "2026-10": 1.7, "2026-11": 1.7, "2026-12": 1.8}},
    "tamar":     {"esperado": {"2026-07": 22.5, "2026-12": 22.0}},   # TNA
    "tcn":       {"esperado": {"2026-07": 1482, "2026-12": 1673}},   # $/USD mayorista
}

def rem():
    """Devuelve las expectativas del REM (inflación/tasa/dólar).
    Hoy: transcripción del informe (REM_FALLBACK). Mañana: parseo del xlsx."""
    return REM_FALLBACK

# El REM se apaga solo si está vencido: si nadie lo actualiza en ~45 días, las
# proyecciones y el "esperado" dejan de emitirse y la app muestra solo el dato
# oficial. Así el REM es opcional, nunca obligatorio, y jamás queda un dato viejo.
REM_VALIDEZ_DIAS = 45

def _rem_vigente(rem_data, dias=REM_VALIDEZ_DIAS):
    f = (rem_data or {}).get("fecha_rem")
    if not f:
        return False
    d = None
    for fmt in (None, "%Y-%m-%d", "%Y/%m/%d"):
        try:
            d = dt.datetime.fromisoformat(f) if fmt is None else dt.datetime.strptime(f, fmt)
            break
        except Exception:
            continue
    if d is None:
        return False
    return (dt.datetime.now() - d).days <= dias


# --- Helpers de fecha/formato -----------------------------------------------
_MES_ABBR = ["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"]
_MES_NOM  = ["enero","febrero","marzo","abril","mayo","junio",
             "julio","agosto","septiembre","octubre","noviembre","diciembre"]

def _mes_abbr(ym):   # "2026-06" -> "jun"
    try: return _MES_ABBR[int(ym[5:7]) - 1]
    except Exception: return ym

def _mes_nombre(ym): # "2026-06" -> "junio"
    try: return _MES_NOM[int(ym[5:7]) - 1]
    except Exception: return ym

def _fmt(x):         # 2.3 -> "2,3"
    try: return ("%.1f" % float(x)).replace(".", ",")
    except Exception: return str(x)


# --- Serie de inflación para el gráfico: oficial (INDEC) + proyección (REM) --
def build_infl_serie(rem_data, mens=None):
    """[{m, ym, v, tipo:'of'|'proy', nuevo?, esperado?}] del año en curso."""
    if mens is None:
        mens = get(f"{AD_IND}/inflacion")           # serie mensual completa INDEC
    if not mens:
        return None
    anio = mens[-1]["fecha"][:4]
    of = [{"m": _mes_abbr(x["fecha"][:7]), "ym": x["fecha"][:7],
           "v": x["valor"], "tipo": "of"}
          for x in mens if x["fecha"][:4] == anio and isinstance(x.get("valor"), (int, float))]
    if not of:
        return None
    esp_map = (((rem_data.get("inflacion", {}) or {}).get("esperado", {}) or {})
               if _rem_vigente(rem_data) else {})
    ult = of[-1]
    ult["nuevo"] = True
    if esp_map.get(ult["ym"]) is not None:
        ult["esperado"] = esp_map[ult["ym"]]
    # Proyección REM: meses posteriores al último dato oficial
    proy = [{"m": _mes_abbr(ym), "ym": ym, "v": v, "tipo": "proy"}
            for ym, v in sorted(esp_map.items()) if ym > ult["ym"]]
    return of + proy

def ipc_mensual(mens=None):
    """Serie mensual COMPLETA del IPC (todas las variaciones históricas), para
    que las calculadoras (inflación/UVA) se actualicen solas mes a mes en vez
    de depender de una serie embebida en el código de la app."""
    if mens is None:
        mens = get(f"{AD_IND}/inflacion")
    if not mens:
        return None
    return [{"ym": x["fecha"][:7], "v": x["valor"]} for x in mens
            if isinstance(x.get("valor"), (int, float))]

def uva_mensual(rows=None):
    """Valor de la UVA por mes (último día del mes), de la serie oficial diaria
    (BCRA vía argentinadatos). La calculadora UVA usa esto en vez de aproximarla
    con el IPC. Si falta, la app cae a la aproximación (nunca datos inventados)."""
    if rows is None:
        rows = get(f"{AD_IND}/uva")                 # [{fecha, valor}] diario
    if not rows:
        return None
    por_mes = {}
    for x in rows:                                  # en orden cronológico → queda el último
        ym = (x.get("fecha") or "")[:7]
        v = x.get("valor")
        if ym and isinstance(v, (int, float)):
            por_mes[ym] = v
    return [{"ym": ym, "v": v} for ym, v in sorted(por_mes.items())] or None


# --- Series de nivel (dólar y tasa): valor actual + sendero proyectado REM ----
# A diferencia de inflación (variación mensual → barras), dólar y tasa son
# NIVELES → la app los dibuja como línea (hoy sólido, proyección punteada).
def _dolar_actual(r):
    dd = (r.get("agregador", {}) or {}).get("dolares") or {}
    may = (dd.get("mayorista") or {}).get("venta") if isinstance(dd, dict) else None
    if may: return may
    pdd = (_prev("agregador").get("dolares") or {})
    may = (pdd.get("mayorista") or {}).get("venta")
    if may: return may
    do = (r.get("oficial", {}) or {}).get("dolar_oficial") or {}
    return do.get("tipo_cotizacion")

def _tasa_actual(r):
    bm = (r.get("oficial", {}) or {}).get("bcra_monetarias") or {}
    for k in ("tasa_tamar", "tasa_badlar"):
        v = (bm.get(k) or {}).get("valor") if isinstance(bm.get(k), dict) else None
        if v is not None:
            return v
    return None

def _serie_nivel(actual, esperado):
    """[{label, v, tipo}] = punto 'hoy' + puntos proyectados del REM.
    Si no hay proyección (REM vencido), devuelve solo 'hoy': la app muestra el
    valor sin sendero, en vez de caer a una proyección de muestra vieja."""
    if actual is None:
        return None
    pts = [{"label": "hoy", "v": round(float(actual), 1), "tipo": "of"}]
    for ym, v in sorted((esperado or {}).items()):
        pts.append({"label": _mes_abbr(ym), "ym": ym, "v": v, "tipo": "proy"})
    return pts

def build_dolar_serie(rem_data, r):
    esp = (rem_data.get("tcn", {}) or {}).get("esperado") if _rem_vigente(rem_data) else None
    return _serie_nivel(_dolar_actual(r), esp)

def build_tasa_serie(rem_data, r):
    esp = (rem_data.get("tamar", {}) or {}).get("esperado") if _rem_vigente(rem_data) else None
    return _serie_nivel(_tasa_actual(r), esp)


# --- Series HISTÓRICAS reales (para los gráficos de detalle) -----------------
# Reemplazan las series "de muestra" (generadas) del prototipo. Fuente gratis:
# argentinadatos (dólar por casa · 🟡, riesgo país · 🟡). Diario alcanza: el
# gráfico es contexto histórico; el valor de hoy lo pone el feed intradía.
HIST_DIAS = 370   # poco más de un año (para el rango "1A")

def _dolar_hist(casa, dias=HIST_DIAS):
    rows = get(f"{AD_COT}/dolares/{casa}")           # [{casa,compra,venta,fecha}]
    pts = [{"f": x.get("fecha"), "v": x.get("venta")}
           for x in rows if x.get("venta") is not None]
    return pts[-dias:]

def _riesgo_hist(dias=HIST_DIAS):
    rows = get(f"{AD_IND}/riesgo-pais")              # [{fecha,valor}]
    pts = [{"f": x.get("fecha"), "v": x.get("valor")}
           for x in rows if x.get("valor") is not None]
    return pts[-dias:]

def historicos():
    """Series históricas diarias por métrica, para los gráficos de detalle.
    Empezamos por dólar (todas las casas gratis) y riesgo país; el resto sigue
    con serie de muestra hasta conectar su fuente."""
    out = {}
    try:
        out["riesgo"] = _riesgo_hist()
    except Exception as e:
        out["riesgo"] = None; print(f"   [hist riesgo] {e}")
    for casa in ("blue", "oficial", "bolsa", "contadoconliqui", "cripto", "mayorista"):
        try:
            out[casa] = _dolar_hist(casa)
        except Exception as e:
            out[casa] = None; print(f"   [hist {casa}] {e}")
    return out


# --- Calendario económico: el calendario de difusión OFICIAL del INDEC (23.47-A) ----
# Antes (hasta el 14-dic-2026) las fechas salían de un patrón fijo ("el IPC sale el
# 14", "el EMAE el 22") y la app las mostraba como "fecha estimada". Comparado ese
# día con el calendario del INDEC: 6 de 7 publicaciones de diciembre tenían otra
# fecha (el IPC de noviembre figuraba para el 14 y sale el 15; "Industria y
# construcción de octubre" figuraba para el 28 y había salido el 9).
#
# Ahora se lee la página del calendario del INDEC (https://www.indec.gob.ar/Calendario/Fecha/0,
# la que abre el menú "Calendario de difusión" de indec.gob.ar). Esa página trae,
# en la variable CalendarJson, todas las publicaciones con fecha y hora. Coincide
# con el PDF del semestre (calendario_2sem2026.pdf, "Actualizado al 1/10/2026").
# Cada evento sale con conf=True ("fecha oficial") y el título tal cual lo escribe
# el INDEC. Se toman solo las publicaciones de la lista de abajo.
#
# 🔒 La página trae también datos personales de quien cargó cada evento (DNI y
# nombre). Por eso la respuesta NO se registra como crudo (no pasa por get()) y de
# cada evento se copian solo la fecha, la hora y el título.
#
# Las fechas del REM (BCRA) y de las licitaciones (Finanzas) se dejaron de mostrar:
# hasta tener su calendario oficial, no se publica una fecha que no se puede verificar.
INDEC_CALENDARIO = "https://www.indec.gob.ar/Calendario/Fecha/0"
# (patrón sobre el título oficial, importancia 1-3, ★destacado). Gana el primero que coincide.
CAL_INDEC = [
    (r"precios al consumidor \(IPC\)",                    3, True),
    (r"canasta b[aá]sica alimentaria",                    3, False),
    (r"Informe de avance del nivel de actividad",         3, False),
    (r"Estimador mensual de actividad econ[oó]mica",      2, False),
    (r"Intercambio comercial argentino",                  2, False),
    (r"Balanza de pagos",                                 2, False),
    (r"Mercado de trabajo\. Tasas",                       2, False),
    (r"producci[oó]n industrial manufacturero",           2, False),
    (r"coyuntura de la actividad de la construcci[oó]n",  2, False),
    (r"[IÍ]ndice de salarios",                            1, False),
    (r"costo de la construcci[oó]n \(ICC\)",              1, False),
    (r"precios mayoristas \(SIPM\)",                      1, False),
    (r"capacidad instalada en la industria",              1, False),
]


_CAL_VAR = None   # se compila al primer uso (el conector no importa re a nivel de módulo)
_JS_ESC = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def _js_literal(html_txt):
    """El string JS de `var CalendarJson = '...'`, crudo y decodificado como lo
    lee el navegador (escapes de barra, comillas, saltos, u+4 hex y x+2 hex).
    (None, None) si no está."""
    import re
    global _CAL_VAR
    if _CAL_VAR is None:
        _CAL_VAR = re.compile(r"\bvar\s+CalendarJson\s*=\s*'")
    m = _CAL_VAR.search(html_txt)
    if not m:
        return None, None
    out, k, n = [], m.end(), len(html_txt)
    ini = k
    while k < n:
        c = html_txt[k]
        if c == "'":
            return html_txt[ini:k], "".join(out)
        if c == "\\" and k + 1 < n:
            d = html_txt[k + 1]
            if d == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", html_txt[k + 2:k + 6]):
                out.append(chr(int(html_txt[k + 2:k + 6], 16))); k += 6; continue
            if d == "x" and re.fullmatch(r"[0-9a-fA-F]{2}", html_txt[k + 2:k + 4]):
                out.append(chr(int(html_txt[k + 2:k + 4], 16))); k += 4; continue
            if d in "\r\n":                       # continuación de línea
                k += 2 + (d == "\r" and html_txt[k + 2:k + 3] == "\n"); continue
            out.append(_JS_ESC.get(d, d)); k += 2; continue
        if c in "\r\n":
            return None, None                     # string JS sin cerrar en la línea
        out.append(c); k += 1
    return None, None


def _calendar_json(html_txt):
    """La lista de eventos de la página del INDEC, o None. Primero como la lee el
    navegador; si eso no es JSON válido, el texto crudo con la comilla simple
    escapada devuelta a comilla simple."""
    import re
    crudo, decod = _js_literal(html_txt)
    if crudo is None:
        return None
    for cand in (decod, crudo.replace("\\'", "'")):
        try:
            datos = json.loads(cand, strict=False)
        except ValueError:
            continue
        if (isinstance(datos, list) and datos and all(isinstance(e, dict) for e in datos)
                and not any(re.search(r'\\[u"\\/]', str(e.get("titulo_espaniol", ""))) for e in datos)):
            return datos
    return None


def calendario(dias=60, cap=25):
    import re, html
    hoy = _ahora_ar().date()
    hasta = hoy + dt.timedelta(days=dias)
    r = requests.get(INDEC_CALENDARIO, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()                               # a propósito, sin _registrar_crudo
    datos = _calendar_json(r.text)
    if not datos:
        raise ValueError("la página del INDEC no trajo el calendario (CalendarJson)")
    ev, vistos, hay_ipc = [], set(), False
    for e in datos:
        if not isinstance(e, dict) or e.get("publicado") == 0:
            continue
        titulo = " ".join(html.unescape(str(e.get("titulo_espaniol") or "")).split())
        fp = str(e.get("fechaPublicacion") or "")
        if not titulo or not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", fp):
            continue
        try:
            f = dt.date.fromisoformat(fp[:10])
        except ValueError:
            continue
        if not (hoy <= f <= hasta):
            continue
        for patron, imp, star in CAL_INDEC:
            if re.search(patron, titulo, re.IGNORECASE):
                hay_ipc = hay_ipc or star
                if (fp[:10], titulo) not in vistos:
                    vistos.add((fp[:10], titulo))
                    item = {"f": fp[:10], "t": titulo, "s": "INDEC", "star": star,
                            "conf": True, "imp": imp, "fuente": "Calendario de difusión del INDEC"}
                    # la hora, solo si los dos campos del INDEC dicen lo mismo
                    hora = re.sub(r"\D", "", str(e.get("hora") or ""))
                    if len(hora) == 4 and fp[11:16] == f"{hora[:2]}:{hora[2:]}":
                        item["h"] = fp[11:16]
                    ev.append(item)
                break
    # El IPC sale todos los meses: si en 60 días no aparece, los títulos cambiaron
    # y la lista estaría incompleta sin que nadie lo note. Mejor no mostrarla.
    if not hay_ipc:
        raise ValueError("el calendario del INDEC no trae el IPC en 60 días: ¿cambiaron los títulos?")
    ev.sort(key=lambda x: (x["f"], not x["star"], -x["imp"]))
    return ev[:cap]


# ===========================================================================
# Breaking news — detector genérico
#
#   Tipos de disparo:
#     · "agendado" → salta cuando cambia el período del dato oficial (ej. sale
#                    el IPC del mes). Trae "esperado" del REM → sorpresa/beat-miss.
#     · "umbral"   → salta cuando un valor cruza un nivel o marca récord (dólar,
#                    riesgo país, merval). No lleva "esperado".
#   Valencia (para el color en la app): "menos_mejor" | "mas_mejor" | "neutro".
#   Regla de oro: UNO solo a la vez, el de mayor prioridad (menor número). Escaso.
# ===========================================================================
def _breaking(bid, text, source, prioridad, metric=None, valor=None,
              esperado=None, valencia="neutro", label="Breaking news"):
    it = {"id": bid, "label": label, "text": text, "source": source,
          # CON zona: un ISO sin offset el navegador lo lee como hora LOCAL,
          # y el runner corre en UTC. Ese era el bug de las dos horas distintas
          # para el mismo hecho. Misma forma que el campo "actualizado", que la
          # app ya renderiza bien.
          "published_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
          "valencia": valencia, "_prioridad": prioridad}
    if metric is not None:   it["metric"]   = metric
    if valor is not None:    it["valor"]    = valor
    if esperado is not None: it["esperado"] = esperado
    return it

def _con_zona(iso):
    """Parsea un published_at y le garantiza zona. Devuelve datetime o None.

    Un published_at escrito ANTES del fix de zona viene sin offset y era UTC
    (el runner corre en UTC). Se normaliza siempre que se lee, porque el
    breaking del día se arrastra de corrida en corrida sin volver a crearse:
    si no se normalizara al leerlo, seguiría sin zona hasta expirar y la app
    le seguiría mostrando la hora corrida."""
    try:
        d = dt.datetime.fromisoformat(iso)
    except Exception:
        return None
    return d if d.tzinfo is not None else d.replace(tzinfo=dt.timezone.utc)

def _vigente(item):
    """True hasta las 23:59:59 HORA ARGENTINA del día de publicación.

    Antes comparaba naive contra naive y, como el runner corre en UTC, el corte
    caía a las 23:59:59 UTC = 21:00 ARG: el breaking se apagaba tres horas antes
    de medianoche. Ahora el día se cierra en hora argentina."""
    pub = _con_zona((item or {}).get("published_at", ""))
    if pub is None:
        return False
    fin = pub.astimezone(TZ_AR).replace(hour=23, minute=59, second=59,
                                        microsecond=0)
    return dt.datetime.now(dt.timezone.utc) <= fin

def _cruce_nivel(prev, cur, paso):
    """Si 'cur' cruzó hacia arriba un múltiplo de 'paso' respecto de 'prev',
    devuelve ese nivel; si no, None. (Para hitos de dólar/riesgo/merval.)"""
    try:
        prev, cur = float(prev), float(cur)
    except (TypeError, ValueError):
        return None
    if cur > prev:
        nivel = (int(cur // paso)) * paso
        if nivel > prev and nivel <= cur:
            return nivel
    return None

def _cruce_bidir(prev, cur, paso):
    """Cruce de un múltiplo de 'paso' en cualquier dirección (para tasas, que
    suben y bajan). Devuelve (nivel, subio) o (None, None)."""
    try:
        prev, cur = float(prev), float(cur)
    except (TypeError, ValueError):
        return None, None
    if prev == cur:
        return None, None
    lo, hi = sorted((prev, cur))
    nivel = (int(lo // paso) + 1) * paso
    if lo < nivel <= hi:
        return nivel, (cur > prev)
    return None, None

def detectar_breaking(r, rem_data):
    """Devuelve UN breaking (o None). Prioriza agendados sobre umbrales."""
    prev = _prev("breaking")
    # Normalizar la hora heredada: los dos caminos de abajo (mantener el del día
    # y conservar la hora del mismo evento) arrastran published_at tal cual. Si
    # viene de antes del fix de zona, sin esto se arrastra sin offset hasta que
    # expire y la app le sigue mostrando la hora de UTC.
    if isinstance(prev, dict) and prev.get("published_at"):
        _d = _con_zona(prev["published_at"])
        if _d is not None:
            prev["published_at"] = _d.isoformat(timespec="seconds")
    cand = []

    # 1) AGENDADO — Inflación (INDEC). Sale ~día 14. valencia: menos es mejor.
    of = r.get("oficial", {})
    infl = of.get("inflacion")
    if isinstance(infl, dict) and not infl.get("error"):
        mes = infl.get("ultimo_mes")
        prev_mes = ((_prev("oficial").get("inflacion") or {}) or {}).get("ultimo_mes")
        if mes and mes != prev_mes and infl.get("mensual") is not None:
            esp = (((rem_data.get("inflacion", {}) or {}).get("esperado", {}) or {}).get(mes)
                   if _rem_vigente(rem_data) else None)
            cand.append(_breaking(
                f"ipc-{mes}",
                f"Inflación de {_mes_nombre(mes)}: {_fmt(infl['mensual'])}%\u00a0mensual",
                "INDEC", prioridad=1, metric="inflacion",
                valor=infl["mensual"], esperado=esp, valencia="menos_mejor"))

    # 2) UMBRAL — Tasa TAMAR cruza un entero % (sube o baja). valencia: neutro.
    bm = of.get("bcra_monetarias") or {}
    tam = (bm.get("tasa_tamar") or {}).get("valor") if isinstance(bm.get("tasa_tamar"), dict) else None
    if tam is not None:
        prev_tam = (((_prev("oficial").get("bcra_monetarias") or {}) or {}).get("tasa_tamar") or {}).get("valor")
        nivel, subio = _cruce_bidir(prev_tam, tam, 1)   # paso=1 punto; ajustable
        if nivel is not None:
            cand.append(_breaking(
                f"tamar-{int(nivel)}-{'up' if subio else 'dn'}",
                f"Tasa TAMAR: {'superó' if subio else 'perforó'} el {int(nivel)}%",
                "BCRA", prioridad=2, metric="tasa",
                valor=tam, valencia="neutro"))

    # 3) UMBRAL — Dólar mayorista cruza un múltiplo de $50 (hito). valencia: neutro.
    ag = r.get("agregador", {})
    dd = ag.get("dolares")
    if isinstance(dd, dict) and not dd.get("error"):
        may = (dd.get("mayorista") or {}).get("venta")
        prev_may = (((_prev("agregador").get("dolares") or {}) or {}).get("mayorista") or {}).get("venta")
        lvl = _cruce_nivel(prev_may, may, 50)
        if lvl:
            cand.append(_breaking(
                f"usd-mayorista-{int(lvl)}",
                f"El dólar mayorista superó los ${int(lvl):,}".replace(",", "."),
                "A3 · BCRA", prioridad=3, metric="dolar",
                valor=may, valencia="neutro"))

    # 4) UMBRAL — Riesgo país cruza un múltiplo de 50 pb. valencia: menos es mejor.
    rp = ag.get("riesgo_pais")
    if isinstance(rp, dict) and rp.get("valor") is not None:
        prev_rp = (_prev("agregador").get("riesgo_pais") or {}).get("valor")
        # récord a la baja o cruce hacia arriba: reportamos el cruce de nivel
        lvl = _cruce_nivel(prev_rp, rp["valor"], 50)
        if lvl:
            cand.append(_breaking(
                f"riesgo-{int(lvl)}",
                f"Riesgo país: superó los {int(lvl)} puntos básicos",
                "JP Morgan · EMBI", prioridad=4, metric="riesgo",
                valor=rp["valor"], valencia="menos_mejor"))

    # (Se agregan más igual: merval récord, reservas, fiscal, etc.)

    if not cand:
        # Sin evento nuevo: mantené el último del día si sigue vigente.
        return prev if (prev and _vigente(prev)) else None

    cand.sort(key=lambda x: x["_prioridad"])
    best = cand[0]
    best.pop("_prioridad", None)
    # Si es el MISMO evento que ya estaba, conservá su hora original (no resetear).
    if prev and prev.get("id") == best["id"]:
        best["published_at"] = prev.get("published_at", best["published_at"])
    return best


# ===========================================================================
# Breaking news → TELEGRAM (inmediato, en el momento que se detecta)
#
#   La app muestra UN breaking a la vez (detectar_breaking). Telegram quiere
#   UN AVISO POR EVENTO: si el mismo momento sale el IPC y salta el dólar, la
#   app muestra uno, pero el canal manda los dos.
#
#   Por eso hay dos caminos con la MISMA detección:
#     · detectar_breaking()      → uno (para la app). NO se toca.
#     · detectar_breaking_todos()→ todos los candidatos nuevos (para Telegram).
#
#   Anti-repetición: guardamos en Supabase (bucket "breaking_tg") la lista de
#   ids ya publicados HOY. Un id se publica una sola vez. Al cambiar el día,
#   la lista se reinicia sola (comparamos la fecha guardada con hoy).
#
#   Los saltos de dólar/Merval usan ESCALONES de 5%: +5% avisa, +7% calla,
#   +10% vuelve a avisar (el id lleva el escalón: usd-salto-5, usd-salto-10).
# ===========================================================================
TG_CHAT_ID = "-1004388956898"        # canal @guarismo_ar (no es secreto)
TG_SALTO_PCT = 5                     # umbral de salto para dólar y Merval

def _to_telegram(texto):
    """Publica en el canal. Requiere TELEGRAM_TOKEN en el entorno.
    Si no está, no hace nada (el pipeline de datos no depende de esto)."""
    import os
    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        print("   [telegram] sin TELEGRAM_TOKEN; se omite el envío.")
        return False
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": TG_CHAT_ID, "text": texto,
                  "parse_mode": "Markdown",
                  "disable_web_page_preview": True},
            timeout=TIMEOUT)
        if not r.ok:
            print(f"   [telegram] {r.status_code}: {r.text[:120]}")
            return False
        return True
    except Exception as e:
        print(f"   [telegram] error: {e}")
        return False

def _escalon_pct(base, actual, paso=TG_SALTO_PCT):
    """Mayor múltiplo de 'paso' que |variación %| alcanzó. 0 si no llegó a 'paso'.
    Ej: base=1000, actual=1075 → +7,5% → escalón 5. actual=1105 → escalón 10.
    Devuelve (escalon_abs, signo) donde signo es +1 (subió) o -1 (bajó)."""
    try:
        base, actual = float(base), float(actual)
        if base <= 0:
            return 0, 0
    except (TypeError, ValueError):
        return 0, 0
    var = (actual / base - 1) * 100
    esc = (int(abs(var) // paso)) * paso
    return esc, (1 if var > 0 else -1)

def _brk_saltos_dolar(r):
    """Saltos de 5% del dólar blue: contra el cierre de ayer Y contra la
    apertura de hoy. Devuelve lista de breaking (puede haber 0, 1 o 2)."""
    out = []
    dd = (r.get("agregador", {}) or {}).get("dolares") or {}
    blue = dd.get("blue") or {}
    v = blue.get("venta")
    if v is None:
        return out

    # a) vs CIERRE DE AYER — el conector ya lo guarda en cierre_valor.
    cierre = blue.get("cierre_valor")
    esc, signo = _escalon_pct(cierre, v)
    if esc >= TG_SALTO_PCT:
        dir_txt = "subió" if signo > 0 else "bajó"
        out.append(_breaking(
            f"usd-apertura-{esc}-{'up' if signo>0 else 'dn'}",
            f"El dólar blue {dir_txt} {esc}% respecto del cierre anterior\n"
            f"Ahora: ${int(v):,}".replace(",", "."),
            "dolarapi", prioridad=1, metric="dolar", valor=v,
            valencia="neutro", label="🔴 Salto del dólar"))

    # b) vs APERTURA DE HOY — bucket "apertura" (lo guarda guardar_apertura()).
    ap = (_prev("apertura").get("blue") or {}).get("valor")
    esc2, signo2 = _escalon_pct(ap, v)
    if esc2 >= TG_SALTO_PCT:
        dir_txt = "subió" if signo2 > 0 else "bajó"
        out.append(_breaking(
            f"usd-intradia-{esc2}-{'up' if signo2>0 else 'dn'}",
            f"El dólar blue {dir_txt} {esc2}% en el día\n"
            f"Ahora: ${int(v):,}".replace(",", "."),
            "dolarapi", prioridad=1, metric="dolar", valor=v,
            valencia="neutro", label="🔴 Salto del dólar"))
    return out

def _brk_saltos_merval(r):
    """Salto de 5% del Merval, contra el cierre anterior (yfinance ya da var_pct
    intradía; para el salto vs cierre usamos el bucket 'apertura')."""
    out = []
    mkt = (r.get("mercado", {}) or {}).get("yfinance") or {}
    mv = (mkt.get("indices") or {}).get("Merval") or {}
    v = mv.get("precio")
    if v is None:
        return out
    ap = (_prev("apertura").get("merval") or {}).get("valor")
    esc, signo = _escalon_pct(ap, v)
    if esc >= TG_SALTO_PCT:
        dir_txt = "subió" if signo > 0 else "bajó"
        out.append(_breaking(
            f"merval-{esc}-{'up' if signo>0 else 'dn'}",
            f"El Merval {dir_txt} {esc}% en el día\n"
            f"Ahora: {v/1_000_000:.2f}".replace(".", ",") + " M pts",
            "BYMA", prioridad=2, metric="merval", valor=v,
            valencia="neutro", label="🔴 Salto del Merval"))
    return out

def detectar_breaking_todos(r, rem_data):
    """TODOS los breaking nuevos (para Telegram). Reusa detectar_breaking para
    los agendados/umbral existentes, y suma los saltos de 5%."""
    todos = []
    # Los que ya detecta el sistema (IPC, TAMAR, dólar $50, riesgo país):
    uno = detectar_breaking(r, rem_data)
    if uno and not uno.get("error"):
        todos.append(uno)
    # Los saltos de 5% (nuevos):
    todos += _brk_saltos_dolar(r)
    todos += _brk_saltos_merval(r)
    return todos

def _fmt_breaking_tg(b):
    """Texto del posteo de breaking para Telegram."""
    label = b.get("label", "🔴 Breaking news")
    ahora = _ahora_ar().strftime("%H:%M")
    L = [f"*{label}* · {ahora}", "", b.get("text", "")]
    esp = b.get("esperado")
    if esp is not None and b.get("valor") is not None:
        try:
            dif = float(b["valor"]) - float(esp)
            comp = "por encima" if dif > 0 else "por debajo" if dif < 0 else "en línea"
            L.append(f"_Esperado: {_fmt(esp)}% · {comp} de lo previsto (REM)_")
        except Exception:
            pass
    L.append("")
    L.append("_Más en_ guarismo.com.ar")
    return "\n".join(L)

def publicar_breaking_tg(r, rem_data):
    """Detecta todos los breaking nuevos y publica en Telegram los que no se
    hayan publicado hoy. Mantiene el registro en el bucket 'breaking_tg'."""
    todos = detectar_breaking_todos(r, rem_data)
    if not todos:
        return None

    hoy = _ahora_ar().date().isoformat()
    reg = _prev("breaking_tg") or {}
    # Reinicio diario: si el registro es de otro día, empezamos limpio.
    ya = set(reg.get("ids", [])) if reg.get("fecha") == hoy else set()

    publicados = list(ya)
    for b in todos:
        bid = b.get("id")
        if not bid or bid in ya:
            continue
        if _to_telegram(_fmt_breaking_tg(b)):
            publicados.append(bid)
            print(f"   [telegram breaking] {bid}")

    # Devolvemos el registro actualizado para escribirlo en Supabase.
    return {"fecha": hoy, "ids": publicados}

def guardar_apertura(r):
    """Guarda el valor de apertura de hoy (blue + Merval) la PRIMERA vez que el
    mercado está abierto en el día. El resto del día no lo pisa. Al otro día,
    como la fecha cambia, se vuelve a guardar. Auto-gestionado, sin mantenimiento.
    Sirve para medir los saltos intradía (vs apertura)."""
    est = (r.get("agregador", {}) or {}).get("mercado") or {}
    if not est.get("abierto"):
        return None
    hoy = _ahora_ar().date().isoformat()
    prev = _prev("apertura")
    if prev.get("fecha") == hoy:
        return None                     # ya guardamos la apertura de hoy
    dd = (r.get("agregador", {}) or {}).get("dolares") or {}
    blue = (dd.get("blue") or {}).get("venta")
    mkt = (r.get("mercado", {}) or {}).get("yfinance") or {}
    merval = ((mkt.get("indices") or {}).get("Merval") or {}).get("precio")
    ap = {"fecha": hoy}
    if blue is not None:
        ap["blue"] = {"valor": blue}
    if merval is not None:
        ap["merval"] = {"valor": merval}
    return ap if (blue is not None or merval is not None) else None


def main():
    job = sys.argv[1] if len(sys.argv) > 1 else "todo"
    if job not in JOBS:
        print(f"Uso: python {sys.argv[0]} [diario|intradia|todo]"); return 1

    # Traza de la corrida: qué código produjo estas capturas y cuándo.
    # GITHUB_SHA lo inyecta Actions; en local queda "local". Con el commit,
    # cualquiera puede ver en el repo el código exacto que generó el dato.
    r = {
        "actualizado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "_traza": {
            "commit": os.getenv("GITHUB_SHA", "local"),
            "workflow": os.getenv("GITHUB_WORKFLOW", "local"),
            "run": os.getenv("GITHUB_RUN_ID", ""),
        },
    }
    for nombre_bucket in JOBS[job]:
        licencia, items = BLOQUES[nombre_bucket]
        r[nombre_bucket] = {"_licencia": licencia}
        for clave, etiqueta, fn_name in items:
            r[nombre_bucket][clave] = bloque(etiqueta, globals()[fn_name])

    # --- REM + serie de inflación + breaking news ---------------------------
    rem_data = rem()
    if isinstance(rem_data, dict):
        rem_data = {**rem_data, "_vigente": _rem_vigente(rem_data)}
    if "oficial" in r:                              # solo cuando corre el bloque oficial
        r["oficial"]["rem"] = rem_data
        mens_raw = None                             # serie mensual IPC (se baja 1 vez)
        try:
            mens_raw = get(f"{AD_IND}/inflacion")
        except Exception as e:
            print(f"   [ipc] {e}")
        if isinstance(mens_raw, list) and mens_raw:
            r["oficial"]["ipc_mensual"] = ipc_mensual(mens_raw)   # para las calculadoras
        r["oficial"]["uva_mensual"] = bloque("UVA mensual (BCRA)", uva_mensual)  # calc UVA real
        r["oficial"]["calendario"] = bloque("calendario (INDEC)", calendario)
        r["oficial"]["infl_serie"] = bloque("serie inflación (INDEC+REM)",
                                            lambda: build_infl_serie(rem_data, mens_raw))
        r["oficial"]["dolar_serie"] = bloque("serie dólar (nivel+REM)",
                                             lambda: build_dolar_serie(rem_data, r))
        r["oficial"]["tasa_serie"] = bloque("serie tasa TAMAR (nivel+REM)",
                                            lambda: build_tasa_serie(rem_data, r))
        hist = bloque("series históricas (dólar+riesgo)", historicos)
        if isinstance(hist, dict):
            r["hist"] = hist                        # fila propia; la app lee raw.hist
    brk = bloque("breaking news", lambda: detectar_breaking(r, rem_data))
    if brk and not brk.get("error"):
        r["breaking"] = brk                         # fila propia; la app lee raw.breaking
        print(f"   [breaking] {brk.get('id')} · {brk.get('text','')[:48]}")

    # --- Apertura del día (para los saltos intradía) ------------------------
    # Se guarda una vez al abrir el mercado; el resto del día no se pisa.
    ap = guardar_apertura(r)
    if ap:
        r["apertura"] = ap                          # bucket propio en Supabase
        print(f"   [apertura] guardada: {ap.get('fecha')}")

    # --- Breaking news → Telegram (inmediato, un aviso por evento) ----------
    # Corre solo cuando hay datos de mercado (bloque agregador/mercado presente).
    if "agregador" in r:
        reg = bloque("breaking → telegram", lambda: publicar_breaking_tg(r, rem_data))
        if reg:
            r["breaking_tg"] = reg                  # registro de ids ya publicados hoy

    with open("guarismo_datos.json", "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2, default=str)
    print("\n✔ Escrito guarismo_datos.json")

    try:
        to_supabase(r)
    except Exception as e:
        print(f"   [supabase] error: {e}")

    # --- Archivo sellado (append-only, con cadena de hashes) ----------------
    # Va DESPUÉS de to_supabase y nunca puede interrumpir la corrida.
    try:
        to_historico(r)
    except Exception as e:
        print(f"   [archivo] error: {e}")

    # --- Espejo del crudo (respaldo de las respuestas originales) -----------
    try:
        to_crudo(r)
    except Exception as e:
        print(f"   [crudo] error: {e}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
