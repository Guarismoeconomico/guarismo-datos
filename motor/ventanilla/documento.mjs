// motor/ventanilla/documento.mjs — COMPRUEBA LA HOJA "COPIA DE UN DOCUMENTO A UNA FECHA" (D5).
// Testigo: VENTANILLADOCUMENTO.
//
// ARCHIVO APARTE (criterio de la 23.152-A). verificar.mjs lo llama con un enganche chico y le presta
// sus piezas. Con el paquete solo, sin confiar en Guarismo:
//   1. las listas diarias (los anclajes) que trae cada sello se encadenan y llegan a su cabeza;
//   2. la copia del documento da la huella y el tamano que una de esas listas dice, y no es una
//      pagina web con nombre de otro tipo de archivo;
//   3. el registro de la descarga da la huella que dice su lista, y de el sale TODO lo que la hoja
//      anota de la captura: la hoja se rehace entera y se compara byte a byte;
//   4. cada sello: publicado y Bitcoin (la pieza de siempre).
// LO QUE NO PRUEBA va dicho en CONTROLES.limites. No lee ni muestra lo que el documento dice adentro.
//
// Los textos de la hoja NO se escriben a mano: los genera un script desde motor/hoja_documento.py.
// Todo detalle es una frase fija: nunca el mensaje de un error ajeno ni un pedazo de lo leido.

import { mismaDireccion } from "./novedades.mjs";

export const PLANTILLA_DOCUMENTO = "plantilla-documento-2027-01-02e";
export const ESQUEMA_DOCUMENTO = "guarismo.hoja/2";

// Generado desde motor/hoja_documento.py. No tocar a mano.
const T = {
  D1: "GUARISMO · Copia de un documento",
  D2: "{tipo} que Guarismo bajó de {sitio} el {cuando}.",
  D3A: "En esta hoja, el documento es el archivo que entregó el servidor de la fuente cuando Guarismo lo pidió en esa captura: una planilla, un informe, un calendario o una página web, entre otros. Cuando guarda una copia, Guarismo no le cambia nada al archivo.",
  D3B: "Guarismo baja el archivo en un momento y anota la fecha y la hora: eso es una captura. Antes o después, la fuente pudo mostrar otra cosa. Ese día puede haber otras capturas del mismo documento, con el mismo contenido o con otro: esta hoja muestra solo la que nombra.",
  D4_GUARDO: "En esa captura, Guarismo bajó el documento, guardó la copia que acompaña esta hoja y dejó un registro de la descarga.",
  D4_IGUAL: "En esa captura, Guarismo bajó el documento y dejó un registro de la descarga. Lo que bajó era idéntico a una copia que ya tenía guardada de una captura anterior. Por eso no guardó otra: esa copia acompaña esta hoja.",
  D5: "La huella es un código de 64 letras y números que se calcula a partir del archivo. Si el archivo cambia en algo, el código cambia. La copia va adentro del archivo con la prueba.",
  COLUMNAS: ["Captura", "Tipo", "Dirección pedida", "Copia", "Tamaño", "Huella (SHA-256)", "Última modificación que declaró el servidor de la fuente", "Sello de la copia (fecha UTC)", "Sello del registro (fecha UTC)"],
  D7: "Guarismo pidió el documento a la dirección que muestra esta hoja. La fecha y la hora de la captura son las que Guarismo anotó en el registro de la descarga, antes de empezar a pedirlo.",
  D9: "Esta hoja dice qué documento bajó Guarismo en la captura que nombra, de qué dirección y cuándo. No dice qué contiene, no afirma que su contenido sea correcto, ni dice si la fuente lo cambió antes o después de esa captura.",
  PRESENTA: "Guarismo guarda copias fechadas de datos que publican otros. No produce esos datos.",
  COMPROBAR: "Para comprobarla hace falta el archivo con la prueba, que se entrega con esta hoja. Se carga en guarismo.com.ar/verificar; el QR abre esa página. Quien tenga ese archivo puede comprobar la hoja, sin ser cliente y sin crear una cuenta. La huella que muestra la página tiene que ser igual a la de la hoja impresa.",
  CUANDO: "{dia} a las {hora}",
  TIPO: {"archivo": "Archivo", "pagina": "Página"},
  TERMINO: "La descarga terminó en: {direccion}",
  BYTES: "{n} bytes",
  SIN_DATO: "Sin dato",
  N_PAGINA: "«Página» es lo que el servidor entregó en la dirección de una página web que Guarismo sigue (un listado, un calendario o la página de una publicación). «Archivo» es cualquier otro: una planilla, un documento o una página web suelta, como una noticia.",
  N_COPIA: "El nombre de la copia lo pone Guarismo y no prueba qué contiene. Antes de la extensión lleva la fecha y la hora (UTC) en que empezó la tanda de capturas en la que se guardó, y un número interno. Si la copia se guardó en una captura anterior, esa fecha es la de aquella tanda.",
  N_ULTIMA: "La última modificación es la que declaró el servidor al responder el pedido, según la anotó Guarismo en el registro de la descarga. Guarismo no la comprobó. No es una fecha de publicación, y no es la fecha que algunas páginas declaran dentro de su propio código.",
  N_SIN_DATO: "La última modificación es la que declaró el servidor al responder el pedido, según la anotó Guarismo en el registro de la descarga. Guarismo no la comprobó. No es una fecha de publicación, y no es la fecha que algunas páginas declaran dentro de su propio código. «Sin dato»: el registro de la descarga no trae una última modificación.",
  N_HUELLA: "La huella es el SHA-256 de la copia guardada.",
  HORAS: "Las horas son de Argentina (UTC−3).",
  SELLOS: ["La copia y el registro de la descarga están incluidos en los sellos diarios de Guarismo de las fechas que muestra esta hoja (UTC). Los sellos se anclan en Bitcoin con OpenTimestamps. El registro de la descarga se selló después de esta captura. La copia se selló después de la captura en la que se guardó, que puede ser anterior a esta. Sobre el tiempo entre cada captura y su sello, solo está lo que anotó Guarismo.", "Un sello prueba que lo sellado ya existía cuando se selló. La fecha y la hora de cada captura son las que anotó Guarismo en el registro."],
};

export const CONTROLES = {
  cadenaOk: "Las listas diarias de lo guardado que trae el paquete (los anclajes) llegan a los sellos diarios del paquete.",
  cadenaMal: "Las listas diarias de lo guardado que trae el paquete NO se pudieron dar por buenas.",
  copiaOk: "El documento del paquete es el que la hoja nombra por su huella, y una lista diaria de lo guardado lo nombra con esa misma huella.",
  copiaMal: "El documento del paquete NO sirve como prueba de esta hoja. El motivo está en el detalle técnico.",
  registroOk: "El registro de la descarga figura, con su huella, en una lista diaria, y lo que la hoja anota de la captura coincide con él: la fecha y la hora, la dirección, el tamaño, la huella, la última modificación y si en esa captura se guardó la copia.",
  registroMal: "El registro de la descarga NO respalda lo que dice la hoja. El motivo está en el detalle técnico.",
  textoOk: "El texto de la hoja es el que Guarismo arma con estos datos.",
  textoMal: "El texto o los datos de la hoja NO son los que Guarismo arma con estos datos.",
  formaMal: "La hoja NO tiene la forma de una hoja de Guarismo.",
  emision: "Se comprobaron los datos de la hoja. Con el paquete solo no se puede saber si esta hoja la entregó Guarismo.",
  limites: "Esto no se puede comprobar con el paquete, y lo dice Guarismo: que esa dirección entregó ese archivo en esa fecha y hora. Es lo que Guarismo anotó al bajarlo; el sello prueba que esa anotación ya existía cuando se selló. La hoja tampoco dice que esa captura sea la única del día, ni que los sellos que muestra sean los primeros que incluyen la copia y su registro: se comprueba que los incluyen. Tampoco se comprueba que lo que entregó el servidor sea el documento esperado y no, por ejemplo, un aviso de error, ni qué mostraron las otras capturas de ese día.",
  paqueteMal: "El paquete no se pudo leer.",
};

const RE_COPIA = /^boveda\/(indec|mecanicad)\/\d{4}\/\d{2}\/([^/]+)_(\d{8}T\d{6}Z)_([0-9]+)\.([0-9A-Za-z]{1,8})$/;
const RE_REGISTRO = /^boveda\/(indec|mecanicad)\/manifiestos\/\d{4}\/\d{2}\/manifiesto_(\d{8}T\d{6}Z)_([0-9]+)\.json$/;
const ANCLAJE = /^boveda\/anclajes\/\d{4}\/\d{2}\/anclaje_\d{8}T\d{6}Z_[0-9A-Za-z]+\.json$/;
const NOMBRE = /^[0-9A-Za-z][0-9A-Za-z_.-]{0,180}$/;
const OFICIAL = /^https?:\/\/(?:[a-z0-9-]+\.)+gob\.ar(?::(?:80|443))?\//;
const SHA = /^[0-9a-f]{64}$/;
const FECHA = /^\d{4}-\d{2}-\d{2}$/;
const MESES_GMT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const GMT = /^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), ([0-9]{2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) ([0-9]{4}) ([0-9]{2}):([0-9]{2}):([0-9]{2}) GMT$/;
const HORA_CAPTURA = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\+00:00|Z)$/;
const CONTROL = /[\x00-\x1f\x7f-\x9f\u2028\u2029]/;
const INTERNO = /cloudflarestorage|x-amz-|awsaccesskeyid/iu;
const SUELTO = /[\ud800-\udfff]/u;
const MAX_REGISTRO = 8 * 1024 * 1024;
const MAX_COPIA = 32 * 1024 * 1024;
const MAX_PASOS = 8000;
const RELOJ_MS = 15 * 60 * 1000, CORRIDA_MS = 6 * 3600 * 1000, ARG_MS = 3 * 3600 * 1000;

const esTexto = (v) => typeof v === "string";
const esObjeto = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
const esEntero = (v) => typeof v === "number" && Number.isSafeInteger(v);
const tiene = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const verdadero = (v) => !(v === null || v === undefined || v === false || v === 0 || v === ""
  || (Array.isArray(v) && !v.length) || (esObjeto(v) && !Object.keys(v).length));
const traeSuelto = (o) => (esTexto(o) ? SUELTO.test(o)
  : o !== null && typeof o === "object" && Object.entries(o).some(([k, v]) => SUELTO.test(k) || traeSuelto(v)));
const poner = (texto, valores) => texto.replace(/\{(\w+)\}/g, (_, k) => valores[k]);

class Falla extends Error {
  constructor(control, detalle) { super(detalle); this.control = control; }
}
const falla = (control, detalle) => { throw new Falla(control, detalle); };

function ms(a, m, d, h = 0, mi = 0, s = 0) {
  const t = new Date(Date.UTC(a, m - 1, d, h, mi, s));
  return a >= 1000 && t.getUTCFullYear() === a && t.getUTCMonth() === m - 1 && t.getUTCDate() === d
    && t.getUTCHours() === h && t.getUTCMinutes() === mi && t.getUTCSeconds() === s ? t.getTime() : NaN;
}
const msDia = (v) => (esTexto(v) && FECHA.test(v) ? ms(...v.split("-").map(Number)) : NaN);
const msNombre = (v) => ms(...[[0, 4], [4, 6], [6, 8], [9, 11], [11, 13], [13, 15]].map(([a, b]) => Number(v.slice(a, b))));
function msCaptura(v) {
  const m = HORA_CAPTURA.exec(esTexto(v) ? v : "");
  return m ? ms(...m.slice(1).map(Number)) : NaN;
}
const isoUtc = (t) => new Date(t).toISOString().slice(0, 19) + "Z";
const diaUtc = (t) => new Date(t).toISOString().slice(0, 10);
// El sitio de la direccion pedida, sin www. ni puerto. La direccion ya paso por OFICIAL.
const sitio = (d) => d.split("/")[2].split(":")[0].replace(/^www\./, "");
const diaArg = (t) => diaUtc(t - ARG_MS);

function mismas(o, claves) {
  if (!esObjeto(o)) falla("paquete", "al paquete le falta una parte");
  const hay = Object.keys(o);
  if (hay.length !== claves.length || claves.some((k) => !tiene(o, k))) falla("paquete", "el paquete no trae exactamente lo que lleva el de esta hoja");
}

function controlarForma(paquete, doc) {
  mismas(paquete, ["esquema", "hoja", "hoja_sha256", "archivos", "sellos"]);
  if (paquete.esquema !== "guarismo.paquete/2") falla("paquete", "el paquete no es del tipo que corresponde a esta hoja");
  mismas(paquete.archivos, [doc.objeto, doc.registro_de_la_descarga]);
  if (!Object.values(paquete.archivos).every(esTexto)) falla("paquete", "un archivo del paquete no tiene la forma conocida");
  const dias = [...new Set([doc.sello_copia, doc.sello_registro])];
  mismas(paquete.sellos, dias);
  for (const d of dias) {
    const s = paquete.sellos[d];
    mismas(s, ["dia", "archivo", "json", "ots_base64", "cadena"]);
    mismas(s.cadena, ["previo", "pasos"]);
    const { previo, pasos } = s.cadena;
    if (!esTexto(s.json) || !esTexto(s.ots_base64) || s.dia !== d || s.archivo !== `sellos/${d}.json`
      || !(previo === null || (esTexto(previo) && SHA.test(previo)))
      || !Array.isArray(pasos) || !pasos.length || pasos.length > MAX_PASOS) falla("paquete", "un sello del paquete no tiene la forma conocida");
    for (const p of pasos) {
      mismas(p, ["clave", "texto"]);
      if (!esTexto(p.clave) || !ANCLAJE.test(p.clave) || !esTexto(p.texto)) falla("paquete", "un anclaje del paquete no tiene la forma conocida");
    }
  }
  return dias.sort();
}

// Los anclajes de cada sello, encadenados hasta su cabeza. Devuelve {dia: {anclajes: Map, horas: Map, ultimo}}.
async function leerSellos(paquete, dias, P) {
  const out = {};
  for (const d of dias) {
    const s = paquete.sellos[d];
    let j = null, fin = null;
    try { j = JSON.parse(s.json); } catch { j = null; }
    const cab = j && j.cabezas && j.cabezas.boveda;
    if (!esObjeto(cab) || !esTexto(cab.hash_cadena) || j.fecha !== d) falla("cadena", "un sello no trae la cabeza de la cadena de su dia");
    try { fin = await P.encadenar(s.cadena.previo, s.cadena.pasos); } catch { falla("cadena", "un anclaje no se puede leer"); }
    if (fin !== cab.hash_cadena) falla("cadena", "la cadena recalculada no llega a la cabeza de un sello");
    const anclajes = new Map(), horas = new Map();
    let ultimo = -Infinity;
    for (const p of s.cadena.pasos) {
      if (INTERNO.test(p.texto)) falla("cadena", "un anclaje trae un dato interno del almacen");
      const a = JSON.parse(p.texto), gen = P.msDeAnclaje(a.generado_utc);
      if (!Number.isFinite(gen) || !Array.isArray(a.objetos) || anclajes.has(p.clave)) falla("cadena", "un anclaje no tiene la forma conocida");
      anclajes.set(p.clave, a.objetos);
      horas.set(p.clave, gen);
      ultimo = Math.max(ultimo, gen);
    }
    out[d] = { anclajes, horas, ultimo };
  }
  return out;
}

// El renglon de una lista diaria que nombra un objeto: {sha256, bytes, last_modified}.
function listado(sellos, dia, anclaje, clave) {
  const objetos = sellos[dia].anclajes.get(anclaje);
  const suyos = Array.isArray(objetos) ? objetos.filter((o) => esObjeto(o) && o.clave === clave) : [];
  return suyos.length === 1 && esTexto(suyos[0].sha256) && SHA.test(suyos[0].sha256) && esEntero(suyos[0].bytes) ? suyos[0] : null;
}

// La misma regla de parece_pagina() en motor/documento.py.
function parecePagina(b) {
  let t = "";
  const desde = b[0] === 0xef && b[1] === 0xbb && b[2] === 0xbf ? 3 : 0;
  for (const x of b.subarray(desde, 2048)) t += String.fromCharCode(x);
  t = t.replace(/^[ \t\n\r\x0b\x0c]+/, "").replace(/[A-Z]/g, (c) => c.toLowerCase());
  return t.startsWith("<!doctype") || t.startsWith("<html") || t.slice(0, 1024).includes("<html");
}

function ultimaModificacion(v) {
  if (v === null || v === undefined || v === "") return null;
  const m = GMT.exec(esTexto(v) ? v : "");
  const t = m ? ms(Number(m[3]), MESES_GMT.indexOf(m[2]) + 1, Number(m[1]), Number(m[4]), Number(m[5]), Number(m[6])) : NaN;
  if (!Number.isFinite(t)) falla("registro", "la ultima modificacion del registro no se lee");
  return isoUtc(t);
}

// Del registro y de las listas, lo que la hoja tiene que decir. Todo lo que dice `doc` se usa solo
// para saber donde buscar: cada dato que sale de aca es del registro o de una lista.
async function derivar(paquete, hoja, sellos, P) {
  const doc = hoja.documento, mc = RE_COPIA.exec(doc.objeto), mr = RE_REGISTRO.exec(doc.registro_de_la_descarga);
  const [, modulo, nombre, selloC, corridaC, ext] = mc;
  const enC = listado(sellos, doc.sello_copia, doc.anclaje_copia, doc.objeto);
  if (!enC) falla("copia", "la lista diaria que cita la hoja no nombra esa copia");
  let copia;
  try { copia = P.base64ABytes(paquete.archivos[doc.objeto], MAX_COPIA); } catch { falla("copia", "la copia del paquete no se puede leer"); }
  if (!copia.length || copia.length !== enC.bytes || await P.sha256Hex(copia) !== enC.sha256) falla("copia", "la copia no da la huella y el tamano de la lista diaria");
  if (!["html", "htm"].includes(ext.toLowerCase()) && parecePagina(copia)) falla("copia", "la copia es una pagina web con nombre de otro tipo de archivo");

  const enR = listado(sellos, doc.sello_registro, doc.anclaje_registro, doc.registro_de_la_descarga);
  if (!enR) falla("registro", "la lista diaria que cita la hoja no nombra ese registro");
  let crudo, texto, entradas;
  try { crudo = P.base64ABytes(paquete.archivos[doc.registro_de_la_descarga], MAX_REGISTRO); } catch { falla("registro", "el registro del paquete no se puede leer"); }
  if (crudo.length !== enR.bytes || await P.sha256Hex(crudo) !== enR.sha256) falla("registro", "el registro no da la huella y el tamano de la lista diaria");
  try {
    texto = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(crudo);
    entradas = JSON.parse(texto).entradas;
  } catch { falla("registro", "el registro no se puede leer"); }
  if (!Array.isArray(entradas) || !entradas.every(esObjeto)) falla("registro", "el registro no tiene la forma conocida");
  if (INTERNO.test(texto)) falla("registro", "el registro trae un dato interno del almacen");
  const suyos = entradas.filter((e) => {
    if (e.archivo !== null && e.archivo !== undefined) return e.archivo === nombre;
    const m = RE_COPIA.exec(esTexto(e.objeto) ? e.objeto : "");
    return Boolean(m) && m[1] === modulo && m[2] === nombre;
  });
  if (suyos.length !== 1) falla("registro", "el registro no trae un renglon, y uno solo, de ese documento");
  const e = suyos[0];
  if (mr[1] !== modulo || (modulo === "indec" && tiene(e, "tipo"))) falla("registro", "el renglon no es de ese grupo de documentos");
  const tipo = modulo === "indec" ? "archivo" : e.tipo;
  if (tiene(e, "error") || (tipo !== "archivo" && tipo !== "pagina") || verdadero(e.retroceso_por_error) || typeof e.cambio !== "boolean") falla("registro", "el renglon no es el de una descarga que se pueda usar");
  const tC = msNombre(selloC), tR = msNombre(mr[2]), guardo = selloC === mr[2] && corridaC === mr[3];
  if (!Number.isFinite(tC) || !Number.isFinite(tR) || e.objeto !== doc.objeto || e.cambio !== guardo || (!guardo && !(tC < tR))) falla("registro", "el registro nombra otra copia, o no cierra si se guardo en esa captura");
  if (e.sha256 !== enC.sha256 || e.bytes !== enC.bytes) falla("registro", "lo que se bajo en esa captura no era identico a la copia");
  const cap = msCaptura(e.capturado_utc), sube = P.msDeAnclaje(enR.last_modified);
  if (!Number.isFinite(cap) || diaArg(cap) !== diaArg(tR)) falla("registro", "la hora de la captura no es del dia del registro");
  if (!(sube >= cap - RELOJ_MS && sube <= cap + CORRIDA_MS + RELOJ_MS)) falla("registro", "la hora en que el almacen recibio el registro no cierra con la de la captura");
  // La copia: se subio en su tanda y, si no se guardo en esta captura, antes de esta captura.
  const subio = P.msDeAnclaje(enC.last_modified);
  if (!(subio >= tC - RELOJ_MS && subio <= tC + CORRIDA_MS + RELOJ_MS) || (!guardo && !(subio <= cap + RELOJ_MS))) falla("copia", "la hora en que el almacen recibio la copia no cierra con la de su captura");
  // La hoja dice que cada sello es posterior a la captura de lo que incluye: la lista diaria no pudo armarse antes.
  if (!(sellos[doc.sello_registro].horas.get(doc.anclaje_registro) >= cap - RELOJ_MS) || !(sellos[doc.sello_copia].horas.get(doc.anclaje_copia) >= tC - RELOJ_MS)) falla("cadena", "una lista diaria dice haberse armado antes que la captura que incluye");
  if (!["html", "htm"].includes(ext.toLowerCase()) && esTexto(e.content_type) && e.content_type.toLowerCase().includes("html")) falla("copia", "el registro dice que lo que se bajo era una pagina web, y la copia tiene nombre de otro tipo de archivo");
  const final = e.url_final === undefined ? null : e.url_final;
  for (const u of final === null ? [e.url] : [e.url, final]) if (!esTexto(u) || CONTROL.test(u) || !OFICIAL.test(u)) falla("registro", "la direccion no es de un sitio .gob.ar o no se puede mostrar");
  const otra = final !== null && final !== "" && !mismaDireccion(e.url, final) ? final : null;
  const um = ultimaModificacion(e.last_modified);
  const sC = msDia(doc.sello_copia), sR = msDia(doc.sello_registro);
  if (sC < msDia(diaUtc(tC)) || sR < msDia(diaUtc(cap)) || sC > sR) falla("registro", "los sellos son anteriores a lo que incluyen");
  const documento = {
    capturado_utc: isoUtc(cap), tipo_de_documento: tipo, direccion: e.url, direccion_final: otra,
    copia: doc.objeto.slice(doc.objeto.lastIndexOf("/") + 1), objeto: doc.objeto, bytes: enC.bytes, sha256: enC.sha256,
    ultima_modificacion_utc: um, guardada_en_esta_captura: guardo,
    sello_copia: doc.sello_copia, anclaje_copia: doc.anclaje_copia,
    registro_de_la_descarga: doc.registro_de_la_descarga, sha256_registro: enR.sha256,
    sello_registro: doc.sello_registro, anclaje_registro: doc.anclaje_registro,
  };
  const larga = (iso) => P.fechaLarga(iso);
  const cuando = (t) => poner(T.CUANDO, { dia: larga(diaArg(t)), hora: new Date(t - ARG_MS).toISOString().slice(11, 16) });
  return {
    vieja: { sello: doc.sello_copia, t: tC }, captura: { sello: doc.sello_registro, t: cap },
    hoja: {
      esquema: ESQUEMA_DOCUMENTO, plantilla: PLANTILLA_DOCUMENTO, tipo: "documento", registro: null,
      pedido: { documento: `${modulo}/${nombre}`, fecha: diaArg(cap) }, documento,
      texto: {
        titulo: T.D1, presentacion: T.PRESENTA, pregunta: poner(T.D2, { tipo: T.TIPO[tipo], sitio: sitio(e.url), cuando: cuando(cap) }),
        definicion: [T.D3A, T.D3B], hecho: guardo ? T.D4_GUARDO : T.D4_IGUAL, acompana: T.D5,
        columnas: T.COLUMNAS,
        celdas: [cuando(cap), T.TIPO[tipo], otra === null ? e.url : `${e.url}\n${T.TERMINO.replace("{direccion}", () => otra)}`,
          documento.copia, poner(T.BYTES, { n: P.conComa(String(enC.bytes)) }), enC.sha256,
          um === null ? T.SIN_DATO : cuando(Date.parse(um)), larga(doc.sello_copia), larga(doc.sello_registro)],
        notas: [...(tipo === "pagina" ? [T.N_PAGINA] : []), T.N_COPIA, um === null ? T.N_SIN_DATO : T.N_ULTIMA, T.N_HUELLA, T.HORAS], origen: T.D7, sellos: T.SELLOS, comprobar: T.COMPROBAR, alcance: T.D9,
      },
    },
  };
}

// paquete: el de motor/paquete_documento.py. Los demas parametros, como verificarNovedades.
export async function verificarDocumento(paquete, leida, okHoja, conQR, opciones, controles, P) {
  const decir = (rotulo, nombre, estado, texto, detalle) => P.control(controles, rotulo, nombre, estado, texto, detalle);
  let sellos = null, r = null, dias = null;
  try {
    const d = esObjeto(leida) ? leida.documento : null;
    if (!esObjeto(d) || leida.esquema !== ESQUEMA_DOCUMENTO || leida.plantilla !== PLANTILLA_DOCUMENTO || leida.tipo !== "documento"
      || SUELTO.test(paquete.hoja) || traeSuelto(leida)) falla("forma", "no es una hoja de documento de la plantilla que esta ventanilla conoce");
    const mc = RE_COPIA.exec(esTexto(d.objeto) ? d.objeto : "");
    if (!mc || !NOMBRE.test(mc[2]) || CONTROL.test(d.objeto) || !RE_REGISTRO.test(esTexto(d.registro_de_la_descarga) ? d.registro_de_la_descarga : "")
      || ![d.anclaje_copia, d.anclaje_registro].every((a) => esTexto(a) && ANCLAJE.test(a))
      || ![d.sello_copia, d.sello_registro].every((x) => Number.isFinite(msDia(x)))) falla("forma", "la hoja no dice que copia, que registro o que sellos usa");
    dias = controlarForma(paquete, d);
    sellos = await leerSellos(paquete, dias, P);
    r = await derivar(paquete, leida, sellos, P);
  } catch (e) {
    const cual = e instanceof Falla ? e.control : "paquete";
    const detalle = e instanceof Falla ? String(e.message) : "algo del paquete no tiene la forma conocida";
    if (cual === "forma") decir("hoja", "texto", "falla", CONTROLES.formaMal, detalle);
    else if (cual === "paquete") decir("paquete", "paquete", "falla", CONTROLES.paqueteMal, detalle);
    else if (cual === "cadena") decir("cadena", "listas", "falla", CONTROLES.cadenaMal, detalle);
    else {
      decir("cadena", "listas", "ok", CONTROLES.cadenaOk);
      if (cual === "copia") decir("documento", "copia", "falla", CONTROLES.copiaMal, detalle);
      else decir("documento", "registro", "falla", CONTROLES.registroMal, detalle);
    }
    return null;
  }
  decir("cadena", "listas", "ok", CONTROLES.cadenaOk, `${dias.length} sello(s)`);
  const textoOk = P.canonPython(r.hoja) === paquete.hoja;
  const ruta = textoOk ? null : P.dondeDifieren(leida, r.hoja);
  decir("hoja", "texto", textoOk ? "ok" : "falla", textoOk ? CONTROLES.textoOk : CONTROLES.textoMal,
    textoOk ? PLANTILLA_DOCUMENTO : ruta === null ? "no esta escrita en la forma canonica" : "difiere en: " + String(ruta).replace(/[^0-9A-Za-z_.]/g, "?").slice(0, 80));
  if (!textoOk || !okHoja) return leida;
  decir("documento", "copia", "ok", CONTROLES.copiaOk, `${r.hoja.documento.bytes} bytes · sha256 ${r.hoja.documento.sha256}`);
  decir("documento", "registro", "ok", CONTROLES.registroOk, `sha256 ${r.hoja.documento.sha256_registro}`);
  if (!conQR) decir("hoja", "emision", "info", CONTROLES.emision);
  decir("documento", "limites", "info", CONTROLES.limites);
  for (const d of dias) {
    const s = paquete.sellos[d], suyas = [r.vieja, r.captura].filter((x) => x.sello === d).map((x) => x.t);
    // Bitcoin se compara con lo mas nuevo que incluye el sello: la lista diaria o la captura, lo que sea posterior.
    const viejo = Math.min(...suyas), ult = Math.max(sellos[d].ultimo, ...suyas);
    await P.verificarSello(`sello ${d}`, { textoSello: s.json, ots: s.ots_base64, archivoSello: `sellos/${d}.json`,
      primero: { dia: d, ms: viejo, utc: isoUtc(viejo) }, ultimo: { dia: d, ms: ult, utc: isoUtc(ult) }, indec: true, genesis: false }, opciones, controles);
  }
  return leida;
}
