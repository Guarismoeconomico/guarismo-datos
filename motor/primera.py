#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/primera.py — LA BUSQUEDA DE "PRIMERA VERSION" (informe R1).
SOLO LECTURA.

QUE CONTESTA (consulta 23.78-A, 17-dic-2026)
    Para cada periodo pedido: cual es la PRIMERA captura de Guarismo en la que
    ese periodo figura con un valor, y que numero traia. Y solo lo contesta si
    la captura ANTERIOR demuestra que ese periodo todavia no estaba.

    Son siempre dos hechos con fecha: "no figuraba en la captura del X, figura
    en la del Y". Nunca "la primera que publico la fuente": Guarismo mira una
    vez por dia, y entre X e Y pudo haber otra version que no vio.

    No calcula nada sobre los numeros: ni diferencias, ni variaciones entre
    primeras versiones (23.80-A).

    Esto NO es la hoja del informe: es la busqueda que la va a alimentar.
    Imprime el resultado y lo deja en JSON.

COMO BUSCA
    Usa el indice y el lector que ya existen (indice.py, indec.py, asof.py) y
    no los toca. De todas las capturas que sirven (OK y con la integridad en
    orden) toma la primera que trae el periodo con valor. Esa es la candidata;
    la captura que sirve inmediatamente antes es "la anterior". El lector
    baja las dos aparte del indice y las comprueba enteras: el numero que se
    entrega y la ausencia que se afirma salen de esa lectura, no del indice.

    ENTRE LA ANTERIOR Y LA PRIMERA puede haber dias sin captura que sirva:
      · un HUECO (fallo la descarga o el guardado) o un dia sin ninguna captura
        de la serie: de ese dia no quedo ningun archivo. No impide contestar,
        pero se informa siempre: la ventana en la que aparecio el periodo es
        mas ancha que un dia (consulta 23.83).
      · algo guardado que no se puede usar: una captura FALLIDA, DEGRADADA o con
        problemas de integridad, o un Excel que ningun manifiesto nombra. Pudo
        traer el periodo antes, y no se puede afirmar lo contrario. Entonces la
        respuesta es NO_DEMOSTRADA.
    Lo mismo si MAS ATRAS hay una captura que no sirve y que llegaba hasta ese
    periodo: pudo aparecer, desaparecer y volver.

    LIMITE CONOCIDO: si esa captura de mas atras es ilegible (no se sabe hasta
    donde llegaba), o es un Excel sin manifiesto, no se detecta. Para que
    importe, el periodo tendria que haber aparecido, desaparecido y vuelto.

RESULTADOS POSIBLES, uno por periodo
    PRIMERA        hay primera version demostrada: valor, captura y anterior
    YA_ESTABA      figura desde la primera captura del archivo: la primera
                   version es anterior a Guarismo y no la tenemos
    NO_DEMOSTRADA  hay una candidata, pero lo anterior no alcanza para afirmar
                   que sea la primera. No se entrega el numero
    NO_FIGURA      ninguna captura que sirva trae ese periodo con un valor

USO
    python motor/primera.py                                 # los ultimos 3 periodos
    python motor/primera.py --serie=indec_emae_desest --ultimos=3
    python motor/primera.py --serie=indec_emae_desest --periodos=2026-07,2026-08
    ... --salida=primera.json   ademas, el resultado en JSON (el mismo archivo da
                                siempre el mismo; el bloque "archivo" y los
                                sellos cambian cuando entran capturas nuevas)

    --ultimos=N son los N periodos mas nuevos de la ultima captura que sirve.
    --periodos acepta AAAA-MM o AAAA-MM-DD, separados por coma. Tope: 36.
    --serie: las mismas de asof.py (indec_* del Excel del INDEC; las demas, de
    datos.gob). --raiz=carpeta es solo para pruebas.

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  contesto (cualquier resultado: es informacion)
    1  no se pudo leer R2 o armar el indice, o el lector no pudo comprobar una
       captura: falla ruidoso a proposito y no entrega ningun numero
    2  parametros invalidos, serie inexistente o faltan variables de entorno
"""

import hashlib
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asof import (PERIODO, SERIE, ErrorLector, _canon, _dia, _es_indec,  # noqa: E402
                  _iso, _origen, _usable, leer_serie, leer_serie_indec)
from indec import _hora_nombre, _sin_host  # noqa: E402
from indice import BUCKET_DEFAULT, RAIZ_REPO, cliente_r2, construir_indice  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

SERIE_DEFAULT = "indec_emae_desest"
ULTIMOS_DEFAULT = 3
TOPE = 36


class _Lector:
    """Lee capturas con el lector de asof.py, que las comprueba enteras.

    valores() lee UNA captura por contenido. En las del INDEC alcanza con la
    huella, que el indice calculo de los puntos; en datos.gob la huella del
    indice es la que declara el archivo, y por eso ahi va por objeto.
    comprobada() baja y comprueba ESA captura (una vez cada una)."""

    def __init__(self, s3, bucket, serie):
        self.s3, self.bucket, self.serie = s3, bucket, serie
        self.leer = leer_serie_indec if _es_indec(serie) else leer_serie
        self.por_huella, self.por_captura = {}, {}

    def valores(self, cap):
        h = cap["sha256_puntos"] if _es_indec(self.serie) else cap["sha256_objeto"]
        if h not in self.por_huella:
            self.por_huella[h] = self.comprobada(cap)["valores"]
        return self.por_huella[h]

    def comprobada(self, cap):
        clave = (cap["capturado_utc"], cap["objeto"],
                 (cap.get("constancia") or {}).get("manifiesto"))
        if clave not in self.por_captura:
            try:
                self.por_captura[clave] = self.leer(self.s3, self.bucket, cap, self.serie)
            except ErrorLector as e:
                raise ErrorLector(f"captura del {cap['capturado_arg']}: {e}") from e
        return self.por_captura[clave]


def _intento(c):
    """Una captura que no sirve, con el porque."""
    ok = c["integridad"] == "ok"
    return {"capturado_arg": c["capturado_arg"], "objeto": c["objeto"],
            "manifiesto": (c.get("constancia") or {}).get("manifiesto"),
            "estado": c["estado"] if ok else "INTEGRIDAD",
            "motivo": _sin_host(c["motivo"] if ok else c["integridad"])}


def _existe(c):
    """Pudo haber un archivo ese dia, sirva o no. Un HUECO es un dia sin
    archivo, salvo que su propio registro tenga problemas de integridad."""
    return c["estado"] != "HUECO" or c["integridad"] != "ok"


def _dias_sin_captura(caps, desde, hasta):
    """Los dias estrictamente entre dos fechas en los que no hay ninguna captura
    de esta serie: no hubo corrida, o la corrida no la trajo."""
    con = {_dia(c) for c in caps}
    d, fin, out = date.fromisoformat(desde) + timedelta(days=1), date.fromisoformat(hasta), []
    while d < fin:
        if d.isoformat() not in con:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _ficha(cap, leida):
    return {"origen": _origen(cap),
            "serie_ese_dia": {k: leida[k] for k in ("n", "desde", "hasta")}}


def primera_version(lector, caps, periodo, huerfanos=()):
    """La primera version de `periodo` en `caps` (las capturas de una serie, en
    orden). `huerfanos`: los Excel guardados que ningun manifiesto nombra.
    Lanza ErrorLector si alguna de las dos no se puede comprobar."""
    base = {"serie": lector.serie, "periodo": periodo}
    i = next((k for k, c in enumerate(caps)
              if _usable(c) and lector.valores(c).get(periodo) is not None), None)
    if i is None:
        return {**base, "resultado": "NO_FIGURA"}
    previas = [k for k in range(i) if _usable(caps[k])]
    dia = _dia(caps[i])
    if not previas:
        malas = [_intento(c) for c in caps[:i] if _existe(c)]
        if malas:
            return {**base, "resultado": "NO_DEMOSTRADA", "figura_el": dia, "entre": malas,
                    "motivo": "ninguna captura anterior sirve para comprobar que no estaba"}
        return {**base, "resultado": "YA_ESTABA", "figura_el": dia}
    j = previas[-1]
    entre = [_intento(c) for c in caps[j + 1:i]]
    no = {**base, "resultado": "NO_DEMOSTRADA", "figura_el": dia, "no_figuraba_el": _dia(caps[j])}
    antes_de = [c for c in caps[:j] if not _usable(c) and (c["hasta"] or "") >= periodo]
    if antes_de:
        return {**no, "entre": [_intento(c) for c in antes_de],
                "motivo": "una captura anterior que no se puede usar llega hasta ese periodo"}
    sueltos = [o for o in huerfanos if _hora_nombre(o) is None or
               caps[j]["capturado_utc"] < _iso(_hora_nombre(o)) < caps[i]["capturado_utc"]]
    if sueltos:
        return {**no, "entre": entre, "sin_manifiesto": sueltos,
                "motivo": "entre las dos hay un archivo guardado que ningun manifiesto nombra"}
    if any(_existe(c) for c in caps[j + 1:i]):
        return {**no, "entre": entre,
                "motivo": "entre las dos hay una captura que no se puede usar"}

    # La respuesta sale de bajar y comprobar ESAS dos capturas, no del indice.
    antes, ahora = lector.comprobada(caps[j]), lector.comprobada(caps[i])
    valor = ahora["valores"].get(periodo)
    if valor is None or antes["valores"].get(periodo) is not None:
        raise ErrorLector("la segunda lectura no coincide con la busqueda")
    return {**base, "resultado": "PRIMERA", "valor": valor, "meta": ahora["meta"],
            "primera": _ficha(caps[i], ahora),
            "anterior": {**_ficha(caps[j], antes),
                         # datos.gob puede listar un periodo sin valor (null)
                         "periodo": "SIN_VALOR" if periodo in antes["valores"] else "NO_FIGURABA"},
            "entre": entre,
            "dias_sin_captura": _dias_sin_captura(caps, _dia(caps[j]), dia)}


def buscar(s3, bucket, indice, serie, periodos=None, ultimos=ULTIMOS_DEFAULT, huerfanos=()):
    """{"serie", "archivo", "periodos": [resultado, ...]}, del periodo mas viejo
    al mas nuevo. Sin `periodos`, los `ultimos` de la ultima captura que sirve."""
    caps, lector = indice[serie], _Lector(s3, bucket, serie)
    sirven = [c for c in caps if _usable(c)]
    if not sirven:
        raise ErrorLector("no hay ninguna captura de esta serie que sirva")
    if not periodos:
        ultima = lector.valores(sirven[-1])
        periodos = sorted(p for p, v in ultima.items() if v is not None)[-ultimos:]
    return {"serie": serie,
            "archivo": {"primera_captura": _dia(sirven[0]), "ultima_captura": _dia(sirven[-1]),
                        "capturas": len(caps), "que_sirven": len(sirven)},
            "periodos": [primera_version(lector, caps, p, huerfanos)
                         for p in sorted(set(periodos))]}


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def _imprimir_captura(rotulo, f):
    o, s = f["origen"], f["serie_ese_dia"]
    print(f"   {rotulo}: {o['capturado_arg']} · la serie iba de {s['desde']} a {s['hasta']}")
    print(f"      objeto: {o['objeto']}")
    print(f"      sha256 {o['sha256_objeto']} · sello: {o['dia_de_sello'] or 'todavia no'}")
    if "constancia" in o:
        k = o["constancia"]
        print(f"      prueba del dia: {k['manifiesto']}")
        print(f"      sha256 {k['sha256_manifiesto']} · sello: {k['dia_de_sello'] or 'todavia no'}")


def _imprimir(r):
    res = r["resultado"]
    print(f"\n▸ {r['periodo']} · {res}")
    if res == "PRIMERA":
        print(f"   valor: {r['valor']!r}")
        _imprimir_captura("no figuraba en" if r["anterior"]["periodo"] == "NO_FIGURABA"
                          else "estaba sin valor en", r["anterior"])
        _imprimir_captura("figura en", r["primera"])
    elif res == "YA_ESTABA":
        print(f"   ya estaba en la primera captura del archivo ({r['figura_el']}): no tenemos "
              "su primera version")
    elif res == "NO_DEMOSTRADA":
        print(f"   figura en la captura del {r['figura_el']}, pero {r['motivo']}")
    else:
        print("   ninguna captura que sirva trae este periodo con un valor")
    for o in r.get("sin_manifiesto") or []:
        print(f"      guardado sin manifiesto: {o}")
    for e in r.get("entre") or []:
        print(f"      captura que no se usa: {e['capturado_arg']} · {e['estado']} · {e['motivo']}")
    if r.get("dias_sin_captura"):
        print("      en el medio, dias sin ninguna captura de esta serie: "
              + ", ".join(r["dias_sin_captura"]))


def _parametros(argv):
    """(args, periodos, ultimos) o None si algo no es valido."""
    args = {"serie": SERIE_DEFAULT}
    for a in argv:
        k, igual, v = a.partition("=")
        if not igual or k not in ("--serie", "--periodos", "--ultimos", "--salida", "--raiz"):
            return None
        args[k[2:]] = v.strip()
    if not SERIE.match(args["serie"]):
        return None
    periodos = []
    for p in (args.get("periodos") or "").split(","):
        p = p.strip()
        if not p:
            continue
        if not PERIODO.match(p):
            return None
        p = p + "-01" if len(p) == 7 else p
        try:
            date.fromisoformat(p)
        except ValueError:
            return None
        periodos.append(p)
    u = args.get("ultimos") or str(ULTIMOS_DEFAULT)
    if not (u.isascii() and u.isdigit() and len(u) <= 2) or not 1 <= int(u) <= TOPE \
            or len(set(periodos)) > TOPE:
        return None
    return args, periodos, int(u)


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la primera version de cada periodo · SOLO LECTURA")
    print("=" * 66)
    leidos = _parametros(argv)
    if leidos is None:
        print("✗ parametros: --serie=nombre [--ultimos=N | --periodos=AAAA-MM,AAAA-MM] "
              f"[--salida=archivo] (hasta {TOPE} periodos)")
        return 2
    args, periodos, ultimos = leidos
    serie, bucket = args["serie"], os.getenv("R2_BUCKET") or BUCKET_DEFAULT
    # Los errores van sin su texto: puede traer el host de R2, y el log es publico.
    try:
        s3 = cliente_r2()
        if s3 is None:
            print("✗ faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")
            return 2
        if _es_indec(serie):
            from indec import construir_indice_indec as construir
        else:
            construir = construir_indice
        indice, _, notas = construir(s3, bucket, raiz=args.get("raiz") or RAIZ_REPO)
    except Exception as e:
        print(f"✗ no pude armar el indice: {type(e).__name__}")
        return 1
    if serie not in indice:
        print(f"✗ la serie '{serie}' no esta en el archivo. Hay: {', '.join(sorted(indice))}")
        return 2
    try:
        r = buscar(s3, bucket, indice, serie, periodos, ultimos,
                   notas.get("excel_sin_manifiesto") or ())
    except ErrorLector as e:
        print(f"✗ el lector no pudo comprobar una captura: {e}")
        print("   No se entrega ningun numero. Revisar el objeto antes de seguir.")
        return 1
    except Exception as e:
        print(f"✗ no se pudo volver a leer una captura: {type(e).__name__}. "
              "No se entrega ningun numero.")
        return 1
    a = r["archivo"]
    print(f"   {serie} · {a['capturas']} capturas, {a['que_sirven']} que sirven · "
          f"del {a['primera_captura']} al {a['ultima_captura']}")
    for p in r["periodos"]:
        _imprimir(p)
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
