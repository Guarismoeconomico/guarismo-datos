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
// La hoja de "primera version" (guarismo.hoja/2, 23-dic-2026) viaja en el mismo
// guarismo.paquete/2 y se comprueba con las mismas piezas. De cada captura que
// la hoja nombra: que cada mes figura en su planilla con ese valor, que en la
// planilla de la captura anterior no figura, y que cada punto del grafico es
// el de su planilla. El eje del grafico se recalcula con la regla fija.
// LA PRUEBA DE CONTINUIDAD de esa hoja (23.88-A; 23.89-A y 23.92-A, del
// 23-dic-2026). Con capturas verdaderas, salteando las del medio, se arma una
// hoja falsa que cierra captura por captura (medido el 23-dic-2026). Por eso,
// de cada mes con primera version se comprueba ademas:
//   · CONTINUIDAD: que entre sus dos capturas no hubo otra. La planilla de la
//     captura en la que el mes figura se tuvo que guardar en esa captura (si
//     ya estaba guardada, falla). Los anclajes que van del que lista el
//     registro de la captura anterior al que lista el de la primera, y los que
//     siguen hasta cubrir 6 horas mas (una corrida que arranco antes pudo
//     subir su registro despues), tienen que venir en el paquete y seguidos:
//     cada cadena arranca donde cerro la del sello anterior, y cada anclaje,
//     donde termino el anterior. El anclaje anterior al primero tiene que
//     cerrar al menos 15 minutos antes de la captura mas vieja. De cada otro
//     archivo del INDEC que listen se sabe que se bajo entre la hora de su
//     nombre y la de su subida. Otra planilla de la serie que con seguridad
//     cae entre las dos capturas es una falla. Un registro de descarga que
//     puede caer en el medio se abre: otra captura entre las dos es una falla;
//     una descarga fallida, una corrida que no pidio la planilla o una
//     captura de antes o de despues no cambian nada.
//   · HISTORIA (23.91-A): que el mes no figuraba antes. Desde el primer
//     anclaje de la cadena, se lee cada planilla de la serie guardada antes
//     de la captura anterior: el mes no puede figurar en ninguna. Toda
//     captura muestra una planilla guardada, asi que no hacen falta los
//     registros.
//   · del mes que ya estaba en la primera captura, que no hay nada anterior
//     desde el primer anclaje de la cadena y hasta 6 horas despues de ella.
//   · un "ok" vale lo que valen los sellos de esos anclajes: si alguno no se
//     pudo consultar o todavia espera a Bitcoin, queda igual que ese sello.
// Para eso el paquete de esta hoja (motor/paquete.py) trae la cadena de
// anclajes entera, con el sello que la cierra aunque no sea de ninguna
// captura, y, ademas de las capturas, las planillas anteriores y los registros
// del medio (pedidosDeMes). Lo que sobra es una falla: lo que nadie comprueba
// no viaja. Lo que falta, o no se puede descartar, queda "no_comprobable": un
// paquete armado antes del 23.92-A se sigue pudiendo leer, y da PARCIAL.
// Testigo: CADENAENTERA.
// DIFERENCIAS CON EL MOTOR, a proposito (medidas el 23-dic-2026 con el motor de
// verdad sobre archivos simulados):
//   · una planilla guardada SIN registro, anterior a la captura anterior, que
//     ya traia el mes: aca es una falla de la historia. YA ALINEADO: desde el
//     28-dic-2026 motor/primera.py tambien la abre y no entrega el valor
//     (testigo alla: HISTORIASUELTA). Antes no la miraba y emitia la hoja.
//   · un registro con otro nombre que puede caer en el medio: el motor lo
//     ignora; aca queda "no_comprobable".
//   · una captura anterior en la que la serie se achico: el motor no la usa
//     como valida, y aca no se puede saber si lo hizo (depende de las 7
//     capturas previas); si una planilla de antes trae mas meses, la historia
//     queda "no_comprobable".
// LIMITES de esa prueba:
//   · cubre lo que los anclajes listan. Un archivo guardado que ningun anclaje
//     lista no aparece aca (23.66); el motor si lo ve, y no entrega el valor.
//   · un anclaje muestra lo que habia guardado el dia en que se armo. El
//     primero es del 14-oct-2026 y lista todo lo anterior junto: se dice en el
//     control (23.90-A).
//   · supone que una corrida no dura mas de 6 horas (MAX_CORRIDA_MS, el tope
//     de un job de GitHub) y que el reloj del almacen no se aparta mas de 15
//     minutos del de la corrida (SUBIDA_ANTES_MS).
// Un mes sin primera version demostrada, o que no figura, no se puede
// comprobar con el paquete, y el veredicto de esa hoja es, a lo sumo, PARCIAL.
//
// La "HOJA DE VERSIONES CAPTURADAS" (plantilla-versiones-2026-12-31a; 23.116-A
// a 23.120, 23.123-B, 23.124-B y 23.132; testigo VENTANILLAVERSIONES)
// tambien es guarismo.hoja/2 y viaja en un guarismo.paquete/2
// (motor/paquete_ediciones.py). Se rehace entera desde sus datos y se compara
// byte por byte, como las otras. Despues:
//   · de cada captura que la hoja NOMBRA (la primera, la ultima, las que
//     guardaron cada planilla y quien guardo la de la primera columna): la
//     planilla, el valor de cada mes pedido o que no figura, el registro, su
//     anclaje, su cadena y su sello, como en las otras hojas.
//   · de cada captura que la hoja CUENTA (T4): que su registro viene en el
//     paquete, figura con su huella en el anclaje que la hoja cita, se subio a
//     una hora compatible con la de su nombre y dice esa hora, la planilla de
//     su columna y si la guardo. 23.124-B: esos registros no traen un sello
//     propio; quedan cubiertos por el sello siguiente del paquete (el de la
//     captura nombrada siguiente o el de cierre), y un "ok" vale lo que valen
//     esos sellos.
//   · que en el tramo NO HAY OTRAS (T3): desde el primer anclaje de la cadena y
//     hasta 6 horas despues de la ultima captura, los anclajes no listan otra
//     captura de la planilla ni otra planilla guardada de la serie que las que
//     la hoja cuenta o nombra. Las dos reglas (que registros y que planillas
//     caen en el tramo) son las de motor/paquete_ediciones.py, y estan escritas
//     en registrosDelTramo y en sinOtrasEnElTramo. Lo que sobra en el paquete
//     es una falla; lo que falta o no se puede ubicar, "no_comprobable".
//   · si la hoja dice que hay algo guardado que no se puede usar (23.119-B),
//     eso no se puede comprobar con el paquete: el veredicto es PARCIAL.
// LIMITES de esa hoja: los de la prueba de continuidad de arriba, y ademas
//   · que una captura sea "valida" lo decide el motor (motor/indec.py). Aca se
//     comprueba lo que se ve en su registro y en la planilla que nombra; que la
//     serie no se haya achicado contra capturas anteriores al tramo no se ve.
//   · de una planilla que la hoja nombra como algo que no se puede usar viajan
//     el nombre y la huella (en su anclaje), no los bytes.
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

export const VERSION = "ventanilla-2027-01-02e";
// La hoja de "novedades entre dos fechas" (D4) va en su archivo aparte (23.152-A):
// aca solo esta el enganche, en verificarPaquete. Testigo: ENGANCHENOVEDADES.
import { verificarNovedades, ESQUEMA_NOVEDADES } from "./novedades.mjs";
// La copia de un documento (D5), igual: archivo aparte y enganche. Testigo: ENGANCHEDOCUMENTO.
import { verificarDocumento, ESQUEMA_DOCUMENTO } from "./documento.mjs";
// La serie entera a una fecha, igual. Testigo: ENGANCHESERIE.
import { verificarSerie, ESQUEMA_SERIE } from "./serie.mjs";
// La caratula de un conjunto de hojas: su paquete trae otros paquetes. Testigo: ENGANCHECONJUNTO.
import { verificarConjunto, ESQUEMA_CONJUNTO, PAQUETE_CONJUNTO } from "./conjunto.mjs";
// paquete/1: series de datos.gob. paquete/2: series del Excel del INDEC.
const ESQUEMAS = ["guarismo.paquete/1", "guarismo.paquete/2", "guarismo.paquete/3"];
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
// La hoja de "primera version" (motor/hoja_primera.py: guarismo.hoja/2,
// plantilla-primera-2026-12-31a), rehecha desde sus propios datos. Lo que se
// puede deducir se deduce y no se copia: horas, fechas, dias del medio, si la
// ausencia quedo sellada antes, la ventana y el eje del grafico, y todo el texto.
// ---------------------------------------------------------------------------

const HOJA_PRIMERA = "guarismo.hoja/2";
export const PLANTILLA_PRIMERA = "plantilla-primera-2026-12-31a";
const VENTANA_MESES = 24; // motor/primera.py: los meses del grafico
const MAX_DIAS_MEDIO = 3700; // entre la captura anterior y la primera: mas de diez años no es una hoja
const MAX_CIFRAS = 40, MAX_EXPONENTE = 400; // un numero del grafico: los de una planilla traen 17 cifras
const MAX_MESES = 400;    // primera.py pide hasta 36; esto es solo un tope
const LINEA = { indec_emae_original: "la serie original", indec_emae_desest: "la serie desestacionalizada",
  indec_emae_tendencia: "la serie tendencia-ciclo" };
// Los textos fijos de motor/hoja_primera.py, tal cual.
const TXT_P = {
  titulo: "GUARISMO · Hoja de primera versión",
  presenta: "Guarismo guarda copias fechadas de datos que publican otros. No produce esos datos.",
  definicion: "En esta hoja, la primera versión de un mes es el valor que traía la primera captura válida de Guarismo en la que ese mes figura, siempre que en la captura válida anterior todavía no figurara. Si hay algo guardado que no se puede usar para comprobarlo, esta hoja no entrega un valor. No es una afirmación sobre lo primero que publicó el INDEC: pudo haber otra versión entre las dos capturas, o en otra publicación.",
  captura: "Una captura es una bajada de la planilla del INDEC con su fecha y hora. En cada una, Guarismo dejó un registro de la descarga. Si la planilla era distinta de la última guardada, la guardó; si no, comprobó que era idéntica.",
  columnas: ["Mes", "Primera versión capturada", "No figuraba en la captura del", "Figura en la captura del"],
  columnas_sellos: ["Captura", "Planilla", "Sello de la planilla (fecha UTC)", "Sello del registro (fecha UTC)"],
  sin_valor: "esta hoja no entrega un valor",
  sin_sello: "todavía sin sello",
  sello: "Un sello prueba que lo sellado ya existía cuando se selló. La fecha y la hora de cada captura son las que anotó Guarismo en el registro.",
  dibujo: "El gráfico es una ayuda para leer. Lo que se comprueba son los datos de la hoja, no el dibujo.",
  alcance: "Esta hoja dice qué mostraba la serie en las capturas de Guarismo que nombra. No afirma que los valores sean correctos ni explica por qué pueden ser distintos entre una captura y otra.",
};
// Lo que la hoja dice de un mes sin primera version demostrada: una de las
// cuatro frases de hoja_primera._motivo, y ninguna otra.
const F_CAPTURA = `(?:[1-9]|[12]\\d|3[01]) de (?:${MESES.join("|")}) de 2\\d{3} a las (?:[01]\\d|2[0-3]):[0-5]\\d`;
const MOTIVOS = new RegExp("^(?:ninguna captura anterior se puede usar" +
  "|hay una planilla guardada que no tiene registro de la descarga" +
  `|la captura del ${F_CAPTURA}, que (?:no se puede usar, llegaba hasta ese mes o más adelante|está en el medio, no se puede usar)` +
  `|(?:las capturas del ${F_CAPTURA}(?:, del ${F_CAPTURA})? y del ${F_CAPTURA}|[1-9]\\d* capturas, entre la del ${F_CAPTURA} y la del ${F_CAPTURA})` +
  ", que (?:no se pueden usar, llegaban hasta ese mes o más adelante|están en el medio, no se pueden usar))$");

const mesLargo = (p) => periodoLargo(p, "R/P1M");
const numeroMes = (p) => Number(p.slice(0, 4)) * 12 + Number(p.slice(5, 7)) - 1;
const mayuscula = (t) => t[0].toUpperCase() + t.slice(1);
const cubre = (c, p) => c.serie_desde <= p && p <= c.serie_hasta;
const cuando = (c) => `${fechaLarga(c.fecha)} a las ${c.hora_arg}`;

// hoja_primera._meses: "junio y julio de 2026", "diciembre de 2026 y enero de 2027"
function mesesJuntos(periodos) {
  const porAnio = new Map();
  for (const p of periodos) {
    const a = p.slice(0, 4);
    if (!porAnio.has(a)) porAnio.set(a, []);
    porAnio.get(a).push(MESES[Number(p.slice(5, 7)) - 1]);
  }
  const partes = [...porAnio].map(([a, m]) => `${enLista(m)} de ${a}`);
  if (partes.length < 2 || [...porAnio.values()].every((m) => m.length === 1)) return enLista(partes);
  return `${partes.slice(0, -1).join("; ")}${partes.length > 2 ? ";" : ","} y ${partes[partes.length - 1]}`;
}

// hoja_primera._pedidos
function mesesPedidos(periodos) {
  const n = periodos.length;
  if (n > 6 && numeroMes(periodos[n - 1]) - numeroMes(periodos[0]) === n - 1) {
    return `los ${n} meses que van de ${mesLargo(periodos[0])} a ${mesLargo(periodos[n - 1])}`;
  }
  return mesesJuntos(periodos);
}

// Los dias estrictamente entre dos fechas.
function diasEntre(a, b) {
  const [ya, ma, da] = dia(a), [yb, mb, db] = dia(b);
  const fin = Date.UTC(yb, mb - 1, db), out = [];
  for (let t = Date.UTC(ya, ma - 1, da) + 86400000; t < fin; t += 86400000) out.push(new Date(t).toISOString().slice(0, 10));
  return out;
}

// motor/eje.py (23.84-C), paso por paso, con enteros exactos (BigInt). Con los
// numeros comunes de JavaScript el eje sale distinto en algunos casos (medido
// el 23-dic-2026): por eso aca no hay ni un double.
export function ejeDe(textos) {
  const ps = textos.map(partesDecimal);
  if (!ps.length) falta("no hay valores para dibujar");
  if (ps.some((x) => x.dig.length > MAX_CIFRAS || Math.abs(x.exp) > MAX_EXPONENTE)) falta("hay un numero que no es el de una planilla");
  let E1 = ps[0].exp, mayor = ps[0].exp;
  for (const x of ps) { if (x.exp < E1) E1 = x.exp; if (x.exp > mayor) mayor = x.exp; }
  E1 -= 1; // un digito de sobra: el 10% sale exacto
  if (mayor - E1 > MAX_EXPONENTE) falta("valores de magnitudes que no se pueden dibujar juntas");
  const abs = (n) => (n < 0n ? -n : n);
  const piso = (a, b) => { const q = a / b; return a % b !== 0n && a < 0n ? q - 1n : q; }; // b > 0
  const v = ps.map((x) => (x.neg ? -1n : 1n) * BigInt(x.dig) * 10n ** BigInt(x.exp - E1));
  let lo = v[0], hi = v[0];
  for (const x of v) { if (x < lo) lo = x; if (x > hi) hi = x; }
  // eje._elegir: valores que no son todos negativos, en unidades de 10^E1
  const elegir = (lo_, hi_) => {
    const minimo1 = (abs(lo_) > abs(hi_) ? abs(lo_) : abs(hi_)) / 10n;
    const cuenta = hi_ - lo_ > minimo1 ? hi_ - lo_ : minimo1;
    if (cuenta === 0n) return { E: 0, desde: 0n, hasta: 5n, paso: 1n }; // todos los valores son cero
    const e = cuenta.toString().length - 1 + E1; // Decimal.adjusted()
    const E = Math.min(E1, e - 2) - 2, f = 10n ** BigInt(E1 - E); // dos digitos mas: 1/4 y 1/20 salen exactos
    const L = lo_ * f, H = hi_ * f, minimo = minimo1 * f;
    let mejor = null;
    for (let k = e - 2; k < e + 2; k++) {
      for (const m of [1n, 2n, 5n]) {
        const paso = m * 10n ** BigInt(k - E);
        for (let n = 5n; n < 10n; n++) {
          const alto = paso * n;
          if (alto < minimo) continue;
          let desde;
          if (L < 0n) { // de los dos signos: el cero, adentro
            desde = piso(L - alto * 5n / 100n, paso) * paso;
            if (desde + alto < paso) continue;
          } else {
            desde = piso(L - alto / 4n, paso) * paso;
            if (desde < 0n) desde = 0n;
          }
          if (desde + alto < H + alto * 5n / 100n) continue;
          if (mejor === null || alto < mejor.alto || (alto === mejor.alto && n < mejor.n)) mejor = { alto, n, desde, paso };
        }
      }
    }
    if (mejor === null) falta("no hay un eje que cumpla la regla");
    return { E, desde: mejor.desde, hasta: mejor.desde + mejor.alto, paso: mejor.paso };
  };
  let r;
  if (hi <= 0n && lo < 0n) { // todos negativos o cero: la misma regla, espejada
    const x = elegir(-hi, -lo);
    r = { E: x.E, desde: -x.hasta, hasta: -x.desde, paso: x.paso };
  } else r = elegir(lo, hi);
  // eje._texto: sin exponente ni ceros de mas
  const texto = (n) => {
    let s = abs(n).toString();
    if (r.E < 0) {
      s = s.padStart(1 - r.E, "0");
      let fin = s.length; // sin los ceros de mas del final de los decimales
      while (fin > s.length + r.E && s[fin - 1] === "0") fin--;
      s = s.slice(0, s.length + r.E) + (fin > s.length + r.E ? "." + s.slice(s.length + r.E, fin) : "");
    } else if (s !== "0") s += "0".repeat(r.E);
    return (n < 0n && s !== "0" ? "-" : "") + s;
  };
  const lineas = [];
  for (let x = r.desde; x <= r.hasta; x += r.paso) lineas.push(texto(x));
  const cortado = !(r.desde <= 0n && 0n <= r.hasta), desde = texto(r.desde), hasta = texto(r.hasta);
  return { regla: "23.84-C", desde, hasta, paso: texto(r.paso), lineas, cortado,
    frase: !cortado ? null : desde.startsWith("-") ? `El eje termina en ${conComa(hasta)}, no en cero.`
      : `El eje empieza en ${conComa(desde)}, no en cero.` };
}

// Una captura de la hoja, rehecha (hoja_primera._captura). Devuelve tambien
// sus horas en milisegundos, que no van a la hoja.
function capturaPrimera(c, rotulo) {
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
  const los2 = planilla.dia_de_sello !== null && registro.dia_de_sello !== null;
  const ultimo = los2 ? (planilla.dia_de_sello > registro.dia_de_sello ? planilla.dia_de_sello : registro.dia_de_sello) : null;
  // Cuando se armo ese sello: lo dice el sello, y se controla contra el (verificarPrimera).
  const sellado = campo(c, "sellado_utc", rotulo);
  if ((ultimo === null) !== (sellado === null)) falta(`${rotulo}: el sello y su hora no se corresponden`);
  let selloMs = null;
  if (sellado !== null) {
    const m = /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})\+00:00$/.exec(esTexto(sellado) ? sellado : "");
    if (!m) falta(`${rotulo}: la hora del sello tiene una forma desconocida`);
    const t = horaUtc(m[1] + "Z", `${rotulo}: la hora del sello`);
    if (t.utc.slice(0, 10) !== ultimo || t.ms < h.ms) falta(`${rotulo}: la hora del sello no cierra`);
    selloMs = t.ms;
  }
  const desde = campo(c, "serie_desde", rotulo), hasta = campo(c, "serie_hasta", rotulo);
  mesLargo(desde); mesLargo(hasta);
  return { ms: h.ms, selloMs, cap: {
    fecha: h.fecha, hora_arg: h.hora, capturado_arg: h.arg, capturado_utc: h.utc, objeto,
    sha256_objeto: sha(campo(c, "sha256_objeto", rotulo), "sha256_objeto"),
    huella_serie: sha(campo(c, "huella_serie", rotulo), "huella_serie"),
    puntos_serie: entero(campo(c, "puntos_serie", rotulo), `${rotulo}: puntos_serie`, 1),
    serie_desde: desde, serie_hasta: hasta, dia_de_sello: ultimo, sellado_utc: sellado,
    planilla: { ...planilla, guardada_arg: hp.arg, guardada_en_esta_captura: hp.corrida === hg.corrida },
    registro: { ...registro, objeto: g.objeto, url: URL_INDEC, sha256_objeto: sha(campo(g, "sha256_objeto", rotulo), "sha256 del registro") },
  } };
}

// hoja_primera._nota_dias (23.83-A)
function notaDias(dias) {
  if (!dias.length) return null;
  if (dias.length === 1) return `Del ${fechaLarga(dias[0])} no hay ninguna captura válida: Guarismo no puede decir si ese día ya figuraba.`;
  const cuales = dias.length === 2 ? `Del ${fechaLarga(dias[0])} y del ${fechaLarga(dias[1])}`
    : `Desde el ${fechaLarga(dias[0])} hasta el ${fechaLarga(dias[dias.length - 1])}, inclusive,`;
  return `${cuales} no hay ninguna captura válida: Guarismo no puede decir si en esos días ya figuraba.`;
}

// hoja_primera._nota_sello (23.86-A)
function notaSello(p, ca, cb) {
  const misma = ca.fecha === cb.fecha;
  const la = `la captura del ${fechaLarga(ca.fecha)}` + (misma ? ` a las ${ca.hora_arg}` : "");
  const dias = new Set([ca, cb].flatMap((c) => [c.planilla.dia_de_sello, c.registro.dia_de_sello]));
  let que;
  if (ca.dia_de_sello === null) que = `${la} todavía no tiene los dos sellos.`;
  else if (dias.size === 1) que = `las dos capturas tienen sello del mismo día, el ${fechaLarga(ca.dia_de_sello)}, posterior a ambas.`;
  else if (ca.dia_de_sello === cb.dia_de_sello) que = `los sellos de las dos capturas recién se completaron el ${fechaLarga(ca.dia_de_sello)}, después de ambas.`;
  else que = `los sellos de ${la} recién se completaron el ${fechaLarga(ca.dia_de_sello)}, después de la captura en la que el mes figura.`;
  const donde = misma ? `en ${la}` : `el ${fechaLarga(ca.fecha)}`;
  return `${mayuscula(mesLargo(p))}: ${que} Que ese mes todavía no figuraba ${donde} se apoya en el ` +
    "registro de Guarismo, no en un sello anterior a la captura en la que figura.";
}

// hoja_primera._guardada: [dia, hora] en que se guardo la planilla de una captura
function guardada(c, caps) {
  const g = caps.find((x) => x.objeto === c.objeto && x.planilla.guardada_en_esta_captura);
  return g ? [g.fecha, g.hora_arg] : [c.planilla.guardada_arg.slice(0, 10), c.planilla.guardada_arg.slice(11, 16)];
}

// hoja_primera._nota_planillas (23.80-A)
function notaPlanillas(con, caps) {
  if (con.length < 2) return null;
  const por = new Map();
  for (const m of con) {
    const s = caps[m.figura].sha256_objeto;
    if (!por.has(s)) por.set(s, []);
    por.get(s).push(m);
  }
  if (por.size === con.length) return "Cada valor sale de una planilla distinta. Por eso esta hoja no calcula variaciones entre ellos.";
  let que;
  if (por.size === 1) que = "Todos los valores salen de la misma planilla.";
  else {
    const grupos = [...por.values()];
    const juntos = grupos.filter((g) => g.length > 1), solos = grupos.filter((g) => g.length === 1).map((g) => g[0].periodo);
    const cuandos = juntos.map((g) => guardada(caps[g[0].figura], caps));
    const conHora = new Set(cuandos.map((x) => x[0])).size < cuandos.length;
    const partes = [];
    juntos.forEach((g, i) => {
      const el = fechaLarga(cuandos[i][0]) + (conHora ? ` a las ${cuandos[i][1]}` : "");
      const cuales = mesesJuntos(g.map((m) => m.periodo));
      partes.push(partes.length ? `${cuales}, de la guardada el ${el}` : `${cuales} salen de la planilla guardada el ${el}`);
    });
    if (solos.length) partes.push(solos.length === 1 ? `${mesLargo(solos[0])}, de otra` : "los demás, cada uno de una planilla distinta");
    que = mayuscula(partes.join("; ")) + ".";
  }
  return `${que} Esta hoja no calcula variaciones entre ellos.`;
}

// La hoja que arma motor/hoja_primera.py con los datos de esta hoja. Devuelve
// { hoja, ms }: ms son las horas de cada captura, para comparar despues.
export function hojaEsperadaPrimera(h) {
  if (!h || typeof h !== "object" || Array.isArray(h)) falta("la hoja no es un objeto");
  if (h.esquema !== HOJA_PRIMERA) falta("la hoja no tiene el esquema guarismo.hoja/2");
  if (h.plantilla !== PLANTILLA_PRIMERA) falta(`esta ventanilla no conoce la plantilla ${String(h.plantilla).slice(0, 40)}`);
  const pedido = campo(h, "pedido", "la hoja");
  const serie = campo(pedido, "serie", "pedido"), periodos = campo(pedido, "periodos", "pedido");
  if (!esTexto(serie) || !Object.hasOwn(SERIES_INDEC, serie)) falta("esta hoja es solo para las series del Excel del INDEC");
  if (!Array.isArray(periodos) || !periodos.length || periodos.length > MAX_MESES) falta("la hoja no trae sus meses");
  periodos.forEach((p, i) => {
    if (!esTexto(p)) falta("mes con forma desconocida");
    mesLargo(p);
    if (i && !(periodos[i - 1] < p)) falta("los meses se repiten o no estan en orden");
  });
  if (!Array.isArray(h.capturas) || !Array.isArray(h.meses) || h.meses.length !== periodos.length) falta("la hoja no trae un renglon por mes");
  const leidas = h.capturas.map((c) => capturaPrimera(c, `captura del ${String(c && c.capturado_utc).slice(0, 20)}`));
  const caps = leidas.map((x) => x.cap);
  caps.forEach((c, i) => { // en orden, y ninguna repetida (hoja_primera._Capturas)
    const a = i ? caps[i - 1] : null;
    if (a && !(a.capturado_utc < c.capturado_utc || (a.capturado_utc === c.capturado_utc && a.registro.objeto < c.registro.objeto))) falta("las capturas no estan en orden");
  });
  const usadas = new Set();
  const lugar = (m, k) => {
    const n = campo(m, k, "un mes");
    if (!Number.isSafeInteger(n) || n < 0 || n >= caps.length) falta("un mes nombra una captura que no esta en la hoja");
    usadas.add(n);
    return n;
  };
  const meses = h.meses.map((m, i) => {
    const p = periodos[i], res = campo(m, "resultado", p);
    if (campo(m, "periodo", p) !== p) falta("los renglones no son los de los meses pedidos");
    if (res === "PRIMERA") {
      const a = lugar(m, "no_figuraba"), b = lugar(m, "figura"), ca = caps[a], cb = caps[b];
      const valor = campo(m, "valor", p);
      partesDecimal(valor);
      if (!(leidas[a].ms < leidas[b].ms)) falta(`${p}: la anterior no es anterior`);
      if (cubre(ca, p) || !cubre(cb, p)) falta(`${p}: hasta donde llegaba cada planilla no cierra`);
      if (ca.sha256_objeto === cb.sha256_objeto) falta(`${p}: las dos capturas son la misma planilla`);
      if (leidas[b].ms - leidas[a].ms > MAX_DIAS_MEDIO * 86400000) falta(`${p}: las dos capturas estan demasiado lejos`);
      return { periodo: p, resultado: res, valor, no_figuraba: a, figura: b, dias_sin_captura: diasEntre(ca.fecha, cb.fecha),
        ausencia_sellada_antes: leidas[a].selloMs !== null && leidas[a].selloMs < leidas[b].ms };
    }
    if (res === "YA_ESTABA" || res === "NO_DEMOSTRADA") {
      const b = lugar(m, "figura");
      if (!cubre(caps[b], p)) falta(`${p}: la captura en la que figura no cierra`);
      if (res === "YA_ESTABA") return { periodo: p, resultado: res, figura: b };
      const motivo = campo(m, "motivo", p);
      if (!esTexto(motivo) || !MOTIVOS.test(motivo)) falta(`${p}: motivo desconocido`);
      return { periodo: p, resultado: res, figura: b, motivo };
    }
    if (res !== "NO_FIGURA") falta(`${p}: resultado desconocido`);
    const ultima = campo(m, "ultima_captura", p);
    dia(ultima, "ultima captura");
    if (caps.some((c) => c.fecha > ultima)) falta(`${p}: la ultima captura no es la ultima`);
    return { periodo: p, resultado: res, ultima_captura: ultima };
  });
  if (usadas.size !== caps.length) falta("la hoja trae una captura que ningun mes usa");
  // hoja_primera._cruces: una misma planilla dice lo mismo en todas las capturas
  // que la nombran, la guardo una sola, y un mismo sello tiene una sola hora.
  const porObjeto = new Map(), porHuella = new Map(), porSello = new Map(), guardaron = new Set();
  const unico = (mapa, k, v, que) => { if (!mapa.has(k)) mapa.set(k, v); else if (mapa.get(k) !== v) falta(que); };
  for (const c of caps) {
    const contenido = canonPython([c.sha256_objeto, c.huella_serie, c.puntos_serie, c.serie_desde, c.serie_hasta]);
    const { guardada_en_esta_captura: guardo, ...prueba } = c.planilla;
    unico(porObjeto, c.objeto, contenido + canonPython(prueba), "una misma planilla con datos distintos en dos capturas");
    unico(porHuella, c.sha256_objeto, contenido, "una misma planilla con datos distintos en dos capturas");
    if (guardo) { if (guardaron.has(c.objeto)) falta("dos capturas dicen haber guardado la misma planilla"); guardaron.add(c.objeto); }
    if (c.puntos_serie !== numeroMes(c.serie_hasta) - numeroMes(c.serie_desde) + 1) falta("la cantidad de meses de una planilla no cierra");
    if (c.dia_de_sello !== null) unico(porSello, c.dia_de_sello, c.sellado_utc, "un mismo sello con dos horas distintas");
  }
  for (const m of meses) { // hoja_primera._cruces: un mes figura por primera vez en SU captura
    const primera = caps.findIndex((c) => cubre(c, m.periodo));
    if (primera !== (m.figura ?? -1)) falta(`${m.periodo}: no cierra con las demas capturas de la hoja`);
    // Sin ninguna captura valida antes: tiene que ser la mas vieja de la hoja.
    if ((m.resultado === "YA_ESTABA" || (m.resultado === "NO_DEMOSTRADA" && m.motivo === "ninguna captura anterior se puede usar"))
      && caps[m.figura].capturado_utc !== caps[0].capturado_utc) falta(`${m.periodo}: una captura sin ninguna valida antes no es la primera de la hoja`);
    if (m.resultado === "PRIMERA" && leidas.some((x) => leidas[m.no_figuraba].ms < x.ms && x.ms < leidas[m.figura].ms)) falta(`${m.periodo}: hay otra captura de la hoja entre las dos`);
  }
  const con = meses.filter((m) => m.resultado === "PRIMERA");

  // El grafico: la ventana sale de los meses (motor/primera.py), las lineas de
  // las planillas que trajeron una primera version, y el eje, de la regla fija.
  let grafico = null, textoGrafico = null;
  if (!con.length) {
    if (campo(h, "grafico", "la hoja") !== null) falta("hay un grafico y ningun mes con valor");
  } else {
    const g = campo(h, "grafico", "la hoja"), hasta = con[con.length - 1].periodo;
    const n0 = numeroMes(hasta) - (VENTANA_MESES - 1);
    const ventana = `${String(Math.floor(n0 / 12)).padStart(4, "0")}-${String(n0 % 12 + 1).padStart(2, "0")}-01`;
    const desde = con[0].periodo < ventana ? con[0].periodo : ventana;
    mesLargo(desde);
    const lineasHoja = campo(g, "lineas", "grafico");
    const huellas = [...new Set(con.map((m) => caps[m.figura].sha256_objeto))];
    if (!Array.isArray(lineasHoja) || lineasHoja.length !== huellas.length) falta("las lineas no son las de las planillas de la hoja");
    const valores = new Map(), todos = [];
    const lineas = huellas.map((s, j) => {
      const c = caps.findIndex((x, i) => x.sha256_objeto === s && con.some((m) => m.figura === i));
      const puntos = campo(lineasHoja[j], "puntos", "una linea");
      const fin = hasta < caps[c].serie_hasta ? hasta : caps[c].serie_hasta;
      if (!Array.isArray(puntos) || puntos.length !== numeroMes(fin) - numeroMes(desde) + 1) falta("a una linea le faltan o le sobran meses");
      const de = new Map();
      const copia = puntos.map((x, k) => {
        if (!Array.isArray(x) || x.length !== 2 || !esTexto(x[0]) || numeroMes(x[0]) !== numeroMes(desde) + k) falta("a una linea le faltan o le sobran meses");
        mesLargo(x[0]);
        partesDecimal(x[1]);
        de.set(x[0], x[1]);
        todos.push(x[1]);
        return [x[0], x[1]];
      });
      valores.set(s, de);
      return { captura: c, puntos: copia };
    });
    for (const m of con) {
      if (valores.get(caps[m.figura].sha256_objeto).get(m.periodo) !== m.valor) falta(`${m.periodo}: el valor no es el de la linea dibujada`);
    }
    grafico = { desde, hasta, lineas, eje: ejeDe(todos) };
    // hoja_primera._texto_grafico
    const una = lineas.length === 1;
    const sin = meses.filter((m) => m.resultado !== "PRIMERA" && lineas.some((l) => l.puntos.some((x) => x[0] === m.periodo))).map((m) => m.periodo);
    const mas = lineas.some((l) => caps[l.captura].serie_desde < desde || caps[l.captura].serie_hasta > hasta);
    textoGrafico = [(una ? "La línea" : "Cada línea") + ` es ${LINEA[serie]} de una planilla del INDEC, tal como estaba cuando Guarismo la guardó. ` +
      (con.length === 1 ? `El punto es la primera versión de ${mesLargo(con[0].periodo)}.` : "Cada punto es la primera versión de un mes."),
    `El gráfico muestra de ${mesLargo(desde)} a ${mesLargo(hasta)}` + (!mas ? "." : una ? "; la planilla trae más meses." : "; las planillas traen más meses.")];
    if (sin.length) textoGrafico.push(`${mayuscula(mesesPedidos(sin))} ${sin.length === 1 ? "aparece" : "aparecen"} en el gráfico, pero sin punto: esta hoja no entrega su primera versión.`);
    if (grafico.eje.frase) textoGrafico.push(grafico.eje.frase);
    textoGrafico.push(TXT_P.dibujo);
  }

  // hoja_primera._fila
  const filas = meses.map((m) => {
    const p = m.periodo;
    if (m.resultado === "PRIMERA") {
      return { mes: mesLargo(p), valor: conComa(m.valor), no_figuraba: cuando(caps[m.no_figuraba]), figura: cuando(caps[m.figura]),
        nota: notaDias(m.dias_sin_captura) };
    }
    let nota;
    if (m.resultado === "YA_ESTABA") {
      const c = caps[m.figura], sola = caps.filter((k) => k.fecha === c.fecha).length === 1;
      nota = `Ya figuraba en la primera captura válida de esta serie que tiene el archivo, la del ${fechaLarga(c.fecha)}` +
        `${sola ? "" : ` a las ${c.hora_arg}`}. No hay una captura anterior en la que no figurara: ${TXT_P.sin_valor}.`;
    } else if (m.resultado === "NO_DEMOSTRADA") {
      nota = `Figura en la captura del ${cuando(caps[m.figura])}, pero Guarismo no puede demostrar que antes no figuraba: ${m.motivo}. ${mayuscula(TXT_P.sin_valor)}.`;
    } else {
      nota = `No figura con un valor en ninguna captura válida de Guarismo. La última captura válida es la del ${fechaLarga(m.ultima_captura)}.`;
    }
    return { mes: mesLargo(p), valor: null, no_figuraba: null, figura: null, nota };
  });
  // hoja_primera._nota_decimales (23.68-A)
  let decimales = null;
  if (con.length === 1) decimales = "El valor es el número completo que guarda la celda de la planilla. Al abrirla en Excel, puede verse con menos decimales.";
  else if (con.length) {
    const varias = new Set(con.map((m) => caps[m.figura].sha256_objeto)).size > 1;
    decimales = "Los valores son los números completos que guardan las celdas de " + (varias ? "las planillas. Al abrirlas" : "la planilla. Al abrirla") + " en Excel, pueden verse con menos decimales.";
  }
  const sinSello = caps.some((c) => c.planilla.dia_de_sello === null || c.registro.dia_de_sello === null);
  const texto = {
    titulo: TXT_P.titulo,
    numero: "Sin número de registro",
    presentacion: TXT_P.presenta,
    pregunta: `Primera versión capturada por Guarismo de la serie «${SERIES_INDEC[serie][0]}», para ${mesesPedidos(periodos)}`,
    definicion: [TXT_P.definicion, TXT_P.captura],
    columnas: TXT_P.columnas,
    filas,
    grafico: textoGrafico,
    notas: ["Las horas son de Argentina (UTC−3). La unidad es Índice 2004=100.", notaPlanillas(con, caps), decimales].filter((x) => x),
    origen: ["Fuente: Instituto Nacional de Estadística y Censos (INDEC)."].concat(caps.length
      ? [`Capturada de: ${ORIGEN_INDEC.capturada_de}, ${ORIGEN_INDEC.sitio} (${ORIGEN_INDEC.bucket}).`,
        `Guarismo tomó estos datos directamente del ${ORIGEN_INDEC.corto}, en la fecha y hora de cada captura.`] : []),
    sellos: caps.length ? ["La planilla y el registro están incluidos en el sello diario de Guarismo de la fecha que muestra la tabla (UTC)" +
      (sinSello ? `, salvo donde dice «${TXT_P.sin_sello}»` : "") + ". Los sellos se anclan en Bitcoin con OpenTimestamps.", TXT_P.sello] : [],
    sellos_tardios: con.filter((m) => !m.ausencia_sellada_antes).map((m) => notaSello(m.periodo, caps[m.no_figuraba], caps[m.figura])),
    columnas_sellos: TXT_P.columnas_sellos,
    capturas: caps.map((c) => { // hoja_primera._texto_captura
      const [d, hora] = guardada(c, caps);
      const planilla = c.planilla.guardada_en_esta_captura ? "guardada en esta captura"
        : d === c.fecha ? `idéntica a la guardada ese mismo día a las ${hora}` : `idéntica a la guardada el ${fechaLarga(d)} a las ${hora}`;
      const sello = (x) => (x.dia_de_sello ? fechaLarga(x.dia_de_sello) : TXT_P.sin_sello);
      return { captura: cuando(c), planilla, sello_planilla: sello(c.planilla), sello_registro: sello(c.registro) };
    }),
    comprobar: TEXTO_COMPROBAR,
    alcance: TXT_P.alcance,
  };
  return { ms: leidas.map((x) => x.ms), hoja: { esquema: HOJA_PRIMERA, plantilla: PLANTILLA_PRIMERA, tipo: "primera_version", registro: null,
    pedido: { serie, periodos: [...periodos] }, capturas: caps, meses, grafico, texto } };
}

// ---------------------------------------------------------------------------
// La "hoja de versiones capturadas", rehecha (motor/hoja_ediciones.py:
// plantilla-versiones-2026-12-31a; 23.116-A a 23.120, 23.123-B, 23.124-B y 23.132).
// Testigo: VENTANILLAVERSIONES.
// ---------------------------------------------------------------------------

export const PLANTILLA_VERSIONES = "plantilla-versiones-2026-12-31a";
const TOPE_VERSIONES = 36; // meses por hoja (23.118-A)
// Los textos fijos de motor/hoja_ediciones.py (T1 a T17d), tal cual.
const TXT_V = {
  titulo: "GUARISMO · Hoja de versiones capturadas",
  t3: ["En esta hoja, una versión de un mes es el valor que traía para ese mes una planilla guardada por Guarismo.",
    "La hoja muestra la planilla que traía la primera captura que nombra y cada planilla que Guarismo guardó después, hasta la última captura que nombra, incluida.",
    "Guarismo guarda una planilla cuando es distinta de la última guardada, aunque los valores de esta serie sean iguales.",
    "No es una afirmación sobre todo lo que publicó el INDEC: pudo haber otra versión entre dos capturas, o en otra publicación."],
  t3c: "La primera captura que nombra esta hoja es la primera captura válida de esta serie que tiene el archivo.",
  t5: "Esta hoja no dice cuál fue la primera versión de un mes. El primer valor que muestra para un mes no es, por eso solo, su primera versión.",
  t6: "Esta hoja compara los valores cifra por cifra y dice si son iguales o distintos. No resta un valor de otro ni calcula variaciones.",
  t8: "no figura",
  t8nota: "«no figura»: esa planilla no trae un valor para ese mes.",
  t9: "El asterisco marca un valor distinto del que trae, para ese mes, la planilla de la columna anterior. Sin asterisco, el valor es igual al de la columna anterior, o en la columna anterior el mes no figura. En la primera columna no hay asteriscos: no hay una planilla anterior en esta hoja.",
  t10: ["Planilla guardada en la captura del", "Valor", "Comparado con el valor de la fila anterior"],
  t11primera: "No hay en esta hoja una planilla anterior.",
  t11anterior: "En la planilla anterior el mes no figura.",
  t11esta: "El mes no figura en esta planilla.",
  t15: "La hoja muestra la planilla que traía la primera captura que nombra y cada planilla que Guarismo guardó después, hasta la última captura que nombra, incluida, si se puede usar. Pueden no ser todas las versiones: ver la nota «Algo guardado que no se puede usar».",
  t16titulo: "Algo guardado que no se puede usar",
  t17: "No se compara: entre esta planilla y la anterior hay algo guardado que no se puede usar.",
  t17celda: "no se puede usar",
  t17sigue: " (no se compara con la anterior)",
  t17d: "Tampoco hay asteriscos en la columna que sigue a algo que no se puede usar: esos valores no se comparan.",
};
const FORMAS_MALA = ["CAPTURA", "CAPTURAS", "PLANILLA_ILEGIBLE", "SIN_REGISTRO"];
const diaYHora = (d, hora) => `${fechaLarga(d)} a las ${hora}`;

// hoja_ediciones._cual: una de las cuatro formas cerradas de T16
function cualMala(x) {
  if (x.forma === "SIN_REGISTRO") return `una planilla sin registro de la descarga; su nombre lleva la fecha ${diaYHora(...x.desde)}`;
  if (x.forma === "PLANILLA_ILEGIBLE") return `la planilla guardada en la captura del ${diaYHora(...x.desde)}, que no se puede leer para esta serie`;
  if (x.forma === "CAPTURA") return `la captura del ${diaYHora(...x.desde)}`;
  return `las ${x.capturas} capturas hechas desde el ${diaYHora(...x.desde)} hasta el ${diaYHora(...x.hasta)}`;
}

// hoja_ediciones._dias_texto (T14)
function diasJuntos(dias) {
  const tramos = [];
  for (const d of dias) {
    const [a, m, x] = dia(d), t = Date.UTC(a, m - 1, x);
    if (tramos.length && t - tramos[tramos.length - 1][1] === 86400000) tramos[tramos.length - 1][1] = t;
    else tramos.push([t, t]);
  }
  const f = (t) => fechaLarga(new Date(t).toISOString().slice(0, 10));
  return tramos.map(([a, b]) => (a === b ? f(a) : `del ${f(a)} al ${f(b)}`)).join("; ");
}

const logico = (v, que) => (typeof v === "boolean" ? v : falta(`${que} no es si o no`));
const lugarEn = (n, tope, que) => (Number.isSafeInteger(n) && n >= 0 && n < tope ? n : falta(`${que} que no esta en la hoja`));

// La hoja que arma motor/hoja_ediciones.py con los datos de esta hoja.
// Devuelve { hoja, ms, malas }: ms son las horas de cada captura; malas, lo que
// no se puede usar con sus horas y dias, que no van a la hoja.
// DIFERENCIA CON EL MOTOR, a proposito: el motor no emite la hoja en tres
// casos sin texto aprobado. Aca el segundo (una planilla que no se compara con
// la anterior sin nada entre las dos) se rechaza, porque "se compara" se
// recalcula. El primero (capturas que sirven y no se cuentan) no se distingue
// con los datos de la hoja, y el tercero (la misma planilla guardada dos
// veces) depende de un dato de la busqueda que la hoja no lleva: una hoja asi
// no la arma el motor, y aca solo dice menos.
export function hojaEsperadaVersiones(h) {
  if (!h || typeof h !== "object" || Array.isArray(h)) falta("la hoja no es un objeto");
  if (h.esquema !== HOJA_PRIMERA) falta("la hoja no tiene el esquema guarismo.hoja/2");
  if (h.plantilla !== PLANTILLA_VERSIONES) falta(`esta ventanilla no conoce la plantilla ${String(h.plantilla).slice(0, 40)}`);
  const pedido = campo(h, "pedido", "la hoja");
  const serie = campo(pedido, "serie", "pedido"), periodos = campo(pedido, "periodos", "pedido");
  const fecha = campo(pedido, "fecha", "pedido"), fecha2 = campo(pedido, "fecha2", "pedido");
  if (!esTexto(serie) || !Object.hasOwn(SERIES_INDEC, serie)) falta("esta hoja es solo para las series del Excel del INDEC");
  if (!Array.isArray(periodos) || periodos.length < 1 || periodos.length > TOPE_VERSIONES) falta(`la hoja lleva de 1 a ${TOPE_VERSIONES} meses`);
  periodos.forEach((p, i) => {
    if (!esTexto(p)) falta("mes con forma desconocida");
    mesLargo(p);
    if (i && numeroMes(p) !== numeroMes(periodos[0]) + i) falta("los meses no son seguidos o no estan en orden");
  });
  dia(fecha, "fecha"); dia(fecha2, "fecha2");
  if (!(fecha < fecha2)) falta("los dos dias del tramo no cierran");
  const forma = periodos.length === 1 ? "un_mes" : "tabla";

  // Las capturas que la hoja nombra, igual que en la hoja de primera version
  if (!Array.isArray(h.capturas) || h.capturas.length < 2) falta("la hoja no trae sus capturas");
  const leidas = h.capturas.map((c) => capturaPrimera(c, `captura del ${String(c && c.capturado_utc).slice(0, 20)}`));
  const caps = leidas.map((x) => x.cap), ms = leidas.map((x) => x.ms);
  caps.forEach((c, i) => {
    const a = i ? caps[i - 1] : null;
    if (a && !(a.capturado_utc < c.capturado_utc || (a.capturado_utc === c.capturado_utc && a.registro.objeto < c.registro.objeto))) falta("las capturas no estan en orden");
  });
  // hoja_ediciones._coherentes
  const porObjeto = new Map(), porHuella = new Map(), porSello = new Map(), guardaron = new Map();
  const unico = (mapa, k, v, que) => { if (!mapa.has(k)) mapa.set(k, v); else if (mapa.get(k) !== v) falta(que); };
  caps.forEach((c, i) => {
    const contenido = canonPython([c.sha256_objeto, c.huella_serie, c.puntos_serie, c.serie_desde, c.serie_hasta]);
    const { guardada_en_esta_captura: guardo, ...prueba } = c.planilla;
    unico(porObjeto, c.objeto, contenido + canonPython(prueba), "una misma planilla con datos distintos en dos capturas");
    unico(porHuella, c.sha256_objeto, contenido, "una misma planilla con datos distintos en dos capturas");
    if (guardo) { if (guardaron.has(c.objeto)) falta("dos capturas dicen haber guardado la misma planilla"); guardaron.set(c.objeto, i); }
    if (c.puntos_serie !== numeroMes(c.serie_hasta) - numeroMes(c.serie_desde) + 1) falta("la cantidad de meses de una planilla no cierra");
    if (c.dia_de_sello !== null) unico(porSello, c.dia_de_sello, c.sellado_utc, "un mismo sello con dos horas distintas");
  });

  const tramoH = campo(h, "tramo", "la hoja");
  const kP = lugarEn(campo(tramoH, "primera", "tramo"), caps.length, "una primera captura");
  const kU = lugarEn(campo(tramoH, "ultima", "tramo"), caps.length, "una ultima captura");
  if (!(ms[kP] < ms[kU]) || caps[kP].fecha !== fecha || caps[kU].fecha !== fecha2) falta("la primera y la ultima captura no son las de los dias pedidos");

  // Las columnas
  if (!Array.isArray(h.columnas) || !h.columnas.length) falta("la hoja no trae sus columnas");
  const columnas = [], malas = [], vistas = new Set();
  let anterior = null, previo = null;
  h.columnas.forEach((x, i) => {
    const R = `columna ${i + 1}`, tipo = campo(x, "tipo", R);
    if (tipo === "no_se_puede_usar") {
      if (anterior === null) falta("la primera columna no es la de la primera captura");
      const formaM = campo(x, "forma", R), regs = campo(x, "registros", R), objeto = campo(x, "objeto", R);
      if (!FORMAS_MALA.includes(formaM) || !Array.isArray(regs)) falta(`${R}: forma desconocida`);
      let desde, hasta, orden, dias;
      if (formaM === "SIN_REGISTRO") {
        const m = FORMA_PLANILLA.exec(esTexto(objeto) ? objeto : "");
        if (regs.length || !m) falta(`${R}: una planilla sin registro con forma desconocida`);
        const t = horaUtc(m[1], `${R}: la hora del nombre`);
        if (t.ms > ms[kU]) falta(`${R}: es posterior a la ultima captura`);
        desde = hasta = [t.fecha, t.hora]; orden = t.ms; dias = [t.fecha];
      } else {
        if (!regs.length || (formaM === "CAPTURA" && regs.length !== 1) || (formaM === "CAPTURAS" && regs.length < 2)) falta(`${R}: la forma no cierra con la cantidad de capturas`);
        if (!(objeto === null || esTexto(objeto))) falta(`${R}: objeto desconocido`);
        const hs = regs.map((g) => horaUtc(campo(g, "capturado_utc", R), `${R}: la hora de una captura`));
        hs.forEach((t, k) => {
          if (!(ms[kP] < t.ms && t.ms < ms[kU])) falta(`${R}: una captura cae fuera del tramo`);
          if (k && !(hs[k - 1].ms < t.ms)) falta(`${R}: las capturas no estan en orden`);
        });
        desde = [hs[0].fecha, hs[0].hora]; hasta = [hs[hs.length - 1].fecha, hs[hs.length - 1].hora];
        orden = hs[0].ms; dias = hs.map((t) => t.fecha);
      }
      const col = { tipo, forma: formaM, desde, hasta, capturas: regs.length, objeto,
        registros: regs.map((g) => {
          const s = campo(g, "sha256_registro", R), clave = campo(g, "registro", R);
          if (!esTexto(clave)) falta(`${R}: registro desconocido`);
          return { capturado_utc: horaUtc(g.capturado_utc, R).utc, registro: clave, sha256_registro: s === null ? null : sha(s, "sha256 del registro") };
        }) };
      columnas.push(col);
      malas.push({ col, orden, dias });
      previo = "mala";
      return;
    }
    if (tipo !== "planilla") falta(`${R}: tipo desconocido`);
    const k = lugarEn(campo(x, "captura", R), caps.length, `${R}: una captura`), c = caps[k];
    let kg = k;
    if (!c.planilla.guardada_en_esta_captura) {
      if (anterior !== null) falta(`${R}: solo la primera columna puede venir de antes`);
      kg = guardaron.has(c.objeto) ? guardaron.get(c.objeto) : -1;
      if (kg < 0 || !(ms[kg] < ms[k])) falta(`${R}: quien guardo la planilla no cierra`);
    }
    if (vistas.has(c.objeto)) falta(`${R}: la misma planilla en dos columnas`);
    vistas.add(c.objeto);
    const vs = campo(x, "valores", R);
    if (!vs || typeof vs !== "object" || Array.isArray(vs) || Object.keys(vs).length !== periodos.length) falta(`${R}: los valores no son los de los meses pedidos`);
    const valores = {}, comparado = {};
    const seCompara = anterior !== null && previo === "planilla";
    for (const p of periodos) {
      const v = campo(vs, p, R);
      if (v !== null) partesDecimal(v);
      if ((v !== null) !== cubre(c, p)) falta(`${R}: ${p} no cierra con hasta donde llegaba la planilla`);
      valores[p] = v;
      const antes = anterior ? anterior.valores[p] : null;
      comparado[p] = !seCompara ? null : v === null ? "NO_FIGURA" : antes === null ? "ANTERIOR_NO_FIGURA" : decimalIgual(v, antes) ? "IGUAL" : "DISTINTO";
    }
    const col = { tipo, captura: k, guardada_por: kg, capturas_validas: 0, se_compara: seCompara, valores, comparado };
    if (forma === "un_mes") {
      const p = periodos[0];
      col.decimal_desde = comparado[p] === "DISTINTO" ? decimalDesde(valores[p], anterior.valores[p]) : null;
    }
    columnas.push(col);
    anterior = col; previo = "planilla";
  });
  const planillas = columnas.filter((c) => c.tipo === "planilla");
  if (!planillas.length || columnas[0].tipo !== "planilla" || planillas[0].captura !== kP) falta("la primera columna no es la de la primera captura");
  // Cada cosa en su lugar (una planilla sin registro puede llevar una hora anterior a la primera captura)
  let hAnt = -Infinity;
  for (const c of columnas) {
    const t = Math.max(c.tipo === "planilla" ? ms[c.captura] : malas.find((m) => m.col === c).orden, ms[kP]);
    if (t < hAnt) falta("las columnas no estan en orden");
    hAnt = t;
  }
  const delArchivo = logico(campo(tramoH, "primera_del_archivo", "tramo"), "primera_del_archivo");
  if (delArchivo && planillas[0].guardada_por !== kP) falta("la primera captura del archivo tiene que haber guardado su planilla");

  // Los registros: una captura por renglon, en orden, cada una en su columna
  if (!Array.isArray(h.registros) || h.registros.length < 2) falta("la hoja no trae sus registros");
  const lugares = columnas.map((c, j) => (c.tipo === "planilla" ? j : -1)).filter((j) => j >= 0);
  const nombradas = new Map(caps.map((c) => [c.capturado_utc, c]));
  const claves = new Set(), contados = new Set();
  let abierta = -1, hPrevia = -Infinity;
  const registros = h.registros.map((x, i) => {
    const R = `registro ${i + 1}`;
    const t = horaUtc(campo(x, "capturado_utc", R), `${R}: la hora`), clave = campo(x, "registro", R);
    const guardo = logico(campo(x, "guardo", R), `${R}: guardo`);
    const anclaje = textoONada(campo(x, "anclaje_registro", R), `${R}: anclaje`);
    nombrada(NOMBRE_REGISTRO, clave, "el registro");
    if (!(hPrevia < t.ms) || claves.has(clave)) falta("los registros no estan en orden o se repiten");
    hPrevia = t.ms; claves.add(clave); contados.add(t.utc);
    const s = sha(campo(x, "sha256_registro", R), "sha256 del registro");
    const c = nombradas.get(t.utc);
    if (c && (c.registro.objeto !== clave || c.registro.sha256_objeto !== s || c.registro.anclaje !== anclaje || c.planilla.guardada_en_esta_captura !== guardo)) falta(`${R}: no dice lo mismo que la captura que la hoja nombra`);
    const abre = i === 0 || guardo;
    if (abre) abierta += 1;
    if (abierta >= lugares.length) falta(`${R}: guardo una planilla que no es columna`);
    const j = lugares[abierta], col = columnas[j];
    if (abre && (caps[col.captura].capturado_utc !== t.utc || caps[col.captura].registro.objeto !== clave)) falta(`${R}: abre una columna y no es la captura de esa columna`);
    col.capturas_validas += 1;
    return { capturado_utc: t.utc, registro: clave, sha256_registro: s, anclaje_registro: anclaje, columna: j, guardo, fecha: t.fecha };
  });
  if (registros[0].capturado_utc !== caps[kP].capturado_utc || registros[registros.length - 1].capturado_utc !== caps[kU].capturado_utc) falta("los registros no empiezan en la primera captura o no terminan en la ultima");
  if (planillas.some((c) => c.capturas_validas < 1)) falta("una planilla sin ninguna captura valida");
  if (malas.some((m) => m.col.registros.some((g) => contados.has(g.capturado_utc)))) falta("una captura que no se puede usar figura entre las que cuentan");
  // Las capturas que la hoja nombra: las de sus registros y, si la primera planilla viene de antes, quien la guardo
  const enUso = new Set([kP, kU, ...planillas.flatMap((c) => [c.captura, c.guardada_por])]);
  caps.forEach((c, i) => {
    if (!enUso.has(i)) falta("la hoja trae una captura que no usa");
    if (!contados.has(c.capturado_utc) && i !== planillas[0].guardada_por) falta("la hoja nombra una captura que no esta entre sus registros");
  });
  if (kP !== (planillas[0].guardada_por !== planillas[0].captura ? 1 : 0) || kU !== caps.length - 1) falta("hay capturas de la hoja fuera del tramo");

  // Los dias sin captura: exactamente los del medio que no tienen nada
  const con = new Set([...registros.map((x) => x.fecha), ...malas.flatMap((m) => m.dias)]);
  const sinCaptura = diasEntre(fecha, fecha2).filter((d) => !con.has(d));
  const fallidas = campo(tramoH, "descargas_fallidas", "tramo");
  if (!Number.isSafeInteger(fallidas) || fallidas < 0) falta("cantidad de descargas fallidas desconocida");
  const tramo = { primera: kP, ultima: kU, capturas_validas: registros.length, primera_del_archivo: delArchivo,
    completa: !malas.length, dias_sin_captura: sinCaptura, descargas_fallidas: fallidas };

  // hoja_ediciones._texto
  const guardadaEl = (c) => cuando(caps[c.guardada_por]);
  const hayMalas = malas.length > 0;
  const definicion = [[TXT_V.t3[0], hayMalas ? TXT_V.t15 : TXT_V.t3[1], TXT_V.t3[2], TXT_V.t3[3]].join(" "), TXT_P.captura];
  if (planillas[0].guardada_por !== planillas[0].captura) definicion.push(`La planilla de la primera captura es la que Guarismo había guardado el ${guardadaEl(planillas[0])}.`);
  else if (delArchivo) definicion.push(TXT_V.t3c);
  let encabezados, filas, notasTabla;
  if (forma === "un_mes") {
    const p = periodos[0];
    let antes = null;
    filas = columnas.map((c) => {
      if (c.tipo !== "planilla") { antes = "mala"; return { planilla: null, valor: null, comparado: `${mayuscula(cualMala(c))}: no se puede usar. No se compara.` }; }
      const v = c.valores[p], cmp = c.comparado[p];
      const dicho = v === null ? TXT_V.t11esta : antes === null ? TXT_V.t11primera : antes === "mala" ? TXT_V.t17
        : cmp === "ANTERIOR_NO_FIGURA" ? TXT_V.t11anterior : textoResultado({ veredicto: cmp, decimal_desde: c.decimal_desde });
      antes = "planilla";
      return { planilla: guardadaEl(c), valor: v === null ? TXT_V.t8 : conComa(v), comparado: dicho };
    });
    encabezados = TXT_V.t10; notasTabla = [];
  } else {
    let antes = null;
    encabezados = ["Mes"];
    for (const c of columnas) {
      encabezados.push(c.tipo !== "planilla" ? mayuscula(cualMala(c)) : `Planilla guardada el ${guardadaEl(c)}` + (antes === "mala" ? TXT_V.t17sigue : ""));
      antes = c.tipo !== "planilla" ? "mala" : "planilla";
    }
    filas = periodos.map((p) => ({ mes: mesLargo(p),
      celdas: columnas.map((c) => (c.tipo !== "planilla" ? TXT_V.t17celda : c.valores[p] === null ? TXT_V.t8
        : conComa(c.valores[p]) + (c.comparado[p] === "DISTINTO" ? "*" : ""))) }));
    notasTabla = [TXT_V.t9 + (hayMalas ? " " + TXT_V.t17d : "")];
    if (planillas.some((c) => periodos.some((p) => c.valores[p] === null))) notasTabla.push(TXT_V.t8nota);
  }
  for (const p of periodos) {
    if (planillas.every((c) => c.valores[p] === null)) notasTabla.push(`${mayuscula(mesLargo(p))} no figura en ninguna de las planillas ` + (hayMalas ? "que esta hoja pudo usar." : "de esta hoja."));
  }
  if (planillas.length === 1 && !hayMalas) notasTabla.push(`En todas las capturas válidas de esta hoja la planilla era idéntica a la guardada el ${guardadaEl(planillas[0])}.`);
  const conValor = planillas.filter((c) => periodos.some((p) => c.valores[p] !== null));
  const cuantos = planillas.reduce((n, c) => n + periodos.filter((p) => c.valores[p] !== null).length, 0);
  const decimales = cuantos === 1 ? "El valor es el número completo que guarda la celda de la planilla. Al abrirla en Excel, puede verse con menos decimales."
    : cuantos ? "Los valores son los números completos que guardan las celdas de " + (conValor.length > 1 ? "las planillas. Al abrirlas" : "la planilla. Al abrirla") + " en Excel, pueden verse con menos decimales."
      : null;
  const notas = ["Las horas son de Argentina (UTC−3). La unidad es Índice 2004=100.", TXT_V.t5, TXT_V.t6, decimales];
  if (sinCaptura.length) notas.push(`Entre la primera y la última captura que nombra esta hoja hay días de los que el archivo no tiene ninguna captura de esta serie: ${diasJuntos(sinCaptura)}.`);
  const sinSello = caps.some((c) => c.planilla.dia_de_sello === null || c.registro.dia_de_sello === null);
  const texto = {
    titulo: TXT_V.titulo,
    numero: "Sin número de registro",
    presentacion: TXT_P.presenta,
    pregunta: [`Versiones capturadas por Guarismo de la serie «${SERIES_INDEC[serie][0]}», para ${periodos.length === 1 ? mesLargo(periodos[0]) : `${mesLargo(periodos[0])} a ${mesLargo(periodos[periodos.length - 1])}`}.`,
      `Desde la captura del ${cuando(caps[kP])} hasta la del ${cuando(caps[kU])}, las dos incluidas.`],
    definicion,
    sostiene: `Desde la primera hasta la última captura que nombra, las dos incluidas, Guarismo hizo ${registros.length} capturas válidas de esta serie. En las que no guardaron planilla, Guarismo comprobó que la planilla era idéntica a la última guardada hasta ese momento; consta en el registro de cada descarga.`,
    columnas: encabezados,
    filas,
    notas_tabla: notasTabla,
    no_se_puede_usar: !hayMalas ? null : { titulo: TXT_V.t16titulo,
      texto: `Entre la primera y la última captura que nombra esta hoja hay algo guardado que no se puede usar: ${malas.map((m) => cualMala(m.col)).join("; ")}. Esta hoja no muestra qué traía; pudo traer otra versión. Por eso no afirma que las versiones que muestra sean todas las que Guarismo capturó entre esas dos capturas. Por ese motivo, la ventanilla de Guarismo dice de esta hoja «Comprobada en parte».` },
    notas: notas.filter((x) => x),
    origen: ["Fuente: Instituto Nacional de Estadística y Censos (INDEC).",
      `Capturada de: ${ORIGEN_INDEC.capturada_de}, ${ORIGEN_INDEC.sitio} (${ORIGEN_INDEC.bucket}).`,
      `Guarismo tomó estos datos directamente del ${ORIGEN_INDEC.corto}, en la fecha y hora de cada captura.`],
    sellos: ["La planilla y el registro están incluidos en el sello diario de Guarismo de la fecha que muestra la tabla (UTC)" +
      (sinSello ? `, salvo donde dice «${TXT_P.sin_sello}»` : "") + ". Los sellos se anclan en Bitcoin con OpenTimestamps.", TXT_P.sello],
    columnas_sellos: TXT_P.columnas_sellos,
    capturas: caps.map((c) => {
      const [d, hora] = guardada(c, caps);
      const planilla = c.planilla.guardada_en_esta_captura ? "guardada en esta captura"
        : d === c.fecha ? `idéntica a la guardada ese mismo día a las ${hora}` : `idéntica a la guardada el ${fechaLarga(d)} a las ${hora}`;
      const sello = (x) => (x.dia_de_sello ? fechaLarga(x.dia_de_sello) : TXT_P.sin_sello);
      return { captura: cuando(c), planilla, sello_planilla: sello(c.planilla), sello_registro: sello(c.registro) };
    }),
    comprobar: TEXTO_COMPROBAR,
    alcance: TXT_P.alcance,
  };
  return { ms, malas, hoja: { esquema: HOJA_PRIMERA, plantilla: PLANTILLA_VERSIONES, tipo: "versiones_capturadas", registro: null, forma,
    pedido: { serie, periodos: [...periodos], fecha, fecha2 }, capturas: caps, tramo, columnas,
    registros: registros.map(({ fecha: _f, ...r }) => r), texto } };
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
async function verificarSello(R, { textoSello, ots, archivoSello, primero, ultimo, indec = false, genesis = true }, opciones, controles) {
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
      // genesis: false lo pide solo la hoja de novedades (novedades.mjs): ahi esta nota no corresponde.
      if (genesis && oks[0].ms - primero.ms > DIAS_GENESIS_MS) {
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
// La hoja de "primera version" trae la cadena entera, desde el primer anclaje:
// uno por noche, son mas de veinte años.
const MAX_PASOS_CADENA = 8000;
// deMas (solo la hoja de "primera version", 23.92-A): el paquete puede traer,
// ademas, un sello mas, posterior a todos los de las capturas (el que cierra la
// cadena), y los archivos que pide la prueba de continuidad. Esos se comprueban
// despues: el sello en verificarConDosPruebas, los archivos en verificarContinuidad.
function controlarPaquete2(paquete, caps, deMas = false) {
  const objeto = (x) => x && typeof x === "object" && !Array.isArray(x);
  const mismas = (o, claves, que) => {
    if (!objeto(o)) throw new Error(`el paquete no trae ${que}`);
    const hay_ = Object.keys(o), van = new Set(claves);
    if (hay_.length !== van.size || hay_.some((k) => !van.has(k))) throw new Error(`el paquete no trae exactamente ${que} que usa la hoja`);
  };
  const incluye = (o, claves, que) => {
    if (!objeto(o)) throw new Error(`el paquete no trae ${que}`);
    if (claves.some((k) => !Object.hasOwn(o, k))) throw new Error(`el paquete no trae ${que} que usa la hoja`);
  };
  const suyos = caps.flatMap((c) => [String(c.planilla.dia_de_sello), String(c.registro.dia_de_sello)]);
  mismas(paquete, ["esquema", "hoja", "hoja_sha256", "archivos", "sellos"], "los campos");
  (deMas ? incluye : mismas)(paquete.archivos, caps.flatMap((c) => [c.objeto, c.registro.objeto]), "los archivos");
  (deMas ? incluye : mismas)(paquete.sellos, suyos, "los sellos");
  const otros = Object.keys(paquete.sellos).filter((d) => !suyos.includes(d));
  if (otros.length > (suyos.length ? 1 : 0) || otros.some((d) => !/^\d{4}-\d{2}-\d{2}$/.test(d) || suyos.some((s) => s >= d))) throw new Error("el paquete trae sellos de mas");
  for (const [d, s] of Object.entries(paquete.sellos)) {
    mismas(s, ["dia", "archivo", "json", "ots_base64", "cadena"], `los campos del sello del ${d}`);
    mismas(s.cadena, ["previo", "pasos"], `la cadena del sello del ${d}`);
    const pasos = s.cadena.pasos;
    if (!Array.isArray(pasos) || pasos.length > (deMas ? MAX_PASOS_CADENA : MAX_PASOS)) throw new Error(`la cadena del sello del ${d} no tiene la forma conocida`);
    // "previo" es null (la cadena arranca ahi) o un sha256. Un texto vacio daba la misma
    // cuenta que null sin serlo: ahora es un paquete mal formado.
    if (![s.json, s.ots_base64].every(esTexto) || !(s.cadena.previo === null || (esTexto(s.cadena.previo) && /^[0-9a-f]{64}$/.test(s.cadena.previo)))) throw new Error(`el sello del ${d} no tiene la forma conocida`);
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

// Lo que una captura de la hoja de siempre (guarismo.hoja/1) dice de su planilla.
function dichoIndec(cap, serie, periodo) {
  return (puntos, huella) => {
    const problemas = [], punto = puntos.find((p) => p[0] === periodo);
    if (cap.resultado === "VALOR") {
      if (!punto || punto[1] !== cap.valor) problemas.push(`para ${periodo} la planilla dice ${punto ? punto[1] : "(no esta)"} y la hoja ${cap.valor}`);
    } else if (punto) problemas.push(`la planilla SI incluye ${periodo} y la hoja dice que no`);
    return { problemas,
      bien: cap.resultado === "VALOR" ? "El valor está en la planilla, tal cual figura en la hoja." : "La planilla no incluye ese período, como dice la hoja.",
      detalle: `${serie} · ${periodo} → ${cap.valor ?? cap.resultado} · huella ${huella}` };
  };
}

// Una captura que se apoya en dos archivos, la planilla y el registro. `dice`
// compara lo que la hoja afirma con los puntos leidos de la planilla.
// Devuelve lo que falta probar afuera: [{ dia, ms, utc }], un sello por archivo.
async function verificarCapturaIndec(cap, R, serie, dice, paquete, finDe, controles) {
  const g = cap.registro;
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
    const dicho = dice(puntos, huella);
    problemas.push(...dicho.problemas);
    if (!control(controles, R, "valor", problemas.length ? "falla" : "ok",
      problemas.length ? "Lo que dice la hoja NO coincide con la planilla." : dicho.bien,
      problemas.length ? problemas.join("; ") : dicho.detalle)) return [];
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

async function verificarCapturasIndec(paquete, esperada, opciones, controles) {
  const serie = esperada.pedido.serie, periodo = esperada.pedido.periodo;
  const con = esperada.capturas.filter((c) => RESULTADOS_CON.has(c.resultado));
  await verificarConDosPruebas(paquete, con.map((cap) => ({ cap, R: cap.rotulo, dice: dichoIndec(cap, serie, periodo) })), serie, opciones, controles);
}

// ---------------------------------------------------------------------------
// La prueba de continuidad de la hoja de "primera version" (23.88-A, 23.89-A,
// 23.92-A)
// ---------------------------------------------------------------------------

const PREFIJO_BOVEDA_INDEC = "boveda/indec/";
const PREFIJO_REGISTROS = "boveda/indec/manifiestos/";
// Los nombres que escribe boveda_indec.py, que son los que lee motor/indec.py.
// Las mismas dos formas estan en motor/paquete.py: deciden que viaja.
const FORMA_REGISTRO = /^boveda\/indec\/manifiestos\/\d{4}\/\d{2}\/manifiesto_(\d{8}T\d{6}Z)_[^/]+\.json$/;
const FORMA_PLANILLA = /^boveda\/indec\/\d{4}\/\d{2}\/emae_mensual_(\d{8}T\d{6}Z)[^/]*\.xls$/;
const nombreDe = (clave) => clave.slice(clave.lastIndexOf("/") + 1);

// "AAAA-MM-DDTHH:MM:SS+00:00", como escribe anclar_boveda.py. NaN si es otra cosa.
function msDeAnclaje(t) {
  const m = /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\+00:00|Z)$/.exec(esTexto(t) ? t : "");
  if (!m) return NaN;
  try { return horaUtc(m[1] + "Z", "la hora").ms; } catch { return NaN; }
}

// Que es, para esta prueba, un objeto que lista un anclaje, y entre que horas
// pudo hacerse su descarga. clase: "registro" (todo lo que hay en la carpeta
// de los registros de descarga del INDEC), "planilla" (una planilla guardada
// de la serie, con la forma conocida) u "otro" (algo con el nombre de la
// planilla y otra forma). null: no cuenta (otro archivo; un ".sha256" acompaña
// al suyo). La descarga no pudo ser antes de que arrancara la corrida (la hora
// del nombre) ni despues de la subida que anoto el anclaje: [desde, hasta]. Si
// el nombre no trae una hora, la corrida arranco, a lo sumo, MAX_CORRIDA_MS
// antes de la subida (mas la holgura del reloj del almacen). conForma: el
// nombre es uno de los dos que el paquete sabe traer.
function claseDeObjeto(o) {
  const clave = o.clave;
  if (!clave.startsWith(PREFIJO_BOVEDA_INDEC) || clave.endsWith(".sha256")) return null;
  const registro = clave.startsWith(PREFIJO_REGISTROS);
  if (!registro && !nombreDe(clave).startsWith(PLANILLA.archivo + "_")) return null;
  const m = (registro ? FORMA_REGISTRO : FORMA_PLANILLA).exec(clave);
  let ms = null;
  if (m) { try { ms = horaUtc(m[1], "la hora del nombre").ms; } catch { ms = null; } }
  return { clase: registro ? "registro" : ms === null ? "otro" : "planilla", conForma: ms !== null,
    desde: ms === null ? o.subida - MAX_CORRIDA_MS - SUBIDA_ANTES_MS : ms, hasta: o.subida };
}

// Los anclajes del paquete, en el orden de la cadena y partidos en tramos. Dos
// sellos quedan en el mismo tramo solo si la cadena del segundo arranca donde
// cerro la del primero: entre los dos no hay ningun anclaje que el paquete no
// traiga. origen: el tramo arranca en el principio de la cadena.
async function tramosDeAnclajes(paquete, finDe) {
  const tramos = [];
  let fin = null;
  for (const d of Object.keys(paquete.sellos).sort()) {
    const c = paquete.sellos[d].cadena;
    if (!tramos.length || c.previo === null || c.previo !== fin) tramos.push({ origen: c.previo === null, pasos: [] });
    for (const p of c.pasos) tramos[tramos.length - 1].pasos.push({ clave: p.clave, texto: p.texto, dia: d });
    fin = await finDe(d);
  }
  return tramos;
}

// Donde esta, en esos tramos, el anclaje que la hoja cita para un archivo.
function lugarDe(tramos, prueba) {
  for (let t = 0; t < tramos.length; t++) {
    const i = tramos[t].pasos.findIndex((p) => p.clave === prueba.anclaje && p.dia === prueba.dia_de_sello);
    if (i >= 0) return { t, i };
  }
  return null;
}

// Un anclaje, leido una sola vez. null si no tiene la forma que escribe
// anclar_boveda.py: con algo asi no se prueba nada.
function anclajeLeido(paso, memo) {
  if (memo.has(paso)) return memo.get(paso);
  let a = null;
  try {
    const j = JSON.parse(paso.texto);
    if (j && typeof j === "object" && Array.isArray(j.objetos) && j.objetos.length === j.n_objetos
      && (j.desde === null || Number.isFinite(msDeAnclaje(j.desde))) && Number.isFinite(msDeAnclaje(j.hasta)) && Number.isFinite(msDeAnclaje(j.generado_utc))
      && j.objetos.every((o) => o && typeof o === "object" && esTexto(o.clave) && esTexto(o.sha256) && Number.isFinite(msDeAnclaje(o.last_modified)))) {
      const armado = msDeAnclaje(j.generado_utc);
      a = { clave: paso.clave, dia: paso.dia, desde: j.desde, desdeMs: j.desde === null ? null : msDeAnclaje(j.desde),
        hasta: j.hasta, hastaMs: msDeAnclaje(j.hasta), armadoMs: armado, armado: new Date(armado).toISOString().slice(0, 10),
        objetos: j.objetos.map((o) => ({ clave: o.clave, sha256: o.sha256, subida: msDeAnclaje(o.last_modified) })) };
    }
  } catch { a = null; }
  memo.set(paso, a);
  return a;
}

// Los anclajes de un tramo desde el lugar i0 hasta el i1, y los que siguen
// hasta que uno llega a la hora `cierre`. Cada anclaje lista todo lo subido
// hasta su "hasta": con el ultimo en `cierre` o despues, nada subido antes de
// esa hora queda afuera. Devuelve { lista, cerrado }, o un texto si entre i0 e
// i1 hay un anclaje que no se puede leer o que no arranca donde termino el
// anterior.
function anclajesHasta(pasos, i0, i1, cierre, memo) {
  const lista = [];
  for (let k = i0; k < pasos.length; k++) {
    const a = anclajeLeido(pasos[k], memo);
    const mal = !a ? "trae un anclaje que no tiene la forma conocida"
      : lista.length && a.desde !== lista[lista.length - 1].hasta ? "trae un anclaje que no arranca donde terminó el anterior" : null;
    if (mal && k <= i1) return mal;
    if (mal) break; // mas alla de i1 no se puede seguir: queda sin cerrar
    lista.push(a);
    if (k >= i1 && a.hastaMs >= cierre) return { lista, cerrado: true };
  }
  return { lista, cerrado: false };
}

// Lo que el paquete tiene que traer, ademas de las capturas de la hoja, por un
// mes con primera version (23.92-A). La MISMA regla esta en motor/paquete.py:
//   · las planillas de la serie que arrancaron a guardarse antes de la captura
//     anterior (hA): para ver que el mes no figuraba en ninguna;
//   · los registros de descarga que pueden caer entre las dos capturas: para
//     ver si fueron otra captura, una descarga fallida o una corrida parcial.
// Solo nombres con la forma conocida. `todos`: los anclajes leidos del paquete.
function pedidosDeMes(todos, hA, hB) {
  const out = new Map();
  for (const a of todos) {
    for (const o of a.objetos) {
      const c = claseDeObjeto(o);
      if (!c || !c.conForma) continue;
      if (c.clase === "planilla" ? c.desde <= hA : c.desde <= hB && c.hasta + SUBIDA_ANTES_MS >= hA) out.set(o.clave, o);
    }
  }
  return out;
}

// Que dice un registro de descarga sobre la planilla de la serie, leido como lo
// lee motor/indec.py: "sin_planilla" (esa corrida no la pidio: no es una
// captura), "hueco" (la descarga fallo), { captura: ms } (la hora de la
// descarga) o "raro" (no se puede decir).
function queDiceRegistro(bytes, clave) {
  try {
    const nombre = horaUtc(FORMA_REGISTRO.exec(clave)[1], "la hora del nombre").ms;
    const man = JSON.parse(dec.decode(bytes));
    if (!man || typeof man !== "object" || !Array.isArray(man.entradas) || !man.entradas.every((e) => e && typeof e === "object" && !Array.isArray(e))) return "raro";
    const filas = man.entradas.filter((e) => e.archivo === PLANILLA.archivo);
    if (!filas.length) return "sin_planilla";
    if (filas.length !== 1 || msDeAnclaje(man.capturado_utc) !== nombre) return "raro";
    const h = msDeAnclaje(filas[0].capturado_utc);
    if (!(h >= nombre && h <= nombre + MAX_CORRIDA_MS)) return "raro";
    return filas[0].error ? "hueco" : { captura: h };
  } catch { return "raro"; }
}

const unosNombres = (claves) => {
  const l = [...new Set(claves)];
  return l.slice(0, 3).map(nombreDe).join(", ") + (l.length > 3 ? ` y ${l.length - 3} más` : "");
};
const diasDe = (lista) => [...new Set(lista.map((a) => a.dia))];
const detalleTramo = (lista) => `${lista.length} anclaje(s): ${nombreDe(lista[0].clave)}` +
  (lista.length > 1 ? ` → ${nombreDe(lista[lista.length - 1].clave)}` : "") + ` · sello(s) ${diasDe(lista).join(", ")}`;
const SIN_PRUEBA = "Lo dice la hoja; el paquete no lo prueba.";
const QUE_MUESTRA = "muestra lo que el archivo tenía guardado ese día; algo guardado y borrado antes no figuraría.";
const SIN_LISTAR = "Un archivo que ningún anclaje lista no aparece acá";

// Un mes con primera version: entre la captura anterior (ca) y la captura en
// la que figura (cb), los anclajes no muestran otra. `abrir(o)`: los bytes de
// un archivo que el paquete trae de mas (ya comprobado contra su anclaje), o
// null si no lo trae.
function entreDosCapturas(tramos, memo, ca, cb, abrir) {
  const A = `la captura del ${cuando(ca)}`, B = `la del ${cuando(cb)}`;
  const nc = (porque, detalle = "") => ({ estado: "no_comprobable", detalle,
    texto: `Que entre ${A} y ${B} no hubo otra no se puede comprobar con el paquete: ${porque}. ${SIN_PRUEBA}` });
  // La planilla de la captura en la que el mes figura es distinta de la
  // anterior: la tuvo que guardar esa misma captura. Si ya estaba guardada, el
  // mes figuraba en algo guardado antes, y la hoja no puede dar ese valor.
  if (!cb.planilla.guardada_en_esta_captura) {
    return { estado: "falla", detalle: cb.objeto,
      texto: `La planilla de la captura del ${cuando(cb)} NO se guardó en esa captura: ya estaba guardada de antes, y entonces esa no es la primera captura en la que el mes figura.` };
  }
  const la = lugarDe(tramos, ca.registro), lb = lugarDe(tramos, cb.registro);
  if (!la || !lb) return nc("no trae el anclaje de una de las dos");
  if (la.t !== lb.t) return nc("no trae los anclajes que van de una a la otra");
  if (la.i > lb.i) return nc("el anclaje de la más vieja es posterior al de la más nueva");
  // El motor ordena las capturas por la hora de la descarga (motor/indec.py),
  // que es la que la hoja da de cada una y ya se comprobo contra su registro.
  const hA = horaUtc(ca.capturado_utc, "la hora de la captura").ms, hB = horaUtc(cb.capturado_utc, "la hora de la captura").ms;
  if (!(hA < hB)) return nc("las dos capturas se superponen en el tiempo");
  // Una corrida que arranco antes de la captura mas nueva pudo subir su
  // registro hasta MAX_CORRIDA_MS despues: hay que mirar hasta ahi. El reloj
  // del almacen no es el de la corrida: se le da la misma holgura que al
  // comprobar cada archivo (SUBIDA_ANTES_MS).
  const r = anclajesHasta(tramos[la.t].pasos, la.i, lb.i, hB + MAX_CORRIDA_MS + SUBIDA_ANTES_MS, memo);
  if (!r.lista) return nc(r);
  const lista = r.lista;
  // Lo que listan los anclajes anteriores se subio antes del "desde" del primero.
  if (lista[0].desdeMs !== null && !(lista[0].desdeMs + SUBIDA_ANTES_MS < hA)) return nc("el anclaje anterior llega hasta menos de 15 minutos antes de la captura más vieja, y no se puede descartar que liste algo de ese momento");
  // De lo demas que listan esos anclajes solo se sabe entre que horas pudo
  // bajarse (claseDeObjeto).
  //   · una planilla que arranco despues de la captura anterior y ya estaba
  //     subida antes de la otra esta, con seguridad, en el medio: falla.
  //   · un registro que quiza esta en el medio se abre, si el paquete lo trae:
  //     otra captura entre las dos es una falla; una descarga fallida, una
  //     corrida que no pidio la planilla o una captura de antes o de despues,
  //     no cambian nada.
  //   · lo demas que no se puede descartar: no se puede comprobar.
  const propios = new Set([ca.registro.objeto, cb.registro.objeto, ca.objeto, cb.objeto]);
  const seguras = [], capturas = [], faltan = [], dudosos = [], cuenta = { registros: 0, huecos: 0, parciales: 0 };
  for (const a of lista) {
    for (const o of a.objetos) {
      const c = claseDeObjeto(o);
      if (!c || propios.has(o.clave)) continue;
      if (c.clase === "planilla" && c.desde > hA && c.hasta + SUBIDA_ANTES_MS < hB) { seguras.push(o.clave); continue; }
      if (!(c.desde <= hB && c.hasta + SUBIDA_ANTES_MS >= hA)) continue;
      if (c.clase !== "registro" || !c.conForma) { dudosos.push(o.clave); continue; }
      const bytes = abrir(o);
      if (!bytes) { faltan.push(o.clave); continue; }
      const dice = queDiceRegistro(bytes, o.clave);
      cuenta.registros++;
      if (dice === "hueco") cuenta.huecos++;
      else if (dice === "sin_planilla") cuenta.parciales++;
      else if (dice === "raro" || dice.captura === hA || dice.captura === hB) dudosos.push(o.clave);
      else if (dice.captura > hA && dice.captura < hB) capturas.push(o.clave);
    }
  }
  if (seguras.length) {
    return { estado: "falla", detalle: unosNombres(seguras),
      texto: `Entre ${A} y ${B} los anclajes listan otra planilla guardada de esta serie: la hoja NO puede dar ese valor como primera versión.` };
  }
  if (capturas.length) {
    return { estado: "falla", detalle: unosNombres(capturas),
      texto: `Entre ${A} y ${B} hay otra captura de la planilla del INDEC, que la hoja saltea: la hoja NO puede dar ese valor como primera versión.` };
  }
  if (dudosos.length) {
    return nc("los anclajes listan otro archivo del INDEC que pudo bajarse entre las dos, y con el paquete no se puede decir qué es", unosNombres(dudosos));
  }
  if (faltan.length) {
    const n = new Set(faltan).size;
    return nc(n === 1 ? "los anclajes listan otro registro de descarga del INDEC que pudo bajarse entre las dos, y el paquete no lo trae"
      : `los anclajes listan otros ${n} registros de descarga del INDEC que pudieron bajarse entre las dos, y el paquete no los trae`, unosNombres(faltan));
  }
  if (!r.cerrado) {
    return nc("no trae anclajes que lleguen hasta 6 horas después de la más nueva, y sin ellos no se puede descartar una corrida que todavía no hubiera terminado", detalleTramo(lista));
  }
  // 23.90-A: un anclaje prueba lo que habia guardado el dia en que se armo.
  let nota = "";
  if (lista[0].armadoMs > hB) {
    nota = (la.i === lb.i ? ` Las dos capturas figuran en un mismo anclaje, con fecha del ${fechaLarga(lista[0].armado)} (fecha UTC), posterior a las dos`
      : ` El anclaje que lista la captura del ${fechaLarga(ca.fecha)} tiene fecha del ${fechaLarga(lista[0].armado)} (fecha UTC), posterior a la captura del ${fechaLarga(cb.fecha)}`) +
      `: ${QUE_MUESTRA}`;
  }
  const medio = !cuenta.registros ? "no hay ningún otro registro de descarga del INDEC que pueda caer entre las dos"
    : `${cuenta.registros} registro(s) de descarga del INDEC que podían caer entre las dos, abiertos: ${cuenta.huecos} con la descarga fallida, ${cuenta.parciales} de corridas que no pidieron esta planilla y ${cuenta.registros - cuenta.huecos - cuenta.parciales} de capturas anteriores o posteriores`;
  return { estado: "ok", dias: diasDe(lista), detalle: `${detalleTramo(lista)} · ${medio}. ${SIN_LISTAR}`,
    texto: `Entre ${A} y ${B}, los anclajes (las listas diarias de lo guardado) no muestran ninguna otra captura de esta planilla ni otra planilla guardada de esta serie.${nota}` };
}

// 23.91-A: el mes no figuraba en ninguna planilla de la serie guardada antes de
// la captura anterior (ca). Asi no pudo figurar en una captura mas vieja y
// despues dejar de figurar: toda captura muestra una planilla guardada.
// `leer(o)`: los puntos de esa planilla (ya comprobada contra su anclaje),
// null si el paquete no la trae, o "raro" si no tiene la forma conocida.
function nuncaAntes(tramos, memo, periodo, ca, cb, leer) {
  const que = mesLargo(periodo), A = `la captura del ${cuando(ca)}`;
  const nc = (porque, detalle = "") => ({ estado: "no_comprobable", detalle,
    texto: `Que ${que} no haya figurado antes de ${A} no se puede comprobar con el paquete: ${porque}. ${SIN_PRUEBA}` });
  const la = lugarDe(tramos, ca.registro);
  if (!la) return nc("no trae su anclaje");
  if (!tramos[la.t].origen) return nc("no trae los anclajes desde el primero de la cadena");
  const hA = horaUtc(ca.capturado_utc, "la hora de la captura").ms;
  const r = anclajesHasta(tramos[la.t].pasos, 0, la.i, hA + MAX_CORRIDA_MS + SUBIDA_ANTES_MS, memo);
  if (!r.lista) return nc(r);
  const lista = r.lista;
  if (lista[0].desde !== null) return nc("el primer anclaje no arranca desde el principio");
  // La planilla de la captura anterior ya se leyo: el mes no figura. La de la
  // captura en la que figura se guardo en esa captura (continuidad).
  const propios = new Set([ca.objeto, cb.objeto]);
  const figura = [], faltan = [], dudosos = [], masLargas = [];
  // El motor no usa como valida una captura en la que la serie se achico contra
  // las anteriores (motor/indec.py): si una planilla de antes trae mas meses
  // que la de la captura anterior, esa captura pudo no ser valida.
  const deA = leer({ clave: ca.objeto }), largoA = Array.isArray(deA) ? deA.length : null;
  let leidas = 1;
  for (const a of lista) {
    for (const o of a.objetos) {
      const c = claseDeObjeto(o);
      if (!c || c.clase === "registro" || propios.has(o.clave) || c.desde > hA) continue;
      if (c.clase === "otro") { dudosos.push(o.clave); continue; }
      const puntos = leer(o);
      if (puntos === null) { faltan.push(o.clave); continue; }
      if (puntos === "raro") { dudosos.push(o.clave); continue; }
      leidas++;
      // Subida antes de la captura anterior: seguro que es de antes. Si no,
      // pudo bajarse despues de ella, y eso lo mira la continuidad.
      if (puntos.some((x) => x[0] === periodo)) (c.hasta + SUBIDA_ANTES_MS < hA ? figura : dudosos).push(o.clave);
      else if (largoA === null || puntos.length > largoA) masLargas.push(o.clave);
    }
  }
  if (figura.length) {
    return { estado: "falla", detalle: unosNombres(figura),
      texto: `${mayuscula(que)} YA figuraba en una planilla de esta serie guardada antes de ${A}: la hoja NO puede dar ese valor como primera versión.` };
  }
  if (dudosos.length) return nc("los anclajes listan otra planilla de esta serie, guardada antes o casi al mismo tiempo, que no se puede leer o ubicar", unosNombres(dudosos));
  if (faltan.length) {
    const n = new Set(faltan).size;
    return nc(n === 1 ? "los anclajes listan otra planilla de esta serie guardada antes, y el paquete no la trae"
      : `los anclajes listan otras ${n} planillas de esta serie guardadas antes, y el paquete no las trae`, unosNombres(faltan));
  }
  if (masLargas.length) return nc("una planilla de esta serie guardada antes trae más meses que la de esa captura, y una captura en la que la serie se achicó puede no ser válida", unosNombres(masLargas));
  if (!r.cerrado) return nc("no trae anclajes que lleguen hasta 6 horas después de ella", detalleTramo(lista));
  return { estado: "ok", dias: diasDe(lista), detalle: `${detalleTramo(lista)} · ${leidas} planilla(s) de la serie guardadas hasta esa captura, leídas. ${SIN_LISTAR}`,
    texto: `${mayuscula(que)} no figura en ninguna planilla de esta serie guardada antes de ${A}, desde el primer anclaje de la cadena. ` +
      `El primer anclaje tiene fecha del ${fechaLarga(lista[0].armado)} (fecha UTC): ${QUE_MUESTRA}` };
}

// Un mes que ya estaba en la primera captura (cf): desde el primer anclaje de
// la cadena, no hay nada del INDEC anterior a ella.
function primeraDelArchivo(tramos, memo, cf) {
  const F = `la captura del ${cuando(cf)}`;
  const nc = (porque, detalle = "") => ({ estado: "no_comprobable", detalle,
    texto: `Que ${F} es la primera del archivo no se puede comprobar con el paquete: ${porque}. ${SIN_PRUEBA}` });
  if (!cf.planilla.guardada_en_esta_captura) return nc("su planilla se guardó en una captura anterior, que el paquete no trae");
  const lf = lugarDe(tramos, cf.registro);
  if (!lf) return nc("no trae su anclaje");
  if (!tramos[lf.t].origen) return nc("no trae los anclajes desde el primero de la cadena");
  const hF = horaUtc(cf.capturado_utc, "la hora de la captura").ms;
  const r = anclajesHasta(tramos[lf.t].pasos, 0, lf.i, hF + MAX_CORRIDA_MS + SUBIDA_ANTES_MS, memo);
  if (!r.lista) return nc(r);
  const lista = r.lista;
  if (lista[0].desde !== null) return nc("el primer anclaje no arranca desde el principio");
  // Anterior, o quiza anterior: todo lo que arranco antes de esa descarga.
  const propios = new Set([cf.registro.objeto, cf.objeto]);
  const antes = [];
  for (const a of lista) {
    for (const o of a.objetos) {
      const c = claseDeObjeto(o);
      if (c && !propios.has(o.clave) && c.desde <= hF) antes.push(o.clave);
    }
  }
  if (antes.length) {
    const n = new Set(antes).size;
    return nc(n === 1 ? "los anclajes listan otro archivo del INDEC que puede ser anterior, y con el paquete no se puede decir qué es"
      : `los anclajes listan otros ${n} archivos del INDEC que pueden ser anteriores, y con el paquete no se puede decir qué son`, unosNombres(antes));
  }
  if (!r.cerrado) {
    return nc("no trae anclajes que lleguen hasta 6 horas después de ella, y sin ellos no se puede descartar una corrida anterior que todavía no hubiera terminado", detalleTramo(lista));
  }
  return { estado: "ok", dias: diasDe(lista), detalle: `${detalleTramo(lista)} · fuera de los de esta captura, ningún registro de descarga del INDEC ni planilla de la serie pudo bajarse antes. ${SIN_LISTAR}`,
    texto: `En los anclajes (las listas diarias de lo guardado), desde el primero de la cadena, no figura ninguna descarga del INDEC ni planilla guardada de esta serie anterior a ${F}. ` +
      `El primer anclaje tiene fecha del ${fechaLarga(lista[0].armado)} (fecha UTC): ${QUE_MUESTRA}` };
}

// La prueba de continuidad, mes por mes. Se apoya en lo que ya se comprobo de
// cada captura: que su registro esta en su anclaje, y que la cadena de cada
// sello llega a su cabeza (verificarAnclado y verificarConDosPruebas).
async function verificarContinuidad(paquete, hoja, finDe, controles) {
  const serie = hoja.pedido.serie, caps = hoja.capturas;
  const con = hoja.meses.filter((m) => m.resultado === "PRIMERA");
  const tramos = await tramosDeAnclajes(paquete, finDe), memo = new Map();
  const todos = tramos.flatMap((t) => t.pasos.map((p) => anclajeLeido(p, memo))).filter((a) => a);
  const horas = (m) => [horaUtc(caps[m.no_figuraba].capturado_utc, "la hora").ms, horaUtc(caps[m.figura].capturado_utc, "la hora").ms];

  // Lo que el paquete trae ademas de las capturas: solo lo que hace falta
  // (pedidosDeMes), y cada archivo tiene que ser el que lista su anclaje. Lo
  // que nadie comprueba no viaja en un paquete.
  const propios = new Set(caps.flatMap((c) => [c.objeto, c.registro.objeto])), pedidos = new Map();
  for (const m of con) for (const [k, o] of pedidosDeMes(todos, ...horas(m))) if (!propios.has(k)) pedidos.set(k, o);
  const deMas = Object.keys(paquete.archivos).filter((k) => !propios.has(k));
  const sobran = deMas.filter((k) => !pedidos.has(k));
  if (sobran.length) {
    control(controles, "paquete", "archivos", "falla", "El paquete trae archivos que la hoja no usa y que no hacen falta para comprobarla.", unosNombres(sobran));
    return;
  }
  const bytesDe = new Map(), otros = [];
  for (const k of deMas) {
    let b = null;
    try { b = base64ABytes(paquete.archivos[k], MAX_GZ); } catch { b = null; }
    if (b && await sha256Hex(b) === pedidos.get(k).sha256) bytesDe.set(k, b); else otros.push(k);
  }
  if (otros.length) {
    control(controles, "paquete", "archivos", "falla", "Un archivo que el paquete trae de más NO es el que lista su anclaje.", unosNombres(otros));
    return;
  }
  if (deMas.length) {
    control(controles, "paquete", "archivos", "ok",
      "Los archivos que el paquete trae además de las capturas son los que listan los anclajes, y son solo los que hacen falta para la prueba de continuidad.", `${deMas.length} archivo(s)`);
  }
  const abrir = (o) => bytesDe.get(o.clave) || null;
  const puntosDe = new Map();
  const leer = (o) => {
    if (!bytesDe.has(o.clave)) return null;
    if (!puntosDe.has(o.clave)) {
      let p;
      try { p = puntosDePlanilla(bytesDe.get(o.clave), serie); } catch { p = "raro"; }
      puntosDe.set(o.clave, p);
    }
    return puntosDe.get(o.clave);
  };
  // Las planillas y los registros de las capturas de la hoja ya se comprobaron; aca se leen de nuevo, por su clave.
  for (const k of propios) { try { bytesDe.set(k, base64ABytes(paquete.archivos[k], MAX_GZ)); } catch { /* ya dio falla antes */ } }

  // Un anclaje vale lo que vale su sello. Si alguno de los sellos de esos
  // anclajes no se pudo consultar, o todavia espera a Bitcoin, la prueba queda
  // igual que ese sello: nunca "ok".
  const segunSellos = (r) => {
    if (r.estado !== "ok") return r;
    const suyos = controles.filter((c) => r.dias.some((d) => c.rotulo === `sello ${d}`));
    const firme = (d) => ["publicado", "bitcoin"].every((n) => suyos.some((c) => c.rotulo === `sello ${d}` && c.nombre === n && c.estado === "ok"));
    if (r.dias.every(firme)) return r;
    const espera = suyos.some((c) => c.estado === "pendiente") && !suyos.some((c) => c.estado === "no_consultado");
    return { ...r, estado: espera ? "pendiente" : "no_consultado",
      texto: `${r.texto} Esto vale cuando estén confirmados los sellos diarios de esos anclajes: ${espera ? "alguno todavía espera a Bitcoin" : "alguno no se pudo consultar"}.` };
  };
  for (const m of hoja.meses) {
    const R = mesLargo(m.periodo);
    if (m.resultado === "PRIMERA") {
      const ca = caps[m.no_figuraba], cb = caps[m.figura];
      const r = segunSellos(entreDosCapturas(tramos, memo, ca, cb, abrir));
      control(controles, R, "continuidad", r.estado, r.texto, r.detalle);
      if (r.estado === "falla") continue;
      const h = segunSellos(nuncaAntes(tramos, memo, m.periodo, ca, cb, leer));
      control(controles, R, "historia", h.estado, h.texto, h.detalle);
    } else if (m.resultado === "YA_ESTABA") {
      const r = segunSellos(primeraDelArchivo(tramos, memo, caps[m.figura]));
      control(controles, R, "primera_del_archivo", r.estado, r.texto, r.detalle);
    }
  }
}

// La hoja de "primera version": cada captura que nombra, contra su planilla.
async function verificarPrimera(paquete, hoja, opciones, controles) {
  const serie = hoja.pedido.serie, lineas = hoja.grafico ? hoja.grafico.lineas : [];
  for (const m of hoja.meses) {
    if (m.resultado === "NO_DEMOSTRADA") {
      control(controles, mesLargo(m.periodo), "motivo", "no_comprobable",
        "Por qué no se puede demostrar la primera versión de ese mes no se puede comprobar con el paquete: la ventanilla comprueba capturas que existen.");
    } else if (m.resultado === "NO_FIGURA") {
      control(controles, mesLargo(m.periodo), "sin_captura", "no_comprobable",
        "Que ese mes no figura en ninguna captura de Guarismo no se puede comprobar con el paquete: la ventanilla comprueba capturas que existen.");
    }
  }
  if (hoja.capturas.some((c) => c.dia_de_sello === null)) throw new Error("una captura de la hoja todavia no tiene sus dos sellos: no se puede comprobar");
  const lista = hoja.capturas.map((cap, i) => {
    const R = `captura del ${cuando(cap)}`;
    // Lo que la hoja dice de ESTA captura: los meses que figuran en ella, los
    // que todavia no figuraban, y los puntos de su linea en el grafico.
    const dice = (puntos, huella) => {
      const mapa = new Map(puntos), problemas = [], vistos = [];
      for (const m of hoja.meses) {
        const p = m.periodo;
        if (m.figura === i) {
          if (!mapa.has(p)) problemas.push(`la planilla no incluye ${p} y la hoja dice que si`);
          else if (m.resultado !== "PRIMERA") vistos.push(`${p} figura`);
          else if (mapa.get(p) !== m.valor) problemas.push(`para ${p} la planilla dice ${mapa.get(p)} y la hoja ${m.valor}`);
          else vistos.push(`${p} → ${m.valor}`);
        }
        if (m.no_figuraba === i) {
          if (mapa.has(p)) problemas.push(`la planilla SI incluye ${p} y la hoja dice que no`);
          else vistos.push(`${p} no figura`);
        }
      }
      let n = 0, mal = 0;
      for (const l of lineas) {
        if (l.captura !== i) continue;
        for (const [p, v] of l.puntos) {
          n++;
          if (mapa.get(p) !== v && mal++ < 3) problemas.push(`el punto de ${p} del grafico no es el de la planilla`);
        }
      }
      return { problemas, bien: "Lo que la hoja dice de esta captura coincide con la planilla.",
        detalle: `${serie} · ${vistos.join(" · ")}${n ? ` · ${n} puntos del gráfico` : ""} · huella ${huella}` };
    };
    // La hora del sello que la hoja usa para decir "sellada antes" es la del sello.
    const despues = () => {
      let js = null;
      try { js = JSON.parse(paquete.sellos[cap.dia_de_sello].json); } catch { js = null; }
      const bien = js !== null && js.generado_utc === cap.sellado_utc;
      control(controles, R, "sello_hora", bien ? "ok" : "falla",
        bien ? "La hora del sello que usa la hoja es la que dice el sello diario." : "La hora del sello que usa la hoja NO es la que dice el sello diario.",
        `sello del ${cap.dia_de_sello} · ${cap.sellado_utc}`);
    };
    return { cap, R, dice, despues };
  });
  const finDe = await verificarConDosPruebas(paquete, lista, serie, opciones, controles, true);
  // Con una falla ya no hay nada que sumar: la prueba de continuidad se apoya
  // en que cada captura, su anclaje y su cadena cierren.
  if (!controles.some((c) => c.estado === "falla")) await verificarContinuidad(paquete, hoja, finDe, controles);
}

// ---------------------------------------------------------------------------
// La hoja de versiones capturadas, contra su paquete (motor/paquete_ediciones.py)
// ---------------------------------------------------------------------------

// Un registro de descarga, leido como lo lee motor/indec.py (y como lo lee el
// paquete, paquete_ediciones._entrada). que: "sin_planilla" (esa corrida no
// trae entrada de esta planilla), "hueco" (la descarga fallo), "captura", o
// "raro" (no se lee, o sus horas no cierran). hora: la de la descarga.
function entradaDeRegistro(bytes, clave) {
  try {
    const nombre = horaUtc(FORMA_REGISTRO.exec(clave)[1], "la hora del nombre").ms;
    const man = JSON.parse(dec.decode(bytes));
    if (!man || typeof man !== "object" || !Array.isArray(man.entradas) || !man.entradas.every((e) => e && typeof e === "object" && !Array.isArray(e))) return { que: "raro" };
    const filas = man.entradas.filter((e) => e.archivo === PLANILLA.archivo);
    if (!filas.length) return { que: "sin_planilla" };
    if (filas.length !== 1 || msDeAnclaje(man.capturado_utc) !== nombre) return { que: "raro" };
    const hora = msDeAnclaje(filas[0].capturado_utc);
    if (!(hora >= nombre && hora <= nombre + MAX_CORRIDA_MS)) return { que: "raro" };
    return { que: filas[0].error ? "hueco" : "captura", hora, fila: filas[0], objeto: esTexto(filas[0].objeto) ? filas[0].objeto : null };
  } catch { return { que: "raro" }; }
}

// LA REGLA DE "LOS DEMAS REGISTROS", la misma de motor/paquete_ediciones.py
// (pedidos_del_tramo): de los anclajes del paquete, todo registro de descarga
// con la forma conocida cuya hora de nombre es anterior o igual a la ultima
// captura y cuya subida, mas 15 minutos, no es anterior a la primera.
function registrosDelTramo(lista, hP, hU) {
  const out = new Map();
  for (const a of lista) {
    for (const o of a.objetos) {
      const m = FORMA_REGISTRO.exec(o.clave);
      let ms = null;
      if (m) { try { ms = horaUtc(m[1], "la hora del nombre").ms; } catch { ms = null; } }
      if (ms !== null && ms <= hU && o.subida + SUBIDA_ANTES_MS >= hP) out.set(o.clave, o);
    }
  }
  return out;
}

// Que entre la primera y la ultima captura no hubo otra captura de esta
// planilla ni otra planilla guardada que las que la hoja cuenta o nombra (T3 y
// T4). x: { hoja, malas, tramos, memo, bytesDe, hP, hU }. Devuelve
// { estado, texto, detalle, dias }.
function sinOtrasEnElTramo(x) {
  const { hoja, tramos, memo, bytesDe, hP, hU } = x;
  const caps = hoja.capturas, cP = caps[hoja.tramo.primera], cU = caps[hoja.tramo.ultima];
  const A = `la captura del ${cuando(cP)}`, B = `la del ${cuando(cU)}`;
  const nc = (porque, detalle = "") => ({ estado: "no_comprobable", detalle,
    texto: `No se puede comprobar con el paquete que entre ${A} y ${B} no hubo otra captura de la planilla del INDEC ni otra planilla guardada que las que la hoja cuenta o nombra: ${porque}. ${SIN_PRUEBA}` });
  const mal = (texto, detalle = "") => ({ estado: "falla", texto, detalle });
  const lu = lugarDe(tramos, cU.registro);
  if (!lu) return nc("no trae el anclaje de la última captura");
  if (!tramos[lu.t].origen) return nc("no trae los anclajes desde el primero de la cadena");
  const r = anclajesHasta(tramos[lu.t].pasos, 0, lu.i, hU + MAX_CORRIDA_MS + SUBIDA_ANTES_MS, memo);
  if (!r.lista) return nc(r);
  const lista = r.lista;
  if (lista[0].desde !== null) return nc("el primer anclaje no arranca desde el principio");

  const planillas = hoja.columnas.filter((c) => c.tipo === "planilla");
  const dePlanillas = new Set(planillas.map((c) => caps[c.captura].objeto));
  const h0 = nombrada(NOMBRE_PLANILLA, caps[planillas[0].captura].objeto, "la planilla").ms;
  const contados = new Set(hoja.registros.map((g) => g.registro));
  const propios = new Set([...contados, ...caps.map((c) => c.registro.objeto)]);
  const nombrados = new Map(); // los registros de lo que no se puede usar (T16)
  const sueltas = new Set();   // las planillas que la hoja nombra como algo que no se puede usar
  for (const c of hoja.columnas) {
    if (c.tipo === "planilla") continue;
    if (esTexto(c.objeto)) sueltas.add(c.objeto);
    for (const g of c.registros) nombrados.set(g.registro, g.sha256_registro);
  }

  // Los registros
  const pedidos = registrosDelTramo(lista, hP, hU);
  const faltan = [], dudosos = [], otras = [], deNombrados = new Set();
  const cuenta = { fallidas: 0, parciales: 0, fuera: 0, nombrados: 0 };
  // De los registros de lo que la hoja dice que no se puede usar: cuantos se
  // leen como una captura sin error, y de esos, cuantos nombran una planilla
  // que la hoja muestra. No es una falla (una captura puede no servir por algo
  // que el registro no dice), pero se informa: verificarVersiones lo dice.
  const vistos = { limpios: 0, deColumna: 0 };
  for (const clave of nombrados.keys()) {
    if (!pedidos.has(clave)) return mal(`La hoja nombra, en algo que no se puede usar, un registro de descarga que los anclajes NO listan entre los que pudieron bajarse entre ${A} y ${B}.`, nombreDe(clave));
  }
  for (const [clave, o] of pedidos) {
    if (propios.has(clave)) continue;
    if (nombrados.has(clave) && nombrados.get(clave) !== null && nombrados.get(clave) !== o.sha256) {
      return mal("Un registro de algo que la hoja dice que no se puede usar NO tiene la huella que lista su anclaje.", nombreDe(clave));
    }
    const bytes = bytesDe.get(clave);
    if (!bytes) { faltan.push(clave); continue; }
    const e = entradaDeRegistro(bytes, clave);
    if (nombrados.has(clave)) {
      cuenta.nombrados++;
      if (e.objeto) deNombrados.add(e.objeto);
      if (e.que === "captura") { vistos.limpios++; if (dePlanillas.has(e.objeto)) vistos.deColumna++; }
    }
    else if (e.que === "sin_planilla") cuenta.parciales++;
    else if (e.que === "raro") dudosos.push(clave);
    else if (!(e.hora >= hP && e.hora <= hU)) cuenta.fuera++;
    else if (e.que === "hueco") cuenta.fallidas++;
    else otras.push(clave);
  }
  if (otras.length) return mal(`Entre ${A} y ${B} hay otra captura de la planilla del INDEC que la hoja NO cuenta ni nombra.`, unosNombres(otras));
  // Lo demas del INDEC que listan esos anclajes: otra planilla de la serie
  const sinNombrar = [], raras = [], listadas = new Set();
  for (const a of lista) {
    for (const o of a.objetos) {
      const c = claseDeObjeto(o);
      if (!c || c.clase === "registro" && c.conForma) continue;
      if (c.clase === "registro") { if (c.desde <= hU && c.hasta + SUBIDA_ANTES_MS >= hP) raras.push(o.clave); continue; }
      if (c.clase === "otro") { if (c.hasta + SUBIDA_ANTES_MS >= h0 && c.desde <= hU) raras.push(o.clave); continue; }
      listadas.add(o.clave);
      if (c.desde > h0 && c.desde <= hU && !dePlanillas.has(o.clave) && !sueltas.has(o.clave) && !deNombrados.has(o.clave)) sinNombrar.push(o.clave);
    }
  }
  if (sinNombrar.length) return mal(`Entre ${A} y ${B} los anclajes listan otra planilla guardada de esta serie que la hoja NO muestra ni nombra.`, unosNombres(sinNombrar));
  for (const k of sueltas) {
    if (!listadas.has(k)) return mal("La hoja nombra, como algo que no se puede usar, una planilla que los anclajes NO listan.", nombreDe(k));
  }
  if (cuenta.fallidas !== hoja.tramo.descargas_fallidas && !faltan.length && !dudosos.length) {
    const tantas = (n) => (n === 1 ? "1 descarga fallida" : `${n} descargas fallidas`);
    return mal(`Entre ${A} y ${B} los registros muestran ${tantas(cuenta.fallidas)}, y la hoja dice ${tantas(hoja.tramo.descargas_fallidas)}.`);
  }
  if (dudosos.length || raras.length) {
    return nc("los anclajes listan otro archivo del INDEC que pudo bajarse entre esas dos capturas, y con el paquete no se puede decir qué es", unosNombres([...dudosos, ...raras]));
  }
  if (faltan.length) {
    const n = new Set(faltan).size;
    return nc(n === 1 ? "los anclajes listan otro registro de descarga del INDEC que pudo bajarse entre esas dos capturas, y el paquete no lo trae"
      : `los anclajes listan otros ${n} registros de descarga del INDEC que pudieron bajarse entre esas dos capturas, y el paquete no los trae`, unosNombres(faltan));
  }
  if (!r.cerrado) {
    return nc("no trae anclajes que lleguen hasta 6 horas después de la última captura, y sin ellos no se puede descartar una corrida que todavía no hubiera terminado", detalleTramo(lista));
  }
  // 23.90-A: un anclaje prueba lo que habia guardado el dia en que se armo.
  const nota = lista[0].armadoMs > hP ? ` El primer anclaje tiene fecha del ${fechaLarga(lista[0].armado)} (fecha UTC): ${QUE_MUESTRA}` : "";
  const otrosN = cuenta.fallidas + cuenta.parciales + cuenta.fuera + cuenta.nombrados;
  const medio = !otrosN ? "no hay ningún otro registro de descarga del INDEC que pueda caer entre la primera y la última captura"
    : `${otrosN === 1 ? "1 registro de descarga del INDEC que podía caer entre la primera y la última captura, abierto" : `${otrosN} registros de descarga del INDEC que podían caer entre la primera y la última captura, abiertos`}: ${cuenta.fallidas} con la descarga fallida, ${cuenta.parciales} de descargas que no pidieron la planilla del INDEC, ${cuenta.fuera} de descargas anteriores o posteriores y ${cuenta.nombrados} de lo que la hoja dice que no se puede usar`;
  return { estado: "ok", dias: diasDe(lista), vistos, nombrados: cuenta.nombrados, detalle: `${detalleTramo(lista)} · ${medio}. ${SIN_LISTAR}`,
    texto: `Entre ${A} y ${B}, los anclajes (las listas diarias de lo guardado) no muestran otra captura de la planilla del INDEC ni otra planilla guardada que las que la hoja cuenta o nombra.${nota}` };
}

// La hoja de versiones capturadas: cada captura que nombra, contra su planilla;
// cada captura que cuenta, contra su registro; y que en el tramo no hay otras.
async function verificarVersiones(paquete, rehecha, opciones, controles) {
  const hoja = rehecha.hoja, serie = hoja.pedido.serie, caps = hoja.capturas, periodos = hoja.pedido.periodos;
  const planillas = hoja.columnas.filter((c) => c.tipo === "planilla");
  if (caps.some((c) => c.dia_de_sello === null)) throw new Error("una captura de la hoja todavia no tiene sus dos sellos: no se puede comprobar");
  // La columna de cada planilla, por su nombre
  const columnaDe = new Map(planillas.map((c) => [caps[c.captura].objeto, c]));
  const lista = caps.map((cap) => {
    const R = `captura del ${cuando(cap)}`, col = columnaDe.get(cap.objeto);
    // Lo que la hoja dice de la planilla de ESTA captura: el valor de cada mes, o que no figura.
    const dice = (puntos, huella) => {
      const mapa = new Map(puntos), problemas = [], vistos = [];
      if (!col) problemas.push("la hoja no muestra la planilla de esta captura");
      else {
        for (const p of periodos) {
          const v = col.valores[p];
          if (v === null) { if (mapa.has(p)) problemas.push(`la planilla SI incluye ${p} y la hoja dice que no`); else vistos.push(`${p} no figura`); }
          else if (!mapa.has(p)) problemas.push(`la planilla no incluye ${p} y la hoja dice que si`);
          else if (mapa.get(p) !== v) problemas.push(`para ${p} la planilla dice ${mapa.get(p)} y la hoja ${v}`);
          else vistos.push(`${p} → ${v}`);
        }
      }
      return { problemas: problemas.slice(0, 6), bien: "Lo que la hoja dice de la planilla de esta captura coincide con la planilla.",
        detalle: `${serie} · ${vistos.slice(0, 4).join(" · ")}${vistos.length > 4 ? ` · y ${vistos.length - 4} más` : ""} · huella ${huella}` };
    };
    const despues = () => {
      let js = null;
      try { js = JSON.parse(paquete.sellos[cap.dia_de_sello].json); } catch { js = null; }
      const bien = js !== null && js.generado_utc === cap.sellado_utc;
      control(controles, R, "sello_hora", bien ? "ok" : "falla",
        bien ? "La hora del sello que usa la hoja es la que dice el sello diario." : "La hora del sello que usa la hoja NO es la que dice el sello diario.",
        `sello del ${cap.dia_de_sello} · ${cap.sellado_utc}`);
    };
    return { cap, R, dice, despues };
  });
  const finDe = await verificarConDosPruebas(paquete, lista, serie, opciones, controles, true);
  if (controles.some((c) => c.estado === "falla")) return;

  const tramos = await tramosDeAnclajes(paquete, finDe), memo = new Map();
  const hP = rehecha.ms[hoja.tramo.primera], hU = rehecha.ms[hoja.tramo.ultima];
  // 23.125 (31-dic-2026). El rotulo es tambien el titulo del grupo en la pagina, que lo
  // compara letra por letra para ordenarlo (index.html, "tanda"): si cambia aca, cambia alla.
  const T = "las capturas, de la primera a la última";
  const A = `la captura del ${cuando(caps[hoja.tramo.primera])}`, B = `la del ${cuando(caps[hoja.tramo.ultima])}`;

  // Lo que el paquete trae ademas de las capturas que la hoja nombra: los
  // registros de las que cuenta y los demas del tramo, y nada mas. Cada uno
  // tiene que ser el que lista su anclaje.
  const todos = tramos.flatMap((t) => t.pasos.map((p) => anclajeLeido(p, memo))).filter((a) => a);
  const listado = new Map();
  for (const a of todos) for (const o of a.objetos) if (!listado.has(o.clave)) listado.set(o.clave, { ...o, anclaje: a.clave, dia: a.dia });
  const suyos = new Set(caps.flatMap((c) => [c.objeto, c.registro.objeto]));
  const contados = new Set(hoja.registros.map((g) => g.registro));
  const pedidos = registrosDelTramo(todos, hP, hU);
  const deMas = Object.keys(paquete.archivos).filter((k) => !suyos.has(k));
  const sobran = deMas.filter((k) => !contados.has(k) && !pedidos.has(k));
  if (sobran.length) {
    control(controles, "paquete", "archivos", "falla", "El paquete trae archivos que la hoja no usa y que no hacen falta para comprobarla.", unosNombres(sobran));
    return;
  }
  const bytesDe = new Map(), otros = [];
  for (const k of deMas) {
    let b = null;
    try { b = base64ABytes(paquete.archivos[k], MAX_GZ); } catch { b = null; }
    const o = listado.get(k);
    if (b && o && await sha256Hex(b) === o.sha256) bytesDe.set(k, b); else otros.push(k);
  }
  if (otros.length) {
    control(controles, "paquete", "archivos", "falla", "Un registro de descarga que trae el paquete NO es el que lista su anclaje.", unosNombres(otros));
    return;
  }
  for (const k of suyos) { try { bytesDe.set(k, base64ABytes(paquete.archivos[k], MAX_GZ)); } catch { /* ya dio falla antes */ } }

  // Cada captura que la hoja cuenta (T4): su registro esta en el paquete,
  // figura con su huella en el anclaje que la hoja cita, se subio a una hora
  // compatible con la de su nombre, y dice lo que la hoja dice de esa captura.
  const mal = [], diasReg = new Set();
  for (const g of hoja.registros) {
    const col = hoja.columnas[g.columna], cap = caps[col.captura], o = listado.get(g.registro);
    const b = bytesDe.get(g.registro), n = nombrada(NOMBRE_REGISTRO, g.registro, "el registro");
    let porque = null;
    if (!b) porque = "no está en el paquete";
    else if (!o || o.anclaje !== g.anclaje_registro || o.sha256 !== g.sha256_registro) porque = "no figura con su huella en el anclaje que cita la hoja";
    else if (!(o.subida >= n.ms - SUBIDA_ANTES_MS && o.subida <= n.ms + MAX_CORRIDA_MS)) porque = "su hora no es compatible con la hora de subida que registró el anclaje";
    else {
      const e = entradaDeRegistro(b, g.registro), f = e.fila;
      if (e.que !== "captura") porque = "no es el registro de una captura (la descarga falló, o sus horas no cierran)";
      else if (new Date(e.hora).toISOString().slice(0, 19) + "Z" !== g.capturado_utc) porque = "dice otra hora de captura";
      else if (f.objeto !== cap.objeto || f.sha256 !== cap.sha256_objeto) porque = "no nombra la planilla de su columna";
      else if (f.cambio !== g.guardo) porque = "no coincide si la planilla se guardó en esa captura";
      else if (f.url !== URL_INDEC) porque = "dice otra dirección";
      else if (f.url_final !== undefined && !/^https?:\/\/([\w-]+\.)*indec\.gob\.ar\//.test(esTexto(f.url_final) ? f.url_final : "")) porque = "dice que la descarga terminó en otro sitio";
    }
    if (porque) mal.push(`${nombreDe(g.registro)}: ${porque}`); else diasReg.add(o.dia);
  }
  // Un anclaje vale lo que vale su sello (igual que en la hoja de primera version).
  const segunSellos = (r) => {
    if (r.estado !== "ok") return r;
    const de = controles.filter((c) => r.dias.some((d) => c.rotulo === `sello ${d}`));
    const firme = (d) => ["publicado", "bitcoin"].every((k) => de.some((c) => c.rotulo === `sello ${d}` && c.nombre === k && c.estado === "ok"));
    if (r.dias.every(firme)) return r;
    const espera = de.some((c) => c.estado === "pendiente") && !de.some((c) => c.estado === "no_consultado");
    return { ...r, estado: espera ? "pendiente" : "no_consultado",
      texto: `${r.texto} Esto vale cuando estén confirmados los sellos diarios de esos anclajes: ${espera ? "alguno todavía espera a Bitcoin" : "alguno no se pudo consultar"}.` };
  };
  const n = hoja.registros.length;
  const g = mal.length ? { estado: "falla", texto: `De las ${n} capturas que la hoja cuenta, ${mal.length === 1 ? "1 NO tiene" : `${mal.length} NO tienen`} un registro de descarga que diga lo mismo que la hoja.`,
    detalle: mal.slice(0, 3).join(" · ") + (mal.length > 3 ? ` · y ${mal.length - 3} más` : "") }
    : segunSellos({ estado: "ok", dias: [...diasReg].sort(), detalle: `${n} registros · sellos ${[...diasReg].sort().join(", ")}`,
      texto: `Cada una de las ${n} capturas válidas que la hoja cuenta tiene su registro de descarga en el paquete. Cada registro figura, con su huella, en un anclaje (una lista diaria de lo guardado) de la cadena, y coincide con lo que la hoja lleva anotado de esa captura: la fecha y la hora, qué planilla era y si se guardó en esa captura.` });
  control(controles, T, "registros", g.estado, g.texto, g.detalle);
  if (g.estado === "falla") return;

  const r = segunSellos(sinOtrasEnElTramo({ hoja, tramos, memo, bytesDe, hP, hU }));
  control(controles, T, "continuidad", r.estado, r.texto, r.detalle);
  if (r.estado === "falla") return;
  if (hoja.tramo.primera_del_archivo) {
    const f = segunSellos(primeraDelArchivo(tramos, memo, caps[hoja.tramo.primera]));
    control(controles, T, "primera_del_archivo", f.estado, f.texto, f.detalle);
  }
  // 23.119-B: con algo que no se puede usar, la hoja no afirma que las versiones sean todas.
  if (!hoja.tramo.completa) {
    // El detalle sale solo si el tramo se llego a recorrer (r.vistos): si no, no se conto nada.
    const v = r.vistos, k = r.nombrados;
    const visto = !v ? ""
      : k === 0 ? "Ningún registro de descarga de eso viene en el paquete"
      : `${k === 1 ? "1 registro de descarga de eso viene" : `${k} registros de descarga de eso vienen`} en el paquete: ${v.limpios} se ${v.limpios === 1 ? "lee" : "leen"} como una captura sin error, y de esos, ${v.deColumna} ${v.deColumna === 1 ? "nombra" : "nombran"} una planilla que la hoja muestra`;
    control(controles, T, "no_se_puede_usar", "no_comprobable",
      `La hoja dice que entre ${A} y ${B} hay algo guardado que no se puede usar, y que las versiones que muestra pueden no ser todas. Con el paquete no se puede comprobar por qué no se puede usar ni qué versión traía.`,
      visto);
  }
}

// Cada sello se comprueba afuera una sola vez, aunque lo usen varios archivos.
// lista: [{ cap, R, dice, despues? }]. Devuelve finDe: la cabeza a la que llega
// la cadena de cada sello del paquete. deMas: ver controlarPaquete2.
async function verificarConDosPruebas(paquete, lista, serie, opciones, controles, deMas = false) {
  controlarPaquete2(paquete, lista.map((x) => x.cap), deMas);
  const cadenas = new Map(), sellados = []; // cada cadena se calcula una sola vez
  const finDe = (d) => {
    if (!cadenas.has(d)) cadenas.set(d, encadenar(paquete.sellos[d].cadena.previo, paquete.sellos[d].cadena.pasos));
    return cadenas.get(d);
  };
  for (const x of lista) {
    const suyos = await verificarCapturaIndec(x.cap, x.R, serie, x.dice, paquete, finDe, controles);
    if (suyos.length && x.despues) x.despues();
    sellados.push(...suyos);
  }
  for (const d of [...new Set(sellados.map((x) => x.dia))].sort()) {
    const suyos = sellados.filter((x) => x.dia === d).sort((a, b) => a.ms - b.ms);
    const s = paquete.sellos[d];
    await verificarSello(`sello ${d}`, { textoSello: s.json, ots: s.ots_base64, archivoSello: `sellos/${d}.json`,
      primero: suyos[0], ultimo: suyos[suyos.length - 1], indec: true }, opciones, controles);
  }
  // El sello que cierra la cadena (23.92-A): no lo usa ninguna captura, y se
  // comprueba igual: la cadena llega a su cabeza, es el publicado y esta en
  // Bitcoin. Lo que incluye es su ultimo anclaje.
  const usados = new Set(lista.flatMap((x) => [x.cap.planilla.dia_de_sello, x.cap.registro.dia_de_sello]));
  for (const d of Object.keys(paquete.sellos).filter((k) => !usados.has(k)).sort()) {
    if (controles.some((c) => c.estado === "falla")) break;
    const s = paquete.sellos[d], pasos = s.cadena.pasos;
    let js = null, t = NaN;
    try { js = JSON.parse(s.json); t = msDeAnclaje(JSON.parse(pasos[pasos.length - 1].texto).generado_utc); } catch { js = null; }
    const cab = js?.cabezas?.boveda, fin = await finDe(d);
    const bien = Boolean(cab) && Number.isFinite(t) && fin === cab.hash_cadena && js.fecha === d && s.dia === d && s.archivo === `sellos/${d}.json`;
    if (!control(controles, `sello ${d}`, "cadena", bien ? "ok" : "falla",
      bien ? `Los anclajes que siguen a las capturas llegan al sello diario del ${fechaLarga(d)} (fecha UTC).` : "La cadena recalculada NO llega al sello que trae el paquete.",
      `${pasos.length} anclaje(s) · cabeza ${fin}`)) continue;
    const ultimo = { dia: d, ms: t, utc: new Date(t).toISOString().slice(0, 19) + "Z" };
    await verificarSello(`sello ${d}`, { textoSello: s.json, ots: s.ots_base64, archivoSello: `sellos/${d}.json`,
      primero: ultimo, ultimo, indec: true }, opciones, controles);
  }
  return finDe;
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
    // La caratula y su paquete van juntos: ni una sin el otro.
    const esCaratula = Boolean(leida) && typeof leida === "object" && leida.esquema === ESQUEMA_CONJUNTO && leida.tipo === "conjunto";
    if (esCaratula !== (paquete.esquema === PAQUETE_CONJUNTO)) throw new Error("el paquete no es del tipo que corresponde a esta hoja");
    if (esCaratula) {
      hoja = await verificarConjunto(paquete, leida, okHoja, Boolean(esperado), op, controles, { control, canonPython, dondeDifieren, sha256Hex, verificarPaquete, TIEMPO_MAXIMO_MS });
      throw Object.assign(new Error("conjunto"), { yaContado: true });
    }
    // ENGANCHENOVEDADES: si la hoja es de novedades, la comprueba su archivo, con las piezas de este.
    if (leida && typeof leida === "object" && leida.esquema === ESQUEMA_NOVEDADES && leida.tipo === "novedades") {
      hoja = await verificarNovedades(paquete, leida, okHoja, Boolean(esperado), op, controles, {
        control, verificarSello, encadenar, canonPython, conComa, fechaLarga, sha256Hex, base64ABytes, msDeAnclaje, dondeDifieren,
      });
      throw Object.assign(new Error("novedades"), { yaContado: true });
    }
    if (leida && typeof leida === "object" && leida.esquema === ESQUEMA_DOCUMENTO && leida.tipo === "documento") {
      hoja = await verificarDocumento(paquete, leida, okHoja, Boolean(esperado), op, controles, {
        control, verificarSello, encadenar, canonPython, conComa, fechaLarga, sha256Hex, base64ABytes, msDeAnclaje, dondeDifieren,
      });
      throw Object.assign(new Error("documento"), { yaContado: true });
    }
    if (leida && typeof leida === "object" && leida.esquema === ESQUEMA_SERIE && leida.tipo === "serie") {
      hoja = await verificarSerie(paquete, leida, okHoja, Boolean(esperado), op, controles, {
        control, canonPython, conComa, decimalPlano, fechaLarga, periodoLargo, de, a_, hay, sha256Hex, base64ABytes, gunzip, dondeDifieren,
        tramoPuntos, puntosCompactos, puntosComoTexto, puntosDePlanilla, SERIES_INDEC, capturaEsperada, origenTexto, origenTextoIndec,
        verificarCaptura, verificarConDosPruebas, dichoIndec,
      });
      throw Object.assign(new Error("serie"), { yaContado: true });
    }
    // Dos hojas comparten el esquema guarismo.hoja/2: se distinguen por la plantilla.
    const versiones = Boolean(leida) && leida.esquema === HOJA_PRIMERA && leida.plantilla === PLANTILLA_VERSIONES;
    const primera = Boolean(leida) && leida.esquema === HOJA_PRIMERA && !versiones;
    let esperada, rehecha = null;
    try {
      if (versiones) rehecha = hojaEsperadaVersiones(leida);
      esperada = versiones ? rehecha.hoja : primera ? hojaEsperadaPrimera(leida).hoja : hojaEsperada(leida);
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
      const indec = primera || versiones || esperada.plantilla === PLANTILLA_INDEC;
      if (indec !== (paquete.esquema === "guarismo.paquete/2")) throw new Error("el paquete no es del tipo que corresponde a esta hoja");
      if (primera) await verificarPrimera(paquete, esperada, op, controles);
      if (versiones) await verificarVersiones(paquete, rehecha, op, controles);
      for (const cap of primera || versiones ? [] : esperada.capturas) {
        if (RESULTADOS_SIN.has(cap.resultado)) {
          control(controles, cap.rotulo, "sin_captura", "no_comprobable",
            "Que ese día no hubo una captura válida no se puede comprobar con el paquete: la ventanilla comprueba capturas que existen.");
          continue;
        }
        if (indec) continue; // van juntas, abajo: comparten archivos y sellos
        const prueba = (Array.isArray(paquete.capturas) ? paquete.capturas : []).find((p) => p && p.rotulo === cap.rotulo);
        await verificarCaptura(cap, prueba, esperada, op, controles);
      }
      if (indec && !primera && !versiones) await verificarCapturasIndec(paquete, esperada, op, controles);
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
