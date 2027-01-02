#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor/hoja_serie.py — la HOJA CANONICA de "serie entera a una fecha", y su archivo. Testigo: HOJASERIE.

Funcion pura: toma lo que escribio motor/serie.py y arma guarismo.hoja/2, tipo "serie", con textos fijos, y
los bytes exactos de "serie.csv" (23.171-A: siempre caratula mas archivo). No lee el almacen.

EL ARCHIVO (23.172): el formato de la 23.148-A (punto y coma, UTF-8 con marca, CRLF, comillas), dos columnas.
    Periodo: 2026-07-15, 2026-07, 2026-T3, 2026-S2 o 2026, segun la frecuencia. Valor: el numero completo, con
    coma decimal y SIN punto de miles (con punto, otro programa lo lee como texto). Sin valor: celda vacia.
    NO VIAJA en el paquete: la ventanilla lo rehace desde la captura y compara su huella (23.175-A).

Controla que los puntos den la huella de la serie que cita la captura: el archivo no puede decir otra cosa.

ESTA HOJA NO SE ENTREGA A NADIE hasta que la ventanilla publicada sepa comprobarla.

USO     python motor/hoja_serie.py --entrada=serie.json --salida=carpeta/hoja.json     (y deja serie.csv al lado)
SALIDAS 0 hoja armada · 1 la entrada no se pudo leer o no cierra · 2 parametros o la salida ya existe · 3 no hay hoja
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoja as HS  # noqa: E402
import hoja_novedades as H  # noqa: E402
from hoja_documento import COMPROBAR  # noqa: E402

ESQUEMA = "guarismo.hoja/2"
PLANTILLA = "plantilla-serie-2027-01-02c"     # cambia con CADA cambio de texto
ARCHIVO = "serie.csv"
Mal, SinTexto = H.Mal, H.SinTexto

S1 = "GUARISMO · Serie entera"
S2 = "La serie «{nombre}»: todos los períodos que traía la captura de Guarismo del {cuando}."
S3 = ("Guarismo baja la serie en un momento y anota la fecha y la hora: eso es una captura. Antes o después, el "
      "sitio de donde se bajó pudo mostrar otra cosa. Ese día "
      "puede haber otras capturas de la serie: esta hoja muestra solo la que nombra.")
S4 = "En esa captura, la serie traía {n} períodos, {de} {a}."
S4_UNO = "En esa captura, la serie traía un solo período: {periodo}."
S4_HUECO = "Si entre el primero y el último falta alguno, la serie no lo traía en esa captura."
S4_VACIO_UNO = "Uno de esos períodos figuraba sin valor: en el archivo, su renglón no trae número."
S4_VACIOS = "De esos períodos, {k} figuraban sin valor: en el archivo, su renglón no trae número."
S5 = ("Todos los períodos, con el valor que tenía cada uno en esa captura, están en el archivo «serie.csv». "
      "Se entrega junto con esta hoja. También se puede bajar de la página al comprobarla. La huella es un código de 64 "
      "letras y números que se calcula a partir del archivo. Si el archivo cambia en algo, el código cambia.")
COLUMNAS = ["Captura", "Serie", "Unidad", "Períodos", "Primer período", "Último período", "Archivo", "Tamaño",
            "Huella del archivo (SHA-256)"]
CON_VALOR, SIN_VALOR = "{periodo}: {valor}", "{periodo}: sin valor"
SIN_UNIDAD = "No declarada"
S6 = ("El archivo tiene un renglón por período y dos columnas, «Período» y «Valor». {clave} es {periodo}. Cada "
      "número va completo, con coma decimal y sin puntos de miles. Una planilla de cálculo puede cambiar lo que "
      "trae el archivo al abrirlo: tomar un período por una fecha, recortar cifras o, si no usa coma decimal, "
      "leer otro número. Si se lo guarda desde ahí, puede dejar de ser el mismo archivo.")
S7 = ("Esta hoja dice qué mostraba la serie en la captura que nombra. No afirma que los valores sean correctos, "
      "ni dice qué mostraba la serie antes o después de esa captura.")
S8 = "Un sello prueba que lo sellado ya existía cuando se selló. La fecha y la hora de la captura son las que anotó Guarismo."
ENCABEZADO = ("Período", "Valor")


def clave_de_periodo(p, frecuencia):
    """Como se escribe el periodo en el archivo. p ya paso por _periodo_largo: existe y cae donde tiene que caer."""
    a, m = p[:4], int(p[5:7])
    return {"R/P1M": p[:7], "R/P3M": f"{a}-T{(m + 2) // 3}", "R/P6M": f"{a}-S{1 if m == 1 else 2}", "R/P1Y": a}.get(frecuencia, p)


def numero(t):
    """El numero completo, con coma decimal y sin punto de miles."""
    return format(HS.Decimal(t), "f").replace(".", ",")


def archivo_csv(puntos, frecuencia):
    filas = [ENCABEZADO] + [(clave_de_periodo(p, frecuencia), "" if v is None else numero(v)) for p, v in puntos]
    return b"\xef\xbb\xbf" + "".join(f'"{a}";"{b}"\r\n' for a, b in filas).encode("utf-8")


def armar_hoja(r):
    """Del resultado de motor/serie.py, leido con hoja.leer_asof, a (hoja, bytes de serie.csv)."""
    if not isinstance(r, dict) or r.get("tipo") != "serie":
        raise Mal("la entrada no es un resultado de la busqueda de una serie")
    if r.get("resultado") == "SIN_HOJA":
        raise SinTexto("la busqueda no dio una serie")
    a, puntos, serie = r.get("as_of"), r.get("puntos"), r.get("serie")
    if r.get("resultado") != "SERIE" or not isinstance(a, dict) or not isinstance(puntos, list) or not puntos \
            or a.get("serie") != serie or a.get("fecha") != r.get("fecha"):
        raise Mal("la entrada no trae una serie entera")
    if str(serie).startswith("indec_") and serie not in HS.SERIES_INDEC:
        raise Mal("la hoja no conoce esa serie del Excel del INDEC")
    cap = HS._captura(a, "captura 1")
    cap.pop("capturas_del_dia")     # el paquete no la prueba: esta hoja no la lleva (revision del 1-ene-2027)
    if cap["resultado"] not in ("VALOR", "VACIO"):
        raise Mal("el ultimo periodo no esta en la captura")
    frec, leidos = cap["frecuencia"], []
    for x in puntos:
        if not isinstance(x, list) or len(x) != 2:
            raise Mal("un punto no tiene la forma conocida")
        leidos.append((x[0], None if x[1] is None else HS._valor_texto(x[1])))
    largos = [HS._periodo_largo(p, frec) for p, _ in leidos]
    if any(not x[0] < y[0] for x, y in zip(leidos, leidos[1:])):
        raise Mal("los periodos no vienen en orden")
    compacto = "[" + ",".join(f'["{p}",{"null" if v is None else v}]' for p, v in leidos) + "]"
    if (hashlib.sha256(compacto.encode()).hexdigest(), len(leidos), leidos[0][0], leidos[-1]) != (
            cap["huella_serie"], cap["puntos_serie"], cap["serie_desde"], (a["periodo"], cap["valor"])) \
            or cap["serie_hasta"] != a["periodo"]:
        raise Mal("los puntos no son los de la captura")
    crudo = archivo_csv(leidos, frec)
    es_indec = serie in HS.SERIES_INDEC
    nombre = HS.SERIES_INDEC[serie][0] if es_indec else cap["descripcion"] if HS._hay(cap["descripcion"]) else serie
    n, vacios = len(leidos), sum(1 for _, v in leidos if v is None)
    cuando = H._cuando(H._hora(cap["capturado_utc"], "la captura"))
    if n == 1:
        hecho = S4_UNO.format(periodo=largos[0])
    else:
        hecho = f"{S4.format(n=HS._con_coma(str(n)), de=HS._de(largos[0]), a=HS._a(largos[-1]))} {S4_HUECO}"
    if vacios:
        hecho += " " + (S4_VACIO_UNO if vacios == 1 else S4_VACIOS.format(k=HS._con_coma(str(vacios))))

    def punto(i):
        v = leidos[i][1]
        return SIN_VALOR.format(periodo=largos[i]) if v is None else CON_VALOR.format(periodo=largos[i], valor=HS._con_coma(v))
    texto = {
        "titulo": S1, "presentacion": H.TXT_PRESENTA, "pregunta": S2.format(nombre=nombre, cuando=cuando),
        "definicion": [S3], "hecho": hecho, "acompana": S5, "columnas": COLUMNAS,
        "celdas": [cuando, nombre, cap["unidades"] if HS._hay(cap["unidades"]) else SIN_UNIDAD, HS._con_coma(str(n)), punto(0), punto(-1),
                   ARCHIVO, H.N11_BYTES.format(n=HS._con_coma(str(len(crudo)))), hashlib.sha256(crudo).hexdigest()],
        "notas": [S6.format(clave=clave_de_periodo(leidos[-1][0], frec), periodo=largos[-1]), S8, H.TXT_HORAS],
        "origen": (HS._origen_texto_indec if es_indec else HS._origen_texto)(cap),
        "comprobar": COMPROBAR, "alcance": S7,
    }
    return {"esquema": ESQUEMA, "plantilla": PLANTILLA, "tipo": "serie", "registro": None,
            "pedido": {"serie": serie, "fecha": cap["fecha"]}, "captura": cap,
            "archivo": {"nombre": ARCHIVO, "bytes": len(crudo), "sha256": hashlib.sha256(crudo).hexdigest(),
                        "periodos": n, "sin_valor": vacios},
            "texto": texto}, crudo


def main(argv):
    print("=" * 66)
    print("  GUARISMO — Motor · la hoja de la serie entera · SOLO LECTURA")
    print("=" * 66)
    args = {}
    for x in argv:
        k, igual, v = x.partition("=")
        if not igual or k not in ("--entrada", "--salida") or k[2:] in args:
            args = {}
            break
        args[k[2:]] = v.strip()
    salida = args.get("salida", "")
    if not args.get("entrada") or not salida:
        print("✗ parametros: --entrada=serie.json --salida=carpeta/hoja.json")
        return 2
    rutas = (salida, salida + ".sha256", os.path.join(os.path.dirname(salida), ARCHIVO))
    if any(os.path.lexists(x) for x in rutas):
        print("✗ la salida ya existe: no se toco nada.")
        return 2
    try:
        with open(args["entrada"], encoding="utf-8") as f:
            hoja, crudo = armar_hoja(HS.leer_asof(f.read()))
        datos = HS.canonica(hoja)
    except SinTexto as e:
        print(f"▸ NO HAY HOJA · {e}")
        return 3
    except Mal as e:
        print(f"✗ no sale ninguna hoja: la entrada no cierra · {e}")
        return 1
    except (OSError, ValueError, HS.ErrorHoja, KeyError, TypeError, AttributeError, RecursionError) as e:
        print(f"✗ no sale ninguna hoja: {type(e).__name__}")
        return 1
    sha, escritos = hashlib.sha256(datos).hexdigest(), []
    try:
        for ruta, contenido in zip(rutas, (datos, f"{sha}  {os.path.basename(salida)}\n".encode(), crudo)):
            with open(ruta, "xb") as f:
                escritos.append(ruta)
                f.write(contenido)
    except OSError as e:
        H._borrar(escritos)
        print(f"✗ no se pudo escribir la hoja: {type(e).__name__}")
        return 1
    t = hoja["texto"]
    print(f"   {t['titulo']}\n   {t['pregunta']}\n   {t['hecho']}")
    for c, v in zip(t["columnas"], t["celdas"]):
        print(f"   · {c}: {v}")
    print(f"\n   {hoja['plantilla']} · {len(datos)} bytes · sha256 {sha}")
    print("   SOLO LECTURA: no se escribio nada en R2, ni en Supabase, ni en el repo.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
