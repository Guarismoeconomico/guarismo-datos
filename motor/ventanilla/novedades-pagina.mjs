// motor/ventanilla/novedades-pagina.mjs — COMO SE VE LA HOJA DE NOVEDADES EN LA PAGINA (D4).
// Testigo: PAGINANOVEDADES.
//
// ARCHIVO APARTE (consulta 23.152-A). index.html lo llama con un enganche chico cuando
// la hoja es de novedades; la comprobacion esta en novedades.mjs y este archivo no
// comprueba nada: DIBUJA. Cada palabra de la hoja sale de hoja.texto, que la ventanilla
// ya rehizo y comparo byte a byte (controles "hoja" y "texto"): la pagina solo la
// muestra si esos dos dieron bien, y no redacta nada de la hoja.
//
// LO PROPIO DE LA PAGINA, aprobado con la 23.155 (1-ene-2027), esta en TEXTOS:
//   · el cartel "Hoja comprobada" de esta hoja (con copias y sin copias). Los demas
//     carteles (pendiente, incompleta, no comprobada) son los de siempre;
//   · los titulos de tres grupos de controles;
//   · "Copia {k} de {n}" sobre cada ficha;
//   · el boton que guarda novedades.csv y su linea (sale tambien si el cartel es "Hoja NO
//     comprobada" por otro motivo, un sello por ejemplo: la regla aprobada mira solo el
//     control del archivo, igual que la hoja se dibuja si su texto cierra). En papel no sale.
//   El subtitulo "Notas" es el de la hoja de primera version.
//
// COMO SE DIBUJA (23.154-A): CADA COPIA ES UNA FICHA, con el nombre de cada dato
// arriba del dato, igual en la computadora, en el telefono y en papel. Nada queda
// cortado ni hay que arrastrar de costado (WCAG 2.2, 1.4.10), y cada dato va atado a
// su nombre (1.3.1: una lista de descripcion, <dl>). Los nombres de los datos son los
// de hoja.texto.columnas, en su orden.
//
// EL ORDEN es el del papel de textos: titulo, presentacion, pregunta, definicion,
// lo que no entra (N4), lo que sostiene (N5 o N6; N4 va justo antes porque dicen
// "el parrafo anterior"), los dias sin registro (N9), las fichas, lo que la hoja no
// dice (N8), las notas de las columnas y la de las horas, el origen, los sellos,
// "cualquiera puede comprobar" y el alcance. Lo que la hoja no trae (la hoja sin
// copias no trae columnas, notas, origen, sellos ni alcance) no se dibuja.
//
// MAS DE 150 COPIAS: la hoja no las lista; van en novedades.csv, adentro del
// paquete. El boton lo guarda tal cual viaja, y sale SOLO si el control del archivo
// dio bien (la ventanilla lo rehizo byte a byte).
//
// Los estilos van puestos en cada elemento (no en una hoja de estilos): este archivo
// se puede sumar sin tocar el <style> de index.html. Usan sus mismas variables.

export const TEXTOS = {
  comprobada: "Las copias, las capturas y el texto de la hoja coinciden con lo que Guarismo guardó y selló, hasta el sello en Bitcoin. Las listas diarias selladas de lo guardado no muestran otra copia de un archivo ni de una página en los días del pedido. El detalle y sus límites están abajo.",
  comprobadaSinCopias: "Las listas diarias selladas de lo guardado, hasta el sello en Bitcoin, no muestran ninguna copia de un archivo ni de una página en los días del pedido, como dice la hoja. El detalle y sus límites están abajo.",
  grupos: { cadena: "Las listas diarias de lo guardado", copias: "Las copias", archivo: "El archivo «novedades.csv»" },
  ficha: "Copia {k} de {n}",
  notas: "Notas",
  boton: "Guardar «novedades.csv»",
  botonNota: "Es el archivo que la hoja nombra por su huella. Sale del paquete que se acaba de comprobar.",
};

export const esNovedades = (r) => Boolean(r && r.hoja && typeof r.hoja === "object"
  && r.hoja.esquema === "guarismo.hoja/2" && r.hoja.tipo === "novedades");

// El cartel propio: solo el de "Hoja comprobada". Con cualquier otro veredicto devuelve
// null y la pagina usa los carteles de siempre (pendiente, incompleta, no comprobada).
// "Comprobada en parte" hoy no puede salir en esta hoja: su ventanilla no emite ningun
// control "no se puede comprobar". Si algun dia lo emite, ese cartel habla de "capturas
// con valor" y no corresponde: antes hay que aprobar uno propio.
export function cartelNovedades(r) {
  if (!esNovedades(r) || r.veredicto !== "COMPROBADA") return null;
  return ["✅", "Hoja comprobada", r.hoja.forma === "ninguna" ? TEXTOS.comprobadaSinCopias : TEXTOS.comprobada];
}

// El titulo de un grupo de controles de esta hoja, o null si es uno de los de siempre
// ("hoja", "paquete", "sello AAAA-MM-DD").
export function tituloGrupoNovedades(rotulo) {
  return Object.hasOwn(TEXTOS.grupos, rotulo) ? TEXTOS.grupos[rotulo] : null;
}

const dicho = (x) => (typeof x === "string" && x ? x : null);
const lista = (x) => (Array.isArray(x) ? x.filter((y) => typeof y === "string" && y) : []);

function el(tipo, texto, estilos) {
  const e = document.createElement(tipo);
  if (texto !== null && texto !== undefined) e.textContent = texto;
  if (estilos) Object.assign(e.style, estilos);
  return e;
}
function parrafo(texto, clase) {
  const p = el("p", texto);
  if (clase) p.className = clase;
  return p;
}

// Los diez datos de una copia, en el orden de las columnas. "ancho": ocupa todo el
// renglon de la ficha (los textos largos). "fijo": letra de ancho fijo (una direccion,
// un nombre de archivo, una huella), que se puede cortar en cualquier letra.
const DATOS = [
  { campo: "captura" },
  { campo: "tipo" },
  { campo: "direccion", ancho: true, fijo: true },
  { campo: "copia", ancho: true, fijo: true },
  { campo: "tamano" },
  { campo: "huella", ancho: true, fijo: true },
  { campo: "ultima_modificacion" },
  { campo: "copias_anteriores", ancho: true },
  { campo: "sello_copia" },
  { campo: "sello_registro" },
];
const FIJO = { fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace", fontSize: ".82rem", overflowWrap: "anywhere", wordBreak: "break-all" };

function ficha(fila, columnas, k, n) {
  const caja = el("section", null, { borderTop: "1px solid var(--linea)", padding: "12px 0 10px", breakInside: "avoid" });
  // Titulo de nivel 3, como "Notas": bajo el <h2> de la tarjeta no salta de nivel, y sirve para
  // ir de copia en copia con un lector de pantalla. La <section> va sin nombre a proposito: con
  // nombre serian hasta 150 regiones, que inutilizan la lista de regiones.
  const titulo = el("h3", TEXTOS.ficha.replace("{k}", String(k)).replace("{n}", String(n)),
    { margin: "0 0 8px", fontSize: ".8rem", fontWeight: "600", color: "var(--gris)" });
  const dl = el("dl", null, { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 15em), 1fr))", gap: "8px 20px", margin: "0" });
  DATOS.forEach((d, i) => {
    const par = el("div", null, { minWidth: "0", gridColumn: d.ancho ? "1 / -1" : "" });
    const dt = el("dt", columnas[i], { fontSize: ".78rem", color: "var(--gris)" });
    // La raya es la de la hoja de primera version para un dato que falta. Aca no llega a verse:
    // la hoja canonica trae siempre los diez datos ("Sin dato", "Primera copia guardada...").
    const dd = el("dd", dicho(fila[d.campo]) || "—", { margin: "0", fontSize: ".93rem", overflowWrap: "anywhere" });
    if (d.fijo) Object.assign(dd.style, FIJO);
    par.append(dt, dd);
    // "La descarga termino en: ..." (N11): un segundo renglon en el dato de la direccion.
    if (d.campo === "direccion" && dicho(fila.termino_en)) par.append(el("dd", fila.termino_en, { margin: "4px 0 0", fontSize: ".93rem", overflowWrap: "anywhere" }));
    dl.append(par);
  });
  caja.append(titulo, dl);
  return caja;
}

// El boton que guarda novedades.csv, tal cual viaja en el paquete. null si no corresponde.
function botonArchivo(r, paquete) {
  const ok = r.controles.some((c) => c.rotulo === "archivo" && c.nombre === "renglones" && c.estado === "ok");
  const d = paquete && typeof paquete === "object" ? paquete.dataset : null;
  if (!ok || !d || typeof d !== "object" || typeof d.base64 !== "string") return null;
  const caja = el("div", null, { margin: "12px 0" });
  caja.className = "no-imprimir";      // en papel un boton no sirve (la regla esta en index.html)
  const b = el("button", TEXTOS.boton, { font: "inherit", fontWeight: "600", color: "#fff", background: "var(--verde)",
    border: "0", borderRadius: "6px", padding: "8px 16px", cursor: "pointer" });
  b.type = "button";
  b.addEventListener("click", () => {
    let crudo;
    try { crudo = Uint8Array.from(atob(d.base64), (c) => c.charCodeAt(0)); } catch { return; }   // no pasa: el control ya lo leyo
    const url = URL.createObjectURL(new Blob([crudo], { type: "text/csv" }));
    const a = el("a");
    a.href = url;
    a.download = "novedades.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  const nota = parrafo(TEXTOS.botonNota, "nota");
  nota.style.margin = "6px 0 0";
  caja.append(b, nota);
  return caja;
}

// Los elementos de la hoja, en orden, para poner dentro de la tarjeta "Lo que dice la
// hoja". r: lo que devolvio la ventanilla. t: r.hoja.texto. paquete: el que se comprobo.
export function mostrarNovedades(r, t, paquete) {
  const partes = [];
  if (dicho(t.titulo)) partes.push(parrafo(t.titulo, "titulo-hoja"));
  if (dicho(t.presentacion)) partes.push(parrafo(t.presentacion, "nota"));
  if (dicho(t.pregunta)) partes.push(parrafo(t.pregunta, "pregunta"));
  partes.push(...lista(t.definicion).map((x) => parrafo(x, "hecho")));
  for (const x of [dicho(t.no_incluye), dicho(t.sostiene), dicho(t.dias_sin_registro)]) if (x) partes.push(parrafo(x, "hecho"));
  const boton = botonArchivo(r, paquete);
  if (boton) partes.push(boton);
  const columnas = lista(t.columnas);
  const filas = (Array.isArray(t.filas) ? t.filas : []).filter((f) => f && typeof f === "object");
  if (columnas.length === DATOS.length) partes.push(...filas.map((f, i) => ficha(f, columnas, i + 1, filas.length)));
  if (dicho(t.no_dice)) {
    const p = parrafo(t.no_dice, "nota");
    if (filas.length) Object.assign(p.style, { borderTop: "1px solid var(--linea)", paddingTop: "12px" });
    partes.push(p);
  }
  const notas = [...lista(t.notas_columnas), ...(dicho(t.horas) ? [t.horas] : [])];
  if (notas.length) {
    const h = el("h3", TEXTOS.notas);
    h.className = "parte";
    partes.push(h, ...notas.map((x) => parrafo(x, "nota")));
  }
  if (dicho(t.origen)) {
    const d = el("div");
    d.className = "origen";
    d.append(parrafo(t.origen));
    partes.push(d);
  }
  partes.push(...lista(t.sellos).map((x) => parrafo(x, "nota")));
  for (const x of [dicho(t.comprobar), dicho(t.alcance)]) if (x) partes.push(parrafo(x, "nota"));
  return partes;
}
