// motor/ventanilla/conjunto.mjs — COMPRUEBA LA CARATULA DE UN CONJUNTO DE HOJAS. Testigo: VENTANILLACONJUNTO.
//
// ARCHIVO APARTE (criterio de la 23.152-A). Un paquete guarismo.paquete/3 trae la caratula y, adentro, el
// paquete entero de cada hoja. Aca:
//   1. cada paquete de adentro trae la hoja que la caratula nombra por su huella, en el mismo orden;
//   2. la caratula se rehace entera desde esas hojas y se compara byte a byte;
//   3. CADA hoja se comprueba con la ventanilla de siempre, sin cambios. El veredicto del conjunto es el
//      peor de todos: si una falla, el conjunto falla.
// Las consultas afuera que se repiten (el mismo sello, el mismo bloque) se hacen una sola vez.
// Lo que dio cada hoja queda en resultadosDe(paquete), para que la pagina la muestre sin volver a comprobar.
//
// Los textos de la hoja NO se escriben a mano: los genera un script desde motor/conjunto.py.

export const PLANTILLA_CONJUNTO = "plantilla-conjunto-2027-01-02c";
export const ESQUEMA_CONJUNTO = "guarismo.hoja/2";
export const PAQUETE_CONJUNTO = "guarismo.paquete/3";

// Generado desde motor/conjunto.py. No tocar a mano.
const T = {
  J1: {"cruce": "GUARISMO · Cruce de series", "documentos": "GUARISMO · Documentos y novedades"},
  J1_SIN_NOV: "GUARISMO · Documentos",
  J2: {"cruce": "{n} hojas que van juntas, con {m} series.", "documentos": "{n} hojas que van juntas: {m} de documentos{y}."},
  J2_NOV: {"0": "", "1": " y una de novedades", "2": " y {k} de novedades"},
  J3: "Esta hoja es una carátula: nombra las hojas que van juntas y la huella de cada una. Cada hoja dice lo suyo y trae su propia prueba. El archivo de esta carátula las reúne: al cargarlo se comprueban todas.",
  J4: {"cruce": "Cada serie va en su hoja, con su unidad y sus fechas. Esta carátula no hace cuentas entre las series, no las compara y no afirma que una tenga relación con otra.", "documentos": "Esta carátula no compara los documentos, no afirma que entre ellos haya un cambio de base o de método, ni dice si son distintos, en qué o por qué."},
  COLUMNAS: ["Hoja", "Qué es", "Qué muestra", "Huella de la hoja (SHA-256)"],
  J5: "El orden de las hojas no indica importancia ni relación entre ellas.",
  J7: "Esta carátula dice qué hojas van juntas. No agrega ningún dato a los de esas hojas, ni afirma que sean todas las que Guarismo podría armar.",
  NUMEROS: {"2": "Dos", "3": "Tres", "4": "Cuatro", "5": "Cinco", "6": "Seis", "7": "Siete", "8": "Ocho", "9": "Nueve", "10": "Diez", "11": "Once", "12": "Doce", "13": "Trece", "14": "Catorce", "15": "Quince", "16": "Dieciséis", "17": "Diecisiete", "18": "Dieciocho", "19": "Diecinueve", "20": "Veinte"},
  CLASES: {"cruce": [["serie", "primera_version", "as_of"], 2, 4], "documentos": [["documento", "novedades"], 2, 20]},
  CONOCIDAS: {"as_of": [["guarismo.hoja/1", "plantilla-2026-12-13d"], ["guarismo.hoja/1", "plantilla-indec-2026-12-16a"]], "primera_version": [["guarismo.hoja/2", "plantilla-primera-2026-12-31a"]], "serie": [["guarismo.hoja/2", "plantilla-serie-2027-01-02c"]], "documento": [["guarismo.hoja/2", "plantilla-documento-2027-01-02e"]], "novedades": [["guarismo.hoja/2", "plantilla-novedades-2027-01-01b"]]},
  MARCA: "GUARISMO · ",
  PRESENTA: "Guarismo guarda copias fechadas de datos que publican otros. No produce esos datos.",
  COMPROBAR: "Para comprobarla hace falta el archivo con la prueba, que se entrega con esta hoja. Se carga en guarismo.com.ar/verificar; el QR abre esa página. Quien tenga ese archivo puede comprobar la hoja, sin ser cliente y sin crear una cuenta. La huella que muestra la página tiene que ser igual a la de la hoja impresa.",
};

export const CONTROLES = {
  textoOk: "El texto de la carátula es el que Guarismo arma con estas hojas.",
  textoMal: "El texto o los datos de la carátula NO son los que Guarismo arma con estas hojas.",
  formaMal: "La hoja NO tiene la forma de una carátula de Guarismo.",
  hojasOk: "El paquete trae las hojas que la carátula nombra por su huella, en el mismo orden, y ninguna más.",
  hojasMal: "El paquete NO trae exactamente las hojas que nombra la carátula.",
  emision: "Se comprobaron los datos de las hojas. Con el paquete solo no se puede saber si esta carátula y sus hojas las entregó Guarismo.",
  hoja: {
    COMPROBADA: "Lo que dice coincide con su prueba, hasta el sello en Bitcoin. Sus límites están en la propia hoja.",
    PENDIENTE: "Se comprobó, pero algún sello todavía espera su confirmación en Bitcoin.",
    INCOMPLETA: "Lo que se pudo revisar coincide, pero faltó una consulta afuera de este navegador.",
    PARCIAL: "Lo que se pudo revisar coincide. Hay una parte que con su paquete no se puede comprobar: la dice la propia hoja.",
    NO_COMPROBADA: "NO se pudo comprobar: algo de lo que afirma no coincide con su prueba.",
  },
  // se suman al renglon de una hoja PARCIAL, que si no callaria lo que falto o lo que espera
  parcialSinConsulta: " Además faltó una consulta afuera de este navegador (el repositorio público de Guarismo o los exploradores de Bitcoin): hasta hacerla, la comprobación de sus sellos no está completa.",
  parcialPendiente: " Además, algún sello todavía espera su confirmación en Bitcoin.",
  paqueteMal: "El paquete no se pudo leer.",
};
const ESTADO = { COMPROBADA: "ok", PENDIENTE: "pendiente", INCOMPLETA: "no_consultado", PARCIAL: "no_comprobable", NO_COMPROBADA: "falla" };

const esTexto = (v) => typeof v === "string";
const esObjeto = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
const SUELTO = /[\ud800-\udfff]/u, SHA = /^[0-9a-f]{64}$/;
const mismas = (o, claves) => esObjeto(o) && Object.keys(o).length === claves.length && claves.every((k) => Object.hasOwn(o, k));
const poner = (texto, valores) => texto.replace(/\{(\w+)\}/g, (_, k) => valores[k]);
const cuantas = (n) => T.NUMEROS[n] ?? String(n);
const HECHOS = new WeakMap();
/** [{ r, paquete }] de cada hoja, en orden; null si el conjunto no llego a comprobarse. */
export const resultadosDe = (paquete) => (paquete && typeof paquete === "object" && HECHOS.get(paquete)) || null;

class Falla extends Error {
  constructor(control, detalle) { super(detalle); this.control = control; }
}
const falla = (control, detalle) => { throw new Falla(control, detalle); };

function caratula(clase, hojas) {
  const [tipos, minimo, maximo] = T.CLASES[clase];
  if (hojas.length < minimo || hojas.length > maximo) falla("forma", "esa clase de conjunto lleva otra cantidad de hojas");
  const vistas = new Set();
  const filas = hojas.map(({ h, sha }, i) => {
    if (!esObjeto(h) || !tipos.includes(h.tipo) || !T.CONOCIDAS[h.tipo].some(([e, p]) => e === h.esquema && p === h.plantilla)) falla("forma", "una hoja no es de un tipo y una plantilla que puedan ir en ese conjunto");
    if (vistas.has(sha)) falla("forma", "la misma hoja esta dos veces");
    vistas.add(sha);
    const t = h.texto;
    if (!esObjeto(t) || !esTexto(t.titulo) || !t.titulo.startsWith(T.MARCA) || !esTexto(t.pregunta) || !esObjeto(h.pedido)) falla("forma", "una hoja no trae su titulo o lo que muestra");
    return [String(i + 1), t.titulo.slice(T.MARCA.length), t.pregunta, sha];
  });
  const n = hojas.length, de = (tipo) => hojas.filter((x) => x.h.tipo === tipo).length;
  let pregunta, titulo = T.J1[clase];
  if (clase === "cruce") {
    const m = new Set(hojas.map((x) => x.h.pedido.serie)).size;
    if (m < 2) falla("forma", "un cruce lleva por lo menos dos series distintas");
    pregunta = poner(T.J2[clase], { n: cuantas(n), m: cuantas(m).toLowerCase() });
  } else {
    const m = de("documento"), k = de("novedades");
    if (m < 2) falla("forma", "un conjunto de documentos lleva por lo menos dos hojas de documento");
    if (!k) titulo = T.J1_SIN_NOV;
    pregunta = poner(T.J2[clase], { n: cuantas(n), m: cuantas(m).toLowerCase(), y: poner(T.J2_NOV[Math.min(k, 2)], { k: cuantas(k).toLowerCase() }) });
  }
  return { esquema: ESQUEMA_CONJUNTO, plantilla: PLANTILLA_CONJUNTO, tipo: "conjunto", registro: null, pedido: { clase },
    hojas: hojas.map(({ h, sha }) => ({ tipo: h.tipo, sha256: sha })),
    texto: { titulo, presentacion: T.PRESENTA, pregunta, definicion: [T.J3, T.J4[clase]], columnas: T.COLUMNAS, filas,
      notas: [T.J5], comprobar: T.COMPROBAR, alcance: T.J7 } };
}

// Cada direccion se consulta una vez por conjunto. Solo se guarda lo que contesto bien: un corte se reintenta.
function unaVez(fetchFn) {
  const memo = new Map();
  return async (url, ...resto) => {
    const k = String(url);
    if (!memo.has(k)) {
      const r = await fetchFn(url, ...resto);
      if (!r.ok) return r;
      memo.set(k, await r.arrayBuffer());      // bytes: el .ots no es texto
    }
    return new Response(memo.get(k).slice(0));
  };
}

// P.verificarPaquete es la ventanilla de siempre; P.opciones, las que recibio.
export async function verificarConjunto(paquete, leida, okHoja, conQR, opciones, controles, P) {
  const decir = (rotulo, nombre, estado, texto, detalle) => P.control(controles, rotulo, nombre, estado, texto, detalle);
  HECHOS.delete(paquete);
  let esperada;
  try {
    const clase = leida.pedido?.clase;
    if (leida.plantilla !== PLANTILLA_CONJUNTO || !esTexto(clase) || !Object.hasOwn(T.CLASES, clase) || SUELTO.test(paquete.hoja)
      || !Array.isArray(leida.hojas) || !leida.hojas.length || !leida.hojas.every((x) => esObjeto(x) && esTexto(x.sha256) && SHA.test(x.sha256))) falla("forma", "no es una caratula de la plantilla que esta ventanilla conoce");
    if (!mismas(paquete, ["esquema", "hoja", "hoja_sha256", "paquetes"]) || !Array.isArray(paquete.paquetes)) falla("paquete", "el paquete no trae exactamente lo que lleva el de una caratula");
    if (paquete.paquetes.length !== leida.hojas.length) falla("hojas", "faltan o sobran paquetes");
    const hojas = [];
    for (const [i, p] of paquete.paquetes.entries()) {
      // un conjunto adentro de otro no existe: un paquete de adentro es siempre de los de siempre
      if (!esObjeto(p) || !["guarismo.paquete/1", "guarismo.paquete/2"].includes(p.esquema) || !esTexto(p.hoja)) falla("hojas", "un paquete de adentro no tiene la forma conocida");
      const sha = await P.sha256Hex(new TextEncoder().encode(p.hoja));
      if (sha !== leida.hojas[i].sha256 || p.hoja_sha256 !== sha) falla("hojas", "un paquete de adentro no trae la hoja que nombra la caratula en ese lugar");
      let h = null;
      try { h = JSON.parse(p.hoja); } catch { falla("hojas", "una hoja de adentro no se puede leer"); }
      hojas.push({ h, sha });
    }
    esperada = caratula(clase, hojas);
  } catch (e) {
    const cual = e instanceof Falla ? e.control : "paquete", detalle = e instanceof Falla ? e.message : "algo del paquete no tiene la forma conocida";
    if (cual === "forma") decir("hoja", "texto", "falla", CONTROLES.formaMal, detalle);
    else if (cual === "hojas") decir("conjunto", "hojas", "falla", CONTROLES.hojasMal, detalle);
    else decir("paquete", "paquete", "falla", CONTROLES.paqueteMal, detalle);
    return null;
  }
  const textoOk = P.canonPython(esperada) === paquete.hoja, ruta = textoOk ? null : P.dondeDifieren(leida, esperada);
  decir("hoja", "texto", textoOk ? "ok" : "falla", textoOk ? CONTROLES.textoOk : CONTROLES.textoMal,
    textoOk ? PLANTILLA_CONJUNTO : ruta === null ? "no esta escrita en la forma canonica" : "difiere en: " + String(ruta).replace(/[^0-9A-Za-z_.]/g, "?").slice(0, 80));
  decir("conjunto", "hojas", "ok", CONTROLES.hojasOk, `${leida.hojas.length} hojas`);
  if (!textoOk || !okHoja) return leida;
  if (!conQR) decir("hoja", "emision", "info", CONTROLES.emision);
  const salida = [], fetchFn = unaVez(opciones.fetchFn), n = paquete.paquetes.length;
  for (const [i, p] of paquete.paquetes.entries()) {
    const r = await P.verificarPaquete(p, { fetchFn, exploradores: opciones.exploradores, powMinimoBits: opciones.powMinimo, tiempoMaximoMs: P.TIEMPO_MAXIMO_MS,
      avance: opciones.avance ? (texto) => opciones.avance(`Hoja ${i + 1} de ${n}. ${texto}`) : undefined });
    salida.push({ r, paquete: p });
    const bien = r.controles.filter((c) => c.estado === "ok").length, mal = r.controles.filter((c) => c.estado === "falla").length;
    const hay = (e) => r.veredicto === "PARCIAL" && r.controles.some((c) => c.estado === e);
    const ademas = (hay("no_consultado") ? CONTROLES.parcialSinConsulta : "") + (hay("pendiente") ? CONTROLES.parcialPendiente : "");
    decir(`hoja ${i + 1}`, "veredicto", ESTADO[r.veredicto] ?? "falla", (CONTROLES.hoja[r.veredicto] ?? CONTROLES.hoja.NO_COMPROBADA) + ademas, `${r.veredicto} · ${bien} bien · ${mal} en falla · sha256 ${leida.hojas[i].sha256}`);
  }
  HECHOS.set(paquete, salida);
  return leida;
}
