// motor/ventanilla/novedades.mjs — LA VENTANILLA DE LA HOJA DE NOVEDADES (D4).
// Testigo: VENTANILLANOVEDADES.
//
// ARCHIVO APARTE (consulta 23.152-A, 1-ene-2027). Todo lo propio de la hoja de
// "novedades entre dos fechas" esta aca. motor/ventanilla/verificar.mjs lo llama
// con un enganche chico cuando la hoja es de novedades, y le presta sus piezas
// (huellas, cadena, sellos, Bitcoin): este archivo no importa nada, para que
// las dos ventanillas no se pisen.
//
// QUE HACE. Con el PAQUETE SOLO (motor/paquete_novedades.py), sin entrar a la
// boveda, rehace la hoja entera y la compara byte a byte con la del paquete:
//   1. LA CADENA. Los anclajes (las listas diarias de lo guardado) vienen
//      repartidos entre los sellos del paquete. Se controla que vayan seguidos
//      desde el primero que hizo Guarismo (previo nulo, "desde" nulo), que cada
//      uno arranque donde termino el anterior, que ninguna clave se repita y
//      que cada tramo llegue a la cabeza "boveda" de su sello.
//   2. EL CIERRE. El primer anclaje cuyo "hasta" llega al fin del ultimo dia
//      del pedido (hora de Argentina) mas 6 h 15 min. Hasta ahi se mira la
//      cadena; lo que viaje despues solo se mira para ver que no liste nada
//      con nombre del tramo.
//   3. LAS COPIAS. Todo objeto de boveda/indec/ y boveda/mecanicad/ que no sea
//      un registro de descarga ni un .sha256, y cuyo nombre lleve una fecha
//      del tramo (pasada a hora de Argentina). Son los renglones, ni uno mas.
//   4. CADA RENGLON. El registro de descarga de la tanda de cada copia tiene
//      que viajar en el paquete, con la huella que lista la cadena, y traer
//      exactamente un renglon con ese objeto y "cambio" verdadero, con la
//      misma huella y el mismo tamano. De ahi salen la captura, el tipo, la
//      direccion y la ultima modificacion. La copia anterior con ese nombre y
//      los dias sin el registro de una tanda salen de la cadena.
//   5. LA HOJA Y EL ARCHIVO. Con todo eso arma la hoja canonica, con los
//      textos de plantilla (los mismos de motor/hoja_novedades.py, generados
//      desde alla: no se transcriben a mano), y con mas de 150 renglones
//      tambien novedades.csv, byte a byte.
//   6. LOS SELLOS. Cada sello del paquete: que sea el publicado y que este en
//      Bitcoin (la misma pieza de siempre, verificarSello).
//
// LAS REGLAS SON LAS DE motor/novedades.py Y motor/hoja_novedades.py, portadas
// una por una. Donde una regla frena alla ("no hay hoja"), aca es una falla:
// una hoja asi no la arma Guarismo. "La descarga termino en" usa la misma
// comparacion de direcciones de la 23.146-B (mismaDireccion).
//
// LO QUE NO REHACE, y lo dice con un renglon de aclaracion (CONTROLES.limites):
//   · lo que ningun anclaje lista (23.66);
//   · lo que la cadena liste despues del sello del cierre (no viaja);
//   · lo que Guarismo reviso al emitir en los registros que no viajan (casos 2
//     y 5 del papel de textos, y que ningun otro registro nombre una copia);
//   · que el sello de cada renglon sea el PRIMERO que incluye la copia. Quien
//     arme un paquete sin un sello del medio y pase sus anclajes al sello
//     siguiente consigue una hoja que nombra un sello posterior: lo que dice
//     sigue siendo cierto (la copia esta bajo ese sello), pero no es la hoja
//     de Guarismo. Es el mismo limite de las otras hojas ("ni que el sello
//     citado sea el primero que la incluye"); con el QR de la hoja no pasa.
// Mas estricta que el motor en un punto: la hora de la captura tiene que
// venir como la escriben los modulos de captura (AAAA-MM-DDTHH:MM:SS+00:00 o
// Z). Y lee solo los registros que viajan.
//
// LOS TEXTOS DE LOS CONTROLES (V1 a V7) estan en CONTROLES, abajo.

export const PLANTILLA_NOVEDADES = "plantilla-novedades-2027-01-01b";
export const ESQUEMA_NOVEDADES = "guarismo.hoja/2";

// Los textos de la hoja. GENERADOS desde motor/hoja_novedades.py: no editar a mano.
const T = {
  TXT_PRESENTA: "Guarismo guarda copias fechadas de datos que publican otros. No produce esos datos.",
  TXT_COMPROBAR: "Cualquiera puede comprobar esta hoja en la ventanilla pública de Guarismo, sin ser cliente y sin crear una cuenta.",
  TXT_SELLO: "Un sello prueba que lo sellado ya existía cuando se selló. La fecha y la hora de cada captura son las que anotó Guarismo en el registro.",
  TXT_HORAS: "Las horas son de Argentina (UTC−3).",
  N1: "GUARISMO · Hoja de novedades",
  N2: "Novedades guardadas por Guarismo desde el {a} hasta el {b}, los dos días incluidos.",
  N2_UN_DIA: "Novedades guardadas por Guarismo el {a}.",
  N3A: "En esta hoja, una novedad es una copia de un archivo o de una página que Guarismo guardó en una captura. No es una afirmación sobre todo lo que publicaron las fuentes: entre una captura y la siguiente pudo haber otros cambios, y Guarismo solo captura los archivos y las páginas que sigue.",
  N3B: "Una captura es una bajada de un archivo o de una página, con su fecha y hora. Cada copia de esta hoja figura en el registro de la descarga de su captura. Guarismo guardó una copia cuando no tenía anotada ninguna con ese nombre o cuando lo que bajó no coincidía con la última que tenía anotada.",
  N3C: "En las páginas web, Guarismo no siempre compara el archivo entero, porque hay páginas cuyo archivo puede cambiar de un pedido a otro aunque su listado sea el mismo. Según la página, mira el listado, el contenido visible, la fecha de modificación que la propia página declara o, si no hay otro dato, el archivo entero. Cuando no comparó el archivo entero, el criterio que usó queda anotado en el registro de la descarga.",
  N4: "Esta hoja lista solo copias de archivos y de páginas web. No incluye los datos que Guarismo baja de servicios de consulta (API), como los del BCRA, datos.gob.ar y UN Comtrade, ni las series de su tablero.",
  N5_TRAMO: "Desde el {a} hasta el {b}, los dos días incluidos, Guarismo guardó",
  N5_UN_DIA: "El {a} Guarismo guardó",
  N5_VARIAS: "{n} copias de archivos o de páginas que tiene selladas, sin contar lo que nombra el párrafo anterior.",
  N5_SON: "Son las {n} que lista esta hoja.",
  N5_UNA: "1 copia de un archivo o de una página, que tiene sellada, sin contar lo que nombra el párrafo anterior. Es la que lista esta hoja.",
  N5_DIA: "Cada copia cuenta en el día de la fecha y la hora que lleva su nombre, pasadas a hora de Argentina (el nombre las lleva en UTC).",
  N6: "Desde el {a} hasta el {b}, los dos días incluidos, no hay ninguna copia de un archivo ni de una página guardada y sellada por Guarismo, sin contar lo que nombra el párrafo anterior.",
  N6_UN_DIA: "Del {a} no hay ninguna copia de un archivo ni de una página guardada y sellada por Guarismo, sin contar lo que nombra el párrafo anterior.",
  N7: "Son más de 150 y esta hoja no las lista: van en el archivo «novedades.csv» de su paquete, una por renglón, con los mismos datos que describe esta hoja.",
  N8: "Si un archivo o una página no figura en un día, esta hoja no dice por qué: puede ser, entre otros motivos, que no haya cambiado, que haya cambiado de un modo que Guarismo no mira, que Guarismo no lo haya bajado ese día o que la descarga haya fallado. Esta hoja no lista las descargas fallidas.",
  N9: "Entre el {a} y el {b} hay días de los que Guarismo no tiene sellado el registro de descarga de alguna de sus dos tandas diarias de capturas: {dias}.",
  N10: ["Captura", "Tipo", "Dirección pedida", "Copia", "Tamaño", "Huella (SHA-256)", "Última modificación que declaró el servidor de la fuente", "Copias anteriores", "Sello de la copia (fecha UTC)", "Sello del registro (fecha UTC)"],
  N11_CUANDO: "{dia} a las {hora}",
  N11_TIPO: {"archivo": "Archivo", "pagina": "Página"},
  N11_TERMINO: "La descarga terminó en: {direccion}",
  N11_BYTES: "{n} bytes",
  N11_SIN_DATO: "Sin dato",
  N11_PRIMERA: "Primera copia guardada con ese nombre.",
  N11_ANTERIOR: "Copia anterior con ese nombre: {nombre}.",
  N12A: "«Página» es lo que el servidor entregó en la dirección de una página web que Guarismo sigue (un listado, un calendario o la página de una publicación). «Archivo» es cualquier otro: una planilla, un documento o una página web suelta, como una noticia.",
  N12B: "«Primera copia guardada con ese nombre» quiere decir que Guarismo no tiene sellada una copia anterior con ese nombre. No dice cuándo lo publicó la fuente, ni que Guarismo no tuviera el mismo contenido con otro nombre: puede ser que haya empezado a capturarlo ese día o que le haya cambiado el nombre. Un mismo nombre no garantiza que sea el mismo archivo de la fuente: copias con el mismo nombre pueden venir de direcciones distintas. La dirección de cada copia de esta hoja es la de su renglón. El nombre de cada copia termina con la fecha y la hora (UTC) en que empezó la tanda de capturas en la que se guardó, y con un número interno. Por eso puede diferir en algunos minutos de la hora de la captura. «Con ese nombre» compara el nombre sin esa parte final.",
  N12C: "La última modificación es la que declaró el servidor al responder el pedido, según la anotó Guarismo en el registro de la descarga. Guarismo no la comprobó. No es una fecha de publicación, y no es la fecha que algunas páginas declaran dentro de su propio código. «Sin dato»: el registro de la descarga no trae una última modificación.",
  N12D: "La huella es el SHA-256 de la copia guardada.",
  N13: "Guarismo pidió cada archivo y cada página a la dirección que muestra su renglón, en la fecha y hora de su captura, según lo anotó en el registro de la descarga.",
  N14: "Cada copia y cada registro están incluidos en el sello diario de Guarismo de la fecha que muestra su renglón (UTC). Los sellos se anclan en Bitcoin con OpenTimestamps.",
  N15: "Esta hoja lista las copias de archivos y de páginas que Guarismo guardó entre las dos fechas que nombra y tiene selladas, con la dirección a la que pidió cada archivo o cada página, y cuándo. No dice qué contienen, no afirma que su contenido sea correcto, ni dice qué cambió en ellos ni por qué.",
  N15_UN_DIA: "Esta hoja lista las copias de archivos y de páginas que guardó Guarismo en la fecha que nombra y tiene selladas, con la dirección a la que pidió cada archivo o cada página, y cuándo. No dice qué contienen, no afirma que su contenido sea correcto, ni dice qué cambió en ellos ni por qué.",
  N15_EMPIEZA: "Esta hoja lista las copias",
  N15_EMPIEZA_CON_ARCHIVO: "Esta hoja, con su archivo «novedades.csv», lista las copias",
  ARCHIVO: "novedades.csv",
};

// Los textos de los controles de esta hoja en la ventanilla.
export const CONTROLES = {
  cadenaOk: "Las listas diarias de lo guardado que trae el paquete (los anclajes) van seguidas, desde la primera hasta la que cierra el pedido, y llegan a los sellos diarios del paquete.",
  cadenaMal: "Las listas diarias de lo guardado que trae el paquete NO van seguidas o NO llegan a sus sellos.",
  todasVarias: "La hoja cuenta {n} copias: son todas las copias de archivos y de páginas que esas listas nombran en los días del pedido.",
  todasUna: "La hoja cuenta 1 copia: es la única copia de un archivo o de una página que esas listas nombran en los días del pedido.",
  todasNinguna: "La hoja no cuenta ninguna copia, y esas listas no nombran ninguna copia de un archivo ni de una página en los días del pedido.",
  todasMal: "Las copias de la hoja NO son las que las listas diarias nombran en los días del pedido.",
  registrosOk: "Cada copia tiene su renglón en el registro de la descarga de su tanda de capturas. Cada registro figura, con su huella, en una lista diaria, y de él sale lo que la hoja anota de esa copia: la fecha y la hora, si es un archivo o una página, la dirección, el tamaño, la huella y la última modificación.",
  registrosMal: "Una copia de la hoja NO tiene un renglón que diga lo mismo en el registro de la descarga de su tanda de capturas.",
  textoOk: "El texto de la hoja es el que Guarismo arma con estos datos.",
  textoMal: "El texto o los datos de la hoja NO son los que Guarismo arma con estos datos.",
  formaMal: "La hoja NO tiene la forma de una hoja de Guarismo.",
  archivoOk: "El archivo «novedades.csv» del paquete es el que la hoja nombra por su huella, y trae un renglón por cada una de las {n} copias, con los mismos datos.",
  archivoMal: "El archivo «novedades.csv» del paquete NO es el que arma Guarismo con estas copias.",
  emision: "Se comprobaron los datos de la hoja. Con el paquete solo no se puede saber si esta hoja la entregó Guarismo.",
  limites: "Esto no se puede comprobar con el paquete, y lo dice Guarismo: que no haya nada guardado que ninguna lista diaria nombre; y lo que revisó al armar la hoja en los registros de descarga que no viajan (los de las tandas que no guardaron ninguna copia en esos días) y en las listas diarias posteriores al último sello del paquete. Tampoco se comprueba que los sellos que muestra cada renglón sean los primeros que incluyen la copia y su registro: se comprueba que los incluyen.",
  paqueteMal: "El paquete no se pudo leer.",
};

const TOPE = 150;
const CORTE = "2026-10-14";
const CIERRE_MS = (6 * 60 + 15) * 60 * 1000;
const MODULOS = ["indec", "mecanicad"];
const AFUERA = new Set(["bcra", "datosgob", "comtrade", "anclajes"]);
const TIPOS = new Set(["pagina", "archivo"]);
const MESES_GMT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const RE_COPIA = /^boveda\/(indec|mecanicad)\/\d{4}\/\d{2}\/([^/]+)_(\d{8}T\d{6}Z)_([^_/.]+)\.([^./]+)$/;
const RE_REGISTRO = /^boveda\/(indec|mecanicad)\/manifiestos\/\d{4}\/\d{2}\/manifiesto_(\d{8}T\d{6}Z)_([^_/.]+)\.json$/;
const NUM = /^[0-9]+$/;
const SHA = /^[0-9a-f]{64}$/;
const FECHA = /^\d{4}-\d{2}-\d{2}$/;
const GMT = /^(Mon|Tue|Wed|Thu|Fri|Sat|Sun), [0-9]{2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT$/;
const HORA_CAPTURA = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\+00:00|Z)$/;
// Los blancos de Python (str.isspace), escritos uno por uno: el \s de JavaScript no es el mismo.
const BLANCO = "\\t\\n\\v\\f\\r \\x1c-\\x1f\\x85\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
const EMPIEZA_DIRECCION = new RegExp(`^https?://[^${BLANCO}/]`);
// Es la de motor/novedades.py sin el "+" del primer tramo: da lo mismo (ese tramo cabe en el
// segundo) y no tarda tiempo cuadratico con una direccion larguisima.
const DIRECCION = new RegExp(`^https?://[^${BLANCO}/\\x00-\\x1f\\x7f-\\x9f][^\\x00-\\x1f\\x7f-\\x9f\\u2028\\u2029]*$`);
const SITIO = /^https?:\/\/[^/?#\\]*/;
const CONTROL = /[\x00-\x1f\x7f-\x9f\u2028\u2029]/;
const EMPIEZA_BIEN = /^[0-9A-Za-z]/;
const ANCLAJE = /^boveda\/anclajes\/\d{4}\/\d{2}\/anclaje_\d{8}T\d{6}Z_[0-9A-Za-z]+\.json$/;
const MAX_PASOS_CADENA = 8000;
const MAX_REGISTRO = 8 * 1024 * 1024;
const MAX_DATASET = 64 * 1024 * 1024;
const MAX_SELLOS = 8000;
// Como en motor/paquete.py: un registro o un anclaje con un dato interno del almacen no viaja en un
// paquete. (El motor busca ademas el sitio y la cuenta del almacen, que aca no se conocen.)
const INTERNO = /cloudflarestorage|x-amz-|awsaccesskeyid/iu;
// Un sustituto suelto: Python no lo puede escribir en UTF-8, y entonces no arma la hoja. Se busca
// en la hoja ya leida: en su texto viaja como escape (seis letras) y ahi no se ve.
const SUELTO = /[\ud800-\udfff]/u;
const traeSuelto = (o) => (typeof o === "string" ? SUELTO.test(o)
  : o !== null && typeof o === "object" && Object.entries(o).some(([k, v]) => SUELTO.test(k) || traeSuelto(v)));

const esTexto = (v) => typeof v === "string";
const esObjeto = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
const esEntero = (v) => typeof v === "number" && Number.isSafeInteger(v);
const tiene = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
// "if x:" de Python, para los valores que trae un JSON.
const verdadero = (v) => !(v === null || v === undefined || v === false || v === 0 || v === ""
  || (Array.isArray(v) && !v.length) || (esObjeto(v) && !Object.keys(v).length));

// Una falla con su renglon: que control la dice y con que detalle.
class Falla extends Error {
  constructor(control, detalle) { super(detalle); this.control = control; }
}
const falla = (control, detalle) => { throw new Falla(control, detalle); };

// El orden de Python para dos textos (por punto de codigo, no por unidad UTF-16).
function comparar(a, b) {
  if (a === b) return 0;
  const x = Array.from(a), y = Array.from(b);
  for (let i = 0; i < Math.min(x.length, y.length); i++) {
    const d = x[i].codePointAt(0) - y[i].codePointAt(0);
    if (d) return d;
  }
  return x.length - y.length;
}

// ---------------------------------------------------------------------------
// Fechas y horas
// ---------------------------------------------------------------------------

// "AAAA-MM-DD" que existe en el calendario -> ms de su medianoche UTC. NaN si no.
function msDeDia(iso) {
  if (!esTexto(iso) || !FECHA.test(iso)) return NaN;
  const [a, m, d] = iso.split("-").map(Number);
  const t = new Date(Date.UTC(a, m - 1, d));
  return a >= 1 && t.getUTCFullYear() === a && t.getUTCMonth() === m - 1 && t.getUTCDate() === d ? t.getTime() : NaN;
}

function msDeCampos(a, m, d, h, mi, s) {
  const t = new Date(Date.UTC(a, m - 1, d, h, mi, s));
  t.setUTCFullYear(a);
  const bien = a >= 1 && a <= 9999 && t.getUTCFullYear() === a && t.getUTCMonth() === m - 1 && t.getUTCDate() === d
    && t.getUTCHours() === h && t.getUTCMinutes() === mi && t.getUTCSeconds() === s;
  return bien ? t.getTime() : NaN;
}

// La fecha del nombre de una copia o de un registro: "AAAAMMDDTHHMMSSZ".
function msDeNombre(sello) {
  const m = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z$/.exec(sello);
  return m ? msDeCampos(...m.slice(1).map(Number)) : NaN;
}

// La hora de la captura, como la escriben los modulos de captura.
function msDeCaptura(t) {
  const m = HORA_CAPTURA.exec(esTexto(t) ? t : "");
  return m ? msDeCampos(...m.slice(1).map(Number)) : NaN;
}

const isoUtc = (ms) => new Date(ms).toISOString().slice(0, 19) + "Z";
const ARG_MS = 3 * 3600 * 1000;
const diaArg = (ms) => new Date(ms - ARG_MS).toISOString().slice(0, 10);
const horaArg = (ms) => new Date(ms - ARG_MS).toISOString().slice(11, 16);

// ---------------------------------------------------------------------------
// "La descarga termino en" (N11, 23.146-B): la misma comparacion de motor/novedades.py
// ---------------------------------------------------------------------------

const NO_RESERVADOS = new Set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~");
const ADMITIDOS = new Set([...NO_RESERVADOS, ...":/?#[]@!$&'()*+,;="]);
const HEXA = new Set("0123456789ABCDEFabcdef");

// UTF-8 de un punto de codigo, como str.encode("utf-8", "surrogatepass") de Python.
function utf8(cp) {
  if (cp < 0x80) return [cp];
  if (cp < 0x800) return [0xc0 | (cp >> 6), 0x80 | (cp & 63)];
  if (cp < 0x10000) return [0xe0 | (cp >> 12), 0x80 | ((cp >> 6) & 63), 0x80 | (cp & 63)];
  return [0xf0 | (cp >> 18), 0x80 | ((cp >> 12) & 63), 0x80 | ((cp >> 6) & 63), 0x80 | (cp & 63)];
}

export function direccionCanonica(d) {
  const c = Array.from(d), n = c.length, sale = [];
  let i = 0;
  while (i < n) {
    if (c[i] === "%") {
      if (i + 2 < n && HEXA.has(c[i + 1]) && HEXA.has(c[i + 2])) {
        const letra = String.fromCharCode(parseInt(c[i + 1] + c[i + 2], 16));
        sale.push(NO_RESERVADOS.has(letra) ? letra : "%" + (c[i + 1] + c[i + 2]).toUpperCase());
        i += 3;
        continue;
      }
      sale.push("%25");
    } else if (ADMITIDOS.has(c[i])) {
      sale.push(c[i]);
    } else {
      sale.push(utf8(c[i].codePointAt(0)).map((b) => "%" + b.toString(16).toUpperCase().padStart(2, "0")).join(""));
    }
    i += 1;
  }
  return sale.join("");
}

export function mismaDireccion(pedida, final) {
  if (pedida === final) return true;
  if (pedida.includes("\\") || final.includes("\\")) return false;
  const a = SITIO.exec(pedida), b = SITIO.exec(final);
  if (!a || !b || a[0] !== b[0]) return false;
  return direccionCanonica(pedida.slice(a[0].length)) === direccionCanonica(final.slice(b[0].length));
}

// ---------------------------------------------------------------------------
// El paquete: su forma
// ---------------------------------------------------------------------------

function mismas(o, claves, que) {
  if (!esObjeto(o)) falla("paquete", `el paquete no trae ${que}`);
  const hay = Object.keys(o), van = new Set(claves);
  if (hay.length !== van.size || hay.some((k) => !van.has(k))) falla("paquete", `el paquete no trae exactamente ${que}`);
}

function controlarForma(paquete, forma) {
  mismas(paquete, ["esquema", "hoja", "hoja_sha256", "archivos", "sellos"].concat(forma === "archivo" ? ["dataset"] : []), "los campos de una hoja de novedades");
  if (paquete.esquema !== "guarismo.paquete/2") falla("paquete", "el paquete no es del tipo que corresponde a esta hoja");
  if (!esObjeto(paquete.archivos) || !esObjeto(paquete.sellos)) falla("paquete", "el paquete no trae archivos o sellos");
  const dias = Object.keys(paquete.sellos);
  if (!dias.length || dias.length > MAX_SELLOS || dias.some((d) => !Number.isFinite(msDeDia(d)))) falla("paquete", "el paquete no trae sellos, trae demasiados, o uno no es de un dia");
  for (const d of dias) {
    const s = paquete.sellos[d];
    mismas(s, ["dia", "archivo", "json", "ots_base64", "cadena"], `los campos del sello del ${d}`);
    mismas(s.cadena, ["previo", "pasos"], `la cadena del sello del ${d}`);
    const pasos = s.cadena.pasos;
    if (!Array.isArray(pasos) || !pasos.length || pasos.length > MAX_PASOS_CADENA) falla("paquete", `la cadena del sello del ${d} no tiene la forma conocida`);
    if (![s.json, s.ots_base64].every(esTexto) || s.dia !== d || s.archivo !== `sellos/${d}.json`
      || !(s.cadena.previo === null || (esTexto(s.cadena.previo) && SHA.test(s.cadena.previo)))) falla("paquete", `el sello del ${d} no tiene la forma conocida`);
    for (const p of pasos) {
      mismas(p, ["clave", "texto"], `los campos de cada anclaje del sello del ${d}`);
      if (!esTexto(p.clave) || !esTexto(p.texto)) falla("paquete", `un anclaje del sello del ${d} no es texto`);
    }
  }
  for (const [k, v] of Object.entries(paquete.archivos)) {
    if (!RE_REGISTRO.test(k) || !esTexto(v)) falla("paquete", "el paquete trae un archivo que no es un registro de descarga");
  }
  if (forma === "archivo") {
    mismas(paquete.dataset, ["nombre", "sha256", "base64"], "los campos del archivo de renglones");
    if (![paquete.dataset.nombre, paquete.dataset.sha256, paquete.dataset.base64].every(esTexto)) falla("paquete", "el archivo de renglones no tiene la forma conocida");
  }
}

// ---------------------------------------------------------------------------
// La cadena
// ---------------------------------------------------------------------------

// Un anclaje con la forma que escribe anclar_boveda.py (leer_anclaje en motor/novedades.py).
function leerAnclaje(texto, P) {
  let j;
  try { j = JSON.parse(texto); } catch { return null; }
  if (!esObjeto(j) || !Array.isArray(j.objetos) || !esEntero(j.n_objetos) || j.objetos.length !== j.n_objetos) return null;
  const hasta = P.msDeAnclaje(j.hasta), gen = P.msDeAnclaje(j.generado_utc);
  const desde = j.desde === null ? null : P.msDeAnclaje(j.desde);
  if (!tiene(j, "desde") || !Number.isFinite(hasta) || !Number.isFinite(gen) || (desde !== null && !Number.isFinite(desde))) return null;
  const objetos = [];
  for (const o of j.objetos) {
    if (!esObjeto(o) || !esTexto(o.clave) || !esTexto(o.sha256) || !SHA.test(o.sha256) || !esEntero(o.bytes) || o.bytes < 0
      || !Number.isFinite(P.msDeAnclaje(o.last_modified))) return null;
    objetos.push([o.clave, o.sha256, o.bytes]);
  }
  return { desde, hasta, generado: gen, objetos };
}

// Los anclajes del paquete, en orden, con el dia del sello que cubre a cada uno.
async function leerCadena(paquete, P) {
  const cadena = [], claves = new Set();
  let fin = null;
  for (const d of Object.keys(paquete.sellos).sort()) {
    const s = paquete.sellos[d];
    let js = null;
    try { js = JSON.parse(s.json); } catch { js = null; }
    const cab = js && js.cabezas && js.cabezas.boveda;
    if (!esObjeto(cab) || !esTexto(cab.hash_cadena) || js.fecha !== d) falla("cadena", `el sello del ${d} no trae la cabeza de la cadena de ese dia`);
    if (s.cadena.previo !== fin) falla("cadena", `la cadena del sello del ${d} no arranca donde cerro la del sello anterior del paquete`);
    try { fin = await P.encadenar(s.cadena.previo, s.cadena.pasos); } catch { falla("cadena", "un anclaje de la cadena no se puede leer"); }
    if (fin !== cab.hash_cadena) falla("cadena", `la cadena recalculada no llega a la cabeza del sello del ${d}`);
    for (const p of s.cadena.pasos) {
      if (INTERNO.test(p.texto)) falla("cadena", "un anclaje trae un dato interno del almacen");
      const a = leerAnclaje(p.texto, P);
      if (!a) falla("cadena", "un anclaje de la cadena no tiene la forma conocida");
      if (claves.has(p.clave)) falla("cadena", "un anclaje figura dos veces en el paquete");
      claves.add(p.clave);
      cadena.push({ ...a, clave: p.clave, sello: d });
    }
  }
  if (cadena[0].desde !== null) falla("cadena", "la cadena del paquete no arranca desde el primer anclaje de Guarismo");
  return cadena;
}

// _clasificar de motor/novedades.py.
function clasificar(cadena) {
  const copias = new Map(), registros = new Map(), vistas = new Set(), nombres = new Map();
  // Primero la cadena entera (caso 8): asi "van seguidas" no se dice sin haberla recorrido toda.
  for (let i = 0; i < cadena.length; i++) {
    if (i > 0 && cadena[i].desde !== cadena[i - 1].hasta) falla("cadena", "caso 8: un anclaje no arranca donde termino el anterior");
    for (const [clave] of cadena[i].objetos) {
      if (vistas.has(clave)) falla("cadena", "caso 8: una clave figura mas de una vez en la cadena");
      vistas.add(clave);
    }
  }
  for (let i = 0; i < cadena.length; i++) {
    const a = cadena[i];
    for (const [clave, sha, peso] of a.objetos) {
      const partes = clave.split("/");
      const carpeta = partes.length > 2 && partes[0] === "boveda" ? partes[1] : "";
      if (AFUERA.has(carpeta)) continue;
      if (carpeta === "semilla") {
        if (i > 0) falla("todas", "un anclaje diario lista boveda/semilla/, que la hoja no tiene clasificada");
        continue;
      }
      if (!MODULOS.includes(carpeta)) falla("todas", "la cadena lista una carpeta que la hoja no tiene clasificada");
      if (clave.endsWith(".sha256")) continue;
      const mr = RE_REGISTRO.exec(clave), mc = RE_COPIA.exec(clave);
      const nombre = partes[1] + "/" + partes[partes.length - 1];
      if (nombres.has(nombre)) falla("todas", "caso 4: el mismo nombre en dos carpetas de un modulo");
      nombres.set(nombre, clave);
      if (mr && NUM.test(mr[3]) && Number.isFinite(msDeNombre(mr[2]))) {
        registros.set(`${mr[1]}/${mr[2]}/${mr[3]}`, { modulo: mr[1], clave, sha256: sha, bytes: peso, anclaje: i, t: msDeNombre(mr[2]) });
      } else if (mc && NUM.test(mc[4]) && Number.isFinite(msDeNombre(mc[3]))) {
        copias.set(clave, { modulo: mc[1], nombre: mc[2], sello: mc[3], corrida: mc[4], ext: mc[5], sha256: sha, bytes: peso, anclaje: i, t: msDeNombre(mc[3]) });
      } else {
        falla("todas", "caso 4: un objeto de las dos carpetas no tiene el nombre esperado");
      }
    }
  }
  return { copias, registros };
}

// ---------------------------------------------------------------------------
// Los renglones, desde la cadena y los registros que viajan
// ---------------------------------------------------------------------------

function ultimaModificacion(e) {
  const lm = e.last_modified;
  if (lm === null || lm === undefined || lm === "") return null;
  const m = GMT.exec(esTexto(lm) ? lm : "");
  const ms = m ? msDeCampos(Number(lm.slice(12, 16)), MESES_GMT.indexOf(m[2]) + 1, Number(lm.slice(5, 7)),
    Number(lm.slice(17, 19)), Number(lm.slice(20, 22)), Number(lm.slice(23, 25))) : NaN;
  if (!Number.isFinite(ms)) falla("registros", "caso 9: una ultima modificacion no se lee como fecha GMT");
  return isoUtc(ms);
}

async function derivar(paquete, hoja, P) {
  const desde = hoja.pedido && hoja.pedido.desde, hasta = hoja.pedido && hoja.pedido.hasta;
  const msDesde = msDeDia(desde), msHasta = msDeDia(hasta);
  if (!Number.isFinite(msDesde) || !Number.isFinite(msHasta) || msHasta < msDesde || desde < CORTE) falla("forma", "los dos dias del pedido no cierran");
  const enTramo = (t) => { const d = diaArg(t); return desde <= d && d <= hasta; };

  const toda = await leerCadena(paquete, P);
  // El cierre: fin del ultimo dia en Argentina (las 03:00 UTC del dia siguiente) mas 6 h 15 min.
  const limite = msHasta + 24 * 3600 * 1000 + ARG_MS + CIERRE_MS;
  const nCierre = toda.findIndex((a) => a.hasta >= limite);
  if (nCierre < 0) falla("cadena", "el paquete no trae el anclaje que cierra el ultimo dia del pedido");
  const cierre = toda[nCierre], cadena = toda.slice(0, nCierre + 1);
  if (cierre.sello !== Object.keys(paquete.sellos).sort().pop()) falla("cadena", "el paquete trae sellos posteriores al del cierre");
  const { copias, registros } = clasificar(cadena);
  for (const a of toda.slice(nCierre + 1)) {
    for (const [clave] of a.objetos) {
      const mr = RE_REGISTRO.exec(clave), mc = RE_COPIA.exec(clave);
      if ((!mr && !mc) || clave.endsWith(".sha256")) continue;
      const t = msDeNombre(mr ? mr[2] : mc[3]);
      if (!Number.isFinite(t) || enTramo(t)) falla("todas", "un anclaje posterior al cierre lista algo con nombre del tramo");
    }
  }
  const delTramo = new Map([...copias].filter(([, v]) => enTramo(v.t)));
  const regTramo = new Map([...registros].filter(([, v]) => enTramo(v.t)));

  // Los registros que viajan: los de las tandas que guardaron alguna copia del tramo, y ninguno mas.
  const tandaDe = (v) => `${v.modulo}/${v.sello}/${v.corrida}`;
  const hacenFalta = new Set();
  for (const v of delTramo.values()) {
    const r = regTramo.get(tandaDe(v));
    if (!r) falla("registros", "caso 1: la cadena no lista el registro de descarga de la tanda de una copia");
    hacenFalta.add(r.clave);
  }
  const viajan = Object.keys(paquete.archivos);
  if (viajan.length !== hacenFalta.size || viajan.some((k) => !hacenFalta.has(k))) falla("registros", "el paquete no trae exactamente los registros de descarga de las copias de la hoja");

  const porObjeto = new Map();
  for (const [tanda, r] of [...regTramo].sort((a, b) => comparar(a[0], b[0]))) {
    if (!hacenFalta.has(r.clave)) continue;
    const crudo = P.base64ABytes(paquete.archivos[r.clave], MAX_REGISTRO);
    if (crudo.length !== r.bytes || await P.sha256Hex(crudo) !== r.sha256) falla("registros", "un registro de descarga no tiene la huella o el tamano que lista su anclaje");
    let entradas, texto;
    try {
      // ignoreBOM: la marca queda en el texto y entonces no se lee, como en Python.
      texto = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(crudo);
      entradas = JSON.parse(texto).entradas;
      if (!Array.isArray(entradas)) throw new Error("sin entradas");
    } catch { falla("registros", "caso 2: un registro de descarga no se puede leer"); }
    if (INTERNO.test(texto)) falla("registros", "caso 2: un registro de descarga trae un dato interno del almacen");
    for (const e of entradas) {
      if (!esObjeto(e)) falla("registros", "caso 3: un renglon de un registro no es un objeto");
      if (r.modulo === "indec" && tiene(e, "tipo")) falla("registros", "caso 3: un renglon del modulo INDEC con tipo");
      if (verdadero(e.retroceso_por_error)) falla("registros", "caso 9: un renglon con retroceso_por_error");
      const tipo = r.modulo === "mecanicad" ? (tiene(e, "tipo") ? e.tipo : null) : null;
      if (tipo === "pagina_sin_listado") falla("registros", "caso 3: una pagina guardada sin su listado");
      if (tiene(e, "cambio") && typeof e.cambio !== "boolean") falla("registros", "caso 3: un renglon con un cambio que no es si o no");
      if (tiene(e, "error") || (r.modulo === "mecanicad" && tipo === "etiqueta_no_resuelta")) {
        if (e.cambio === true) falla("registros", "caso 3: un renglon que no bajo nada y dice que cambio");
        continue;
      }
      if (r.modulo === "mecanicad") {
        if (tipo === null) falla("registros", "caso 9: un renglon de la mecanica D sin tipo");
        if (!esTexto(tipo) || !TIPOS.has(tipo)) falla("registros", "caso 3: un renglon de un tipo que la hoja no conoce");
      }
      if (e.cambio === true) {
        if (!esTexto(e.objeto) || !copias.has(e.objeto)) falla("registros", "caso 5: un renglon con cambio nombra un objeto que la cadena no lista como copia");
        if (!delTramo.has(e.objeto)) falla("registros", "un registro del tramo dice que guardo una copia que no es del tramo");
        if (!porObjeto.has(e.objeto)) porObjeto.set(e.objeto, []);
        porObjeto.get(e.objeto).push({ tanda, e });
      }
    }
  }

  // La copia anterior con ese nombre: por el orden de la cadena, y tiene que dar lo mismo por el de los nombres.
  const ident = (v) => `${v.modulo}\u0000${v.nombre}\u0000${v.ext}`;
  const anterior = new Map(), ultima = new Map(), ultimaPorNombre = new Map();
  for (const [clave, v] of [...copias].sort((a, b) => a[1].anclaje - b[1].anclaje || a[1].t - b[1].t || comparar(a[0], b[0]))) {
    anterior.set(clave, ultima.has(ident(v)) ? ultima.get(ident(v)) : null);
    ultima.set(ident(v), clave);
  }
  for (const [clave, v] of [...copias].sort((a, b) => a[1].t - b[1].t || comparar(a[0], b[0]))) {
    const previa = ultimaPorNombre.has(ident(v)) ? ultimaPorNombre.get(ident(v)) : null;
    if (delTramo.has(clave) && previa !== anterior.get(clave)) falla("todas", "el orden de la cadena y el de los nombres no dan la misma copia anterior");
    ultimaPorNombre.set(ident(v), clave);
  }

  const nombreDe = (clave) => clave.slice(clave.lastIndexOf("/") + 1);
  const renglones = [];
  for (const [clave, v] of delTramo) {
    const suyos = porObjeto.get(clave) || [];
    if (suyos.length !== 1 || suyos[0].tanda !== tandaDe(v)) falla("registros", "caso 1: una copia del tramo no casa con un renglon del registro de su tanda");
    const e = suyos[0].e;
    if (e.sha256 !== v.sha256 || !esEntero(e.bytes) || e.bytes !== v.bytes) falla("registros", "caso 1: el renglon de una copia no trae su huella y su tamano");
    const ant = anterior.get(clave);
    if (ant !== null && copias.get(ant).sha256 === v.sha256) falla("todas", "caso 6: una copia con la misma huella que su copia anterior con ese nombre");
    const cap = msDeCaptura(e.capturado_utc);
    if (!Number.isFinite(cap) || diaArg(cap) !== diaArg(v.t)) falla("registros", "caso 7: el dia del nombre de una copia no es el de su captura");
    const url = e.url;
    if (!esTexto(url) || !EMPIEZA_DIRECCION.test(url)) falla("registros", "un renglon del tramo no tiene una direccion pedida");
    if (!DIRECCION.test(url)) falla("registros", "un renglon del tramo tiene una direccion pedida con un caracter de control");
    const final = tiene(e, "url_final") ? e.url_final : null;
    if (final !== null && !(esTexto(final) && DIRECCION.test(final))) falla("registros", "un renglon del tramo tiene una direccion final que no se lee");
    const reg = regTramo.get(tandaDe(v));
    renglones.push({
      capturado_utc: isoUtc(cap),
      tipo: v.modulo === "mecanicad" ? e.tipo : "archivo",
      direccion: url,
      direccion_final: final && !mismaDireccion(url, final) ? final : null,
      copia: nombreDe(clave),
      objeto: clave,
      bytes: v.bytes,
      sha256: v.sha256,
      ultima_modificacion_utc: ultimaModificacion(e),
      copia_anterior: ant === null ? null : nombreDe(ant),
      sello_copia: cadena[v.anclaje].sello,
      anclaje_copia: cadena[v.anclaje].clave,
      registro: reg.clave,
      sello_registro: cadena[reg.anclaje].sello,
      anclaje_registro: cadena[reg.anclaje].clave,
    });
  }
  renglones.sort((a, b) => comparar(a.capturado_utc, b.capturado_utc) || comparar(a.copia, b.copia));

  // Lo que motor/hoja_novedades.py exige de su entrada y no sale solo de lo anterior:
  // con algo de esto Guarismo no arma la hoja.
  const diaUtc = (ms) => new Date(ms).toISOString().slice(0, 10);
  if (!ANCLAJE.test(cierre.clave) || !ANCLAJE.test(cadena[0].clave) || cierre.sello < diaUtc(cierre.hasta)) falla("forma", "el cierre o el primer anclaje no tienen la forma que la hoja admite");
  for (const x of renglones) {
    if (CONTROL.test(x.objeto) || (x.copia_anterior !== null && CONTROL.test(x.copia_anterior))) falla("forma", "el nombre de una copia trae un caracter de control");
    if (!ANCLAJE.test(x.anclaje_copia) || !ANCLAJE.test(x.anclaje_registro)) falla("forma", "un anclaje de un renglon no tiene el nombre esperado");
    for (const d of [x.sello_copia, x.sello_registro]) {
      if (d < x.capturado_utc.slice(0, 10) || d > cierre.sello) falla("forma", "un sello anterior a la captura o posterior al cierre");
    }
  }

  // Los sellos del paquete: los de los renglones y el del cierre, ni uno mas.
  const nombrados = new Set([cierre.sello]);
  for (const x of renglones) { nombrados.add(x.sello_copia); nombrados.add(x.sello_registro); }
  const sellos = Object.keys(paquete.sellos);
  if (sellos.length !== nombrados.size || sellos.some((d) => !nombrados.has(d))) falla("cadena", "el paquete no trae exactamente los sellos que la hoja nombra y el del cierre");

  // Los dias sin el registro de alguna de las dos tandas (N9).
  const conRegistro = new Map();
  for (const r of regTramo.values()) {
    const d = diaArg(r.t);
    if (!conRegistro.has(d)) conRegistro.set(d, new Set());
    conRegistro.get(d).add(r.modulo);
  }
  const diasSin = [];
  for (let t = msDesde; t <= msHasta; t += 24 * 3600 * 1000) {
    const d = new Date(t).toISOString().slice(0, 10);
    if ((conRegistro.get(d) || new Set()).size < MODULOS.length) diasSin.push(d);
  }
  // De cada sello, el anclaje mas nuevo que INCLUYE (todos los de su tramo, nombrados o no):
  // un bloque de Bitcoin anterior a ese anclaje no puede contener el sello.
  const ultimoDe = new Map();
  for (const a of toda) ultimoDe.set(a.sello, Math.max(ultimoDe.has(a.sello) ? ultimoDe.get(a.sello) : a.generado, a.generado));
  return {
    desde, hasta, renglones, diasSin,
    cierre: { anclaje: cierre.clave, hasta: isoUtc(cierre.hasta), sello: cierre.sello },
    anclajes: cadena.length, primero: cadena[0].clave, total: toda.length, ultimoDe,
  };
}

// ---------------------------------------------------------------------------
// La hoja (motor/hoja_novedades.py) y el archivo de los renglones
// ---------------------------------------------------------------------------

const poner = (texto, valores) => texto.replace(/\{(\w+)\}/g, (_, k) => valores[k]);

function diasTexto(dias, P) {
  const tramos = [];
  for (const d of dias) {
    const t = msDeDia(d);
    if (tramos.length && t - tramos[tramos.length - 1][1] === 24 * 3600 * 1000) tramos[tramos.length - 1][1] = t;
    else tramos.push([t, t]);
  }
  const larga = (t) => P.fechaLarga(new Date(t).toISOString().slice(0, 10));
  return tramos.map(([a, b]) => (a === b ? larga(a) : `del ${larga(a)} al ${larga(b)}`)).join("; ");
}

export function celdas(fila) {
  const direccion = fila.termino_en === null ? fila.direccion : `${fila.direccion}\n${fila.termino_en}`;
  return [fila.captura, fila.tipo, direccion, fila.copia, fila.tamano, fila.huella, fila.ultima_modificacion,
    fila.copias_anteriores, fila.sello_copia, fila.sello_registro];
}

// Los bytes exactos de novedades.csv (23.148-A).
export function archivoCsv(filas) {
  const lineas = [T.N10, ...filas.map(celdas)];
  for (const linea of lineas.slice(1)) {
    for (const c of linea) {
      if (!EMPIEZA_BIEN.test(c) || CONTROL.test(c.split("\n").join(""))) falla("forma", "una celda del archivo no empieza con una letra o un numero, o trae un caracter de control");
    }
  }
  const texto = lineas.map((l) => l.map((c) => '"' + c.split('"').join('""') + '"').join(";") + "\r\n").join("");
  const cuerpo = new TextEncoder().encode(texto), crudo = new Uint8Array(cuerpo.length + 3);
  crudo.set([0xef, 0xbb, 0xbf], 0);
  crudo.set(cuerpo, 3);
  return crudo;
}

async function armarHoja(r, P) {
  const cuando = (iso) => { const ms = msDeCaptura(iso); return poner(T.N11_CUANDO, { dia: P.fechaLarga(diaArg(ms)), hora: horaArg(ms) }); };
  const filas = r.renglones.map((x) => ({
    captura: cuando(x.capturado_utc),
    tipo: T.N11_TIPO[x.tipo],
    direccion: x.direccion,
    termino_en: x.direccion_final === null ? null : poner(T.N11_TERMINO, { direccion: x.direccion_final }),
    copia: x.copia,
    tamano: poner(T.N11_BYTES, { n: P.conComa(String(x.bytes)) }),
    huella: x.sha256,
    ultima_modificacion: x.ultima_modificacion_utc === null ? T.N11_SIN_DATO : cuando(x.ultima_modificacion_utc),
    copias_anteriores: x.copia_anterior === null ? T.N11_PRIMERA : poner(T.N11_ANTERIOR, { nombre: x.copia_anterior }),
    sello_copia: P.fechaLarga(x.sello_copia),
    sello_registro: P.fechaLarga(x.sello_registro),
  }));
  const n = r.renglones.length, unDia = r.desde === r.hasta;
  if (r.diasSin.length && unDia) falla("forma", "un pedido de un solo dia al que le falta el registro de una tanda: no hay texto para ese caso");
  const a = P.fechaLarga(r.desde), b = P.fechaLarga(r.hasta);
  const forma = n === 0 ? "ninguna" : n > TOPE ? "archivo" : "lista";
  let sostiene;
  if (forma === "ninguna") {
    sostiene = [poner(unDia ? T.N6_UN_DIA : T.N6, { a, b })];
  } else {
    sostiene = [poner(unDia ? T.N5_UN_DIA : T.N5_TRAMO, { a, b })];
    if (n === 1) sostiene.push(T.N5_UNA);
    else sostiene.push(poner(T.N5_VARIAS, { n: P.conComa(String(n)) }), forma === "archivo" ? T.N7 : poner(T.N5_SON, { n: P.conComa(String(n)) }));
  }
  sostiene.push(T.N5_DIA);
  let alcance = unDia ? T.N15_UN_DIA : T.N15;
  if (forma === "archivo") {
    if (!alcance.startsWith(T.N15_EMPIEZA)) falla("forma", "el alcance no empieza como se espera");
    alcance = T.N15_EMPIEZA_CON_ARCHIVO + alcance.slice(T.N15_EMPIEZA.length);
  }
  const crudo = forma === "archivo" ? archivoCsv(filas) : null;
  const conCopias = forma !== "ninguna";
  const datos = r.renglones.map((x) => { const d = { ...x }; delete d.copia; return d; });
  const hoja = {
    esquema: ESQUEMA_NOVEDADES, plantilla: PLANTILLA_NOVEDADES, tipo: "novedades", registro: null,
    forma,
    pedido: { desde: r.desde, hasta: r.hasta },
    cierre: r.cierre, primer_anclaje: r.primero, anclajes_hasta_el_cierre: r.anclajes,
    copias: n, tope: TOPE,
    renglones: forma === "lista" ? datos : [],
    archivo: crudo === null ? null : { nombre: T.ARCHIVO, sha256: await P.sha256Hex(crudo), bytes: crudo.length, renglones: n },
    dias_sin_registro: r.diasSin,
    texto: {
      titulo: T.N1,
      presentacion: T.TXT_PRESENTA,
      pregunta: poner(unDia ? T.N2_UN_DIA : T.N2, { a, b }),
      definicion: [T.N3A, T.N3B, T.N3C],
      no_incluye: T.N4,
      sostiene: sostiene.join(" "),
      dias_sin_registro: r.diasSin.length ? poner(T.N9, { a, b, dias: diasTexto(r.diasSin, P) }) : null,
      columnas: conCopias ? T.N10 : [],
      filas: forma === "lista" ? filas : [],
      no_dice: T.N8,
      notas_columnas: conCopias ? [T.N12A, T.N12B, T.N12C, T.N12D] : [],
      horas: conCopias ? T.TXT_HORAS : null,
      origen: conCopias ? T.N13 : null,
      sellos: conCopias ? [T.N14, T.TXT_SELLO] : [],
      comprobar: T.TXT_COMPROBAR,
      alcance: conCopias ? alcance : null,
    },
  };
  return { hoja, crudo, forma, n };
}

// ---------------------------------------------------------------------------
// La verificacion
// ---------------------------------------------------------------------------

// Donde difiere la hoja del paquete de la rehecha, limpio y recortado para mostrar.
function dondeDifiere(ruta) {
  if (ruta === null) return "trae los mismos datos, pero no esta escrita en la forma canonica";
  return "difiere en: " + String(ruta).replace(/[^0-9A-Za-z_.]/g, "?").slice(0, 80);
}

// paquete: el de motor/paquete_novedades.py. leida: su hoja ya leida. okHoja: la
// huella de la hoja ya se controlo. conQR: vino el sha256 del QR. P: las piezas
// que presta verificar.mjs. Devuelve la hoja si tiene la forma conocida, o null.
export async function verificarNovedades(paquete, leida, okHoja, conQR, opciones, controles, P) {
  let r = null, armada = null;
  try {
    if (!esObjeto(leida) || leida.esquema !== ESQUEMA_NOVEDADES || leida.plantilla !== PLANTILLA_NOVEDADES) falla("forma", "no es una hoja de novedades de la plantilla que esta ventanilla conoce");
    if (SUELTO.test(paquete.hoja) || traeSuelto(leida)) falla("forma", "la hoja trae un caracter que no se puede escribir en UTF-8");
    if (!["lista", "archivo", "ninguna"].includes(leida.forma)) falla("forma", "la hoja no dice si lista las copias o van en archivo");
    controlarForma(paquete, leida.forma);
    r = await derivar(paquete, leida, P);
    armada = await armarHoja(r, P);
  } catch (e) {
    // El detalle es siempre una frase fija de este archivo: nunca el mensaje de un error ajeno,
    // que puede arrastrar un pedazo de lo que se estaba leyendo (el log del ensayo es publico).
    const cual = e instanceof Falla ? e.control : "paquete";
    const detalle = e instanceof Falla ? String(e.message) : "algo del paquete no tiene la forma conocida";
    if (cual === "cadena") P.control(controles, "cadena", "listas", "falla", CONTROLES.cadenaMal, detalle);
    else if (cual === "todas") { P.control(controles, "cadena", "listas", "ok", CONTROLES.cadenaOk); P.control(controles, "copias", "todas", "falla", CONTROLES.todasMal, detalle); }
    else if (cual === "registros") { P.control(controles, "cadena", "listas", "ok", CONTROLES.cadenaOk); P.control(controles, "copias", "registros", "falla", CONTROLES.registrosMal, detalle); }
    else if (cual === "forma") P.control(controles, "hoja", "texto", "falla", CONTROLES.formaMal, detalle);
    else P.control(controles, "paquete", "paquete", "falla", CONTROLES.paqueteMal, detalle);
    return null;
  }
  const dias = Object.keys(paquete.sellos).sort();
  P.control(controles, "cadena", "listas", "ok", CONTROLES.cadenaOk,
    `${r.total} anclajes · ${dias.length} sello(s) · hasta el cierre, ${r.anclajes} · cierre ${r.cierre.anclaje}`);
  const textoOk = P.canonPython(armada.hoja) === paquete.hoja;
  P.control(controles, "hoja", "texto", textoOk ? "ok" : "falla", textoOk ? CONTROLES.textoOk : CONTROLES.textoMal,
    textoOk ? `${leida.plantilla}` : dondeDifiere(P.dondeDifieren(leida, armada.hoja)));
  if (!textoOk || !okHoja) return leida;
  const n = armada.n;
  P.control(controles, "copias", "todas", "ok",
    n === 0 ? CONTROLES.todasNinguna : n === 1 ? CONTROLES.todasUna : poner(CONTROLES.todasVarias, { n: P.conComa(String(n)) }),
    `del ${r.desde} al ${r.hasta} · las copias cuentan en el dia de su nombre, en hora de Argentina`);
  if (n) P.control(controles, "copias", "registros", "ok", CONTROLES.registrosOk, `${Object.keys(paquete.archivos).length} registro(s) de descarga`);
  if (armada.forma === "archivo") {
    let bien = false, detalle = "";
    try {
      const viaja = P.base64ABytes(paquete.dataset.base64, MAX_DATASET);
      const sha = await P.sha256Hex(viaja);
      bien = paquete.dataset.nombre === T.ARCHIVO && sha === armada.hoja.archivo.sha256 && paquete.dataset.sha256 === sha
        && viaja.length === armada.crudo.length && viaja.every((x, i) => x === armada.crudo[i]);
      detalle = `${viaja.length} bytes · sha256 ${sha}`;
    } catch { detalle = "el archivo de los renglones no se puede leer"; }
    if (!P.control(controles, "archivo", "renglones", bien ? "ok" : "falla",
      bien ? poner(CONTROLES.archivoOk, { n: P.conComa(String(n)) }) : CONTROLES.archivoMal, detalle)) return leida;
  }
  if (!conQR) P.control(controles, "hoja", "emision", "info", CONTROLES.emision);
  P.control(controles, "copias", "limites", "info", CONTROLES.limites);

  // Los sellos: el publicado y Bitcoin, con la pieza de siempre. "ultimo" es el anclaje mas nuevo
  // que el sello incluye: un bloque anterior no puede contenerlo. La nota de "genesis" no se pide
  // (genesis: false): su texto habla de fechas anotadas por el servicio de almacenamiento, y en
  // esta hoja las fechas son las que anoto Guarismo en el registro (lo dice la hoja misma: "La
  // fecha y la hora de cada captura son las que anoto Guarismo en el registro"). Un sello que
  // llego tarde a Bitcoin se ve en el renglon del bloque, que dice su fecha.
  for (const d of dias) {
    const s = paquete.sellos[d], ms = r.ultimoDe.get(d);
    const ultimo = { dia: d, ms, utc: isoUtc(ms) };
    await P.verificarSello(`sello ${d}`, { textoSello: s.json, ots: s.ots_base64, archivoSello: `sellos/${d}.json`,
      primero: ultimo, ultimo, indec: true, genesis: false }, opciones, controles);
  }
  return leida;
}
