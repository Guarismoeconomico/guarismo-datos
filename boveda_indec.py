#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
boveda_indec.py — Captura los cuadros publicados del INDEC a la boveda.

POR QUE EXISTE
    El INDEC publica sus series como archivos Excel y los SOBRESCRIBE en cada
    publicacion, conservando el mismo nombre. La URL no cambia; el contenido
    si. Nadie guarda las versiones viejas.

    El EMAE es el caso extremo: la serie desestacionalizada se re-estima ENTERA
    con cada dato nuevo. La propia metodologia del INDEC lo declara (Metodologia
    INDEC N 20, seccion II.a): las mensualizaciones sufren modificaciones a
    medida que se agregan observaciones trimestrales.

    Lo que no se captura el dia que estaba, no se recupera nunca.

CINCO PATRONES DE URL — verificados el 3, el 4 y el 7-sep-2026
    (a) Fija de verdad: sh_emae_mensual_base2004.xls. El caso ideal.
    (b) Con el año adentro: sh_isac_2026.xls. Fija doce meses y despues rota.
        Se escribe {anio} y lo resuelve urls_candidatas() — automatico, para
        que nadie tenga que editar el diccionario cada enero.
    (c) Con el MES DE PUBLICACION trimestral: sh_oferta_demanda_06_26.xls.
        Se escribe {trim} y lo resuelve _trimestres_publicacion().
    (d) Con el DIA DE PUBLICACION adentro: ica_cuadros_20_08_26.xls, donde el
        20 es el dia en que salio el informe y cambia mes a mes.
    (e) Con el MES DE PUBLICACION mensual: sh_ipc_08_26.xls,
        variaciones_salarios_08_26.xls. Se escribe {mes} y lo resuelve
        _meses_publicacion(). Es el patron mas barato de los cinco: no hay
        ventana de dias que probar, solo el mes corriente y el anterior.
    (f) Con el MES DEL DATO: relevamiento-expectativas-mercado-ago-2026.pdf.
        Se escribe {mes3} y lo resuelve _meses_dato(). Es (e) AL REVES, y por
        eso es un patron aparte: el BCRA nombra por el mes del dato y el INDEC
        por el de publicacion. El REM de agosto salio el 4 de septiembre.

    (g) Con el TRIMESTRE DEL DATO en romanos: cin_II_2026.xls, los cuadros
        integrados de la balanza de pagos. Se escribe {trimdato} y lo
        resuelve _trimestres_dato(). Es (c) AL REVES: el PIB nombra por el
        mes de publicacion (sh_oferta_demanda_09_26) y la balanza por el
        trimestre que mide (cin_II_2026, publicado en septiembre). Agregado
        el 13-dic-2026 (consulta 23.29 -> A, paso 2). Testigo: CINROMANO.

    El patron (d) parecia imposible de cablear y por eso el ICA estaba anotado
    como mecanica D (scraping). No hace falta: se prueban los dias de la
    ventana de publicacion y el que no existe devuelve la pagina de error del
    INDEC, que _es_html() ya trata igual que un 404. Es el mismo truco que (c),
    con otra unidad de tiempo.

DOS VECES SE DIO POR IMPOSIBLE ALGO QUE ERA UNA LINEA
    El cuadro vivo del articulo 15 (redeterminacion de obra publica) estaba
    anotado como mecanica D porque en la web vive detras de
    bajarCuadroEstadistico.asp?idc=<hash>. Verificado el 7-sep-2026: ese idc
    ROTA EN CADA RENDER de la pagina — se rendereo la misma pagina dos veces y
    los tres tokens dieron distinto. Cablear el idc habria funcionado un dia y
    fallado al siguiente, en silencio.

    Pero el .asp es solo un envoltorio. El MISMO cuadro tiene URL plana y fija:
    op_icc_sipm_2016.xls, servida por el sitio actual con content-type
    application/vnd.ms-excel. El "2016" es el anio de arranque de la serie, NO
    la version: el archivo bajado el 7-sep-2026 trae datos hasta julio de 2026.

    REGLA QUE QUEDA: antes de escribir un scraper para un link ofuscado, buscar
    la URL plana del mismo archivo en la pagina vieja del organismo. Dos de dos.

QUE HACE
    Baja cada archivo, lo hashea, y lo sube a R2 SOLO SI CAMBIO respecto de la
    ultima vez. Pero escribe un manifiesto TODOS LOS DIAS, haya cambio o no.

    Esa asimetria es a proposito. El manifiesto diario es lo que despues prueba
    "el 5 de septiembre el archivo todavia decia lo mismo" sin guardar treinta
    copias identicas de un Excel que se publica una vez por mes.

FORMATO
    boveda/indec/AAAA/MM/emae_mensual_20260901T221500Z.xls       (+ .sha256)
    boveda/indec/manifiestos/AAAA/MM/manifiesto_20260901T221500Z.json
    _estado/indec_hashes.json                                     (ultimo hash visto)

    Si _estado se pierde, la unica consecuencia es que se re-sube una copia.
    Nunca se pierde nada.

ATESTACION DE TIEMPO
    Se guardan los headers Date y Last-Modified del servidor del INDEC. El Date
    es una atestacion de tiempo de un TERCERO independiente: si el reloj del
    runner se corriera, el desfasaje queda documentado. Y el Last-Modified dice
    cuando el INDEC toco el archivo por ultima vez — dato notarial propio.

HUECOS, NO MENTIRAS
    Si un archivo falla, queda registrado en el manifiesto con su error y su
    fecha. Si fallan TODOS, el proceso termina en rojo y no sube nada.

EL LOG DICE QUE URL RESOLVIO — 15-sep-2026
    En las entradas con fecha en la URL ({anio}, {aniosig}, {trim}, {dia},
    {mes}, {mes3})
    el renglon del log termina con el nombre del archivo que efectivamente se
    bajo y con los candidatos descartados antes, agrupados por motivo. Antes
    el seco no lo decia en ningun lado: si fallaba el primer candidato y pegaba
    el segundo, el renglon se veia igual. Las entradas de URL plana no
    cambian ni un caracter.

EL WASDE SE FUE EL MISMO DIA QUE ENTRO — 18-sep-2026
    La entrada usda_wasde bajaba bien desde el navegador y desde las
    herramientas del asistente, y el runner de GitHub recibio 403 del USDA.
    Son clientes distintos y el unico que cuenta es el que captura.
    El modulo hizo lo correcto: un 403 no es "no esta", asi que NO retrocedio
    al WASDE del mes anterior y dejo hueco fechado. Fue la primera prueba en
    produccion del arreglo del retroceso.
    La entrada se saco para no dejar una alarma sonando todas las noches.
    Vuelve por otra puerta (el archivo oficial en Cornell), y esa puerta se
    prueba DESDE EL RUNNER, no desde el navegador.

EL PRIMER DATO NO ARGENTINO — 17-sep-2026
    noaa_roni y noaa_oni son de la NOAA. Entran aca por la misma razon que el
    REM del BCRA: son archivos de URL fija que la fuente REESCRIBE, y lo unico
    que cambia es el contenido. El Niño manda sobre la cosecha argentina.

UN ARCHIVO DESLISTADO — 17-sep-2026
    La entrada coloc_deslistado_31_5_26 no es del INDEC: es
    un archivo de Finanzas que su pagina dejo de listar. La mecanica D solo
    ve lo listado; la B baja URLs fijas. Por eso vive aca.

EL SEGUNDO DESLISTADO — 21-sep-2026
    fiscal_deslistado_julio_zip: el resultado fiscal de julio 2026 de la
    Secretaria de Hacienda. La pagina infoestadistica lo listaba el 17-sep y
    el 18-sep (article:modified_time 11:31) ya no. Misma razon que el de
    colocaciones. Segunda fuente que saca lo suyo de su listado.

EL IPC SE SACO LA FECHA DEL NOMBRE — 21-nov-2026 (consulta 23.6 -> A)
    Desde el 1-nov ipc_cuadros daba HUECO todos los dias: sh_ipc_11_26.xls y
    sh_ipc_10_26.xls devolvian la pagina de error del INDEC. No era la fuente
    sin publicar: el IPC de octubre salio el 12-nov y ese dia entraron como
    NUEVO ipc_aperturas, ipc_serie_divisiones y compania. El informe de prensa
    de esa edicion ya no cita sh_ipc_MM_AA.xls: cita una URL FIJA,
    sh_ipc_divisiones.xls (verificado el 21-nov desde el navegador, NO desde
    el runner: Excel, 2.396.160 bytes, Last-Modified 12-nov-2026 19:04:10 GMT).
    Pasa del patron (e) al (a). El ultimo con fecha, sh_ipc_09_26.xls (el de
    agosto), sigue en el servidor y queda vigilado como deslistado.
    Hipotesis, no verificada: la edicion de septiembre (mediados de octubre)
    ya salio con el nombre fijo y se piso el 12-nov. Si es asi, esa edicion
    del cuadro no esta en la boveda. Los datos del IPC si: vienen por los csv
    de URL fija. Testigo: SINFECHA.

EL ICC GENERAL — 13-dic-2026 (punto 9 de la cola, consulta 23.33)
    Hasta hoy del ICC entraban el cuadro del articulo 15 (icc_op_art15) y la
    metodologia. Faltaba el indice general con sus capitulos (materiales,
    mano de obra, gastos generales) y la apertura por item de obra: el
    insumo de las redeterminaciones y el dato que el INDEC declara
    provisorio todos los meses. Reconocimiento del 13-dic desde el
    navegador, sobre la pagina del INDEC Nivel4-Tema-3-5-33 (de ahi salen
    las URLs; ninguna se armo):
      - VERIFICADO: los siete archivos tienen nombre fijo y Last-Modified
        del 17-nov-2026, el dia del ICC de octubre. El rotulo de la pagina
        dice "noviembre de 2015 a octubre de 2026".
      - INFERIDO, de un solo caso: que el INDEC los pisa con cada ICC. El de
        noviembre sale el 17-dic-2026 (calendario del 2do semestre): si es
        asi, la version de octubre desaparece ese dia a las 16. Por eso este
        cambio corre antes, en la diaria del 15-dic.
      - NO entra "como_usar_indice_precios_2022.pdf": es una guia de uso,
        no una metodologia (Last-Modified 29-oct-2025).
    Testigo: CAPITULOSICC.

LA BALANZA DE PAGOS COMPLETA — 13-dic-2026 (consulta 23.29 -> A, paso 1)
    Hasta hoy solo entraba bdp_servicios_pais. Reconocimiento del 13-dic
    desde el navegador, sobre la pagina del INDEC Nivel4-Tema-3-35-45 (de
    ahi salen todas las URLs; ninguna se armo):
      - VERIFICADO: los cuadros integrados llevan la edicion en el nombre
        (cin_II_2026.xls) y el servidor conserva las ediciones viejas: se
        pidieron cin_I_2020, cin_IV_2022, cin_I_2024, cin_IV_2024 y las de
        2025 y 2026, y todas respondieron con un Excel. Entran en el paso 2.
      - VERIFICADO: los cinco archivos de nombre fijo que entran (los tres
        SDMX y las dos bases) tienen hoy Last-Modified del 29-sep-2026, el
        dia del informe del 2T (fecha impresa en el informe). La
        metodologia es de otra fecha y no se pisa con el informe. El del
        3T sale el 22-dic-2026 (calendario del INDEC del 2do semestre).
      - INFERIDO, de un solo caso: que el INDEC los pisa con cada informe.
        Si es asi, la version del 2T desaparece el 22-dic. Por eso van
        primero, y el manifiesto del 14-dic tiene que decir 29-sep.
      - Tambien entra la Metodologia INDEC N 23, por la regla del Tier 4
        (cada metodologia, hasheada).
      - NO entran tres SDMX que repiten el dato de un csv o xlsx de la misma
        pagina (Base_transferencias_SDMX.xml, base_servicios_digitales_
        SDMX.xml y base_trimestral_servicios_SDMX.xml, de 59 MB): el csv y
        el xlsx entran ahora, y el de servicios por pais ya estaba.
    Hipotesis de un caso: cin_II_2025.xls tiene Last-Modified 3-oct-2025 y
    el informe del 2T-2025 se difundio el lunes 29-sep-2025 (prensa de ese
    dia). El INDEC pudo retocar la edicion despues de publicarla.
    Testigo: SDMXBDP.

RETROCESO POR ERROR — diagnosticado y corregido el 15-sep-2026
    Hasta esta version, bajar_resolviendo() pasaba al candidato siguiente
    ante CUALQUIER error. Si el archivo del periodo vigente existia pero el
    servidor fallaba tres veces seguidas (timeout, 5xx), se bajaba el del
    periodo ANTERIOR, su hash difería del ultimo visto, y el log decia NUEVO.
    Al dia siguiente, NUEVO otra vez. Un hipo del servidor disfrazado de
    revision fuera de fecha.

    AHORA se retrocede SOLO si el candidato NO ESTA (NoEsta: 404, o una
    pagina HTML donde se esperaba un archivo). Cualquier otro error corta:
    la entrada queda HUECO con corte_por_error=True y el motivo escrito.
    Decision firme: un hueco fechado vale mas que un archivo viejo servido
    como nuevo.

    POR QUE ES SEGURO, medido y no supuesto:
      INDEC  un archivo inexistente redirige a Error-Default con 2xx y HTML
             -> NoEsta (verificado el 3-sep-2026).
      BCRA   un archivo inexistente devuelve su pagina "No se encontraron
             resultados", en la misma URL, sin redirigir (verificado en el
             navegador el 15-sep-2026 con ...-sep-2026.pdf). Sea 404 o 200
             con HTML, bajar() lo trata como NoEsta. NO es la pagina de
             bloqueo con Transaction ID que el mismo sitio da para wp-json.
      El codigo HTTP exacto del BCRA no se vio: el navegador no lo muestra.
      Por los dos caminos posibles el resultado es el mismo.

    El aviso "⚠ RETROCESO POR ERROR" queda en el codigo y NO deberia sonar
    nunca. Si suena, el corte fallo: eso es el hallazgo.

METADATOS EN ASCII — 15-sep-2026
    R2 rechaza metadatos con caracteres no-ASCII (ParamValidationError, probado
    con stub). Las 43 URLs de hoy son ASCII, asi que esto no cambia nada hoy.
    Es el mismo arreglo que la mecanica D, puesto antes de que haga falta.

SEIS ENTRADAS DEL BCRA RETIRADAS — 1-ene-2027 (N6, consulta 23.144 -> A)
    Testigo: SEISRETIRADAS.
    Salieron del catalogo rem_informe, rem_tablas, itcrm_serie, itcnm_serie,
    itcrm_metodologia e itcnm_metodologia. El catalogo pasa de 64 a 58.

    POR QUE, con lo que se leyo en el log de la diaria del 31-dic-2026
    (corrida 53046924073, renglon final "62/64 OK · 0 nuevos · 2 huecos"):
      rem_informe, rem_tablas
          HUECO esa noche, con 404 en los dos candidatos: fueron los 2
          huecos del renglon final. {mes3} arma el nombre de antes del
          renombre del 24-sep-2026 (ver (15) en boveda_mecanicad.py). El
          informe y las tablas de la edicion 2026-11 los bajo esa noche la
          mecanica D por el link de la pagina (fuente bcra_rem).
      itcrm_metodologia, itcnm_metodologia
          mismo tamaño (271.518 y 206.716 bytes) y mismos 12 primeros
          caracteres del sha que las que bajo esa noche la mecanica D por el
          link de la pagina (fuente bcra_itcrm).
      itcrm_serie, itcnm_serie
          decian "sin cambios", pero el archivo de esa URL no era el que
          enlaza la pagina: 3.670.465 y 3.994.163 bytes aca contra 3.691.695
          y 4.009.643 por el link. (17) en boveda_mecanicad.py cuenta que
          esas URLs quedaron con el archivo viejo. "Sin cambios" no era
          "todo bien".

    LO QUE SE DEJA DE HACER: vigilar esas cuatro URLs viejas del tipo de
    cambio. (17) decia que las itcrm_* e itcnm_* quedaban para eso. El dia
    que el BCRA las saque o las cambie, ya no queda anotado.

    LO GUARDADO NO SE TOCA. Las copias que haya de estas seis y los
    manifiestos que las nombran quedan en la boveda, sellados. En
    _estado/indec_hashes.json quedan las claves que tuviera de estas seis
    (el modulo reescribe el estado entero y no borra claves): este modulo
    ya no las lee y no molestan.

    QUEDAN ACA las cinco rem_* de URL fija, como vigilancia de las URLs
    viejas (ver (15) en boveda_mecanicad.py). No son el camino por el que
    entra el REM: ese es el link de la pagina.

    El patron (f), {mes3}, queda sin ninguna entrada que lo use. El
    resolvedor _meses_dato() no se saco.

VARIABLES DE ENTORNO
    R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (obligatorias)
    R2_BUCKET                                             (opcional, default guarismo-crudo)

CODIGOS DE SALIDA
    0  todo bien (aunque algun archivo tenga hueco)
    1  fallaron TODAS las descargas
    3  hay datos pero R2 fallo  <- corrida en ROJO a proposito
"""

import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from urllib.parse import quote

import requests

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass

TIMEOUT = 120
REINTENTOS = 3
PAUSA = 1.0

BUCKET_DEFAULT = "guarismo-crudo"
PREFIJO = "boveda/indec"
ESTADO = "_estado/indec_hashes.json"

UA = {"User-Agent": "Guarismo/1.0 (+https://guarismo.com.ar; infoguarismo@gmail.com)"}

# Ventana de publicacion para el patron (d), el que lleva el DIA adentro.
# Verificado sobre 17 ediciones del ICA leyendole el pie a los propios
# informes: el dia observado va del 17 al 22, y ONCE de las diecisiete
# cayeron un 20. Se prueba primero el 20 y despues se baja de a uno, con
# margen de cinco dias para abajo y dos para arriba.
DIA_TIPICO = 20
DIA_DESDE = 12
DIA_HASTA = 24

# URLs verificadas sobre informes de prensa oficiales. El hash aleatorio del
# INDEC afecta a los PDF de prensa (uploads/informesdeprensa/), NO a estos
# cuadros. Pero hay CUATRO patrones distintos y conviene no confundirlos:
#
#   (a) URL fija de verdad, sin fecha en el nombre. Se sobrescribe en cada
#       publicacion conservando el nombre. Es el caso ideal.
#   (b) URL con el AÑO adentro (sh_isac_2026.xls). Fija durante doce meses y
#       despues rota. Se escribe {anio} y lo resuelve urls_candidatas().
#   (c) URL con el MES de publicacion trimestral (sh_oferta_demanda_06_26.xls).
#       Se escribe {trim}.
#   (d) URL con el DIA de publicacion (ica_cuadros_20_08_26.xls). Se escribe
#       {dia} y lo resuelve _dias_publicacion() probando la ventana.
#   (e) URL con el MES de publicacion mensual (sh_ipc_08_26.xls). Se escribe
#       {mes} y lo resuelve _meses_publicacion() con caida al mes anterior.
#   (f) URL con el MES DEL DATO (relevamiento-expectativas-mercado-ago-2026).
#       Se escribe {mes3} y lo resuelve _meses_dato(). Inverso a (e).
#
# Lo que NO entra aca es lo que no tiene nombre predecible NI URL plana: los
# comunicados de Hacienda con slug cambiante, el listado de SAGyP. El cuadro
# vivo del art. 15 del ICC SI entra: su link web lleva un idc que rota en cada
# render, pero el mismo archivo tiene URL plana y fija (ver icc_op_art15).
#
# NOTA SOBRE EL IPC: se captura y se hashea. ARCHIVAR NO ES PUBLICAR. Nada de
# esto sale a ninguna pantalla como afirmacion propia de Guarismo. Misma regla
# intocable que los ids 27/28/29 de boveda_bcra.py.
ARCHIVOS = {
    "emae_mensual": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_emae_mensual_base2004.xls",
        "ext": "xls",
        "desc": "EMAE. Numeros indice base 2004=100 y variaciones. Serie original, "
                "desestacionalizada y tendencia-ciclo.",
    },
    "emae_actividad": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_emae_actividad_base2004.xls",
        "ext": "xls",
        "desc": "EMAE por sector de actividad. Base 2004=100 y variaciones.",
    },
    "emae_metodologia": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/metodologia_emae_ago_16.pdf",
        "ext": "pdf",
        "desc": "Metodologia INDEC N 20 — EMAE base 2004, agosto 2016. ISSN 2545-7179.",
    },

    # --- Tier 1: desestacionalizadas que se re-estiman con cada dato ------
    # Patron (b): el año va adentro del nombre.
    "ipi_manufacturero": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_ipi_manufacturero_{anio}.xls",
        "ext": "xls",
        "desc": "IPI manufacturero. Serie original, desestacionalizada y tendencia-ciclo, "
                "base 2004=100, nivel general y divisiones, desde enero 2016.",
    },
    "isac": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_isac_{anio}.xls",
        "ext": "xls",
        "desc": "ISAC. Indicador sintetico de la actividad de la construccion. Serie "
                "original, desestacionalizada y tendencia-ciclo, desde enero 2012.",
    },
    "ipi_metodologia": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/metodologia_ipi_manufacturero_2019.pdf",
        "ext": "pdf",
        "desc": "Metodologia del IPI manufacturero, 2019. Documenta X-11 de X-13ARIMA-SEATS "
                "y el metodo H13 para tendencia-ciclo.",
    },

    # --- Tier 1: PIB trimestral. La serie del cupon PBI -------------------
    # Patron (c) predecible: el mes de PUBLICACION (03/06/09/12) va adentro.
    "pib_oferta_demanda": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_oferta_demanda_{trim}.xls",
        "ext": "xls",
        "desc": "PIB. Series trimestrales de oferta y demanda globales, serie original, "
                "desde 2004. Informe de avance del nivel de actividad.",
    },
    "pib_oferta_demanda_desest": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_oferta_demanda_desest_{trim}.xls",
        "ext": "xls",
        "desc": "PIB. Series trimestrales DESESTACIONALIZADAS de oferta y demanda "
                "globales. Es la que se re-estima entera con cada publicacion: la mas "
                "irrecuperable de las dos.",
    },

    # --- Tier 4: cuadros completos del IPC --------------------------------
    # Seis con URL fija de verdad y un deslistado. Hasta la edicion de
    # septiembre de 2026 el cuadro principal llevaba el MES DE PUBLICACION en
    # el nombre (patron (e), sh_ipc_MM_AA.xls); desde la de octubre la URL es
    # fija (ver "EL IPC SE SACO LA FECHA DEL NOMBRE" en el encabezado).
    "ipc_aperturas": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_ipc_aperturas.xls",
        "ext": "xls",
        "desc": "IPC. Series de las principales aperturas regionales desde diciembre 2016.",
    },
    "ipc_precios_promedio": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_ipc_precios_promedio.xls",
        "ext": "xls",
        "desc": "IPC. Serie de precios promedio.",
    },
    "ipc_serie_aperturas": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/serie_ipc_aperturas.csv",
        "ext": "csv",
        "desc": "IPC. Serie historica de aperturas, formato csv.",
    },
    "ipc_serie_divisiones": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/serie_ipc_divisiones.csv",
        "ext": "csv",
        "desc": "IPC. Serie historica por division, formato csv.",
    },
    "ipc_serie_metadatos": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/serie_ipc_metadatos.txt",
        "ext": "txt",
        "desc": "IPC. Metadatos de las series. Un cambio aca es un cambio de definicion: "
                "vale tanto como el dato.",
    },
    "ipc_divisiones": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_ipc_divisiones.xls",
        "ext": "xls",
        "desc": "IPC. Cuadros con las series desde diciembre 2016 hasta el mes de "
                "referencia del informe. URL FIJA desde la edicion de octubre de 2026: "
                "el informe de prensa del 12-nov-2026 la cita asi. Sucede a "
                "ipc_cuadros (sh_ipc_MM_AA.xls, patron (e), hasta la edicion de "
                "agosto). ARCHIVAR NO ES PUBLICAR: nada de esto sale a ninguna pantalla.",
    },
    # --- El ultimo cuadro del IPC con fecha en el nombre, DESLISTADO. -------
    # sh_ipc_09_26.xls es la edicion de agosto 2026 (Last-Modified
    # 10-sep-2026 18:52:05 GMT, sha256 f57bf8516dd7..., ya en R2 bajo
    # ipc_cuadros). Desde la edicion de octubre el INDEC usa una URL fija y
    # este archivo quedo colgado. Misma logica que coloc_deslistado_31_5_26:
    #   sin cambios -> sigue en el servidor
    #   HUECO 404   -> lo borraron. Eso es el dato, con fecha.
    #   NUEVO       -> alguien subio OTRA cosa con este nombre.
    "ipc_deslistado_09_26": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/sh_ipc_09_26.xls",
        "ext": "xls",
        "desc": "IPC. Cuadros, edicion de agosto 2026: el ultimo publicado con el mes "
                "en el nombre. Desde la edicion de octubre el cuadro vive en "
                "sh_ipc_divisiones.xls. Clase B, archivo deslistado.",
    },

    # --- Sector externo ---------------------------------------------------
    "bdp_servicios_pais": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/Base_servicios_internacionales_trim_pais.csv",
        "ext": "csv",
        "desc": "Balanza de pagos. Servicios trimestrales por rubro y pais. "
                "URL verificada sobre informe de 2025 — confirmar en el primer manifiesto.",
    },
    # Balanza de pagos completa (consulta 23.29 -> A, paso 1, 13-dic-2026).
    # Patron (a): nombre fijo. Las URLs y los rotulos ("Anios ...") salen de la
    # pagina Nivel4-Tema-3-35-45. El nombre en mayusculas (IIP.XML, EXD.XML)
    # es el que usa el INDEC.
    "bdp_sdmx_bop": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/BOP.xml",
        "ext": "xml",
        "desc": "Estadisticas de balanza de pagos, en formato SDMX-ML. Anios 2006-2026 "
                "(rotulo de la pagina del INDEC al 13-dic-2026). Nombre fijo.",
    },
    "bdp_sdmx_iip": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/IIP.XML",
        "ext": "xml",
        "desc": "Estadisticas de posicion de inversion internacional, en formato "
                "SDMX-ML. Anios 2006-2026 (rotulo de la pagina del INDEC al "
                "13-dic-2026). Nombre fijo.",
    },
    "bdp_sdmx_exd": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/EXD.XML",
        "ext": "xml",
        "desc": "Estadisticas de deuda externa, en formato SDMX-ML. Anios 2006-2026 "
                "(rotulo de la pagina del INDEC al 13-dic-2026). Nombre fijo.",
    },
    "bdp_transferencias_pais": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/base_transferencias_personales.csv",
        "ext": "csv",
        "desc": "Base de datos de la estimacion de las transferencias personales de "
                "la balanza de pagos por pais interlocutor. Anios 2015-2026 (rotulo "
                "de la pagina del INDEC al 13-dic-2026). Nombre fijo.",
    },
    "bdp_servicios_digitales": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/base_servicios_digitales.xlsx",
        "ext": "xlsx",
        "desc": "Estimacion de la importacion de servicios digitales: base de datos "
                "en xlsx de la pagina de balanza de pagos del INDEC. Nombre fijo.",
    },
    # Paso 2 (23.29-A): los cuadros integrados. Patron (g). El INDEC conserva
    # TODAS las ediciones (verificado el 13-dic-2026: cin_I_2020, cin_IV_2022,
    # cin_I_2024, cin_IV_2024 y las seis de 2025 y 2026 en el servidor), asi
    # que la vieja no se pierde. Se baja todos los dias igual: si el INDEC
    # retoca la edicion despues de publicarla (cin_II_2025: informe del
    # 29-sep-2025, Last-Modified 3-oct-2025, un caso), la captura lo ve.
    "bdp_cuadros_integrados": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/cin_{trimdato}.xls",
        "ext": "xls",
        "desc": "Estadisticas integradas de balanza de pagos, posicion de inversion "
                "internacional y deuda externa (rotulo de la pagina del INDEC al "
                "13-dic-2026, junto a cin_II_2026.xls: 'Anios 2006-2026'). "
                "Patron (g): el trimestre del dato va en el nombre, en numeros "
                "romanos.",
    },
    "bdp_metodologia_23": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/bdp_pii_de_metodologia_23.pdf",
        "ext": "pdf",
        "desc": "Metodologia INDEC N 23: balanza de pagos, posicion de inversion "
                "internacional y deuda externa. Metodologia hasheada del Tier 4.",
    },
    "comex_metodologia_precios": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/metodologia_preciosycantidades.pdf",
        "ext": "pdf",
        "desc": "Metodologia de indices de precios y cantidades del comercio exterior. "
                "URL citada en informes del ICA — confirmar en el primer manifiesto.",
    },
    "comex_metodologia": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/metodologia_comex.pdf",
        "ext": "pdf",
        "desc": "Metodologia del intercambio comercial argentino. URL fija citada por "
                "el propio INDEC como el enlace metodologico del comercio exterior. "
                "Patron (a).",
    },

    # --- Tier 1: ICA, el patron (d) --------------------------------------
    # El ICA es mensual y sale entre el 17 y el 22. Su URL lleva la FECHA DE
    # PUBLICACION adentro; la resuelve _dias_publicacion() probando la ventana
    # del mes corriente y, si todavia no salio, la del mes anterior. Esa caida
    # es la misma que hace _trimestres_publicacion() con el PIB, y por el mismo
    # motivo: sin ella quedaria un hueco inventado dos semanas por mes.
    #
    # POR QUE SE BAJA TODOS LOS DIAS Y NO UNA VEZ POR MES: el informe de mayo
    # 2026 se difundio el 18/06/2026 y el propio PDF declara "Fecha de
    # actualizacion: 24/6/2026" — seis dias despues. Si el INDEC retoca el
    # cuadro conservando el nombre, la captura diaria lo ve como NUEVO. Ese par
    # antes/despues es exactamente el producto.
    #
    # LA FUENTE DECLARA SU PROVISORIEDAD CON NUMERO, cada mes: en la edicion de
    # mayo 2026, el 12,7% de la documentacion aduanera oficializada del mes
    # seguia pendiente al cierre del informe, y los exportadores pueden
    # corregir valores entre 60 y 180 dias despues del embarque. Ese porcentaje
    # cambia edicion a edicion: es serie propia sin interpretar nada.
    "ica_cuadros": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/ica_cuadros_{dia}.xls",
        "ext": "xls",
        "desc": "ICA. Cuadros del informe tecnico y complementarios del intercambio "
                "comercial argentino de bienes (40 cuadros). Patron (d): el dia de "
                "publicacion va adentro del nombre.",
    },
    "ica_anexo_cuadros": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/ica_anexo_cuadros_{dia}.xls",
        "ext": "xls",
        "desc": "ICA. Anexo con el detalle de las series que componen el informe. "
                "Verificado en las ediciones de feb, abr, jun y jul de 2026, y en "
                "2024 y 2025. OJO: el informe de mayo 2026 apunta dos veces al "
                "ica_cuadros y no nombra el anexo — si ese mes no existe, queda un "
                "hueco fechado, que es el registro correcto.",
    },

    # --- Tier 2: redeterminacion de obra publica (el comprador #2) --------
    # Regimen vigente: Dec. 490/2023, que sustituyo al 691/2016, que a su vez
    # reemplazo la metodologia del 1295/2002. El INDEC sigue rotulando sus
    # cuadros "Dec. 1295/02" porque la estructura de indices es la de 2002.
    # En las tres versiones los precios de referencia son los del INDEC.
    #
    # El ICC nace provisorio TODOS los meses: la nota al pie de cada informe
    # declara que capataz y seguro ART entran despues del cierre mensual, lo
    # que incide en la provisoriedad del capitulo Mano de obra y, por arrastre,
    # del nivel general. Ese par provisorio/definitivo es el producto.
    #
    # El cuadro VIVO del art. 15 SI se puede cablear: ver icc_op_art15 abajo.
    # Su link en la web lleva un idc que rota en cada render, pero el mismo
    # archivo tiene URL plana y fija. Los 7 archivos SH-ICC-* de serie
    # historica terminan en octubre de 2015 — backfill Clase B, bloque aparte.
    "sipm_series": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/series_sipm_dic2015.xls",
        "ext": "xls",
        "desc": "SIPM. Series completas de IPIM, IPIB e IPP desde diciembre 2015. El "
                "IPIB es el insumo del articulo 15 del regimen de redeterminacion de "
                "obra publica. URL fija citada al pie de cada informe del SIPM.",
    },
    "sipm_metodologia": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/metodologia1_8_sipm.pdf",
        "ext": "pdf",
        "desc": "Metodologia del SIPM. Documenta la formula Laspeyres de ponderaciones "
                "fijas base 1993 y el origen de los ponderadores (Censo Nacional "
                "Economico 1994).",
    },
    "icc_metodologia": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/metodologia_icc.pdf",
        "ext": "pdf",
        "desc": "Metodologia del ICC en el Gran Buenos Aires, base 1993=100.",
    },
    # --- EL CUADRO VIVO DEL ARTICULO 15 — el insumo vendible del segmento #2 --
    # Doce cuadros en nueve solapas: IPIB por inciso, ICC continuacion, ICC,
    # servicios, mano de obra, equipos, gastos generales y materiales, con la
    # estructura del art. 15 inciso por inciso (e, i, j, k, t, w...).
    #
    # LA FUENTE DECLARA SU VENTANA PROVISORIA CON FECHAS, y ICC e IPIB tienen
    # ventanas DISTINTAS en el mismo archivo. En la edicion bajada el 7-sep-2026:
    # ICC provisorio de febrero a julio de 2026 (SEIS meses), IPIB solo julio
    # (UNO). Esa frase cambia edicion a edicion: es serie propia, igual que el
    # porcentaje de documentacion pendiente del ICA. Se archiva, no se comenta.
    #
    # Y la misma frase aparece con DOS palabras distintas dentro del archivo:
    # "provisorios" en las tres solapas de IPIB, "preliminares" en las nueve
    # del ICC. Ademas, en la solapa 11 y 12 una de las dos notas quedo un mes
    # atrasada. Nada de eso se interpreta: se registra con fecha.
    "icc_op_art15": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/op_icc_sipm_2016.xls",
        "ext": "xls",
        "desc": "Obra publica. Cuadro VIVO del articulo 15 del Anexo Metodologico: "
                "ICC e IPIB por inciso, mas capitulos materiales, mano de obra, "
                "gastos generales, equipos y servicios. Es el insumo legal de la "
                "redeterminacion de precios (Dec. 1295/02, hoy via 490/2023). "
                "Patron (a), URL fija: el '2016' del nombre es el anio de arranque "
                "de la serie, NO la version — verificado el 7-sep-2026, el archivo "
                "trae datos hasta julio de 2026 y su metadato OLE dice guardado el "
                "14-ago-2026. En la web el INDEC lo sirve detras de "
                "bajarCuadroEstadistico.asp?idc=<hash>, con un idc que ROTA en cada "
                "render; esta URL plana es el mismo objeto y no rota.",
    },

    # ICC general, capitulos e items (consulta 23.33, 13-dic-2026). Patron (a):
    # nombre fijo, el INDEC los reescribe con cada ICC. Las URLs y los rotulos
    # salen de la pagina Nivel4-Tema-3-5-33. Como en el IPC, entran el cuadro
    # (xls), las series (csv) y los metadatos (un cambio ahi es un cambio de
    # definicion).
    "icc_cuadros": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/icc_variaciones_indices_2016.xls",
        "ext": "xls",
        "desc": "ICC. Indices y variaciones del nivel general y capitulos (rotulo de la "
                "pagina del INDEC al 13-dic-2026: noviembre de 2015 a octubre de 2026). "
                "Nombre fijo.",
    },
    "icc_cuadros_item": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/icc_variaciones_indices_item_2016.xls",
        "ext": "xls",
        "desc": "ICC. Indices y variaciones del indice por item de obra (rotulo de la "
                "pagina al 13-dic-2026: noviembre de 2015 a octubre de 2026). Nombre fijo.",
    },
    "icc_serie_indices": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/indice_icc_general_capitulos.csv",
        "ext": "csv",
        "desc": "ICC. Serie del indice, nivel general y capitulos, formato csv (rotulo de "
                "la pagina al 13-dic-2026: enero de 2022 a octubre de 2026). Nombre fijo.",
    },
    "icc_serie_variaciones": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/indice_icc_variacion_general_capitulos.csv",
        "ext": "csv",
        "desc": "ICC. Serie de las variaciones, nivel general y capitulos, formato csv "
                "(rotulo de la pagina al 13-dic-2026: noviembre de 2015 a octubre de "
                "2026). Nombre fijo.",
    },
    "icc_serie_item_indices": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/indice_icc_item_obra.csv",
        "ext": "csv",
        "desc": "ICC. Serie del indice por item de obra, formato csv (rotulo de la "
                "pagina al 13-dic-2026: enero de 2022 a octubre de 2026). Nombre fijo.",
    },
    "icc_serie_item_variaciones": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/indice_icc_variacion_item_obra.csv",
        "ext": "csv",
        "desc": "ICC. Serie de las variaciones por item de obra, formato csv (rotulo de "
                "la pagina al 13-dic-2026: noviembre de 2015 a octubre de 2026). "
                "Nombre fijo.",
    },
    "icc_serie_metadatos": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/economia/metadatos_series_icc.txt",
        "ext": "txt",
        "desc": "ICC. Metadatos de las series del indice del costo de la construccion en "
                "el Gran Buenos Aires, base 1993. Un cambio aca es un cambio de "
                "definicion. Nombre fijo.",
    },

    # --- Tier 2: salarios -------------------------------------------------
    # ATENCION: estos NO viven en /ftp/cuadros/economia/ sino en
    # /ftp/cuadros/sociedad/. Es el unico bloque fuera de economia.
    "salarios_indice": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/sociedad/indice_salarios.csv",
        "ext": "csv",
        "desc": "Indice de salarios. Serie historica desde octubre 2015, formato csv. "
                "El componente privado NO registrado se estima y se revisa: es la "
                "parte con vintage real de toda la familia laboral.",
    },
    "salarios_variacion": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/sociedad/variacion_indice_salarios.csv",
        "ext": "csv",
        "desc": "Indice de salarios. Variaciones porcentuales por sector, serie "
                "historica en csv.",
    },
    "salarios_metadatos": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/sociedad/metadatos_series_salarios.txt",
        "ext": "txt",
        "desc": "Indice de salarios. Metadatos de las series. Gemelo de "
                "ipc_serie_metadatos: un cambio aca es un cambio de definicion, "
                "no de dato.",
    },
    "salarios_cvs_diarios": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/sociedad/sh_cvs_diarios_{anio}.xls",
        "ext": "xls",
        "desc": "Coeficiente de variacion salarial, serie DIARIA, base 31 de octubre "
                "2016=100. Patron (b): el anio va adentro del nombre, lo resuelve "
                "urls_candidatas() con caida al anio anterior.",
    },
    "salarios_metodologia": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/sociedad/cvs_metodologia.pdf",
        "ext": "pdf",
        "desc": "Metodologia del coeficiente de variacion salarial. Declara el rezago "
                "de cinco meses del indice mensual construido a partir de la EPH.",
    },
    "salarios_cuadros": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/sociedad/variaciones_salarios_{mes}.xls",
        "ext": "xls",
        "desc": "Indice de salarios. Cuadros con las series historicas desde octubre "
                "2015. Patron (e): el MES DE PUBLICACION va adentro del nombre y va "
                "DOS meses adelante del dato. Verificado sobre doce ediciones; la de "
                "jun-2026 apunta a variaciones_salarios_08_26.xls y lleva impreso "
                "'Buenos Aires, 20 de agosto de 2026' dentro del propio informe. "
                "Complementa a salarios_indice/salarios_variacion, que son los csv "
                "de URL fija: este es el cuadro completo.",
    },

    # --- REM del BCRA: las cinco de URL FIJA --------------------------------
    #
    # Cinco entradas con la URL del REM de antes del renombre del 24-sep-2026
    # (ver (15) en boveda_mecanicad.py). Quedan como vigilancia de esas URLs
    # viejas; el REM entra por el link de la pagina (fuente bcra_rem).
    # En la diaria del 31-dic-2026 las cinco dijeron "sin cambios". Tres
    # tenian el mismo tamaño y el mismo comienzo de sha que la copia de la
    # mecanica D (participantes, metodologia_ranking, consideraciones) y dos
    # no: rem_historico 1.613.254 bytes aca contra 1.680.935 por el link, y
    # rem_ranking 3.362.176 contra 354.763. No esta verificado que el BCRA
    # siga reescribiendo estas URLs.
    #
    # Eran SIETE. Los otros dos, rem_informe y rem_tablas (los que llevan el
    # mes del dato en el nombre, patron (f)), se retiraron el 1-ene-2027: ver
    # "SEIS ENTRADAS DEL BCRA RETIRADAS" en el encabezado.
    #
    # CRONOGRAMA verificado sobre cuatro ediciones: abr-2026 -> 07/05,
    # jul-2026 -> 06/08, ago-2026 -> 04/09. Regla: entre el dia 4 y el 8 del
    # mes siguiente. La propia pagina declara que el relevamiento se hace
    # "los ultimos 3 dias habiles de cada mes".
    "rem_participantes": {
        "url": "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/"
               "informes/listado-relevamiento-expectativas-mercado.pdf",
        "ext": "pdf",
        "desc": "REM, listado de participantes. URL FIJA: el BCRA publica SOLO el "
                "listado vigente y lo pisa cada mes — la lista del mes pasado deja "
                "de existir. Los participantes pasaron de 45 en jul-2026 (33 "
                "consultoras + 12 entidades) a 47 en ago-2026 (35 + 12). "
                "IRRECUPERABLE: capturarlo mensualmente construye una serie de "
                "quien pronostica la economia argentina que no existe en ningun lado.",
    },
    "rem_ranking": {
        "url": "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/"
               "informes/ranking-relevamiento-expectativas-mercado.xlsx",
        "ext": "xlsx",
        "desc": "REM, ranking de participantes por precision. URL FIJA, se pisa cada "
                "mes. Es la propia fuente midiendo QUIEN ACERTO — un derivado de "
                "precision hecho por el BCRA. IRRECUPERABLE.",
    },
    "rem_historico": {
        "url": "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/"
               "informes/historico-relevamiento-expectativas-mercado.xlsx",
        "ext": "xlsx",
        "desc": "REM, resultados historicos acumulados. URL FIJA, se pisa cada mes. "
                "Si el BCRA corrige un valor viejo, no queda rastro en ningun otro "
                "lado. IRRECUPERABLE, y es la pieza mas valiosa de las cinco fijas.",
    },
    "rem_metodologia_ranking": {
        "url": "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/"
               "informes/metodologia-relevamiento-expectativas-mercado.pdf",
        "ext": "pdf",
        "desc": "REM, metodologia del ranking. URL FIJA. Metodologia hasheada del "
                "Tier 4: el dia que cambie como se mide la precision, queda el antes "
                "y el despues probados.",
    },
    "rem_consideraciones": {
        "url": "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/"
               "informes/consideraciones-relevamiento-expectativas-mercado.pdf",
        "ext": "pdf",
        "desc": "REM, consideraciones metodologicas del relevamiento. URL FIJA. "
                "Metodologia hasheada del Tier 4.",
    },

    # --- ITCRM / ITCNM del BCRA: RETIRADAS el 1-ene-2027 -------------------
    #
    # Aca estaban itcrm_serie, itcnm_serie, itcrm_metodologia e
    # itcnm_metodologia, con la URL armada a mano. Las dos series y las dos
    # metodologias vigentes las baja la mecanica D desde el link de la pagina
    # (fuente bcra_itcrm en boveda_mecanicad.py). La pagina de metodologias
    # anteriores la mira la fuente bcra_itcrm_metodologias_ant: la pagina
    # todas las noches, los archivos solo con --backfill (el 31-dic-2026:
    # "4 links · 4 sin resolver · 0 a capturar"). Ver "SEIS ENTRADAS DEL BCRA
    # RETIRADAS" en el encabezado.
    #
    # LO QUE SE ANOTO DE ESTOS ARCHIVOS CUANDO ENTRARON ACA. Se conserva tal
    # cual, sin volver a verificarlo:
    #
    # Entraron REEMPLAZANDO al REER del BIS, que publicaba lo mismo con una
    # condicion incomoda (no puede haber cargo especifico por el dato en un
    # producto comercial). Estos son 🟢 y diarios, contra el mensual del BIS.
    #
    # 🔴 LOS DOS XLSX SON IRRECUPERABLES, Y NO ES OBVIO
    #   Parecen "una serie historica que se baja una vez". No lo son: es UN
    #   archivo con URL fija que el BCRA REESCRIBE TODOS LOS DIAS, agregando
    #   el dato del dia. Y no solo agrega: el ITCRM incorpora indices de
    #   precios que llegan despues, con "un mecanismo de diarizacion de las
    #   estimaciones y de replicacion de los ultimos datos" que declara la
    #   propia pagina. Traducido: los valores recientes se RECALCULAN hacia
    #   atras. Si no se captura todos los dias, esa version no existe mas.
    #
    #   Y las ponderaciones se mueven solas: la pagina declara promedios
    #   moviles de 12 meses (hoy Brasil 32%, zona euro 19%, China 16%,
    #   EEUU 12%). Un indice cuyas ponderaciones cambian mes a mes se revisa
    #   hacia atras sin avisar.
    #
    # EL modified_time DE LA PAGINA NO SIRVE de gatillo: dice 20-ago-2026
    # mientras los archivos cambian a diario. Manda el hash.

    # --- Tier 4: el calendario del INDEC COMO DATO ------------------------
    #
    # No es una serie: es la PROMESA de la fuente. Capturarlo todos los dias
    # convierte un corrimiento de fecha en un hecho registrado y fechado, que
    # es el insumo del indicador propio de puntualidad.
    #
    # 🔴 SE REESCRIBE, y por eso es irrecuperable. El INDEC declara que
    # "cada mes se publica el cronograma del mismo mes del año siguiente":
    # el PDF del semestre se actualiza mes a mes. El capturado el 15-sep-2026
    # dice adentro "Actualizado al 1/7/2026". La version anterior no queda en
    # ningun lado.
    #
    # Patron (b): el año va adentro y lo resuelve urls_candidatas(). En enero
    # el 2sem del año nuevo todavia no existe y cae al del año anterior, que
    # es lo correcto.
    #
    # SEMESTREQUEVIENE (28-dic-2026, consulta 23.115 -> A). El 1sem usa
    # {aniosig} y no {anio}: de julio a diciembre prueba primero el AÑO
    # SIGUIENTE. Visto el 28-dic-2026 desde un navegador (no desde el runner):
    # la pagina del calendario del INDEC enlazaba calendario_2sem2026.pdf y
    # calendario_1sem2027.pdf, este ultimo con Last-Modified 11-nov-2026. Con
    # {anio} la boveda siguio bajando calendario_1sem2026.pdf (Last-Modified
    # 2-mar-2026, ya sin enlace en la pagina) y nunca pidio el de 2027: sus
    # versiones anteriores a este cambio de codigo no estan en la boveda. Ese
    # mismo dia calendario_2sem2027.pdf y calendario_1sem2028.pdf todavia no
    # existian (el INDEC devolvia la pagina de error): por eso el 2sem sigue
    # con {anio}, que ya prueba primero el año en curso.
    # HIPOTESIS DE UN CASO: que el 1sem del año siguiente aparece cuando el
    # 1sem del año en curso ya termino. Por eso el año siguiente se prueba
    # solo desde julio: de enero a junio el semestre en curso es el vigente y
    # no se lo suelta aunque aparezca el del año que viene.
    "indec_calendario_1sem": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/publicaciones/"
               "calendario_1sem{aniosig}.pdf",
        "ext": "pdf",
        "desc": "Calendario de difusion del INDEC, primer semestre. La fecha "
                "prometida de cada publicacion. Tier 4: un corrimiento es un hecho.",
    },
    "indec_calendario_2sem": {
        "url": "https://www.indec.gob.ar/ftp/cuadros/publicaciones/"
               "calendario_2sem{anio}.pdf",
        "ext": "pdf",
        "desc": "Calendario de difusion del INDEC, segundo semestre. Idem 1sem.",
    },
    "indec_politica_difusion": {
        "url": "https://sitioanterior.indec.gob.ar/ftp/cuadros/publicaciones/"
               "politica_difusion_indec.pdf",
        "ext": "pdf",
        "desc": "Politicas de difusion estadistica del INDEC. Es el documento que "
                "DECLARA la hora: 'se ha fijado el horario de las 4 p.m. UTC-03:00 "
                "para todas las estadisticas comprendidas en el calendario'. Cierra "
                "una verificacion que estaba pendiente. "
                "⚠️ Vive en sitioanterior.indec.gob.ar, la URL fragil: razon de mas "
                "para hashearlo antes de que se caiga.",
    },
    # --- Finanzas: un corte de colocaciones que la pagina DESLISTO. ---------
    # Visto en colocacionesdedeuda el 08-sep-2026 (fila "30-04-2026"). El
    # 11-sep la pagina lo saco del listado y el 17-sep el archivo SEGUIA en el
    # servidor. Va aca, como URL fija, porque la mecanica D solo captura lo
    # que la pagina lista. Clase B: se captura despues de publicado y despues
    # de deslistado. Si un dia da HUECO con 404, lo borraron: eso es el dato.
    # El nombre dice 31-5-26 y el contenido llega al 29-05-2026: la fila de la
    # pagina decia 30-04-2026. Se guarda como lo que es, sin elegir fecha.
    "coloc_deslistado_31_5_26": {
        "url": "https://www.argentina.gob.ar/sites/default/files/"
               "colocaciones_31-5-26.xlsx",
        "ext": "xlsx",
        "desc": "Colocaciones de deuda 2026, corte que la pagina rotulo 30-04-2026 "
                "y retiro del listado el 11-sep-2026. Nombre: 31-5-26. Contenido: "
                "operaciones hasta el 29-05-2026 (visto en una copia del navegador, "
                "que no es evidencia). Clase B, archivo deslistado.",
    },
    # --- Hacienda: el resultado fiscal de JULIO 2026, deslistado. ----------
    # La pagina infoestadistica lo listaba con la etiqueta "Julio" bajo 2026
    # (manifiesto de la mecanica D del 17-sep-2026: 61.806 bytes, sha256
    # 9107041850435f29..., Last-Modified 18-ago-2026 14:27:09 GMT, en R2 desde
    # el 07-sep). El 18-sep la pagina se modifico (11:31 ARG) y julio salio
    # del listado: hoy lista agosto y junio. Julio ya esta capturado; esta
    # entrada mide otra cosa: si el archivo SIGUE en el servidor.
    #   sin cambios  -> deslistado pero guardado
    #   HUECO 404    -> borrado. Eso es el dato, con fecha.
    #   NUEVO        -> alguien subio OTRA cosa con este nombre.
    # OJO: el nombre no trae año. Si Hacienda lo borra, en julio de 2027
    # puede volver a existir "julio.zip" con otro contenido. El NUEVO lo
    # registraria; el periodo lo dice la pagina, nunca este nombre.
    "fiscal_deslistado_julio_zip": {
        "url": "https://www.argentina.gob.ar/sites/default/files/julio.zip",
        "ext": "zip",
        "desc": "Resultado fiscal SPN base caja, Secretaria de Hacienda, publicado con "
                "la etiqueta 'Julio' bajo 2026 y retirado del listado de "
                "infoestadistica el 18-sep-2026. Se archiva el ZIP tal cual lo "
                "publico el organismo, sin descomprimir. Clase B, archivo deslistado.",
    },
    # --- NOAA / CPC: el indice de El Niño. Cableado el 17-sep-2026. ---------
    # LA FUENTE DECLARA QUE REVISA: "RONI values may change up to two months
    # after the initial real time value is posted", por el filtro sobre
    # ERSSTv6. Y las climatologias se recalculan cada 5 años, con lo que
    # cambian valores de hace decadas. Capturar el archivo entero todos los
    # dias es el vintage que no existe en ningun lado.
    # Dominio publico (obra del gobierno de EE.UU.): redistribuible.
    # Se actualiza al dia 5 de cada mes. Texto plano, ~20 KB.
    "noaa_roni": {
        "url": "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt",
        "ext": "txt",
        "desc": "RONI (Relative Oceanic Niño Index), el indice OFICIAL de ENSO desde "
                "el 01-02-2026 (PIS 26-05 del NWS). Tres meses corridos del Niño 3.4 "
                "relativo, base ERSSTv6. Serie por trimestre movil desde 1950. La "
                "fuente declara que un valor puede cambiar hasta dos meses despues.",
    },
    "noaa_oni": {
        "url": "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
        "ext": "txt",
        "desc": "ONI (Oceanic Niño Index) base ERSSTv5: el indice que RONI reemplazo "
                "como oficial en febrero de 2026. Se sigue publicando y es la serie "
                "con la que esta escrita toda la literatura anterior. Trae TOTAL y "
                "ANOM por trimestre movil desde 1950.",
    },

    # --- USDA FAS: las circulares World Markets and Trade -----------------
    #
    # Consulta 19.2, 25-sep-2026. ESMIS dejo de publicarlas en agosto de 2025
    # (Grain y Oilseeds WM&T: "Latest Release Aug 12 2025"). Las vigentes
    # viven en apps.fas.usda.gov con UNA URL FIJA por circular, que el FAS
    # REESCRIBE el dia del WASDE. Es el caso ITCRM: la version del mes pasado
    # no queda en ningun lado. (Reescritura mensual: hipotesis de un caso —
    # hoy dice septiembre 2026 y Last-Modified 11-sep-2026.)
    #
    # POR QUE MECANICA B Y NO D: la pagina que las lista
    # (psdDataPublications.aspx) redirige a app/index.html, una aplicacion
    # JavaScript de 2,3 KB sin los links adentro. No hay pagina server-side de
    # donde sacar la URL. La URL la cita el propio PDF del FAS.
    #
    # PROBADO EN EL RUNNER (sonda-usda, 25-sep-2026): apps.fas.usda.gov
    # responde 200 con PDF de verdad. www.fas.usda.gov da 403 (como usda.gov).
    #
    # Los headers traen Last-Modified: grain 11-sep 14:58 UTC, oilseeds 11-sep
    # 15:48 UTC. El manifiesto los guarda; la hora de publicacion prometida
    # es la del WASDE (12:00 ET).
    #
    # Dominio publico (obra del gobierno de EE.UU.): redistribuible.
    "usda_circular_grain": {
        "url": "https://apps.fas.usda.gov/psdonline/circulars/grain.pdf",
        "ext": "pdf",
        "desc": "USDA FAS — Grain: World Markets and Trade, circular mensual VIGENTE. "
                "URL FIJA que se reescribe el dia del WASDE. Trae las tablas PSD de "
                "trigo, arroz y granos gruesos por pais, Argentina incluida.",
    },
    "usda_circular_oilseeds": {
        "url": "https://apps.fas.usda.gov/psdonline/circulars/oilseeds.pdf",
        "ext": "pdf",
        "desc": "USDA FAS — Oilseeds: World Markets and Trade, circular mensual "
                "VIGENTE. URL FIJA que se reescribe el dia del WASDE. Soja, girasol "
                "y derivados por pais, Argentina incluida.",
    },
}

# Tipo de contenido por extension. Se declara al subir a R2 para que el objeto
# se pueda abrir despues sin adivinar.
TIPOS = {
    "pdf": "application/pdf",
    "xls": "application/vnd.ms-excel",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv; charset=utf-8",
    "txt": "text/plain; charset=utf-8",
    "zip": "application/zip",
    "xml": "application/xml",
}


def _cliente():
    import boto3
    from botocore.config import Config

    endpoint = os.getenv("R2_ENDPOINT")
    key = os.getenv("R2_ACCESS_KEY_ID")
    secret = os.getenv("R2_SECRET_ACCESS_KEY")
    if not (endpoint and key and secret):
        raise RuntimeError("faltan R2_ENDPOINT / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY")

    return boto3.client(
        "s3",
        endpoint_url=endpoint.rstrip("/"),
        aws_access_key_id=key,
        aws_secret_access_key=secret,
        region_name="auto",
        config=Config(signature_version="s3v4",
                      retries={"max_attempts": 5, "mode": "standard"}),
    )


class NoEsta(Exception):
    """El archivo no esta en esa URL. No tiene sentido reintentar."""


def _es_html(datos, headers):
    """¿La respuesta es una pagina web en vez del archivo que pedimos?

    EL CASO REAL — verificado en el navegador el 3-sep-2026
        Se pidio sh_oferta_demanda_09_26.xls, un cuadro que el INDEC todavia no
        publico. El servidor NO devolvio 404: REDIRIGIO a
        indec.gob.ar/indec/web/Error-Default y sirvio esa pagina con estado 2xx.
        La pagina dice "ERROR 404" en el texto, pero el codigo HTTP no.

        Resultado: el modulo bajo 37 KB de HTML, los hasheo y los archivo como
        si fueran una planilla. Los dos cuadros del PIB quedaron con IDENTICO
        sha256, que es imposible entre el original y el desestacionalizado.
        Es el peor modo de falla de un archivo notarial: no un hueco, sino un
        dato falso con fecha y sello.

        Y no afectaba solo al PIB. Sin esta guarda, TODA la resolucion de fecha
        ({anio} y {trim}) era decorativa: el candidato inexistente nunca
        fallaba, asi que nunca se caia al periodo anterior.

    Se detecta por dos vias independientes — el Content-Type declarado y la
    cabeza del contenido — porque cualquiera de las dos puede mentir sola.
    """
    if "html" in (headers.get("Content-Type") or "").lower():
        return True
    cabeza = datos[:2048].lstrip().lower()
    return (cabeza.startswith(b"<!doctype")
            or cabeza.startswith(b"<html")
            or b"<html" in cabeza[:1024])


def bajar(url, ext="bin"):
    """Descarga binaria con reintentos. Devuelve (bytes, headers, url_final).

    Un 404 corta de inmediato: reintentarlo es tiempo perdido, y ademas es la
    señal que necesita urls_candidatas() para pasar al periodo anterior. Una
    pagina HTML donde esperabamos un archivo se trata IGUAL que un 404, porque
    es lo que el INDEC devuelve en vez de un 404.
    """
    ultimo = None
    for intento in range(REINTENTOS):
        try:
            r = requests.get(url, headers=UA, timeout=TIMEOUT)
            if r.status_code == 404:
                raise NoEsta(f"404 — no existe {url}")
            r.raise_for_status()
            if not r.content:
                raise ValueError("respuesta vacia")
            if ext != "html" and _es_html(r.content, r.headers):
                raise NoEsta(
                    f"el servidor devolvio una pagina HTML de {len(r.content)} "
                    f"bytes en vez de un .{ext} (destino final: {r.url}). "
                    f"El archivo no esta publicado.")
            return r.content, dict(r.headers), r.url
        except NoEsta:
            raise
        except Exception as e:
            ultimo = e
            if intento < REINTENTOS - 1:
                time.sleep(2.0 * (intento + 1))
    raise ultimo


def _trimestres_publicacion(hoy=None):
    """Los dos ultimos meses de publicacion trimestral, como (mm, aa).

    El INDEC publica el Informe de avance del nivel de actividad en marzo,
    junio, septiembre y diciembre, cerca del dia 20. El nombre del cuadro lleva
    el MES DE PUBLICACION, no el trimestre del dato: el 1er trimestre de 2026
    salio como sh_oferta_demanda_06_26.xls. Verificado sobre cinco ediciones
    (12_25, 03_26, 06_26, 06_25, 06_24) el 3-sep-2026.

    Se devuelven DOS candidatos a proposito: durante las tres primeras semanas
    del mes de publicacion el archivo nuevo todavia no existe, y el vigente es
    el del trimestre anterior. Sin el segundo candidato quedaria un hueco
    inventado tres semanas por trimestre.
    """
    hoy = hoy or datetime.now(timezone.utc)
    anio, mes = hoy.year, (hoy.month // 3) * 3
    if mes == 0:                      # enero y febrero miran a diciembre
        anio, mes = anio - 1, 12
    salida = []
    for _ in range(2):
        salida.append((mes, anio % 100))
        mes -= 3
        if mes == 0:
            anio, mes = anio - 1, 12
    return salida


ROMANOS = {3: "IV", 6: "I", 9: "II", 12: "III"}


def _trimestres_dato(hoy=None):
    """Los dos ultimos trimestres del dato de la balanza de pagos, como "II_2026".

    El INDEC publica la balanza en marzo, junio, septiembre y diciembre, y el
    nombre del cuadro lleva el TRIMESTRE QUE MIDE, en romanos:
        marzo 2026      -> cin_IV_2025   (el cuarto trimestre del año anterior)
        junio 2026      -> cin_I_2026
        septiembre 2026 -> cin_II_2026
        diciembre 2025  -> cin_III_2025
    Verificado sobre esas cuatro ediciones el 13-dic-2026, con su
    Last-Modified (27-mar, 24-jun, 29-sep-2026 y 23-dic-2025).

    Se apoya en _trimestres_publicacion() para no tener dos calendarios: el
    mes de publicacion es el mismo, solo cambia como se escribe. Mismos dos
    candidatos y por la misma razon: hasta que sale el informe nuevo, el
    vigente es el del trimestre anterior.
    """
    salida = []
    for mm, aa in _trimestres_publicacion(hoy):
        anio = 2000 + aa - (1 if mm == 3 else 0)
        salida.append(f"{ROMANOS[mm]}_{anio}")
    return salida


def _dias_publicacion(hoy=None):
    """Los dias candidatos de publicacion, como (dd, mm, aa), en orden.

    El ICA sale una vez por mes, entre el 17 y el 22, y su nombre de archivo
    lleva ese dia adentro. No hay forma de saber cual es sin preguntar: se
    prueban todos los de la ventana y el que no existe devuelve la pagina de
    error del INDEC, que bajar() ya trata igual que un 404.

    ORDEN, y no es capricho: primero el 20, porque once de las diecisiete
    ediciones verificadas cayeron ese dia. Con eso, veintiseis dias de cada
    treintaiuno se resuelven en UN solo pedido. Despues se baja de a uno desde
    el tope. Medido sobre un mes completo: 2,2 pedidos por dia en promedio,
    peor dia 9 (la vispera de la publicacion, cuando el mes corriente todavia
    no tiene nada y hay que caer al anterior).

    TOPE DEL MES CORRIENTE = el dia de hoy. Un archivo fechado el 22 no puede
    existir el 20: pedirlo seria gastar un pedido en algo imposible.

    EL MES ANTERIOR SIEMPRE VA, y es la pieza que evita el hueco inventado.
    Del 1 al 16 el archivo del mes todavia no existe y el vigente es el del mes
    pasado: sin ese segundo bloque el modulo registraria un hueco todos los
    dias durante media vida. Es la misma decision, por el mismo motivo, que
    _trimestres_publicacion() toma para el PIB.
    """
    hoy = hoy or datetime.now(timezone.utc)

    def bloque(anio, mes, tope):
        dias = []
        if DIA_DESDE <= DIA_TIPICO <= tope:
            dias.append(DIA_TIPICO)
        dias += [d for d in range(tope, DIA_DESDE - 1, -1) if d != DIA_TIPICO]
        return [(d, mes, anio % 100) for d in dias]

    salida = []
    if hoy.day >= DIA_DESDE:
        salida += bloque(hoy.year, hoy.month, min(DIA_HASTA, hoy.day))
    pa, pm = (hoy.year - 1, 12) if hoy.month == 1 else (hoy.year, hoy.month - 1)
    salida += bloque(pa, pm, DIA_HASTA)
    return salida


# Abreviatura castellana de tres letras, como la escribe el BCRA en el nombre
# del archivo. Verificadas contra URLs reales: abr, jul, ago.
#
# ⚠️ SEPTIEMBRE VA CON DOS FORMAS, "sep" y "set". En castellano las dos se
# usan y NO esta verificado cual elige el BCRA. Probar las dos cuesta UN pedido
# extra durante un mes al año; equivocarse cuesta perder la captura Clase A de
# esa edicion. Cuando se vea cual responde, se deja una sola y se borra esta
# nota.
MES3 = {1: ("ene",), 2: ("feb",), 3: ("mar",), 4: ("abr",), 5: ("may",),
        6: ("jun",), 7: ("jul",), 8: ("ago",), 9: ("sep", "set"),
        10: ("oct",), 11: ("nov",), 12: ("dic",)}


def _meses_dato(hoy=None):
    """Los dos ultimos meses DE DATO, como "{abrev}-{aaaa}".

    PATRON (f), y existe porque el BCRA nombra AL REVES que el INDEC.
    El informe del REM de agosto de 2026 se publico el 4 de septiembre y se
    llama relevamiento-expectativas-mercado-ago-2026.pdf: el nombre lleva el
    mes del DATO. El INDEC, en cambio, nombra por mes de PUBLICACION. Meter
    los dos en el mismo resolvedor seria garantizar que alguien se confunda.

    DOS CANDIDATOS, por el mismo motivo que los otros cuatro patrones: el REM
    sale entre el dia 4 y el 8, asi que durante la primera semana de cada mes
    el informe del mes anterior todavia no existe y el vigente es el de dos
    meses atras. Sin el segundo candidato el modulo registraria un hueco
    inventado una semana de cada cuatro.

    Y NO SE BAJA MAS DE DOS, a proposito: dos meses seguidos sin publicar es un
    hecho de la fuente y tiene que quedar como HUECO FECHADO, no taparse con
    un archivo viejo.
    """
    hoy = hoy or datetime.now(timezone.utc)
    anio, mes = (hoy.year - 1, 12) if hoy.month == 1 else (hoy.year, hoy.month - 1)
    salida = []
    for _ in range(2):
        for abrev in MES3[mes]:
            salida.append(f"{abrev}-{anio}")
        anio, mes = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    return salida


def _meses_publicacion(hoy=None):
    """Los dos ultimos meses de publicacion mensual, como (mm, aa).

    Patron (e). El nombre del archivo lleva el MES DE PUBLICACION, no el mes
    del dato. Verificado el 7-sep-2026 leyendole el pie a los informes de
    prensa del propio INDEC:

      Indice de salarios — DOCE ediciones, el archivo va DOS meses adelante
      del dato: dic-2022 -> 02_23, abr-2023 -> 06_23, ago-2024 -> 10_24,
      sep-2024 -> 11_24, dic-2024 -> 02_25, abr-2025 -> 06_25,
      sep-2025 -> 11_25, oct-2025 -> 12_25, dic-2025 -> 02_26,
      feb-2026 -> 04_26, may-2026 -> 07_26, jun-2026 -> 08_26. La ultima
      lleva impreso "Buenos Aires, 20 de agosto de 2026" adentro del PDF:
      la fecha de publicacion y el nombre del archivo coinciden.

      IPC — CUATRO ediciones, el archivo va UN mes adelante del dato:
      ene-2025 -> 02_25, sep-2025 -> 10_25, mar-2026 -> 04_26,
      jul-2026 -> 08_26.

    EL REZAGO NO ENTRA EN EL RESOLVEDOR, y esa es la gracia: que salarios
    vaya +2 y el IPC +1 da exactamente igual, porque los dos archivos
    aparecen en el mes CORRIENTE. Una sola funcion sirve para los dos, y para
    cualquier cuadro mensual que aparezca despues.

    DOS CANDIDATOS, por el mismo motivo que el PIB y el ICA: el IPC rota
    alrededor del 11 y salarios alrededor del 20, asi que media vida el
    archivo del mes corriente todavia no existe y el vigente es el del mes
    pasado. Sin el segundo candidato el modulo registraria un hueco inventado
    quince dias de cada treinta.

    Y NO SE BAJA MAS DE UN MES, a proposito. Dos candidatos ya cubren un mes
    sin publicacion. Dos meses seguidos sin publicar es un hecho de la fuente
    y tiene que quedar como HUECO FECHADO, no taparse con un archivo viejo.

    Costo: 1 pedido por dia por archivo cuando el del mes ya salio, 2 cuando
    todavia no. Es el patron mas barato de los cinco.
    """
    hoy = hoy or datetime.now(timezone.utc)
    anio, mes = hoy.year, hoy.month
    salida = []
    for _ in range(2):
        salida.append((mes, anio % 100))
        mes -= 1
        if mes == 0:
            anio, mes = anio - 1, 12
    return salida


def urls_candidatas(url):
    """Resuelve {anio}, {trim}, {dia} o {mes} en la URL. Los candidatos, en orden.

    POR QUE
        Varios cuadros del INDEC llevan una fecha en el nombre:
          {anio} → sh_isac_2026.xls            (fija doce meses, rota en enero)
          {aniosig} → calendario_1sem2027.pdf  (igual que {anio}; de julio a
                                                diciembre prueba antes el año
                                                SIGUIENTE)
          {trim} → sh_oferta_demanda_06_26.xls (mes de publicacion trimestral)
          {dia}  → ica_cuadros_20_08_26.xls    (dia de publicacion mensual)
          {mes}  → sh_ipc_08_26.xls            (mes de publicacion mensual)
          {mesaa}→ wasde0926.pdf               (igual que {mes}, pero PEGADO)
        Hoy NINGUNA entrada usa {mesaa}: la del WASDE salio el 18-sep-2026
        (ver abajo). El patron queda probado, listo para cuando vuelva.
        Dejar esas fechas escritas a mano significaria que el modulo empieza a
        devolver 404 hasta que alguien se acuerde de editarlo. Eso es
        mantenimiento manual, y en este proyecto lo que no es automatico no va.

        En todos los casos se prueba el periodo corriente y, si no esta, el
        anterior; {aniosig} prueba ademas, antes, el año siguiente (de julio a
        diciembre). Eso cubre la ventana real entre que el periodo arranca y
        que el INDEC efectivamente publica.

    Lo unico que NO se resuelve asi es lo que no tiene nombre predecible NI URL
    plana: los comunicados de Hacienda con slug cambiante y el listado de SAGyP.
    """
    if "{mes3}" in url:
        return [url.replace("{mes3}", p) for p in _meses_dato()]
    if "{trimdato}" in url:
        return [url.replace("{trimdato}", t) for t in _trimestres_dato()]
    if "{trim}" in url:
        return [url.replace("{trim}", f"{mm:02d}_{aa:02d}")
                for mm, aa in _trimestres_publicacion()]
    if "{dia}" in url:
        return [url.replace("{dia}", f"{dd:02d}_{mm:02d}_{aa:02d}")
                for dd, mm, aa in _dias_publicacion()]
    if "{mes}" in url:
        return [url.replace("{mes}", f"{mm:02d}_{aa:02d}")
                for mm, aa in _meses_publicacion()]
    # Igual que {mes} pero sin separador: el USDA escribe wasde0926.pdf.
    # Mismo calendario, misma ventana de dos meses, otra tipografia.
    if "{mesaa}" in url:
        return [url.replace("{mesaa}", f"{mm:02d}{aa:02d}")
                for mm, aa in _meses_publicacion()]
    # Igual que {anio}, con un candidato mas adelante: el año siguiente, el
    # corriente y el anterior. El año siguiente se prueba SOLO de julio a
    # diciembre: hasta el 30-jun el semestre en curso es el vigente y no se
    # lo suelta aunque aparezca el del año que viene. SEMESTREQUEVIENE.
    if "{aniosig}" in url:
        hoy = datetime.now(timezone.utc)
        anios = [hoy.year, hoy.year - 1]
        if hoy.month >= 7:
            anios.insert(0, hoy.year + 1)
        return [url.replace("{aniosig}", str(a)) for a in anios]
    if "{anio}" not in url:
        return [url]
    anio = datetime.now(timezone.utc).year
    return [url.replace("{anio}", str(anio)),
            url.replace("{anio}", str(anio - 1))]


def bajar_resolviendo(cfg):
    """Baja probando los candidatos. Devuelve (bytes, headers, pedida, final).

    'pedida' es la URL que resolvimos del diccionario; 'final' es donde termino
    el pedido despues de redirects. Se registran las dos porque si el INDEC
    redirige, eso es un hecho de la fuente y va al manifiesto.
    """
    ext = cfg.get("ext", "bin")
    ultimo = None
    descartados = []
    for u in urls_candidatas(cfg["url"]):
        try:
            datos, headers, final = bajar(u, ext)
            return datos, headers, u, final, descartados
        except Exception as e:
            # Cada candidato descartado queda con su MOTIVO.
            ausente = isinstance(e, NoEsta)
            descartados.append({"url": u, "motivo": _motivo(e),
                                "ausente": ausente})
            ultimo = e
            if not ausente:
                # El archivo puede EXISTIR y el servidor fallo. Retroceder
                # seria servir el periodo anterior como si fuera novedad.
                # Ver "RETROCESO POR ERROR" en el encabezado.
                try:
                    e.corte_por_error = True
                except Exception:
                    pass
                break
    try:
        ultimo.descartados = descartados
    except Exception:
        pass
    raise ultimo


def _motivo(e):
    """Por que se descarto un candidato, en palabras cortas y estables."""
    if isinstance(e, NoEsta):
        return "no esta (404)" if str(e).startswith("404") else "no esta (HTML)"
    resp = getattr(e, "response", None)
    if resp is not None and getattr(resp, "status_code", None) is not None:
        return f"HTTP {resp.status_code}"
    return type(e).__name__


def _nombre(url):
    return (url or "").rsplit("/", 1)[-1]


def _resumen(descartados):
    """'2 × no esta (404) · 1 × Timeout', en orden de aparicion."""
    cuenta = {}
    for d in descartados:
        cuenta[d["motivo"]] = cuenta.get(d["motivo"], 0) + 1
    return " · ".join(f"{n} × {m}" for m, n in cuenta.items())


def _sufijo(cfg, url_usada, descartados):
    """Lo que se agrega al renglon del log. Vacio para las URLs planas."""
    if "{" not in cfg["url"]:
        return ""
    s = f"  ← {_nombre(url_usada)}"
    if descartados:
        s += f"  [descartados: {_resumen(descartados)}]"
    malos = [d for d in descartados if not d["ausente"]]
    if malos:
        s += f"  ⚠ RETROCESO POR ERROR ({_resumen(malos)}): puede ser un NUEVO falso"
    return s


def _url_ascii(url):
    """La URL para los METADATOS de R2, que solo aceptan ASCII. Si ya es
    ASCII se devuelve identica."""
    url = url or ""
    if url.isascii():
        return url
    return quote(url, safe=":/?#[]@!$&'()*+,;=%~")


# Los unicos codigos que significan "todavia no existe", que es CORRECTO en la
# primera corrida. Cualquier otra cosa significa "no pude leer".
NO_EXISTE = ("NoSuchKey", "NoSuchBucket", "404", "NotFound")


def leer_estado(s3, bucket):
    """Ultimo hash visto de cada archivo. Distingue "no existe" de "no puedo leer".

    POR QUE ESTO ABORTA LA CORRIDA
      Un `except Exception: return {}` trata igual dos cosas que no se
      parecen:

        NoSuchKey     -> primera corrida. {} es la respuesta correcta.
        AccessDenied  -> la credencial es valida pero no puede LEER el estado.

      En el segundo caso, devolver {} hace que el modulo trate los
      29 objetos como nuevos, los RE-ARCHIVE, y despues pise el estado
      bueno con uno reconstruido a ciegas.

      Y en este modulo eso es peor que perder bytes: el log diria
      "29 nuevos", que en la tabla de vigilancia significa
      "UN ORGANISMO PUBLICO". Un hipo de credencial se disfrazaria de evento
      de publicacion masiva. Mejor un workflow en rojo que una noticia falsa.

      Paso de verdad el 8-sep-2026 en boveda_privadas.py, con un token cuya
      fecha de INICIO todavia no habia llegado.
    """
    try:
        obj = s3.get_object(Bucket=bucket, Key=ESTADO)
        return json.loads(obj["Body"].read().decode("utf-8"))
    except Exception as e:
        codigo = type(e).__name__
        try:
            codigo = e.response["Error"]["Code"]          # botocore ClientError
        except Exception:
            pass
        if codigo in NO_EXISTE or type(e).__name__ in NO_EXISTE:
            print(f"[indec] sin estado previo ({codigo}) — se trata todo como nuevo")
            return {}
        raise RuntimeError(
            f"no se pudo LEER el estado ({codigo}). La credencial responde pero "
            f"no entrega {ESTADO}. Se aborta a proposito: seguir re-archivaria "
            f"todo y pisaria el estado bueno."
        ) from e


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)

    # --seco: baja, resuelve la URL y hashea todo, pero NO escribe un solo
    # byte en R2. Existe por la decision firme "toda fuente nueva se estrena
    # en seco". Hasta el 8-sep-2026 esta era la unica mecanica sin modo seco
    # ni workflow manual: una entrada nueva entraba directo a produccion, sin
    # red, y si la URL no resolvia el hueco aparecia en la boveda diaria.
    seco = "--seco" in argv

    # --fuente=a,b,c: limita a esas entradas. Sin esto, probar UNA entrada
    # nueva obliga a bajar las 29 (unos 30 MB) para mirar una sola linea.
    solo = None
    for a in argv:
        if a.startswith("--fuente="):
            solo = {x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()}

    ahora = datetime.now(timezone.utc)
    run = re.sub(r"[^a-zA-Z0-9]+", "", os.getenv("GITHUB_RUN_ID", "local"))[:20]
    sello = f"{ahora:%Y%m%dT%H%M%SZ}_{run or 'local'}"
    bucket = os.getenv("R2_BUCKET") or BUCKET_DEFAULT

    if solo is not None:
        # Un typo en --fuente= dejaria CERO archivos, y el modulo terminaria
        # diciendo "Fallaron TODAS las descargas". Es un diagnostico FALSO: no
        # fallo nada, no se pidio nada. Se aborta con codigo 2 y se dice cual
        # fue el error. Mismo criterio que la mecanica D.
        desconocidos = sorted(solo - set(ARCHIVOS))
        if desconocidos:
            print(f"[indec] archivo(s) inexistente(s): {', '.join(desconocidos)}")
            print(f"[indec] disponibles: {', '.join(sorted(ARCHIVOS))}")
            return 2

    archivos = {k: v for k, v in ARCHIVOS.items() if solo is None or k in solo}

    print(f"[indec] {len(archivos)} de {len(ARCHIVOS)} archivos · "
          f"captura de cuadros publicados")
    if seco:
        print("[indec] ⚠ MODO SECO: no se escribe NADA en R2. Solo se informa.")
    if solo is not None:
        print(f"[indec] ⚠ SELECCION PARCIAL: {', '.join(sorted(solo))}")

    try:
        s3 = _cliente()
    except Exception as e:
        print(f"[indec] R2 fallo (cliente): {type(e).__name__}: {e}")
        return 3

    try:
        estado = leer_estado(s3, bucket)
    except Exception as e:
        print(f"[indec] R2 fallo (estado): {e}")
        return 3
    entradas, ok, nuevos, huecos = [], 0, 0, 0

    for clave, cfg in sorted(archivos.items()):
        capturado = datetime.now(timezone.utc).isoformat(timespec="seconds")
        url_usada = cfg["url"]
        try:
            datos, headers, url_usada, url_final, descartados = bajar_resolviendo(cfg)
            sufijo = _sufijo(cfg, url_usada, descartados)
            sha = hashlib.sha256(datos).hexdigest()
            previo = (estado.get(clave) or {}).get("sha256")
            cambio = (sha != previo)

            entrada = {
                "archivo": clave,
                # La URL efectivamente descargada, que es lo que importa
                # notarialmente. Si la plantilla tenia año, queda la resuelta.
                "url": url_usada,
                "descripcion": cfg["desc"],
                "capturado_utc": capturado,
                "bytes": len(datos),
                "sha256": sha,
                # Atestacion de tiempo de un tercero independiente.
                "http_date": headers.get("Date"),
                "last_modified": headers.get("Last-Modified"),
                "etag": headers.get("ETag"),
                # Se REGISTRA, no decide nada. Si un dia el INDEC devuelve una
                # pagina de error con 200, el content-type lo delata y queda
                # la evidencia fechada en el manifiesto.
                "content_type": headers.get("Content-Type"),
                "cambio": cambio,
            }
            if url_usada != cfg["url"]:
                entrada["url_plantilla"] = cfg["url"]
            if descartados:
                entrada["candidatos_descartados"] = descartados
                if any(not d["ausente"] for d in descartados):
                    entrada["retroceso_por_error"] = True
            if url_final and url_final != url_usada:
                # El INDEC redirigio. Es un hecho de la fuente: se registra.
                entrada["url_final"] = url_final

            if cambio:
                nombre = f"{clave}_{sello}.{cfg['ext']}"
                obj = f"{PREFIJO}/{ahora:%Y/%m}/{nombre}"
                if not seco:
                    s3.put_object(
                        Bucket=bucket, Key=obj, Body=datos,
                        ContentType=TIPOS.get(cfg["ext"], "application/octet-stream"),
                        Metadata={
                            "sha256": sha,
                            "origen": "boveda-indec",
                            "url": _url_ascii(url_usada)[:900],
                            "capturado-utc": capturado,
                        },
                    )
                    s3.put_object(
                        Bucket=bucket, Key=obj + ".sha256",
                        Body=f"{sha}  {nombre}\n".encode("utf-8"),
                        ContentType="text/plain; charset=utf-8",
                    )
                entrada["objeto"] = obj if not seco else obj + "  (SECO: no escrito)"
                estado[clave] = {"sha256": sha, "objeto": obj, "visto_utc": capturado}
                nuevos += 1
                marca = "NUEVO  →" if previo else "PRIMERA→"
                print(f"   [indec] {clave:<26} {marca} {len(datos):>8} bytes  {sha[:12]}…{sufijo}")
            else:
                # Sin cambios: no se re-sube el binario, pero el manifiesto de
                # hoy deja constancia de que seguia diciendo lo mismo.
                entrada["objeto"] = (estado.get(clave) or {}).get("objeto")
                print(f"   [indec] {clave:<26} sin cambios {len(datos):>8} bytes  {sha[:12]}…{sufijo}")

            ok += 1
        except Exception as e:
            entrada = {
                "archivo": clave,
                "url": url_usada,
                "capturado_utc": capturado,
                "error": f"{type(e).__name__}: {e}",
            }
            probados = getattr(e, "descartados", None)
            corte = getattr(e, "corte_por_error", False)
            if probados and "{" in cfg["url"]:
                # Un hueco de una URL con fecha tiene que decir QUE se probo.
                # Antes quedaba la plantilla con {mes} adentro y nada mas.
                entrada["candidatos_descartados"] = probados
            if corte and "{" in cfg["url"]:
                entrada["corte_por_error"] = True
            huecos += 1
            extra = (f"  [probados {len(probados)}: {_resumen(probados)}]"
                     if probados and "{" in cfg["url"] else "")
            if corte and "{" in cfg["url"]:
                extra += "  (no se retrocede: el vigente no respondio, puede existir)"
            print(f"   [indec] {clave:<26} HUECO — {type(e).__name__}: {e}{extra}")

        entradas.append(entrada)
        time.sleep(PAUSA)

    if ok == 0:
        print("✗ Fallaron TODAS las descargas. No hay nada que archivar.")
        return 1

    manifiesto = {
        "guarismo": "manifiesto de captura · cuadros publicados del INDEC",
        "capturado_utc": ahora.isoformat(timespec="seconds"),
        "fuente": "INDEC · indec.gob.ar",
        "archivos_pedidos": len(archivos),
        "archivos_del_catalogo": len(ARCHIVOS),
        # Un manifiesto parcial tiene que decir que es parcial, o dentro
        # de un año parece una corrida en la que faltaron 28 archivos.
        "seleccion_parcial": sorted(solo) if solo is not None else None,
        "ok": ok,
        "nuevos": nuevos,
        "huecos": huecos,
        "run_id": os.getenv("GITHUB_RUN_ID", "local"),
        "commit": os.getenv("GITHUB_SHA", "local"),
        "entradas": entradas,
    }

    if seco:
        print(f"[indec] {ok}/{len(archivos)} OK · {nuevos} habrian sido nuevos · "
              f"{huecos} huecos")
        print("[indec] SECO · no se escribio nada (ni objetos, ni manifiesto, "
              "ni estado).")
        print("[indec] Si el log dice lo esperado, correr de nuevo sin --seco.")
        if huecos:
            print(f"⚠ {huecos} archivo(s) con hueco. Revisar arriba cuales.")
        return 0

    try:
        clave_man = f"{PREFIJO}/manifiestos/{ahora:%Y/%m}/manifiesto_{sello}.json"
        s3.put_object(
            Bucket=bucket, Key=clave_man,
            Body=json.dumps(manifiesto, ensure_ascii=False, sort_keys=True,
                            indent=1, default=str).encode("utf-8"),
            ContentType="application/json; charset=utf-8",
        )
        s3.put_object(
            Bucket=bucket, Key=ESTADO,
            Body=json.dumps(estado, ensure_ascii=False, sort_keys=True,
                            indent=1, default=str).encode("utf-8"),
            ContentType="application/json; charset=utf-8",
        )
    except Exception as e:
        print(f"[indec] R2 fallo (manifiesto/estado): {type(e).__name__}: {e}")
        return 3

    print(f"[indec] {ok}/{len(archivos)} OK · {nuevos} nuevos · {huecos} huecos")
    print(f"[indec] manifiesto: {clave_man}")
    if huecos:
        print(f"⚠ {huecos} archivo(s) con hueco registrado. Revisar arriba cuales.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
