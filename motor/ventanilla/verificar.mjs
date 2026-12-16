// motor/ventanilla/verificar.mjs — PIEZA 5 DEL MOTOR (2 de 2): la ventanilla.
//
// Comprueba un paquete de prueba (motor/paquete.py) SIN confiar en Guarismo:
// todo se recalcula en la compu de quien mira. El mismo codigo corre en el
// navegador (index.html) y en Node 18+ (cli.mjs, en el workflow motor-hoja).
//
// Lo que comprueba:
//   0. la hoja: su sha256 (el del QR, si lo hay) y que la hoja ENTERA es la que
//      arma motor/hoja.py con sus datos: mismos campos, la hora sacada del
//      nombre del objeto (como motor/indice.py), la clase y el origen de la
//      tabla de bovedas, la comparacion recalculada y el TEXTO de plantilla
//      rehecho palabra por palabra (auditoria 3, 13-dic: antes el texto que
//      se mostraba no se comprobaba)
//   y por cada captura de la hoja que trae un valor:
//   1. el archivo es el mismo que se capturo: su sha256 es el de la hoja
//   2. el valor esta adentro, tal cual: la linea de la serie, su huella
//      recalculada, el numero escrito para ese periodo, y los metadatos que
//      la hoja cita
//   3. el archivo esta en el anclaje: el anclaje lo lista con su sha256, y la
//      hora de subida que registro el anclaje cierra con la de la captura
//   4. el anclaje esta en la cadena sellada: la cadena boveda recalculada
//      (la misma formula de anclar_boveda.py) llega a la cabeza del sello
//   5. el sello del paquete es el publicado en sellos/ del repo publico de
//      Guarismo. OBLIGATORIO: es lo unico que dice que el sello es DE
//      GUARISMO (cualquiera puede sellar un archivo propio en Bitcoin)
//   6. el sello esta en Bitcoin: el .ots prueba ESE archivo de sello, y la
//      raiz de Merkle que resulta esta en el bloque, segun DOS de los tres
//      exploradores publicos (23.19-A y 23.31-A), con prueba de trabajo real
// Las series del Excel del INDEC (guarismo.paquete/2, 16-dic-2026) se comprueban
// igual, pero cada captura se apoya en DOS archivos: la planilla guardada y el
// registro de la descarga de ese dia. La ventanilla lee la planilla (.xls) aca
// mismo, controla que el registro diga lo que dice la hoja, y sigue a los dos
// por su anclaje y su cadena; cada sello se consulta afuera una sola vez.
//
// LIMITES de COMPROBADA, en las dos: dice que lo que la hoja muestra de cada
// captura es cierto. No dice que esa sea la unica captura del dia ni la ultima
// (capturas_del_dia no se puede comprobar con el paquete), ni si el motor la
// habia descartado, ni que el sello citado sea el primero que la incluye.
//
// Las capturas sin archivo (HUECO, SIN_CAPTURA) no se pueden comprobar con el
// paquete: se dice ("no_comprobable") y el veredicto no es COMPROBADA.
//
// Nunca convierte un valor a numero: lo lee como texto, igual que la hoja
// (23.9-A, RFC 8259 seccion 6). Nunca adivina: lo que no puede comprobar lo
// dice ("no se pudo consultar", "pendiente"), y no lo da por bueno.

export const VERSION = "ventanilla-2026-12-16a";
// paquete/1: series de datos.gob. paquete/2: series del Excel del INDEC.
const ESQUEMAS = ["guarismo.paquete/1", "guarismo.paquete/2"];
export const REPO_RAW = "https://raw.githubusercontent.com/Guarismoeconomico/guarismo-datos/main/";
// Consulta 23.31-A (13-dic-2026): tres exploradores, confirman dos. Desde la
// compu de Fredjug mempool.space se tranco 20 a 40 s y despues contesto en
// 0,15 s; con dos exploradores eso dejaba la comprobacion incompleta.
// BlockCypher es otro operador y otro programa: no se cae por la misma causa.
// No da la cabecera armada: da sus seis campos (ver, prev_block, mrkl_root,
// time, bits, nonce) y la ventanilla la rearma; tiene que dar el mismo hash
// que BlockCypher declara y tener prueba de trabajo real, como las otras.
// Verificado el 13-dic con el bloque 972410: la cabecera rearmada es igual
// byte por byte a la de Blockstream. Testigo: TERCEREXPLORADOR.
export const EXPLORADORES = [
  { nombre: "Blockstream", base: "https://blockstream.info/api" },
  { nombre: "mempool.space", base: "https://mempool.space/api" },
  { nombre: "BlockCypher", base: "https://api.blockcypher.com/v1/btc/main", tipo: "blockcypher" },
];
// Cuantos exploradores tienen que coincidir para dar el bloque por confirmado
// (23.19-A: dos, con prueba de trabajo real).
export const CONFIRMAN = 2;
// Cuando ya confirmaron dos, cuanto mas se espera al resto antes de decidir.
// Si en ese tiempo alguno dice que el bloque NO tiene el sello, es falla.
const GRACIA_MS = 3000;
// Consulta 23.27-A (13-dic-2026): tiempo maximo de cada consulta afuera (el
// repositorio publico y los exploradores). mempool.space tardo 52 segundos en
// una consulta y la ventanilla quedo en "Comprobando…" sin decir nada. Pasado
// este tiempo la consulta cuenta como "no se pudo consultar" (INCOMPLETA), que
// es lo que es: nunca como una falla de la hoja. Testigo: RELOJEXPLORADOR.
export const TIEMPO_MAXIMO_MS = 20000;
// Prueba de trabajo minima de una cabecera de Bitcoin, en bits en cero. Los
// bloques desde 2021 tienen mas de 76; un explorador (o un intermediario) que
// inventa una cabecera no la puede fabricar.
export const POW_MINIMO_BITS = 72;
// Un bloque puede declarar una hora hasta 2 horas adelantada (regla de Bitcoin).
const TOLERANCIA_BLOQUE_MS = 2 * 3600 * 1000;
// Mas de dos dias entre la captura y su bloque de Bitcoin: captura de la genesis.
const DIAS_GENESIS_MS = 2 * 24 * 3600 * 1000;
// Entre la hora del nombre del objeto (boveda_datosgob.subir_a_r2) y la hora
// de subida que R2 registra y el anclaje copia (last_modified) pasan segundos.
const SUBIDA_ANTES_MS = 15 * 60 * 1000;
const SUBIDA_DESPUES_MS = 2 * 3600 * 1000;
// Topes contra un paquete enorme o una bomba gzip (un paquete real pesa KB).
const MAX_GZ = 32 * 1024 * 1024;
const MAX_DESCOMPRIMIDO = 256 * 1024 * 1024;
const MAX_OTS = 256 * 1024;

const RESULTADOS_CON = new Set(["VALOR", "VACIO", "PERIODO_FUERA"]);
const RESULTADOS_SIN = new Set(["HUECO", "SIN_CAPTURA"]);
const TAG_BITCOIN = "0588960d73d71901";
const TAG_PENDIENTE = "83dfe30d2ef90c8e";
const MAGIA_OTS = hexABytes(
  "004f70656e54696d657374616d7073000050726f6f6600bf89e2e884e89294");

// ---------------------------------------------------------------------------
// Bytes, hashes y texto
// ---------------------------------------------------------------------------

const enc = new TextEncoder();
const dec = new TextDecoder("utf-8", { fatal: true });

export function hexABytes(h) {
  if (typeof h !== "string" || h.length % 2 || /[^0-9a-f]/i.test(h)) throw new Error("hex invalido");
  const b = new Uint8Array(h.length / 2);
  for (let i = 0; i < b.length; i++) b[i] = parseInt(h.substr(i * 2, 2), 16);
  return b;
}

export function bytesAHex(b) {
  return Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
}

function base64ABytes(s, max) {
  if (typeof s !== "string") throw new Error("base64 que no es texto");
  if (s.length > Math.ceil(max / 3) * 4 + 4) throw new Error("archivo demasiado grande para una prueba");
  const bin = atob(s);
  const b = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) b[i] = bin.charCodeAt(i);
  return b;
}

function concatenar(a, b) {
  const c = new Uint8Array(a.length + b.length);
  c.set(a, 0);
  c.set(b, a.length);
  return c;
}

function iguales(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

async function sha256(bytes) {
  return new Uint8Array(await globalThis.crypto.subtle.digest("SHA-256", bytes));
}

async function sha256Hex(bytes) {
  return bytesAHex(await sha256(bytes));
}

async function sha256Texto(s) {
  return sha256Hex(enc.encode(s));
}

async function gunzip(bytes) {
  const lector = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")).getReader();
  const partes = [];
  let total = 0;
  for (;;) {
    const { done, value } = await lector.read();
    if (done) break;
    total += value.length;
    if (total > MAX_DESCOMPRIMIDO) { await lector.cancel(); throw new Error("el archivo descomprimido es demasiado grande"); }
    partes.push(value);
  }
  const out = new Uint8Array(total);
  let i = 0;
  for (const p of partes) { out.set(p, i); i += p.length; }
  return out;
}

// json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
// de Python, para los tipos que usan la fila de la cadena y la hoja (texto,
// enteros, booleanos, null). Un decimal no entra: no hay ninguno.
export function canonPython(o) {
  if (o === null) return "null";
  if (typeof o === "string") return JSON.stringify(o);
  if (typeof o === "boolean") return o ? "true" : "false";
  if (typeof o === "number") {
    if (!Number.isSafeInteger(o)) throw new Error("numero no entero en la forma canonica");
    return String(o);
  }
  if (Array.isArray(o)) return "[" + o.map(canonPython).join(",") + "]";
  if (typeof o !== "object") throw new Error(`tipo ${typeof o} fuera de la forma canonica`);
  const claves = Object.keys(o).sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  return "{" + claves.map((k) => JSON.stringify(k) + ":" + canonPython(o[k])).join(",") + "}";
}

// La fila de guarismo_historico que anclar_boveda.py inserta por un anclaje,
// reconstruida desde el anclaje mismo (ver motor/paquete.py).
export async function contenidoDeFila(clave, textoAnclaje) {
  const a = JSON.parse(textoAnclaje);
  return canonPython({
    guarismo: "anclaje de la bóveda",
    tipo: a.tipo,
    anclaje: clave,
    sha256_anclaje: await sha256Texto(textoAnclaje),
    n_objetos: a.n_objetos,
    bytes_total: a.bytes_total,
    desde: a.desde,
    hasta: a.hasta,
    run_id: a.run_id,
    commit: a.commit,
  });
}

export async function encadenar(previo, pasos) {
  let h = previo;
  for (const p of pasos) {
    const hc = await sha256Texto(await contenidoDeFila(p.clave, p.texto));
    h = await sha256Texto((h || "") + hc);
  }
  return h;
}

// ---------------------------------------------------------------------------
// La linea de la serie, leida como TEXTO
// ---------------------------------------------------------------------------

// El tramo exacto `"puntos": [...]` de la linea, tal como lo escribio
// boveda_datosgob.py (json.dumps con separadores por defecto: ", " y ": ").
function tramoPuntos(linea) {
  const marca = '"puntos": [';
  const i = linea.indexOf(marca);
  if (i < 0 || linea.indexOf(marca, i + 1) >= 0) throw new Error("la linea no tiene un unico campo puntos");
  let prof = 0;
  for (let j = i + marca.length - 1; j < linea.length; j++) {
    const c = linea[j];
    if (c === '"') { // las fechas no tienen comillas escapadas; igual se saltan enteras
      const k = linea.indexOf('"', j + 1);
      if (k < 0) break;
      j = k;
      continue;
    }
    if (c === "[") prof++;
    else if (c === "]" && --prof === 0) return linea.slice(i + marca.length - 1, j + 1);
  }
  throw new Error("puntos sin cerrar");
}

// La huella de la diaria: sha256(json.dumps(puntos, sort_keys=True,
// separators=(",", ":"), ensure_ascii=False)). Los puntos son [fecha, numero
// o null]: sacar los espacios de los separadores reproduce ese texto sin
// convertir ningun numero.
export function puntosCompactos(tramo) {
  if (/[^0-9A-Za-z\[\]",.:+\- ]/.test(tramo)) throw new Error("puntos con caracteres inesperados");
  return tramo.replace(/, /g, ",");
}

// [["AAAA-MM-DD", texto], ...] sin convertir nada.
export function puntosComoTexto(compacto) {
  const re = /\["(\d{4}-\d{2}-\d{2})",(null|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?)\]/g;
  const out = [];
  let m, fin = 1;
  if (!compacto.startsWith("[") || !compacto.endsWith("]")) throw new Error("puntos sin corchetes");
  while ((m = re.exec(compacto)) !== null) {
    if (m.index !== fin) throw new Error("puntos con forma desconocida");
    out.push([m[1], m[2]]);
    fin = re.lastIndex + 1; // salta la coma
  }
  if (compacto.length !== 2 && fin !== compacto.length) throw new Error("puntos con forma desconocida");
  return out;
}

// ---------------------------------------------------------------------------
// Numeros como texto (lo mismo que Decimal de Python, sin convertir a double)
// ---------------------------------------------------------------------------

const NUMERO_JSON = /^(-?)(0|[1-9]\d*)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/;

function partesDecimal(t) {
  const m = typeof t === "string" ? NUMERO_JSON.exec(t) : null;
  if (!m) throw new Error(`valor que no es numero JSON: ${String(t).slice(0, 40)}`);
  const frac = m[3] || "";
  const e = m[4] ? parseInt(m[4], 10) : 0;
  if (Math.abs(e) > 100000) throw new Error("exponente fuera de rango");
  return { neg: m[1] === "-", dig: (m[2] + frac).replace(/^0+/, "") || "0", exp: e - frac.length };
}

// format(Decimal(t), "f") de Python: notacion fija, con los decimales que
// dice el exponente, conservando el signo (tambien el de -0).
export function decimalPlano(t, sinSigno = false) {
  const { neg, dig, exp } = partesDecimal(t);
  let s;
  if (exp >= 0) s = dig === "0" ? "0" : dig + "0".repeat(exp);
  else {
    const k = -exp;
    const d = dig.padStart(k + 1, "0");
    s = d.slice(0, d.length - k) + "." + d.slice(d.length - k);
  }
  return (neg && !sinSigno ? "-" : "") + s;
}

// Decimal(a) == Decimal(b)
export function decimalIgual(a, b) {
  const norm = (t) => {
    let { neg, dig, exp } = partesDecimal(t);
    if (dig === "0") return "0";
    while (dig.endsWith("0")) { dig = dig.slice(0, -1); exp++; }
    return `${neg ? "-" : ""}${dig}e${exp}`;
  };
  return norm(a) === norm(b);
}

// hoja._con_coma
export function conComa(t) {
  const plano = decimalPlano(t);
  const signo = plano.startsWith("-") ? "-" : "";
  let [entera, decimales = ""] = plano.replace(/^-/, "").split(".");
  if (entera.length >= 5) {
    const grupos = [];
    while (entera) { grupos.unshift(entera.slice(-3)); entera = entera.slice(0, -3); }
    entera = grupos.join(".");
  }
  return signo + entera + (decimales ? "," + decimales : "");
}

// hoja._decimal_desde
export function decimalDesde(a, b) {
  if (decimalIgual(a, b) || partesDecimal(a).neg !== partesDecimal(b).neg) return null;
  const [ia, fa0 = ""] = decimalPlano(a, true).split(".");
  const [ib, fb0 = ""] = decimalPlano(b, true).split(".");
  if (ia !== ib) return null;
  const largo = Math.max(fa0.length, fb0.length);
  const fa = fa0.padEnd(largo, "0"), fb = fb0.padEnd(largo, "0");
  for (let i = 0; i < largo; i++) if (fa[i] !== fb[i]) return i + 1;
  return null;
}

// ---------------------------------------------------------------------------
// La hoja, rehecha (motor/hoja.py: plantilla-2026-12-13d, datos.gob, y
// plantilla-indec-2026-12-16a, el Excel del INDEC)
// ---------------------------------------------------------------------------

const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
  "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const TRIMESTRES = { 1: "primer", 4: "segundo", 7: "tercer", 10: "cuarto" };
const SEMESTRES = { 1: "primer", 7: "segundo" };
const FRECUENCIAS = new Map([["R/P1D", null], ["R/P1M", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]],
  ["R/P3M", [1, 4, 7, 10]], ["R/P6M", [1, 7]], ["R/P1Y", [1]]]);
// hoja.ORIGENES, mas la clase que les da motor/indice.py (datos.gob: siempre A)
const ORIGENES = [{ prefijo: "boveda/datosgob/", capturada_de: "API de series de datos.gob.ar",
  sitio: "un sitio que reúne series de varios organismos", corto: "datos.gob.ar",
  bucket: "agregador", clase: "A" }];
const CLASES = {
  A: (corto) => `Clase A: Guarismo tomó este dato directamente de ${corto}, en la fecha y hora de la captura.`,
  B: (corto) => `Clase B: Guarismo recuperó este dato más tarde, de un archivo de ${corto}.`,
};
const CONTROL = /[\x00-\x1f\x7f-\x9f\u2028\u2029]/;
// str.isspace() de Python (lo que saca str.strip())
const ESPACIO_PY = "\\t\\n\\x0b\\x0c\\r\\x1c-\\x1f \\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
const SOLO_ESPACIO = new RegExp(`^[${ESPACIO_PY}]*$`);
const TEXTO_COMPROBAR = "Cualquiera puede comprobar esta hoja en la ventanilla pública de " +
  "Guarismo, sin ser cliente y sin crear una cuenta.";
const TEXTO_ALCANCE = "Esta hoja dice qué mostraba la serie en cada captura de Guarismo. " +
  "No afirma que los valores sean correctos ni explica por qué pueden ser " +
  "distintos entre una captura y otra.";
export const PLANTILLAS_CONOCIDAS = ["plantilla-2026-12-13d", "plantilla-indec-2026-12-16a"];

class ErrorHoja extends Error {}
const falta = (m) => { throw new ErrorHoja(m); };

function dia(iso, que = "fecha") {
  if (typeof iso !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) falta(`${que} con forma desconocida`);
  const [a, m, d] = iso.split("-").map(Number);
  const t = new Date(Date.UTC(a, m - 1, d));
  if (a < 1 || t.getUTCFullYear() !== a || t.getUTCMonth() !== m - 1 || t.getUTCDate() !== d) falta(`${que} que no existe: ${iso}`);
  return [a, m, d];
}

export function fechaLarga(iso) {
  const [a, m, d] = dia(String(iso).slice(0, 10));
  return `${d} de ${MESES[m - 1]} de ${a}`;
}

function periodoLargo(periodo, frecuencia) {
  const [a, m, d] = dia(periodo, "periodo");
  if (frecuencia === null) return `el período ${periodo}`;
  if (!FRECUENCIAS.has(frecuencia)) falta(`frecuencia ${frecuencia}: no se como nombrar sus periodos`);
  if (frecuencia === "R/P1D") return `el ${fechaLarga(periodo)}`;
  if (d !== 1 || !FRECUENCIAS.get(frecuencia).includes(m)) falta(`periodo ${periodo} no es el comienzo de un periodo ${frecuencia}`);
  if (frecuencia === "R/P1M") return `${MESES[m - 1]} de ${a}`;
  if (frecuencia === "R/P3M") return `el ${TRIMESTRES[m]} trimestre de ${a}`;
  if (frecuencia === "R/P6M") return `el ${SEMESTRES[m]} semestre de ${a}`;
  return `el año ${a}`;
}

const de = (t) => (t.startsWith("el ") ? `del ${t.slice(3)}` : `de ${t}`);
const a_ = (t) => (t.startsWith("el ") ? `al ${t.slice(3)}` : `a ${t}`);
const hay = (v) => typeof v === "string" && !SOLO_ESPACIO.test(v);

function origenDe(objeto) {
  const o = ORIGENES.find((x) => typeof objeto === "string" && objeto.startsWith(x.prefijo));
  if (!o) falta("objeto de una boveda que la ventanilla no conoce");
  return o;
}

// La hora de la captura sale del NOMBRE del objeto, como en motor/indice.py
// (_sello_snap): .../snapshot_AAAAMMDDTHHMMSSZ_<corrida>.ndjson.gz
export function horaDelObjeto(objeto) {
  const m = /\/snapshot_(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z_[^/]*\.ndjson\.gz$/.exec(objeto || "");
  if (!m) falta("el nombre del objeto no trae la hora de la captura");
  const [, A, M, D, h, mi, s] = m;
  const t = Date.UTC(+A, +M - 1, +D, +h, +mi, +s);
  const utc = new Date(t);
  if (utc.getUTCHours() !== +h || utc.getUTCDate() !== +D || utc.getUTCMinutes() !== +mi || utc.getUTCSeconds() !== +s) falta("hora del objeto invalida");
  const art = new Date(t - 3 * 3600 * 1000).toISOString(); // Argentina, UTC-3, sin horario de verano
  return { ms: t, utc: `${A}-${M}-${D}T${h}:${mi}:${s}Z`, arg: `${art.slice(0, 10)} ${art.slice(11, 16)} ART`,
    fecha: art.slice(0, 10), hora: art.slice(11, 16) };
}

const esTexto = (v) => typeof v === "string";
const textoONada = (v, que) => (v === null || esTexto(v) ? v : falta(`${que} con forma desconocida`));
const textoVisible = (v, que) => {
  textoONada(v, que);
  if (v !== null && CONTROL.test(v)) falta(`${que} con caracteres de control`);
  return v;
};
const entero = (v, que, minimo = 0) => (Number.isSafeInteger(v) && v >= minimo ? v : falta(`${que} no es un entero valido`));
const sha = (v, que) => (esTexto(v) && /^[0-9a-f]{64}$/.test(v) ? v : falta(`${que} no es un sha256`));
const campo = (o, k, que) => (o && typeof o === "object" && !Array.isArray(o) && Object.hasOwn(o, k) ? o[k] : falta(`falta '${k}' en ${que}`));

// ---------------------------------------------------------------------------
// La hoja de las series del Excel del INDEC (plantilla-indec-2026-12-16a):
// cada captura se apoya en dos archivos, la planilla guardada y el registro de
// la descarga de ese dia (consultas 23.65-A y 23.67-A)
// ---------------------------------------------------------------------------

const PLANTILLA_INDEC = "plantilla-indec-2026-12-16a";
// hoja.SERIES_INDEC: nombre para la hoja, columna y su encabezado
const SERIES_INDEC = {
  indec_emae_original: ["Estimador Mensual de Actividad Económica (EMAE), serie original",
    "emae_mensual:C", "Índice Serie Original 2004=100"],
  indec_emae_desest: ["Estimador Mensual de Actividad Económica (EMAE), serie desestacionalizada",
    "emae_mensual:E", "Índice Serie Desestacionalizada 2004=100"],
  indec_emae_tendencia: ["Estimador Mensual de Actividad Económica (EMAE), serie tendencia-ciclo",
    "emae_mensual:G", "Índice Serie Tendencia-Ciclo 2004=100"],
};
const URL_INDEC = "https://www.indec.gob.ar/ftp/cuadros/economia/sh_emae_mensual_base2004.xls";
const ORIGEN_INDEC = { capturada_de: "planilla de Excel «sh_emae_mensual_base2004.xls»",
  sitio: "publicada en el sitio del INDEC, indec.gob.ar", corto: "sitio del INDEC", bucket: "oficial" };
// De la hora del nombre (comienzo de la corrida) a la descarga, y a la subida:
// el tope de un job de GitHub, como en motor/indec.py.
const MAX_CORRIDA_MS = 6 * 3600 * 1000;
const NOMBRE_PLANILLA = /^boveda\/indec\/\d{4}\/\d{2}\/emae_mensual_((\d{8}T\d{6}Z)_[A-Za-z0-9]+)\.xls$/;
const NOMBRE_REGISTRO = /^boveda\/indec\/manifiestos\/\d{4}\/\d{2}\/manifiesto_((\d{8}T\d{6}Z)_[A-Za-z0-9]+)\.json$/;

// La hora, desde "AAAA-MM-DDTHH:MM:SSZ" (o sin guiones, como en los nombres).
function horaUtc(t, que) {
  const m = /^(\d{4})-?(\d{2})-?(\d{2})T(\d{2}):?(\d{2}):?(\d{2})Z$/.exec(esTexto(t) ? t : "");
  if (!m) falta(`${que} con forma desconocida`);
  const [A, M, D, h, mi, s] = m.slice(1).map(Number);
  const ms = Date.UTC(A, M - 1, D, h, mi, s), utc = new Date(ms).toISOString().slice(0, 19) + "Z";
  if (utc !== `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:${m[6]}Z`) falta(`${que} que no existe`);
  const art = new Date(ms - 3 * 3600 * 1000).toISOString(); // Argentina, UTC-3, sin horario de verano
  return { ms, utc, fecha: art.slice(0, 10), hora: art.slice(11, 16), arg: `${art.slice(0, 10)} ${art.slice(11, 16)} ART` };
}

function nombrada(re, clave, que) {
  const m = re.exec(esTexto(clave) ? clave : "");
  if (!m) falta(`nombre de ${que} desconocido`);
  return { corrida: m[1], ...horaUtc(m[2], `la hora del nombre de ${que}`) };
}

// Anclaje y sello de una de las dos pruebas (hoja._prueba)
function pruebaEsperada(p, que) {
  const d = textoONada(campo(p, "dia_de_sello", que), `${que}: dia_de_sello`);
  const anclaje = textoONada(campo(p, "anclaje", que), `${que}: anclaje`);
  if (d !== null) dia(d, "dia de sello");
  if (d !== null && !anclaje) falta(`${que}: el sello no cierra`);
  return { anclaje, dia_de_sello: d, sello: d === null ? null : `sellos/${d}.json` };
}

// Lo mismo que capturaEsperada, para una captura con valor de la planilla. La
// hora de la descarga no sale del nombre: la da la hoja, y se controla contra
// lo que dice el registro (verificarCapturaIndec).
function capturaEsperadaIndec(c, rotulo, serie) {
  const res = campo(c, "resultado", rotulo);
  if (res === "VACIO") falta(`${rotulo}: una planilla del INDEC no puede dar esto`);
  const objeto = campo(c, "objeto", rotulo);
  const h = horaUtc(campo(c, "capturado_utc", rotulo), `${rotulo}: la hora de la captura`);
  const p = campo(c, "planilla", rotulo), g = campo(c, "registro", rotulo);
  const planilla = pruebaEsperada(p, `${rotulo}: la planilla`), registro = pruebaEsperada(g, `${rotulo}: el registro`);
  const hp = nombrada(NOMBRE_PLANILLA, objeto, "la planilla"), hg = nombrada(NOMBRE_REGISTRO, campo(g, "objeto", rotulo), "el registro");
  if (hp.ms > h.ms) falta(`${rotulo}: la planilla es posterior a la captura`);
  if (hg.ms > h.ms || h.ms > hg.ms + MAX_CORRIDA_MS) falta(`${rotulo}: el registro no es el de esta captura`);
  for (const [x, t] of [[planilla, hp], [registro, hg]]) {
    if (x.dia_de_sello !== null && x.dia_de_sello < t.utc.slice(0, 10)) falta(`${rotulo}: hay un sello anterior a lo que sella`);
  }
  // El sello de la captura es el mas tardio de los dos, o ninguno si a uno le falta.
  const anclaje = textoONada(campo(c, "anclaje", rotulo), `${rotulo}: anclaje`);
  const los2 = planilla.dia_de_sello !== null && registro.dia_de_sello !== null;
  const ultimo = los2 ? (planilla.dia_de_sello > registro.dia_de_sello ? planilla.dia_de_sello : registro.dia_de_sello) : null;
  if (los2 && ![planilla, registro].some((x) => x.dia_de_sello === ultimo && x.anclaje === anclaje)) falta(`${rotulo}: el sello de la captura no es el mas tardio de los dos`);
  let valor = null;
  if (res === "VALOR") { valor = campo(c, "valor", rotulo); partesDecimal(valor); }
  const desde = campo(c, "serie_desde", rotulo), hasta = campo(c, "serie_hasta", rotulo);
  dia(desde, "comienzo de la serie"); dia(hasta, "fin de la serie");
  const [, columna, encabezado] = SERIES_INDEC[serie];
  return {
    fecha: h.fecha, valor, capturado_arg: h.arg, capturado_utc: h.utc, hora_arg: h.hora, clase: "A", objeto,
    sha256_objeto: sha(campo(c, "sha256_objeto", rotulo), "sha256_objeto"),
    huella_serie: sha(campo(c, "huella_serie", rotulo), "huella_serie"),
    puntos_serie: entero(campo(c, "puntos_serie", rotulo), `${rotulo}: puntos_serie`, 1),
    serie_desde: desde, serie_hasta: hasta,
    anclaje, dia_de_sello: ultimo, sello: ultimo === null ? null : `sellos/${ultimo}.json`,
    capturada_de: ORIGEN_INDEC.capturada_de, bucket: ORIGEN_INDEC.bucket,
    fuente_declarada: "Instituto Nacional de Estadística y Censos (INDEC)",
    descripcion: encabezado, unidades: "Índice 2004=100", frecuencia: "R/P1M", id_serie: columna,
    planilla: { ...planilla, guardada_arg: hp.arg, guardada_en_esta_captura: hp.corrida === hg.corrida },
    registro: { ...registro, objeto: g.objeto, url: URL_INDEC, sha256_objeto: sha(campo(g, "sha256_objeto", rotulo), "sha256 del registro") },
  };
}

// hoja._origen_texto_indec
function origenTextoIndec(cap) {
  if (!RESULTADOS_CON.has(cap.resultado)) return null;
  const p = cap.planilla, dp = p.dia_de_sello, dg = cap.registro.dia_de_sello, guardo = p.guardada_arg.slice(0, 10);
  const bajo = p.guardada_en_esta_captura ? "la guardó"
    : guardo === cap.fecha ? `comprobó que era idéntica a la que guardó ese mismo día a las ${p.guardada_arg.slice(11, 16)}`
    : `comprobó que era idéntica a la que guardó el ${fechaLarga(guardo)}`;
  const uno = "(fecha UTC), que se ancla en Bitcoin con OpenTimestamps.";
  let sello;
  if (!dp && !dg) sello = "Todavía sin sello diario de Guarismo.";
  else if (!dg) sello = `La planilla está incluida en el sello diario de Guarismo del ${fechaLarga(dp)} ${uno} El registro de la descarga todavía no tiene sello.`;
  else if (!dp) sello = `El registro de la descarga está incluido en el sello diario de Guarismo del ${fechaLarga(dg)} ${uno} La planilla todavía no tiene sello.`;
  else if (dp === dg) sello = `La planilla y el registro de la descarga están incluidos en el sello diario de Guarismo del ${fechaLarga(dp)} ${uno}`;
  else {
    sello = `La planilla está incluida en el sello diario de Guarismo del ${fechaLarga(dp)}, y el registro de la descarga, ` +
      `en el del ${fechaLarga(dg)} (fechas UTC). Los dos se anclan en Bitcoin con OpenTimestamps.`;
  }
  return { fuente: `Fuente: ${cap.fuente_declarada}.`,
    capturada_de: `Capturada de: ${cap.capturada_de}, ${ORIGEN_INDEC.sitio} (${cap.bucket}).`,
    clase: `Clase A: Guarismo tomó este dato directamente del ${ORIGEN_INDEC.corto}, en la fecha y hora de la captura.`,
    descarga: `En esta captura, Guarismo bajó la planilla, ${bajo} y dejó un registro de la descarga.`,
    sello };
}

// hoja._nota_decimales (23.68-A)
function notaDecimales(caps) {
  const n = caps.filter((c) => c.resultado === "VALOR").length;
  if (!n) return null;
  return n === 1
    ? "El valor es el número completo que guarda la celda de la planilla. Al abrirla en Excel, puede verse con menos decimales."
    : "Los valores son los números completos que guardan las celdas de la planilla. Al abrirla en Excel, pueden verse con menos decimales.";
}

// Una captura, rehecha desde sus propios campos: lo que se puede deducir
// (hora, fecha, clase, origen, archivo de sello) se deduce, no se copia.
function capturaEsperada(c, rotulo, serieIndec) {
  const res = campo(c, "resultado", rotulo);
  const fecha = campo(c, "fecha", rotulo);
  dia(fecha);
  const cap = { rotulo, fecha, resultado: res,
    capturas_del_dia: entero(campo(c, "capturas_del_dia", rotulo), `${rotulo}: capturas_del_dia`) };
  if (RESULTADOS_CON.has(res) && serieIndec) {
    Object.assign(cap, capturaEsperadaIndec(c, rotulo, serieIndec));
    if (cap.fecha !== fecha) falta(`${rotulo}: la hoja dice ${fecha} y la captura es del ${cap.fecha}`);
  } else if (RESULTADOS_CON.has(res)) {
    const objeto = campo(c, "objeto", rotulo);
    const o = origenDe(objeto);
    const h = horaDelObjeto(objeto);
    let valor = null;
    if (res === "VALOR") {
      valor = campo(c, "valor", rotulo);
      partesDecimal(valor);
    }
    const sello = textoONada(campo(c, "dia_de_sello", rotulo), `${rotulo}: dia_de_sello`);
    if (sello !== null) dia(sello, "dia de sello");
    const desde = campo(c, "serie_desde", rotulo), hasta = campo(c, "serie_hasta", rotulo);
    dia(desde, "comienzo de la serie"); dia(hasta, "fin de la serie");
    Object.assign(cap, {
      fecha: h.fecha,
      valor,
      capturado_arg: h.arg,
      capturado_utc: h.utc,
      hora_arg: h.hora,
      clase: o.clase,
      objeto,
      sha256_objeto: sha(campo(c, "sha256_objeto", rotulo), "sha256_objeto"),
      huella_serie: sha(campo(c, "huella_serie", rotulo), "huella_serie"),
      puntos_serie: entero(campo(c, "puntos_serie", rotulo), `${rotulo}: puntos_serie`, 1),
      serie_desde: desde,
      serie_hasta: hasta,
      anclaje: textoONada(campo(c, "anclaje", rotulo), `${rotulo}: anclaje`),
      dia_de_sello: sello,
      sello: sello === null ? null : `sellos/${sello}.json`,
      capturada_de: o.capturada_de,
      bucket: o.bucket,
      fuente_declarada: textoVisible(campo(c, "fuente_declarada", rotulo), "fuente"),
      descripcion: textoVisible(campo(c, "descripcion", rotulo), "descripcion"),
      unidades: textoVisible(campo(c, "unidades", rotulo), "unidades"),
      frecuencia: textoONada(campo(c, "frecuencia", rotulo), "frecuencia"),
      id_serie: textoONada(campo(c, "id_serie", rotulo), "id_serie"),
    });
    if (cap.fecha !== fecha) falta(`${rotulo}: la hoja dice ${fecha} y el archivo es del ${cap.fecha}`);
  } else if (RESULTADOS_SIN.has(res)) {
    const ce = campo(c, "cercanas", rotulo);
    const antes = campo(ce, "antes", rotulo), despues = campo(ce, "despues", rotulo);
    for (const x of [antes, despues]) if (x !== null) dia(x, "captura cercana");
    cap.cercanas = { antes, despues };
    if (res === "HUECO") {
      const est = campo(c, "estados_del_dia", rotulo);
      if (!Array.isArray(est) || !est.length) falta(`${rotulo}: HUECO sin estados del dia`);
      cap.estados_del_dia = est.map((e) => Object.fromEntries(
        ["capturado_arg", "objeto", "estado", "motivo"].map((k) => [k, textoONada(campo(e, k, rotulo), k)])));
    }
  } else {
    falta(`${rotulo}: resultado desconocido`);
  }
  return cap;
}

function hecho(cap, periodo, periodoTxt, misma) {
  const serie = misma ? "la misma serie" : "la serie";
  const res = cap.resultado;
  if (RESULTADOS_CON.has(res)) {
    const cuando = `En la captura del ${fechaLarga(cap.fecha)} a las ${cap.hora_arg} (hora de Argentina, UTC−3)`;
    if (res === "VALOR") {
      const unidad = hay(cap.unidades) ? ` (${cap.unidades})` : "";
      return `${cuando}, ${serie} mostraba para ${periodoTxt} el valor ${conComa(cap.valor)}${unidad}.`;
    }
    if (res === "VACIO") return `${cuando}, ${serie} incluía ${periodoTxt}, pero sin valor.`;
    const desde = periodoLargo(cap.serie_desde, cap.frecuencia);
    const hasta = periodoLargo(cap.serie_hasta, cap.frecuencia);
    if (cap.serie_desde < periodo && periodo < cap.serie_hasta) {
      return `${cuando}, ${serie} iba ${de(desde)} ${a_(hasta)}, pero no incluía ${periodoTxt}.`;
    }
    return `${cuando}, ${serie} no incluía ${periodoTxt}: iba ${de(desde)} ${a_(hasta)}.`;
  }
  if (res === "HUECO") {
    return `Del ${fechaLarga(cap.fecha)} no hay una captura válida de esta serie, así que Guarismo no entrega un valor para ese día.`;
  }
  return `Del ${fechaLarga(cap.fecha)} no hay ninguna captura de esta serie, así que Guarismo no entrega un valor para ese día.`;
}

function notaCercanas(cap) {
  if (!RESULTADOS_SIN.has(cap.resultado)) return null;
  const ce = cap.cercanas;
  const antes = ce.antes ? fechaLarga(ce.antes) : "ninguna";
  const despues = ce.despues ? fechaLarga(ce.despues) : "ninguna";
  return `Capturas válidas más cercanas al ${fechaLarga(cap.fecha)}: antes, ${antes}; después, ${despues}.`;
}

function origenTexto(cap) {
  if (!RESULTADOS_CON.has(cap.resultado)) return null;
  const o = ORIGENES.find((x) => x.capturada_de === cap.capturada_de);
  const fuente = hay(cap.fuente_declarada) ? cap.fuente_declarada : "no declarada";
  const sello = cap.dia_de_sello
    ? `Incluida en el sello diario de Guarismo del ${fechaLarga(cap.dia_de_sello)} (fecha UTC), que se ancla en Bitcoin con OpenTimestamps.`
    : "Todavía sin sello diario de Guarismo.";
  return { fuente: `Fuente declarada en la serie: ${fuente}.`,
    capturada_de: `Capturada de: ${cap.capturada_de}, ${o.sitio} (${cap.bucket}).`,
    clase: CLASES[cap.clase](o.corto),
    sello };
}

function comparacion(c1, c2) {
  if (c1.resultado === "VALOR" && c2.resultado === "VALOR") {
    const igual = decimalIgual(c1.valor, c2.valor);
    return { veredicto: igual ? "IGUAL" : "DISTINTO", misma_huella: c1.huella_serie === c2.huella_serie,
      decimal_desde: igual ? null : decimalDesde(c1.valor, c2.valor) };
  }
  return { veredicto: "NO_COMPARABLE", misma_huella: null, decimal_desde: null };
}

function textoResultado(cmp) {
  if (cmp.veredicto === "IGUAL") return "Los dos valores son iguales.";
  if (cmp.veredicto === "DISTINTO") {
    const n = cmp.decimal_desde;
    if (n !== null && n >= 2) {
      const en = n === 2 ? "el primer decimal" : `los primeros ${n - 1} decimales`;
      return `Los dos valores son distintos. Coinciden en la parte entera y en ${en}; difieren desde el decimal ${n}.`;
    }
    return "Los dos valores son distintos.";
  }
  return "No se pueden comparar: por lo menos en una de las dos fechas no hay un valor.";
}

// La hoja que arma motor/hoja.py con los datos de esta hoja. Si la hoja del
// paquete no es EXACTAMENTE esta (mismos bytes canonicos), algo se toco.
export function hojaEsperada(h) {
  if (!h || typeof h !== "object" || Array.isArray(h)) falta("la hoja no es un objeto");
  if (h.esquema !== "guarismo.hoja/1") falta("la hoja no tiene el esquema guarismo.hoja/1");
  if (!PLANTILLAS_CONOCIDAS.includes(h.plantilla)) falta(`esta ventanilla no conoce la plantilla ${String(h.plantilla).slice(0, 40)}`);
  const tipo = h.tipo;
  const n = tipo === "as_of" ? 1 : tipo === "comparacion" ? 2 : falta("tipo de hoja desconocido");
  if (!Array.isArray(h.capturas) || h.capturas.length !== n) falta(`una hoja ${tipo} tiene ${n} captura(s)`);
  const pedido = campo(h, "pedido", "la hoja");
  const serie = campo(pedido, "serie", "pedido"), periodo = campo(pedido, "periodo", "pedido");
  if (!esTexto(serie) || !serie) falta("serie con forma desconocida");
  dia(periodo, "periodo");
  // La plantilla y la serie tienen que corresponderse, como en motor/hoja.py.
  const indec = h.plantilla === PLANTILLA_INDEC;
  if (indec !== Object.hasOwn(SERIES_INDEC, serie) || (!indec && serie.startsWith("indec_"))) falta("la serie no es de esa plantilla");
  const caps = h.capturas.map((c, i) => capturaEsperada(c, `captura ${i + 1}`, indec ? serie : null));
  if (tipo === "comparacion" && !(caps[0].fecha < caps[1].fecha)) falta("las fechas tienen que ser distintas y en orden");
  const conMeta = caps.filter((c) => RESULTADOS_CON.has(c.resultado));
  for (const k of ["id_serie", "frecuencia"]) if (new Set(conMeta.map((c) => c[k])).size > 1) falta(`la serie cambio de ${k}`);
  const frecuencia = indec ? "R/P1M" : conMeta.length ? conMeta[conMeta.length - 1].frecuencia : null;
  const descs = conMeta.filter((c) => hay(c.descripcion)).map((c) => c.descripcion);
  const nombre = indec ? SERIES_INDEC[serie][0] : descs.length ? descs[descs.length - 1] : serie;
  const periodoTxt = periodoLargo(periodo, frecuencia);
  const cmp = tipo === "comparacion" ? comparacion(caps[0], caps[1]) : null;
  const hechos = caps.map((c, i) => hecho(c, periodo, periodoTxt, i > 0 && RESULTADOS_CON.has(caps[0].resultado)));
  const notas = caps.map(notaCercanas).concat(indec ? [notaDecimales(caps)] : []).filter((x) => x);
  const conDesc = conMeta.filter((c) => hay(c.descripcion));
  if (new Set(conDesc.map((c) => c.descripcion)).size > 1) {
    notas.push("La descripción de la serie no era la misma en las dos capturas: " +
      conDesc.map((c) => `«${c.descripcion}» en la del ${fechaLarga(c.fecha)}`).join(" y ") + ".");
  }
  const conUnidad = conMeta.filter((c) => hay(c.unidades));
  if (new Set(conUnidad.map((c) => c.unidades)).size > 1) {
    notas.push("La unidad de la serie no era la misma en las dos capturas: " +
      conUnidad.map((c) => `«${c.unidades}» en la del ${fechaLarga(c.fecha)}`).join(" y ") + ".");
  }
  return {
    esquema: "guarismo.hoja/1",
    plantilla: h.plantilla,
    tipo,
    registro: null,
    pedido: { serie, periodo, fechas: caps.map((c) => c.fecha) },
    capturas: caps,
    comparacion: cmp,
    texto: {
      titulo: "GUARISMO · Hoja de archivo",
      numero: "Sin número de registro",
      pregunta: `Qué mostraba la serie «${nombre}» para ${periodoTxt}, en ${tipo === "comparacion" ? "dos capturas" : "una captura"} de Guarismo`,
      hechos,
      resultado: cmp ? textoResultado(cmp) : null,
      notas,
      origen: caps.map(indec ? origenTextoIndec : origenTexto),
      comprobar: TEXTO_COMPROBAR,
      alcance: TEXTO_ALCANCE,
    },
  };
}

// El primer lugar donde dos objetos JSON difieren ("capturas.1.fecha").
function dondeDifieren(a, b, ruta = "") {
  if (a === b) return null;
  if (a && b && typeof a === "object" && typeof b === "object" && Array.isArray(a) === Array.isArray(b)) {
    const claves = [...new Set([...Object.keys(a), ...Object.keys(b)])].sort();
    for (const k of claves) {
      const d = dondeDifieren(a[k], b[k], ruta ? `${ruta}.${k}` : k);
      if (d) return d;
    }
    return null;
  }
  return ruta || "(raiz)";
}

// ---------------------------------------------------------------------------
// La planilla del INDEC (.xls), leida aca mismo. El mismo lector que
// motor/indec.py, con los mismos controles: contenedor OLE2 + registros BIFF8,
// sin codigo de terceros. Nunca adivina: si la planilla no es la conocida, no
// sale ningun valor.
// ---------------------------------------------------------------------------

const FIRMA_XLS = hexABytes("d0cf11e0a1b11ae1");
const FIN_FAT = 0xfffffffa; // de aca para arriba, marcas de la FAT, no sectores
const PLANILLA = {
  archivo: "emae_mensual",
  titulo: "Estimador Mensual de Actividad Económica. Números índice, base 2004=100 y variaciones porcentuales",
  encabezado: ["Período", "", "Índice Serie Original 2004=100",
    "Var % respecto a igual período del año anterior", "Índice Serie Desestacionalizada 2004=100",
    "Var % respecto al mes anterior", "Índice Serie Tendencia-Ciclo 2004=100", "Var % respecto al mes anterior"],
  desde: "2004-01-01",
  columnas: { indec_emae_original: 2, indec_emae_desest: 4, indec_emae_tendencia: 6 },
};
const MESES_PLANILLA = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
  "Septiembre", "Octubre", "Noviembre", "Diciembre"];
const noPrevisto = (m) => { throw new Error(`la planilla no tiene la forma conocida: ${m}`); };

// repr(float) de Python, que es como la hoja y la huella escriben el numero.
// Los digitos son los mismos que da JavaScript (los menos que identifican al
// double); cambia como se escriben: 150 es "150.0" y 1e-7 es "1e-07".
export function reprPython(x) {
  if (!Number.isFinite(x)) noPrevisto("hay un numero que no es finito");
  const [m, e0] = Math.abs(x).toExponential().split("e");
  const dig = m.replace(".", ""), e = Number(e0);
  const signo = x < 0 || Object.is(x, -0) ? "-" : "";
  if (e < -4 || e >= 16) {
    return `${signo}${dig[0]}${dig.length > 1 ? "." + dig.slice(1) : ""}e${e < 0 ? "-" : "+"}${String(Math.abs(e)).padStart(2, "0")}`;
  }
  if (e < 0) return `${signo}0.${"0".repeat(-e - 1)}${dig}`;
  const d = dig.padEnd(e + 2, "0");
  return `${signo}${d.slice(0, e + 1)}.${d.slice(e + 1)}`;
}

// Bytes con los limites controlados: leer afuera es un error, nunca un cero.
class Datos {
  constructor(b) { this.b = b; this.v = new DataView(b.buffer, b.byteOffset, b.byteLength); }
  get largo() { return this.b.length; }
  u8(o) { return this.v.getUint8(o); }
  u16(o) { return this.v.getUint16(o, true); }
  u32(o) { return this.v.getUint32(o, true); }
  f64(o) { return this.v.getFloat64(o, true); }
  tramo(o, n) {
    if (o < 0 || n < 0 || o + n > this.b.length) noPrevisto("archivo cortado");
    return new Datos(this.b.subarray(o, o + n));
  }
  texto(o, letras, ancho) {
    const t = this.tramo(o, letras * ancho).b;
    if (ancho === 2) return new TextDecoder("utf-16le", { fatal: true, ignoreBOM: true }).decode(t);
    let s = "";
    for (const x of t) s += String.fromCharCode(x);
    return s;
  }
}

// El flujo "Workbook" del contenedor OLE2.
function libroDeXls(bytes) {
  const b = new Datos(bytes);
  if (!iguales(bytes.subarray(0, 8), FIRMA_XLS)) noPrevisto("no es un .xls");
  if (b.u16(30) !== 9 || b.u32(72) !== 0) noPrevisto("contenedor distinto");
  const sector = (n) => b.tramo((n + 1) * 512, 512);
  const fat = [];
  for (let i = 0; i < 109; i++) {
    const x = b.u32(76 + 4 * i);
    if (x >= FIN_FAT) continue;
    const s = sector(x);
    for (let k = 0; k < 128; k++) fat.push(s.u32(4 * k));
  }
  const cadena = (s) => {
    const partes = [], vistos = new Set();
    while (s < FIN_FAT) {
      if (vistos.has(s) || s >= fat.length) noPrevisto("cadena de sectores rota");
      vistos.add(s);
      partes.push(sector(s).b);
      s = fat[s];
    }
    const out = new Uint8Array(partes.length * 512);
    partes.forEach((p, i) => out.set(p, i * 512));
    return new Datos(out);
  };
  const dir = cadena(b.u32(48));
  for (let i = 0; i < dir.largo; i += 128) {
    const largo = Math.min(64, Math.max(0, dir.u16(i + 64) - 2));
    const nombre = Array.from({ length: largo >> 1 }, (_, k) => String.fromCharCode(dir.u16(i + 2 * k))).join("");
    if (nombre !== "Workbook") continue;
    const tam = dir.u32(i + 120);
    if (tam < b.u32(56)) noPrevisto("libro en el flujo chico");
    return cadena(dir.u32(i + 116)).tramo(0, tam);
  }
  return noPrevisto("no hay libro");
}

// Un numero RK: entero de 30 bits o la mitad alta de un double, /100 opcional.
function numeroRk(v) {
  let x;
  if (v & 2) x = v >> 2;
  else {
    const d = new DataView(new ArrayBuffer(8));
    d.setUint32(4, (v & 0xfffffffc) >>> 0, true);
    x = d.getFloat64(0, true);
  }
  return v & 1 ? x / 100 : x;
}

// La tabla de textos (SST), solo si entra en un registro.
function textosDeXls(r) {
  const out = [], total = r.u32(4);
  let q = 8;
  for (let i = 0; i < total; i++) {
    const k = r.u16(q), f = r.u8(q + 2), ancho = f & 1 ? 2 : 1;
    q += 3;
    let corridas = 0, ext = 0;
    if (f & 8) { corridas = r.u16(q); q += 2; }
    if (f & 4) { ext = r.u32(q); q += 4; }
    out.push(r.texto(q, k, ancho));
    q += k * ancho + corridas * 4 + ext;
  }
  return out;
}

// { hojas, celdas: Map("fila,columna" -> numero o texto), formulas }
export function leerXls(bytes) {
  const wb = libroDeXls(bytes), hojas = [], celdas = new Map();
  let textos = [], formulas = 0, bofs = 0, fines = 0, p = 0;
  const poner = (f, c, v) => {
    const k = `${f},${c}`;
    if (celdas.has(k)) noPrevisto("una celda viene dos veces");
    celdas.set(k, v);
  };
  while (p + 4 <= wb.largo) {
    const t = wb.u16(p), n = wb.u16(p + 2), r = wb.tramo(p + 4, n);
    p += 4 + n;
    if (t === 0x809) { // BOF: libro + hoja, nada mas
      if (++bofs > 2) noPrevisto("hay mas de una hoja, o un grafico incrustado");
      if (r.u16(0) !== 0x0600) noPrevisto("no es BIFF8");
    } else if (t === 0x0a) fines++; // EOF: uno por parte
    else if (t === 0x2f) noPrevisto("libro cifrado");
    else if (t === 0x85) { // BOUNDSHEET; el nombre, hasta donde llegue el registro (como motor/indec.py)
      const w = r.u8(7) & 1 ? 2 : 1;
      hojas.push(r.texto(8, Math.min(r.u8(6), Math.floor((n - 8) / w)), w));
    }
    else if (t === 0xfc) textos = textosDeXls(r);
    else if (t === 0x203) poner(r.u16(0), r.u16(2), r.f64(6)); // NUMBER
    else if (t === 0x27e) poner(r.u16(0), r.u16(2), numeroRk(r.u32(6))); // RK
    else if (t === 0xbd) { // MULRK
      for (let k = 0; k < Math.floor((n - 6) / 6); k++) poner(r.u16(0), r.u16(2) + k, numeroRk(r.u32(6 + 6 * k)));
    } else if (t === 0xfd) { // LABELSST
      const i = r.u32(6);
      if (i >= textos.length) noPrevisto("texto que no esta en la tabla");
      poner(r.u16(0), r.u16(2), textos[i]);
    } else if (t === 0x06) formulas++;
  }
  if (bofs !== 2 || fines !== 2) noPrevisto("el libro o la hoja no estan completos");
  return { hojas, celdas, formulas };
}

// " ".join(str(v).split()) de Python
const BLANCOS = new RegExp(`[${ESPACIO_PY}]+`);
const plano = (v) => (v === undefined ? "" : typeof v === "number" ? reprPython(v) : v.split(BLANCOS).filter(Boolean).join(" "));

// [["AAAA-MM-01", numero como texto], ...] de `serie`. Se leen las tres series
// de la planilla: si una no cierra, no sale ninguna (igual que motor/indec.py).
export function puntosDePlanilla(bytes, serie) {
  const { hojas, celdas, formulas } = leerXls(bytes);
  if (hojas.length !== 1 || hojas[0] !== "Tabla") noPrevisto("las hojas son otras");
  if (plano(celdas.get("0,0")) !== PLANILLA.titulo) noPrevisto("cambio el titulo");
  PLANILLA.encabezado.forEach((x, c) => { if (plano(celdas.get(`2,${c}`)) !== x) noPrevisto(`cambio el encabezado de la columna ${c + 1}`); });
  const ancho = PLANILLA.encabezado.length;
  let ultima = 0;
  for (const k of celdas.keys()) {
    const [f, c] = k.split(",").map(Number);
    if (c >= ancho) noPrevisto("hay columnas de mas");
    if (f > ultima) ultima = f;
  }
  if (formulas) noPrevisto("hay formulas");
  const salida = {};
  for (const [nombre, col] of Object.entries(PLANILLA.columnas)) {
    const out = [];
    let anio = null, espera = null;
    for (let f = 4; f <= ultima; f++) {
      const m = MESES_PLANILLA.indexOf(plano(celdas.get(`${f},1`))) + 1;
      if (!m) { // una nota al pie va en la primera columna; otra cosa no se sabe de cuando es
        for (let c = 1; c < ancho; c++) if (celdas.has(`${f},${c}`)) noPrevisto(`fila ${f + 1}: hay datos pero el mes no se reconoce`);
        continue;
      }
      const a = celdas.get(`${f},0`);
      if (a !== undefined) {
        if (!Number.isSafeInteger(a) || a < 1 || a > 9999) noPrevisto(`fila ${f + 1}: el año no es un numero entero`);
        anio = a;
      }
      if (anio === null) noPrevisto(`fila ${f + 1}: mes sin año`);
      if (espera !== null && anio * 12 + m !== espera) noPrevisto(`fila ${f + 1}: los meses no son corridos`);
      espera = anio * 12 + m + 1;
      const v = celdas.get(`${f},${col}`);
      if (typeof v !== "number" || !Number.isFinite(v)) noPrevisto(`fila ${f + 1}: la columna ${col + 1} no trae un numero`);
      out.push([`${String(anio).padStart(4, "0")}-${String(m).padStart(2, "0")}-01`, reprPython(v)]);
    }
    if (!out.length || out[0][0] !== PLANILLA.desde) noPrevisto("la serie no empieza donde se esperaba");
    salida[nombre] = out;
  }
  return Object.hasOwn(salida, serie) ? salida[serie] : noPrevisto("esa serie no esta en la planilla");
}

// ---------------------------------------------------------------------------
// OpenTimestamps (formato del cliente oficial: opentimestamps-client), con
// los mismos limites que la biblioteca oficial (python-opentimestamps)
// ---------------------------------------------------------------------------

class Lector {
  constructor(b) { this.b = b; this.i = 0; }
  byte() { if (this.i >= this.b.length) throw new Error(".ots cortado"); return this.b[this.i++]; }
  bytes(n) {
    if (this.i + n > this.b.length) throw new Error(".ots cortado");
    const r = this.b.slice(this.i, this.i + n); this.i += n; return r;
  }
  varuint() {
    let v = 0, mul = 1, b;
    do { b = this.byte(); v += (b & 0x7f) * mul; mul *= 128; if (mul > 2 ** 56) throw new Error("varuint enorme"); } while (b & 0x80);
    return v;
  }
  varbytes(max, min = 0) {
    const n = this.varuint();
    if (n > max || n < min) throw new Error(".ots con un campo de largo invalido");
    return this.bytes(n);
  }
}

// Recorre el arbol del .ots y devuelve cada atestacion con el mensaje al que
// llega. Solo las operaciones que usan los calendarios y Bitcoin: sha256,
// append, prepend. Otra operacion: el .ots no se puede leer (falla).
async function recorrerOts(lec, msg, out, prof = 0) {
  if (prof > 256) throw new Error(".ots demasiado profundo");
  const unaRama = async (tag) => {
    if (tag === 0x00) {
      const t = bytesAHex(lec.bytes(8));
      const carga = lec.varbytes(8192);
      const at = { tag: t, mensaje: msg };
      const lc = new Lector(carga);
      if (t === TAG_BITCOIN) at.altura = lc.varuint();
      else if (t === TAG_PENDIENTE) at.calendario = dec.decode(lc.varbytes(1000));
      else lc.i = carga.length; // atestacion que no se usa: se ignora entera
      if (lc.i !== carga.length) throw new Error("atestacion con bytes de mas");
      out.push(at);
      return;
    }
    let nuevo;
    if (tag === 0x08) nuevo = await sha256(msg);
    else if (tag === 0xf0) nuevo = concatenar(msg, lec.varbytes(4096, 1));
    else if (tag === 0xf1) nuevo = concatenar(lec.varbytes(4096, 1), msg);
    else throw new Error(`operacion del .ots que esta ventanilla no sabe hacer: 0x${tag.toString(16)}`);
    if (nuevo.length > 4096) throw new Error(".ots con un mensaje demasiado largo");
    await recorrerOts(lec, nuevo, out, prof + 1);
  };
  let tag = lec.byte();
  while (tag === 0xff) {
    await unaRama(lec.byte());
    tag = lec.byte();
  }
  await unaRama(tag);
}

export async function leerOts(otsBytes) {
  if (otsBytes.length > MAX_OTS) throw new Error(".ots demasiado grande");
  const lec = new Lector(otsBytes);
  if (!iguales(lec.bytes(MAGIA_OTS.length), MAGIA_OTS)) throw new Error("no es un .ots");
  if (lec.varuint() !== 1) throw new Error("version de .ots desconocida");
  if (lec.byte() !== 0x08) throw new Error("el .ots no usa sha256 para el archivo");
  const digest = lec.bytes(32);
  const atestaciones = [];
  await recorrerOts(lec, digest, atestaciones);
  if (lec.i !== otsBytes.length) throw new Error("bytes de mas al final del .ots");
  return { digest: bytesAHex(digest), atestaciones };
}

// Envuelve el fetch con el tiempo maximo. El reloj cubre tambien la lectura del
// cuerpo (el corte llega por la misma señal). No se desengancha (unref) a
// proposito: la prueba del 13-dic mostro que en Node, sin otra cosa viva, el
// proceso terminaba antes de que el reloj cortara. cli.mjs sale con
// process.exit, asi que un reloj que queda andando no demora el runner.
// Un sitio que ya no respondio no se vuelve a esperar en la misma comprobacion:
// el sello trae una atestacion por calendario (hasta 4 bloques), y la prueba
// del 13-dic mostro que un explorador caido costaba 4 veces el tiempo maximo.
// Consulta 23.30-A (13-dic-2026): antes de darlo por caido se le da UN
// reintento. La primera consulta a mempool.space tardo 6,6 s, mas de 20 s y
// 17,6 s, y la siguiente 0,15 s: lo lento es armar la primera conexion, y para
// el reintento ya esta armada. Un solo reintento por sitio y por
// comprobacion: el peor caso es el doble del tiempo maximo, no cuatro veces.
// Testigo: REINTENTOUNICO.
function conTiempoMaximo(fetchFn, ms) {
  if (!fetchFn || !(ms > 0) || typeof AbortController !== "function") return fetchFn;
  const lentos = new Set();
  const reintentados = new Set();
  const segundos = Math.round(ms / 1000);
  const intento = (url, init, sitio) => {
    const corte = new AbortController();
    setTimeout(() => corte.abort(), ms);
    return fetchFn(url, { ...init, signal: corte.signal }).then((r) => {
      // Auditoria 12: el corte puede llegar mientras se lee el cuerpo. Se
      // envuelven las dos lecturas que usa la ventanilla para que digan lo
      // mismo que un corte antes de la respuesta, y marquen el sitio. Aca ya
      // no hay reintento: la respuesta empezo a llegar.
      const leer = (k) => typeof r[k] !== "function" ? undefined : async () => {
        try { return await r[k](); } catch (e) {
          if (!corte.signal.aborted) throw e;
          if (sitio) lentos.add(sitio);
          throw new Error(`no respondió en ${segundos} segundos`);
        }
      };
      return { ok: r.ok, status: r.status, text: leer("text"), arrayBuffer: leer("arrayBuffer") };
    }, (e) => { throw corte.signal.aborted ? Object.assign(new Error("corte"), { corte: true }) : e; });
  };
  return async (url, init = {}) => {
    let sitio = "";
    try { sitio = new URL(url).host; } catch { /* se consulta igual */ }
    if (sitio && lentos.has(sitio)) throw new Error("no respondió antes, en esta misma comprobación");
    try {
      return await intento(url, init, sitio);
    } catch (e) {
      if (!e.corte) throw e;
      if (!sitio || reintentados.has(sitio)) {
        if (sitio) lentos.add(sitio);
        throw new Error(`no respondió en ${segundos} segundos`);
      }
      reintentados.add(sitio);
    }
    try {
      return await intento(url, init, sitio);
    } catch (e) {
      if (!e.corte) throw e;
      lentos.add(sitio);
      throw new Error(`no respondió en ${segundos} segundos, ni al reintentar`);
    }
  };
}

// Un aviso de en que paso va la comprobacion. Nunca rompe la comprobacion.
function avisar(op, texto) {
  try { if (typeof op.avance === "function") op.avance(texto); } catch { /* solo es un aviso */ }
}

async function traer(fetchFn, url) {
  const r = await fetchFn(url, { cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer" });
  return r;
}

async function traerTexto(fetchFn, url) {
  const r = await traer(fetchFn, url);
  if (!r.ok) throw Object.assign(new Error(`HTTP ${r.status}`), { status: r.status });
  return (await r.text()).trim();
}

// Bits en cero de la prueba de trabajo de una cabecera de 80 bytes, o null si
// el hash no cumple el objetivo que la misma cabecera declara (nBits).
export async function trabajoDeCabecera(cab) {
  const h = (await sha256(await sha256(cab))).reverse(); // big-endian
  const bits = cab[72] | (cab[73] << 8) | (cab[74] << 16) | (cab[75] * 2 ** 24);
  const exp = bits >>> 24, mant = bits & 0x007fffff;
  if (bits & 0x00800000 || mant === 0 || exp < 3 || exp > 32) return null;
  const objetivo = new Uint8Array(32);
  const pos = 32 - exp; // el byte mas alto de la mantisa
  objetivo[pos] = (mant >>> 16) & 0xff;
  if (pos + 1 < 32) objetivo[pos + 1] = (mant >>> 8) & 0xff;
  if (pos + 2 < 32) objetivo[pos + 2] = mant & 0xff;
  for (let i = 0; i < 32; i++) {
    if (h[i] < objetivo[i]) break;
    if (h[i] > objetivo[i]) return null;
  }
  let ceros = 0;
  for (const b of h) { if (b === 0) { ceros += 8; continue; } ceros += Math.clz32(b) - 24; break; }
  return ceros;
}

// Una atestacion de Bitcoin se cumple si el mensaje es la raiz de Merkle del
// bloque de esa altura (bytes 36..68 de la cabecera, en el orden en que
// viajan). Se pregunta a cada explorador por separado; la cabecera tiene que
// ser la de ese hash y tener prueba de trabajo real.
// 23.31-A: la cabecera de 80 bytes a partir de los campos de BlockCypher, en el
// orden y con los bytes como viajan en Bitcoin (enteros en little-endian; los
// hashes, que se escriben al reves, se dan vuelta).
function cabeceraDeCampos(j, altura) {
  const hex64 = (x) => typeof x === "string" && /^[0-9a-f]{64}$/.test(x);
  const u32 = (x) => Number.isInteger(x) && x >= -(2 ** 31) && x < 2 ** 32;
  const segundos = Date.parse(j && j.time) / 1000;
  if (!j || j.height !== altura || !hex64(j.hash) || !hex64(j.prev_block) || !hex64(j.mrkl_root)
      || !u32(j.ver) || !u32(j.bits) || !u32(j.nonce) || !Number.isInteger(segundos) || segundos < 0) {
    throw new Error("respuesta rara");
  }
  const cab = new Uint8Array(80);
  const dv = new DataView(cab.buffer);
  dv.setUint32(0, j.ver >>> 0, true);
  cab.set(hexABytes(j.prev_block).reverse(), 4);
  cab.set(hexABytes(j.mrkl_root).reverse(), 36);
  dv.setUint32(68, segundos >>> 0, true);
  dv.setUint32(72, j.bits >>> 0, true);
  dv.setUint32(76, j.nonce >>> 0, true);
  return { hash: j.hash, cab };
}

async function consultarExplorador(at, fetchFn, ex, powMinimo) {
    try {
      let hash, cab;
      if (ex.tipo === "blockcypher") {
        let j;
        try { j = JSON.parse(await traerTexto(fetchFn, `${ex.base}/blocks/${at.altura}?limit=1`)); } catch (e) {
          if (e instanceof SyntaxError) throw new Error("respuesta rara");
          throw e;
        }
        ({ hash, cab } = cabeceraDeCampos(j, at.altura));
      } else {
        hash = await traerTexto(fetchFn, `${ex.base}/block-height/${at.altura}`);
        if (!/^[0-9a-f]{64}$/.test(hash)) throw new Error("respuesta rara");
        cab = hexABytes(await traerTexto(fetchFn, `${ex.base}/block/${hash}/header`));
      }
      if (cab.length !== 80) throw new Error("cabecera de largo raro");
      const h2 = (await sha256(await sha256(cab))).reverse();
      if (bytesAHex(h2) !== hash) throw new Error("la cabecera no es la del bloque");
      const ceros = await trabajoDeCabecera(cab);
      if (ceros === null || ceros < powMinimo) throw new Error("la cabecera no tiene la prueba de trabajo de un bloque real");
      const raiz = cab.slice(36, 68);
      const t = cab[68] | (cab[69] << 8) | (cab[70] << 16) | (cab[71] * 2 ** 24);
      return { explorador: ex.nombre, ok: iguales(raiz, at.mensaje),
               bloque: hash, ms: t * 1000, hora_utc: new Date(t * 1000).toISOString() };
    } catch (e) {
      return { explorador: ex.nombre, ok: null, error: String(e.message || e) };
    }
}

// Los exploradores se consultan a la vez (23.27-A) y el resultado sale en el
// orden de la lista, no en el de llegada. 23.31-A: no se espera al ultimo si
// ya confirmaron dos; se le dan GRACIA_MS mas y despues se decide con lo que
// hay. El que no llego queda como "no se pudo consultar", nunca como "ok".
function comprobarEnBloque(at, fetchFn, exploradores, powMinimo) {
  const quorum = Math.min(CONFIRMAN, exploradores.length);
  return new Promise((resolver) => {
    const res = new Array(exploradores.length).fill(null);
    let listos = 0, gracia = null, terminado = false;
    const cerrar = () => {
      if (terminado) return;
      terminado = true;
      if (gracia) clearTimeout(gracia);
      resolver(res.map((r, i) => r || { explorador: exploradores[i].nombre, ok: null,
        error: "no contestó a tiempo; ya habían confirmado otros dos" }));
    };
    exploradores.forEach((ex, i) => {
      // Auditoria 15 (m1): consultarExplorador no rechaza, pero si algun dia
      // lo hiciera, el explorador queda "no se pudo consultar" y la
      // comprobacion no se cuelga.
      consultarExplorador(at, fetchFn, ex, powMinimo)
        .catch((e) => ({ explorador: ex.nombre, ok: null, error: String((e && e.message) || e) }))
        .then((r) => {
        if (terminado) return;
        res[i] = r;
        listos += 1;
        if (listos === exploradores.length) return cerrar();
        if (!gracia && res.filter((x) => x && x.ok === true).length >= quorum) gracia = setTimeout(cerrar, GRACIA_MS);
      });
    });
    if (!exploradores.length) cerrar();
  });
}

// "A", "A y B", "A, B y C".
function enLista(nombres) {
  return nombres.length < 2 ? nombres.join("") : `${nombres.slice(0, -1).join(", ")} y ${nombres[nombres.length - 1]}`;
}

// ---------------------------------------------------------------------------
// La verificacion
// ---------------------------------------------------------------------------

function control(lista, rotulo, nombre, estado, texto, detalle = "") {
  lista.push({ rotulo, nombre, estado, texto, detalle });
  return estado === "ok";
}

async function verificarCaptura(cap, prueba, hoja, opciones, controles) {
  const R = cap.rotulo;
  if (!prueba || typeof prueba !== "object") {
    control(controles, R, "paquete", "falla", "El paquete no trae la prueba de esta captura.");
    return;
  }

  // 1. el archivo
  let gz;
  try {
    gz = base64ABytes(prueba.objeto?.gz_base64, MAX_GZ);
  } catch (e) {
    control(controles, R, "archivo", "falla", "El archivo del paquete no se pudo leer.", String(e.message || e));
    return;
  }
  const shaObj = await sha256Hex(gz);
  if (!control(controles, R, "archivo", shaObj === cap.sha256_objeto && prueba.objeto.clave === cap.objeto ? "ok" : "falla",
    shaObj === cap.sha256_objeto ? "El archivo es el mismo que Guarismo capturó ese día."
      : "El archivo del paquete NO es el que cita la hoja.",
    `${cap.objeto} · sha256 ${shaObj}`)) return;

  // 2. el valor adentro
  try {
    const lineas = dec.decode(await gunzip(gz)).split("\n").filter((l) => l.trim());
    const serie = hoja.pedido.serie;
    const filas = lineas.map((l) => JSON.parse(l));
    const candidatas = lineas.filter((l, i) => filas[i].serie === serie && !filas[i]._manifiesto);
    if (candidatas.length !== 1) throw new Error(`hay ${candidatas.length} lineas con la serie ${serie}`);
    const linea = candidatas[0];
    const fila = JSON.parse(linea);
    if (!Array.isArray(fila.puntos) || !fila.puntos.length) throw new Error(`la linea de ${serie} no trae puntos`);
    const compacto = puntosCompactos(tramoPuntos(linea));
    const huella = await sha256Texto(compacto);
    const puntos = puntosComoTexto(compacto);
    const problemas = [];
    if (huella !== fila.sha256_puntos) problemas.push("la huella de la linea no coincide con sus puntos");
    if (huella !== cap.huella_serie) problemas.push("la huella no es la que cita la hoja");
    if (puntos.length !== cap.puntos_serie || puntos.length !== fila.puntos.length || puntos.length !== fila.n) problemas.push("la cantidad de puntos no coincide");
    if (new Set(puntos.map((p) => p[0])).size !== puntos.length) problemas.push("hay periodos repetidos en la serie");
    for (const [campoFila, deHoja] of [["fuente", "fuente_declarada"], ["descripcion", "descripcion"], ["unidades", "unidades"], ["frecuencia", "frecuencia"], ["id", "id_serie"]]) {
      if ((fila[campoFila] ?? null) !== (cap[deHoja] ?? null)) problemas.push(`el campo ${campoFila} no es el que cita la hoja`);
    }
    const periodo = hoja.pedido.periodo;
    const punto = puntos.find((p) => p[0] === periodo);
    if (cap.resultado === "VALOR") {
      const leido = punto ? punto[1] : "(no esta)";
      if (!punto || punto[1] !== cap.valor) problemas.push(`para ${periodo} el archivo dice ${leido} y la hoja ${cap.valor}`);
    } else if (cap.resultado === "VACIO") {
      if (!punto || punto[1] !== "null") problemas.push(`para ${periodo} el archivo no dice "sin valor"`);
    } else if (punto) {
      problemas.push(`el archivo SI incluye ${periodo} y la hoja dice que no`);
    }
    if (puntos.length && (puntos[0][0] !== cap.serie_desde || puntos[puntos.length - 1][0] !== cap.serie_hasta)) problemas.push("el rango de la serie no coincide");
    if (!control(controles, R, "valor", problemas.length ? "falla" : "ok",
      problemas.length ? "El valor de la hoja NO coincide con el archivo." : "El valor está en el archivo, tal cual figura en la hoja.",
      problemas.length ? problemas.join("; ") : `${serie} · ${periodo} → ${cap.resultado === "VALOR" ? cap.valor : cap.resultado} · huella ${huella}`)) return;
  } catch (e) {
    control(controles, R, "valor", "falla", "No se pudo leer el valor dentro del archivo.", String(e.message || e));
    return;
  }

  // 3. el anclaje, y la hora de subida que registro
  const pasos = Array.isArray(prueba.cadena?.pasos) ? prueba.cadena.pasos : [];
  const anc = pasos.find((p) => p && p.clave === cap.anclaje);
  let entrada = null;
  try {
    if (anc) for (const o of JSON.parse(anc.texto).objetos || []) if (o.clave === cap.objeto) entrada = o;
  } catch { entrada = null; }
  if (!control(controles, R, "anclaje", entrada && entrada.sha256 === cap.sha256_objeto ? "ok" : "falla",
    entrada && entrada.sha256 === cap.sha256_objeto ? "El archivo quedó registrado en el anclaje de ese día."
      : "El anclaje NO lista este archivo con su huella.",
    cap.anclaje || "(sin anclaje)")) return;
  const captura = horaDelObjeto(cap.objeto);
  const subida = Date.parse(entrada.last_modified);
  const dif = subida - captura.ms;
  if (!control(controles, R, "hora", Number.isFinite(dif) && dif >= -SUBIDA_ANTES_MS && dif <= SUBIDA_DESPUES_MS ? "ok" : "falla",
    Number.isFinite(dif) && dif >= -SUBIDA_ANTES_MS && dif <= SUBIDA_DESPUES_MS
      ? "La fecha y hora de la captura coinciden con las que quedaron registradas en el anclaje."
      : "La fecha y hora de la captura NO coinciden con las registradas en el anclaje.",
    `captura ${captura.utc} · subida ${entrada.last_modified}`)) return;

  // 4. la cadena hasta la cabeza del sello
  const dia_ = cap.dia_de_sello;
  const archivoSello = `sellos/${dia_}.json`;
  let textoSello, sello;
  try {
    textoSello = prueba.sello?.json;
    if (typeof textoSello !== "string") throw new Error("sin sello");
    sello = JSON.parse(textoSello);
  } catch (e) {
    control(controles, R, "cadena", "falla", "El paquete no trae el sello diario de esta captura.", String(e.message || e));
    return;
  }
  const cab = sello?.cabezas?.boveda;
  const fin = await encadenar(prueba.cadena?.previo ?? null, pasos);
  const selloOk = typeof dia_ === "string" && /^\d{4}-\d{2}-\d{2}$/.test(dia_) && prueba.sello.dia === dia_
    && prueba.sello.archivo === archivoSello && sello.fecha === dia_;
  const cadenaOk = Boolean(cab) && fin === cab.hash_cadena && selloOk;
  if (!control(controles, R, "cadena", cadenaOk ? "ok" : "falla",
    cadenaOk ? `El anclaje está en la cadena que cierra el sello diario del ${fechaLarga(dia_)} (fecha UTC).`
      : "La cadena recalculada NO llega al sello que cita la hoja.",
    `${pasos.length} anclaje(s) · cabeza ${fin}`)) return;

  // 5 y 6. el sello publicado y Bitcoin
  await verificarSello(R, { textoSello, ots: prueba.sello.ots_base64, archivoSello, primero: captura, ultimo: captura }, opciones, controles);
}

// Los pasos 5 y 6: lo unico que se consulta afuera. primero y ultimo: la hora
// del archivo mas viejo y la del mas nuevo de los que se apoyan en este sello.
async function verificarSello(R, { textoSello, ots, archivoSello, primero, ultimo, indec = false }, opciones, controles) {
  const { fetchFn, exploradores, powMinimo } = opciones;
  // 5. el sello publicado: lo que dice que el sello es DE GUARISMO
  avisar(opciones, "Consultando el sello publicado en el repositorio público de Guarismo…");
  let publico = null;
  try {
    publico = await traerTexto(fetchFn, REPO_RAW + archivoSello);
  } catch (e) {
    if (e.status === 404) {
      control(controles, R, "publicado", "falla",
        "El sello del paquete NO está publicado en el repositorio de Guarismo.", REPO_RAW + archivoSello);
      return;
    }
    control(controles, R, "publicado", "no_consultado",
      "No se pudo consultar el repositorio público de Guarismo. Sin esa consulta no se puede saber si el sello es de Guarismo.",
      String(e.message || e));
  }
  if (publico !== null) {
    if (!control(controles, R, "publicado", publico === textoSello.trim() ? "ok" : "falla",
      publico === textoSello.trim() ? "El sello del paquete es el mismo que está publicado." : "El sello del paquete NO es el publicado.",
      REPO_RAW + archivoSello)) return;
  }

  // 6. Bitcoin
  const digestSello = await sha256Hex(enc.encode(textoSello));
  let leido;
  try {
    leido = await leerOts(base64ABytes(ots, MAX_OTS));
  } catch (e) {
    control(controles, R, "bitcoin", "falla", "El archivo de sello en Bitcoin (.ots) no se pudo leer.", String(e.message || e));
    return;
  }
  // Un sello recien hecho viaja con su .ots pendiente; el publicado se completa
  // horas despues. Si el publico prueba el MISMO archivo y trae Bitcoin, se usa.
  if (!leido.atestaciones.some((a) => a.tag === TAG_BITCOIN) && publico !== null) {
    try {
      const r = await traer(fetchFn, REPO_RAW + archivoSello + ".ots");
      if (r.ok) {
        const otro = await leerOts(new Uint8Array(await r.arrayBuffer()));
        if (otro.digest === leido.digest && otro.atestaciones.some((a) => a.tag === TAG_BITCOIN)) leido = otro;
      }
    } catch { /* se sigue con el del paquete */ }
  }
  if (leido.digest !== digestSello) {
    control(controles, R, "bitcoin", "falla", "El .ots NO prueba este archivo de sello.", `.ots ${leido.digest} · sello ${digestSello}`);
    return;
  }
  // Auditoria 6: la atestacion del bloque MAS VIEJO primero (un .ots trae una
  // por calendario: el sello 2026-10-21 trae 972434, 972423, 972410 y 972412,
  // en ese orden). "Existia el ..." vale desde el primer bloque que lo prueba,
  // y asi la fecha informada no depende del orden de los calendarios.
  const btc = leido.atestaciones.filter((a) => a.tag === TAG_BITCOIN).sort((a, b) => a.altura - b.altura);
  if (!btc.length) {
    control(controles, R, "bitcoin", "pendiente",
      "El sello todavía espera su confirmación en Bitcoin, que suele tardar unas horas. Se puede volver a comprobar más tarde.",
      `${leido.atestaciones.length} atestación(es) pendientes`);
    return;
  }
  let unSolo = null;
  const detalles = [];
  for (const at of btc) {
    avisar(opciones, `Consultando el bloque ${at.altura} de Bitcoin en ${enLista(exploradores.map((x) => x.nombre))}…`);
    const res = await comprobarEnBloque(at, fetchFn, exploradores, powMinimo);
    detalles.push(`bloque ${at.altura}: ` + res.map((r) => `${r.explorador} ${r.ok === true ? "ok" : r.ok === false ? "NO" : r.error}`).join(", "));
    const oks = res.filter((r) => r.ok === true);
    if (res.some((r) => r.ok === false) || new Set(oks.map((r) => r.bloque)).size > 1) {
      control(controles, R, "bitcoin", "falla", `El bloque ${at.altura} de Bitcoin NO contiene este sello.`, detalles.join(" · "));
      return;
    }
    if (oks.length && oks[0].ms + TOLERANCIA_BLOQUE_MS < ultimo.ms) {
      control(controles, R, "bitcoin", "falla", indec
        ? `El bloque ${at.altura} de Bitcoin es anterior a lo que este sello dice incluir.`
        : `El bloque ${at.altura} de Bitcoin es anterior a la captura: el sello no puede incluirla.`, detalles.join(" · "));
      return;
    }
    if (oks.length >= Math.min(CONFIRMAN, exploradores.length)) {
      control(controles, R, "bitcoin", "ok",
        `El sello está en el bloque ${at.altura} de Bitcoin, del ${fechaLarga(oks[0].hora_utc)} (fecha UTC), según ${enLista(oks.map((r) => r.explorador))}.`,
        detalles.join(" · "));
      // 23.20-A (M6): las capturas de la genesis (1-sep a 14-oct-2026) se
      // sellaron todas juntas despues. Bitcoin prueba el dia del bloque; el dia
      // de la captura lo respalda la hora de subida a R2 (control "hora").
      if (oks[0].ms - primero.ms > DIAS_GENESIS_MS) {
        control(controles, R, "genesis", "info",
          indec ? `Bitcoin prueba que lo que incluye este sello ya existía el ${fechaLarga(oks[0].hora_utc)} (fecha UTC). Las fechas de la hoja anteriores a ese día las registró el servicio de almacenamiento al recibir los archivos; no las prueba Bitcoin.`
            : `Bitcoin prueba que el archivo ya existía el ${fechaLarga(oks[0].hora_utc)} (fecha UTC). La fecha de la captura, anterior, la registró el servicio de almacenamiento al recibir el archivo; esa fecha no la prueba Bitcoin.`,
          `${indec ? "archivo" : "captura"} ${primero.utc} · bloque ${oks[0].hora_utc}`);
      }
      return;
    }
    if (oks.length && !unSolo) unSolo = { at, ex: oks[0].explorador };
  }
  control(controles, R, "bitcoin", "no_consultado",
    unSolo
      ? `El sello figura en el bloque ${unSolo.at.altura} de Bitcoin según ${unSolo.ex}, pero no se pudo confirmar con un segundo explorador desde este navegador.`
      : "No se pudo consultar ningún explorador de Bitcoin desde este navegador. La prueba está completa en el paquete; falta solo esa consulta.",
    detalles.join(" · "));
}

// ---------------------------------------------------------------------------
// Las capturas del Excel del INDEC: guarismo.paquete/2
// ---------------------------------------------------------------------------

// Que archivos y que sellos necesita esta hoja. El paquete tiene que traer
// esos y ninguno mas: lo que ninguna captura usa no se comprueba, y entonces
// no puede viajar adentro de un paquete "comprobado".
// Entre dos sellos hay un anclaje por noche: 400 es mas de un año sin sellar.
const MAX_PASOS = 400;
function controlarPaquete2(paquete, caps) {
  const objeto = (x) => x && typeof x === "object" && !Array.isArray(x);
  const mismas = (o, claves, que) => {
    if (!objeto(o)) throw new Error(`el paquete no trae ${que}`);
    const hay_ = Object.keys(o), van = new Set(claves);
    if (hay_.length !== van.size || hay_.some((k) => !van.has(k))) throw new Error(`el paquete no trae exactamente ${que} que usa la hoja`);
  };
  mismas(paquete, ["esquema", "hoja", "hoja_sha256", "archivos", "sellos"], "los campos");
  mismas(paquete.archivos, caps.flatMap((c) => [c.objeto, c.registro.objeto]), "los archivos");
  mismas(paquete.sellos, caps.flatMap((c) => [String(c.planilla.dia_de_sello), String(c.registro.dia_de_sello)]), "los sellos");
  for (const [d, s] of Object.entries(paquete.sellos)) {
    mismas(s, ["dia", "archivo", "json", "ots_base64", "cadena"], `los campos del sello del ${d}`);
    mismas(s.cadena, ["previo", "pasos"], `la cadena del sello del ${d}`);
    const pasos = s.cadena.pasos;
    if (!Array.isArray(pasos) || pasos.length > MAX_PASOS) throw new Error(`la cadena del sello del ${d} no tiene la forma conocida`);
    if (![s.json, s.ots_base64].every(esTexto) || !(s.cadena.previo === null || esTexto(s.cadena.previo))) throw new Error(`el sello del ${d} no tiene la forma conocida`);
    for (const p of pasos) {
      mismas(p, ["clave", "texto"], `los campos de cada anclaje del sello del ${d}`);
      if (!esTexto(p.clave) || !esTexto(p.texto)) throw new Error(`un anclaje del sello del ${d} no es texto`);
    }
  }
}

// Anclaje, hora de subida y cadena de uno de los dos archivos de la captura.
async function verificarAnclado(R, x, sello, finDe, controles) {
  const pasos = sello.cadena.pasos;
  const anc = pasos.find((p) => p && p.clave === x.anclaje);
  let entradas = [];
  try { if (anc) entradas = (JSON.parse(anc.texto).objetos || []).filter((o) => o.clave === x.clave); } catch { entradas = []; }
  const mal = (nombre, texto, detalle) => control(controles, R, `${x.que}_${nombre}`, "falla", texto, detalle);
  if (entradas.length !== 1 || entradas[0].sha256 !== x.sha) return mal("anclaje", `El anclaje NO lista ${x.el} con su huella.`, x.anclaje || "(sin anclaje)");
  const subida = Date.parse(entradas[0].last_modified), horas = `${x.desde.utc} · subida ${entradas[0].last_modified}`;
  if (!(subida >= x.desde.ms - SUBIDA_ANTES_MS && subida <= x.desde.ms + MAX_CORRIDA_MS)) return mal("hora", `${x.hora} NO son compatibles con la hora de subida que registró el anclaje.`, horas);
  let js = null;
  try { js = JSON.parse(sello.json); } catch { js = null; }
  const cab = js?.cabezas?.boveda, fin = await finDe(x.dia);
  const cadena = `${pasos.length} anclaje(s) · cabeza ${fin}`;
  if (!cab || fin !== cab.hash_cadena || js.fecha !== x.dia || sello.dia !== x.dia || sello.archivo !== `sellos/${x.dia}.json`) {
    return mal("cadena", "La cadena recalculada NO llega al sello que cita la hoja.", cadena);
  }
  control(controles, R, `${x.que}_anclaje`, "ok",
    `${x.El} figura, con su huella, en la cadena que cierra el sello diario del ${fechaLarga(x.dia)} (fecha UTC).`, `${x.anclaje} · ${cadena}`);
  return control(controles, R, `${x.que}_hora`, "ok", `${x.hora} son compatibles con la hora de subida que registró el anclaje.`, horas);
}

// Devuelve lo que falta probar afuera: [{ dia, ms, utc }], un sello por archivo.
async function verificarCapturaIndec(cap, paquete, hoja, finDe, controles) {
  const R = cap.rotulo, g = cap.registro, serie = hoja.pedido.serie, periodo = hoja.pedido.periodo;
  const abrir = async (clave, huella, nombre, si, no) => {
    let b;
    try { b = base64ABytes(paquete.archivos[clave], MAX_GZ); } catch (e) {
      control(controles, R, nombre, "falla", no, String(e.message || e));
      return null;
    }
    const s = await sha256Hex(b);
    return control(controles, R, nombre, s === huella ? "ok" : "falla", s === huella ? si : no, `${clave} · sha256 ${s}`) ? b : null;
  };

  // 1. la planilla, y el valor adentro
  const planilla = await abrir(cap.objeto, cap.sha256_objeto, "archivo",
    "La planilla del paquete es la que cita la hoja.", "La planilla del paquete NO es la que cita la hoja.");
  if (!planilla) return [];
  try {
    const puntos = puntosDePlanilla(planilla, serie);
    const huella = await sha256Texto("[" + puntos.map(([p, v]) => `["${p}",${v}]`).join(",") + "]");
    const problemas = [];
    if (huella !== cap.huella_serie) problemas.push("la huella de la serie no es la que cita la hoja");
    if (puntos.length !== cap.puntos_serie) problemas.push("la cantidad de puntos no coincide");
    if (puntos[0][0] !== cap.serie_desde || puntos[puntos.length - 1][0] !== cap.serie_hasta) problemas.push("el rango de la serie no coincide");
    const punto = puntos.find((p) => p[0] === periodo);
    if (cap.resultado === "VALOR") {
      if (!punto || punto[1] !== cap.valor) problemas.push(`para ${periodo} la planilla dice ${punto ? punto[1] : "(no esta)"} y la hoja ${cap.valor}`);
    } else if (punto) problemas.push(`la planilla SI incluye ${periodo} y la hoja dice que no`);
    const bien = cap.resultado === "VALOR" ? "El valor está en la planilla, tal cual figura en la hoja."
      : "La planilla no incluye ese período, como dice la hoja.";
    if (!control(controles, R, "valor", problemas.length ? "falla" : "ok",
      problemas.length ? "Lo que dice la hoja NO coincide con la planilla." : bien,
      problemas.length ? problemas.join("; ") : `${serie} · ${periodo} → ${cap.valor ?? cap.resultado} · huella ${huella}`)) return [];
  } catch (e) {
    control(controles, R, "valor", "falla", "No se pudo leer el valor dentro de la planilla.", String(e.message || e));
    return [];
  }

  // 2. el registro de la descarga, y lo que dice adentro
  const registro = await abrir(g.objeto, g.sha256_objeto, "registro",
    "El registro de la descarga que trae el paquete es el que cita la hoja.", "El registro del paquete NO es el que cita la hoja.");
  if (!registro) return [];
  const hp = nombrada(NOMBRE_PLANILLA, cap.objeto, "la planilla"), hg = nombrada(NOMBRE_REGISTRO, g.objeto, "el registro");
  const problemas = [];
  try {
    // isoformat de Python: "+00:00" en vez de "Z"
    const enUtc = (t) => horaUtc(esTexto(t) ? t.replace(/\+00:00$/, "Z") : t, "la hora").utc;
    const man = JSON.parse(dec.decode(registro));
    const filas = man.entradas.filter((e) => e.archivo === PLANILLA.archivo);
    if (filas.length !== 1) throw new Error(`el registro trae ${filas.length} entradas de la planilla`);
    const f = filas[0];
    if (enUtc(man.capturado_utc) !== hg.utc) problemas.push("su hora no es la de su nombre");
    if (f.error) problemas.push("dice que la descarga fallo");
    if (f.url !== g.url) problemas.push("dice otra direccion");
    // Si el sitio redirigio la descarga, boveda_indec.py anota adonde llego.
    if (f.url_final !== undefined && !/^https?:\/\/([\w-]+\.)*indec\.gob\.ar\//.test(esTexto(f.url_final) ? f.url_final : "")) problemas.push("dice que la descarga termino en otro sitio");
    if (f.sha256 !== cap.sha256_objeto) problemas.push("dice otra huella de la planilla");
    if (f.objeto !== cap.objeto) problemas.push("nombra otra planilla guardada");
    if (f.cambio !== cap.planilla.guardada_en_esta_captura) problemas.push("no coincide si la planilla se guardo en esa captura");
    if (enUtc(f.capturado_utc) !== cap.capturado_utc) problemas.push("dice otra hora de captura");
  } catch (e) { problemas.push(String(e.message || e)); }
  if (!control(controles, R, "registro_dice", problemas.length ? "falla" : "ok",
    problemas.length ? "El registro de la descarga NO dice lo mismo que la hoja."
      : "El registro dice la misma dirección, fecha y hora de descarga que la hoja, y nombra esa planilla.",
    problemas.length ? problemas.join("; ") : `${g.url} · ${cap.capturado_utc}`)) return [];

  // 3. cada archivo, en su anclaje y en su cadena
  const salida = [];
  for (const x of [
    { que: "planilla", El: "La planilla", el: "la planilla", hora: "La fecha y hora en que se guardó la planilla",
      clave: cap.objeto, sha: cap.sha256_objeto, anclaje: cap.planilla.anclaje, dia: cap.planilla.dia_de_sello, desde: hp },
    { que: "registro", El: "El registro de la descarga", el: "el registro de la descarga", hora: "La fecha y hora del registro",
      clave: g.objeto, sha: g.sha256_objeto, anclaje: g.anclaje, dia: g.dia_de_sello, desde: hg },
  ]) {
    if (!await verificarAnclado(R, x, paquete.sellos[x.dia], finDe, controles)) return [];
    salida.push({ dia: x.dia, ms: x.desde.ms, utc: x.desde.utc });
  }
  return salida;
}

// Cada sello se comprueba afuera una sola vez, aunque lo usen varios archivos.
async function verificarCapturasIndec(paquete, esperada, opciones, controles) {
  const con = esperada.capturas.filter((c) => RESULTADOS_CON.has(c.resultado));
  controlarPaquete2(paquete, con);
  const cadenas = new Map(), sellados = []; // cada cadena se calcula una sola vez
  const finDe = (d) => {
    if (!cadenas.has(d)) cadenas.set(d, encadenar(paquete.sellos[d].cadena.previo, paquete.sellos[d].cadena.pasos));
    return cadenas.get(d);
  };
  for (const cap of con) sellados.push(...await verificarCapturaIndec(cap, paquete, esperada, finDe, controles));
  for (const d of [...new Set(sellados.map((x) => x.dia))].sort()) {
    const suyos = sellados.filter((x) => x.dia === d).sort((a, b) => a.ms - b.ms);
    const s = paquete.sellos[d];
    await verificarSello(`sello ${d}`, { textoSello: s.json, ots: s.ots_base64, archivoSello: `sellos/${d}.json`,
      primero: suyos[0], ultimo: suyos[suyos.length - 1], indec: true }, opciones, controles);
  }
}

// paquete: el objeto JSON de motor/paquete.py. opciones.shaEsperado: el que
// trae el QR (si lo trae). Devuelve { veredicto, hoja, controles }.
export async function verificarPaquete(paquete, opciones = {}) {
  const op = {
    fetchFn: conTiempoMaximo(opciones.fetchFn || globalThis.fetch?.bind(globalThis),
      Number.isFinite(opciones.tiempoMaximoMs) ? opciones.tiempoMaximoMs : TIEMPO_MAXIMO_MS),
    avance: opciones.avance,
    exploradores: opciones.exploradores || EXPLORADORES,
    powMinimo: Number.isInteger(opciones.powMinimoBits) ? opciones.powMinimoBits : POW_MINIMO_BITS,
  };
  const controles = [];
  let hoja = null;
  try {
    if (!paquete || !ESQUEMAS.includes(paquete.esquema) || typeof paquete.hoja !== "string") throw new Error(`no es un paquete de Guarismo (${ESQUEMAS.join(" o ")})`);
    const shaHoja = await sha256Texto(paquete.hoja);
    const esperado = opciones.shaEsperado ? String(opciones.shaEsperado).toLowerCase() : null;
    const okHoja = shaHoja === paquete.hoja_sha256 && (!esperado || esperado === shaHoja);
    control(controles, "hoja", "hoja", okHoja ? "ok" : "falla",
      okHoja ? (esperado ? "La hoja es la que indica el código QR: su huella coincide." : "La hoja coincide con la huella que trae el paquete.")
        : "La hoja NO coincide con su huella.",
      `sha256 ${shaHoja}` + (esperado && esperado !== shaHoja ? ` · el QR dice ${esperado}` : ""));
    const leida = JSON.parse(paquete.hoja);
    let esperada;
    try {
      esperada = hojaEsperada(leida);
    } catch (e) {
      control(controles, "hoja", "texto", "falla", "La hoja NO tiene la forma de una hoja de Guarismo.", String(e.message || e));
      throw Object.assign(new Error("hoja"), { yaContado: true });
    }
    const textoOk = canonPython(esperada) === paquete.hoja;
    control(controles, "hoja", "texto", textoOk ? "ok" : "falla",
      textoOk ? "El texto de la hoja es el que Guarismo arma con estos datos." : "El texto o los datos de la hoja NO son los que Guarismo arma con estos datos.",
      textoOk ? `${leida.plantilla}` : `difiere en: ${dondeDifieren(leida, esperada)}`);
    hoja = leida;
    if (okHoja && textoOk) {
      // 23.20-A (M4): sin el QR, lo que se comprueba son los datos; que la hoja
      // la haya emitido Guarismo lo confirma su numero de registro (pieza 7).
      if (!esperado) {
        control(controles, "hoja", "emision", "info",
          "Se comprobaron los datos de la hoja. Con el paquete solo no se puede saber si esta hoja la entregó Guarismo.");
      }
      const indec = esperada.plantilla === PLANTILLA_INDEC;
      if (indec !== (paquete.esquema === "guarismo.paquete/2")) throw new Error("el paquete no es del tipo que corresponde a esta hoja");
      for (const cap of esperada.capturas) {
        if (RESULTADOS_SIN.has(cap.resultado)) {
          control(controles, cap.rotulo, "sin_captura", "no_comprobable",
            "Que ese día no hubo una captura válida no se puede comprobar con el paquete: la ventanilla comprueba capturas que existen.");
          continue;
        }
        if (indec) continue; // van juntas, abajo: comparten archivos y sellos
        const prueba = (Array.isArray(paquete.capturas) ? paquete.capturas : []).find((p) => p && p.rotulo === cap.rotulo);
        await verificarCaptura(cap, prueba, esperada, op, controles);
      }
      if (indec) await verificarCapturasIndec(paquete, esperada, op, controles);
    }
  } catch (e) {
    if (!e.yaContado) control(controles, "paquete", "paquete", "falla", "El paquete no se pudo leer.", String(e.message || e));
  }
  // "info" no suma ni resta: es una aclaracion, no un control.
  const estados = controles.map((c) => c.estado).filter((s) => s !== "info");
  const veredicto = estados.includes("falla") ? "NO_COMPROBADA"
    : estados.includes("no_comprobable") ? "PARCIAL"
    : estados.includes("no_consultado") ? "INCOMPLETA"
    : estados.includes("pendiente") ? "PENDIENTE"
    : estados.length && estados.every((s) => s === "ok") ? "COMPROBADA" : "NO_COMPROBADA";
  return { version: VERSION, veredicto, hoja, controles };
}
