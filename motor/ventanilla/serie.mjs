// motor/ventanilla/serie.mjs — COMPRUEBA LA HOJA "SERIE ENTERA A UNA FECHA". Testigo: VENTANILLASERIE.
//
// ARCHIVO APARTE (criterio de la 23.152-A). verificar.mjs lo llama con un enganche chico y le presta sus
// piezas. El paquete es el de siempre para esa captura: la planilla y su registro (INDEC), o la foto de
// datos.gob. Con eso solo:
//   1. se lee la serie ENTERA de la captura y se rehacen la hoja y "serie.csv" (que no viaja): la hoja tiene
//      que dar byte a byte, y nombra la huella del archivo;
//   2. la captura, su anclaje, su cadena, su sello publicado y Bitcoin: las piezas de siempre, sin cambios.
// El archivo rehecho queda en archivoDeSerie(paquete), para el boton de la pagina.
//
// Los textos de la hoja NO se escriben a mano: los genera un script desde motor/hoja_serie.py.

export const PLANTILLA_SERIE = "plantilla-serie-2027-01-02c";
export const ESQUEMA_SERIE = "guarismo.hoja/2";

// Generado desde motor/hoja_serie.py. No tocar a mano.
const T = {
  S1: "GUARISMO · Serie entera",
  S2: "La serie «{nombre}»: todos los períodos que traía la captura de Guarismo del {cuando}.",
  S3: "Guarismo baja la serie en un momento y anota la fecha y la hora: eso es una captura. Antes o después, el sitio de donde se bajó pudo mostrar otra cosa. Ese día puede haber otras capturas de la serie: esta hoja muestra solo la que nombra.",
  S4: "En esa captura, la serie traía {n} períodos, {de} {a}.",
  S4_UNO: "En esa captura, la serie traía un solo período: {periodo}.",
  S4_HUECO: "Si entre el primero y el último falta alguno, la serie no lo traía en esa captura.",
  S4_VACIO_UNO: "Uno de esos períodos figuraba sin valor: en el archivo, su renglón no trae número.",
  S4_VACIOS: "De esos períodos, {k} figuraban sin valor: en el archivo, su renglón no trae número.",
  S5: "Todos los períodos, con el valor que tenía cada uno en esa captura, están en el archivo «serie.csv». Se entrega junto con esta hoja. También se puede bajar de la página al comprobarla. La huella es un código de 64 letras y números que se calcula a partir del archivo. Si el archivo cambia en algo, el código cambia.",
  COLUMNAS: ["Captura", "Serie", "Unidad", "Períodos", "Primer período", "Último período", "Archivo", "Tamaño", "Huella del archivo (SHA-256)"],
  CON_VALOR: "{periodo}: {valor}",
  SIN_VALOR: "{periodo}: sin valor",
  SIN_UNIDAD: "No declarada",
  S6: "El archivo tiene un renglón por período y dos columnas, «Período» y «Valor». {clave} es {periodo}. Cada número va completo, con coma decimal y sin puntos de miles. Una planilla de cálculo puede cambiar lo que trae el archivo al abrirlo: tomar un período por una fecha, recortar cifras o, si no usa coma decimal, leer otro número. Si se lo guarda desde ahí, puede dejar de ser el mismo archivo.",
  S7: "Esta hoja dice qué mostraba la serie en la captura que nombra. No afirma que los valores sean correctos, ni dice qué mostraba la serie antes o después de esa captura.",
  S8: "Un sello prueba que lo sellado ya existía cuando se selló. La fecha y la hora de la captura son las que anotó Guarismo.",
  ENCABEZADO: ["Período", "Valor"],
  ARCHIVO: "serie.csv",
  PRESENTA: "Guarismo guarda copias fechadas de datos que publican otros. No produce esos datos.",
  COMPROBAR: "Para comprobarla hace falta el archivo con la prueba, que se entrega con esta hoja. Se carga en guarismo.com.ar/verificar; el QR abre esa página. Quien tenga ese archivo puede comprobar la hoja, sin ser cliente y sin crear una cuenta. La huella que muestra la página tiene que ser igual a la de la hoja impresa.",
  CUANDO: "{dia} a las {hora}",
  BYTES: "{n} bytes",
  HORAS: "Las horas son de Argentina (UTC−3).",
};

export const CONTROLES = {
  archivoOk: "La huella de «serie.csv» que nombra la hoja es la del archivo que sale de la captura del paquete: un renglón por cada período que traía la serie, con el mismo número, o sin número si no traía valor.",
  archivoMal: "La huella de «serie.csv» que nombra la hoja NO es la del archivo que sale de la captura del paquete.",
  textoOk: "El texto de la hoja es el que Guarismo arma con estos datos.",
  textoMal: "El texto o los datos de la hoja NO son los que Guarismo arma con estos datos.",
  formaMal: "La hoja NO tiene la forma de una hoja de Guarismo.",
  capturaMal: "La serie del paquete NO se pudo leer o no es la que cita la hoja.",
  emision: "Se comprobaron los datos de la hoja. Con el paquete solo no se puede saber si esta hoja la entregó Guarismo.",
  limites: "Con el paquete no se puede comprobar que el sitio haya entregado esos datos en esa fecha y hora: es lo que Guarismo anotó al bajarlos. Tampoco se puede saber si esa captura es la última del día, cuántas hubo ese día, si Guarismo la descartó por incompleta, ni si los sellos que muestra la hoja son los primeros que la incluyen: se comprueba que la incluyen.",
  paqueteMal: "El paquete no se pudo leer.",
};

const esTexto = (v) => typeof v === "string";
const esObjeto = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
const SUELTO = /[\ud800-\udfff]/u;
const MAX_ARCHIVO = 32 * 1024 * 1024;
const poner = (texto, valores) => texto.replace(/\{(\w+)\}/g, (_, k) => valores[k]);
const HECHOS = new WeakMap();
/** Los bytes de "serie.csv", solo si la comprobacion de ese paquete termino sin ninguna falla. */
export const archivoDeSerie = (paquete) => (paquete && typeof paquete === "object" && HECHOS.get(paquete)) || null;

class Falla extends Error {
  constructor(control, detalle) { super(detalle); this.control = control; }
}
const falla = (control, detalle) => { throw new Falla(control, detalle); };
const mismas = (o, claves) => esObjeto(o) && Object.keys(o).length === claves.length && claves.every((k) => Object.hasOwn(o, k));

// La foto de datos.gob con su prueba: los campos justos en cada nivel. Lo que nadie comprueba no viaja.
function capturaJusta(c, cap) {
  return mismas(c, ["rotulo", "objeto", "cadena", "sello"]) && c.rotulo === cap.rotulo
    && mismas(c.objeto, ["clave", "sha256", "bytes", "gz_base64"]) && c.objeto.clave === cap.objeto && c.objeto.sha256 === cap.sha256_objeto
    && esTexto(c.objeto.gz_base64) && c.objeto.bytes === Math.floor(c.objeto.gz_base64.replace(/=+$/, "").length * 3 / 4)
    && mismas(c.cadena, ["previo", "pasos"]) && (c.cadena.previo === null || /^[0-9a-f]{64}$/.test(c.cadena.previo)) && Array.isArray(c.cadena.pasos)
    && c.cadena.pasos.every((p) => mismas(p, ["clave", "texto"]) && esTexto(p.clave) && esTexto(p.texto))
    && mismas(c.sello, ["dia", "archivo", "json", "ots_base64"]) && Object.values(c.sello).every(esTexto);
}

function claveDePeriodo(p, frecuencia) {
  const a = p.slice(0, 4), m = Number(p.slice(5, 7));
  return { "R/P1M": p.slice(0, 7), "R/P3M": `${a}-T${Math.floor((m + 2) / 3)}`, "R/P6M": `${a}-S${m === 1 ? 1 : 2}`, "R/P1Y": a }[frecuencia] ?? p;
}

// La serie entera, como texto, desde el archivo del paquete. La huella del archivo y la de la serie las
// controlan ademas las piezas de siempre; aca se exigen antes de usar un solo numero.
async function leerPuntos(paquete, cap, serie, indec, P) {
  const b64 = indec ? paquete.archivos[cap.objeto] : paquete.capturas[0].objeto?.gz_base64;
  let bytes, puntos;
  try { bytes = P.base64ABytes(b64, MAX_ARCHIVO); } catch { falla("captura", "el archivo del paquete no se puede leer"); }
  if (await P.sha256Hex(bytes) !== cap.sha256_objeto) falla("captura", "el archivo del paquete no es el que cita la hoja");
  try {
    if (indec) puntos = P.puntosDePlanilla(bytes, serie);
    else {
      const lineas = new TextDecoder("utf-8", { fatal: true }).decode(await P.gunzip(bytes)).split("\n").filter((l) => l.trim());
      const suyas = lineas.filter((l) => { const f = JSON.parse(l); return f.serie === serie && !f._manifiesto; });
      if (suyas.length !== 1) falla("captura", "el archivo del paquete no trae una linea, y una sola, de esa serie");
      puntos = P.puntosComoTexto(P.puntosCompactos(P.tramoPuntos(suyas[0])));
    }
  } catch (e) { if (e instanceof Falla) throw e; falla("captura", "la serie del paquete no se puede leer"); }
  const compacto = "[" + puntos.map(([p, v]) => `["${p}",${v}]`).join(",") + "]";
  if (!puntos.length || await P.sha256Hex(new TextEncoder().encode(compacto)) !== cap.huella_serie) falla("captura", "la serie del paquete no da la huella que cita la hoja");
  if (puntos.some((p, i) => i && !(puntos[i - 1][0] < p[0]))) falla("captura", "los periodos de la serie no vienen en orden");
  return puntos;
}

async function rehacer(paquete, leida, cap, serie, indec, P) {
  const puntos = await leerPuntos(paquete, cap, serie, indec, P), frec = cap.frecuencia;
  const largos = puntos.map(([p]) => P.periodoLargo(p, frec)), n = puntos.length, vacios = puntos.filter((p) => p[1] === "null").length;
  const filas = [T.ENCABEZADO, ...puntos.map(([p, v]) => [claveDePeriodo(p, frec), v === "null" ? "" : P.decimalPlano(v).replace(".", ",")])];
  const crudo = new TextEncoder().encode("\ufeff" + filas.map(([a, b]) => `"${a}";"${b}"\r\n`).join("")), huella = await P.sha256Hex(crudo);
  const ultimo = puntos[n - 1], esperada = ultimo[1] === "null" ? ["VACIO", null] : ["VALOR", ultimo[1]];
  // capturaEsperada copia de la hoja el valor, el rango y la cantidad: aca salen de la captura.
  Object.assign(cap, { resultado: esperada[0], valor: esperada[1], puntos_serie: n, serie_desde: puntos[0][0], serie_hasta: ultimo[0] });
  const nombre = indec ? P.SERIES_INDEC[serie][0] : P.hay(cap.descripcion) ? cap.descripcion : serie;
  const cuando = poner(T.CUANDO, { dia: P.fechaLarga(cap.fecha), hora: cap.hora_arg }), num = (x) => P.conComa(String(x));
  let hecho = n === 1 ? poner(T.S4_UNO, { periodo: largos[0] }) : `${poner(T.S4, { n: num(n), de: P.de(largos[0]), a: P.a_(largos[n - 1]) })} ${T.S4_HUECO}`;
  if (vacios) hecho += " " + (vacios === 1 ? T.S4_VACIO_UNO : poner(T.S4_VACIOS, { k: num(vacios) }));
  const punto = (i) => (puntos[i][1] === "null" ? poner(T.SIN_VALOR, { periodo: largos[i] }) : poner(T.CON_VALOR, { periodo: largos[i], valor: P.conComa(puntos[i][1]) }));
  return { crudo, huella, hoja: {
    esquema: ESQUEMA_SERIE, plantilla: PLANTILLA_SERIE, tipo: "serie", registro: null,
    pedido: { serie, fecha: cap.fecha }, captura: cap,
    archivo: { nombre: T.ARCHIVO, bytes: crudo.length, sha256: huella, periodos: n, sin_valor: vacios },
    texto: {
      titulo: T.S1, presentacion: T.PRESENTA, pregunta: poner(T.S2, { nombre, cuando }), definicion: [T.S3], hecho, acompana: T.S5, columnas: T.COLUMNAS,
      celdas: [cuando, nombre, P.hay(cap.unidades) ? cap.unidades : T.SIN_UNIDAD, num(n), punto(0), punto(n - 1), T.ARCHIVO, poner(T.BYTES, { n: num(crudo.length) }), huella],
      notas: [poner(T.S6, { clave: claveDePeriodo(ultimo[0], frec), periodo: largos[n - 1] }), T.S8, T.HORAS],
      origen: indec ? P.origenTextoIndec(cap) : P.origenTexto(cap), comprobar: T.COMPROBAR, alcance: T.S7,
    },
  } };
}

// paquete: el de motor/paquete_serie.py. Los demas parametros, como verificarNovedades.
export async function verificarSerie(paquete, leida, okHoja, conQR, opciones, controles, P) {
  const decir = (rotulo, nombre, estado, texto, detalle) => P.control(controles, rotulo, nombre, estado, texto, detalle);
  HECHOS.delete(paquete);
  let r, cap, serie, indec;
  try {
    serie = leida.pedido?.serie;
    if (leida.plantilla !== PLANTILLA_SERIE || !esTexto(serie) || SUELTO.test(paquete.hoja) || !esObjeto(leida.captura) || !esObjeto(leida.archivo)) falla("forma", "no es una hoja de serie entera de la plantilla que esta ventanilla conoce");
    indec = Object.hasOwn(P.SERIES_INDEC, serie);
    try {
      // esta hoja no lleva cuantas capturas hubo ese dia (el paquete no lo prueba)
      if (Object.hasOwn(leida.captura, "capturas_del_dia")) throw new Error("de mas");
      cap = P.capturaEsperada({ ...leida.captura, capturas_del_dia: 1 }, "captura 1", indec ? serie : null);
      delete cap.capturas_del_dia;
    } catch { falla("forma", "la captura que nombra la hoja no tiene la forma conocida"); }
    if (!["VALOR", "VACIO"].includes(cap.resultado) || (serie.startsWith("indec_") && !indec)) falla("forma", "la captura que nombra la hoja no tiene la forma conocida");
    const bien = indec ? paquete.esquema === "guarismo.paquete/2" && mismas(paquete, ["esquema", "hoja", "hoja_sha256", "archivos", "sellos"]) && esObjeto(paquete.archivos)
      : paquete.esquema === "guarismo.paquete/1" && mismas(paquete, ["esquema", "hoja", "hoja_sha256", "capturas"]) && Array.isArray(paquete.capturas) && paquete.capturas.length === 1 && capturaJusta(paquete.capturas[0], cap);
    if (!bien) falla("paquete", "el paquete no trae exactamente lo que lleva el de esta hoja");
    r = await rehacer(paquete, leida, cap, serie, indec, P);
  } catch (e) {
    const cual = e instanceof Falla ? e.control : "captura", detalle = e instanceof Falla ? e.message : "algo del paquete no tiene la forma conocida";
    if (cual === "forma") decir("hoja", "texto", "falla", CONTROLES.formaMal, detalle);
    else if (cual === "paquete") decir("paquete", "paquete", "falla", CONTROLES.paqueteMal, detalle);
    else decir("captura 1", "serie", "falla", CONTROLES.capturaMal, detalle);
    return null;
  }
  const textoOk = P.canonPython(r.hoja) === paquete.hoja, ruta = textoOk ? null : P.dondeDifieren(leida, r.hoja);
  decir("hoja", "texto", textoOk ? "ok" : "falla", textoOk ? CONTROLES.textoOk : CONTROLES.textoMal,
    textoOk ? PLANTILLA_SERIE : ruta === null ? "no esta escrita en la forma canonica" : "difiere en: " + String(ruta).replace(/[^0-9A-Za-z_.]/g, "?").slice(0, 80));
  const archivoOk = leida.archivo.sha256 === r.huella && leida.archivo.bytes === r.crudo.length;
  decir("archivo", "renglones", archivoOk ? "ok" : "falla", archivoOk ? CONTROLES.archivoOk : CONTROLES.archivoMal, `${r.crudo.length} bytes · sha256 ${r.huella}`);
  if (!textoOk || !archivoOk || !okHoja) return leida;
  if (!conQR) decir("hoja", "emision", "info", CONTROLES.emision);
  decir("archivo", "limites", "info", CONTROLES.limites);
  const pedido = { serie, periodo: cap.serie_hasta };
  if (indec) await P.verificarConDosPruebas(paquete, [{ cap, R: cap.rotulo, dice: P.dichoIndec(cap, serie, pedido.periodo) }], serie, opciones, controles);
  else await P.verificarCaptura(cap, paquete.capturas[0], { pedido }, opciones, controles);
  if (!controles.some((c) => c.estado === "falla")) HECHOS.set(paquete, r.crudo);
  return leida;
}
