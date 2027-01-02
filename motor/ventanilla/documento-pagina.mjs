// motor/ventanilla/documento-pagina.mjs — COMO SE VE LA HOJA "COPIA DE UN DOCUMENTO" (D5) EN LA PAGINA.
// Testigo: PAGINADOCUMENTO.
//
// ARCHIVO APARTE, con un enganche chico en index.html (criterio de la 23.152-A). No comprueba nada:
// DIBUJA. Cada palabra de la hoja sale de hoja.texto, que la ventanilla ya rehizo y comparo.
// EL DOCUMENTO NO SE MUESTRA ACA: se guarda. Abrir adentro de la pagina un archivo bajado de otro
// sitio (una pagina web con programas, por ejemplo) seria correrlo como si fuera de Guarismo. El
// boton sale solo si el control de la copia dio bien, la hoja no quedo NO comprobada y cada sello se vio
// publicado: sin eso, el paquete podria ser un invento que cierra consigo mismo (1-ene-2027).

export const TEXTOS = {
  comprobada: "El documento, la captura y el texto de la hoja coinciden con lo que Guarismo guardó y selló, hasta el sello en Bitcoin. El detalle y sus límites están abajo.",
  grupos: { cadena: "Las listas diarias de lo guardado", documento: "El documento y su registro" },
  notas: "Notas",
  boton: "Guardar el documento",
  botonNota: "Es la copia que la hoja nombra por su huella. Sale de este mismo paquete.",
};

export const esDocumento = (r) => Boolean(r && r.hoja && typeof r.hoja === "object"
  && r.hoja.esquema === "guarismo.hoja/2" && r.hoja.tipo === "documento");
export function cartelDocumento(r) {
  return esDocumento(r) && r.veredicto === "COMPROBADA" ? ["✅", "Hoja comprobada", TEXTOS.comprobada] : null;
}
export function tituloGrupoDocumento(rotulo) {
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
const ANCHOS = new Set([2, 3, 5]);      // la direccion, el nombre y la huella ocupan todo el renglon
const FIJO = { fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace", fontSize: ".82rem", overflowWrap: "anywhere", wordBreak: "break-all" };

function datos(columnas, celdas) {
  const dl = el("dl", null, { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 15em), 1fr))", gap: "8px 20px",
    margin: "12px 0", borderTop: "1px solid var(--linea)", paddingTop: "12px" });
  columnas.forEach((c, i) => {
    const par = el("div", null, { minWidth: "0", gridColumn: ANCHOS.has(i) ? "1 / -1" : "" });
    par.append(el("dt", c, { fontSize: ".78rem", color: "var(--gris)" }));
    celdas[i].split("\n").forEach((x, j) => {
      const dd = el("dd", x, { margin: j ? "4px 0 0" : "0", fontSize: ".93rem", overflowWrap: "anywhere" });
      if (ANCHOS.has(i) && !j) Object.assign(dd.style, FIJO);
      par.append(dd);
    });
    dl.append(par);
  });
  return dl;
}

function boton(r, paquete) {
  const pub = r.controles.filter((c) => c.nombre === "publicado");
  const ok = r.veredicto !== "NO_COMPROBADA" && pub.length > 0 && pub.every((c) => c.estado === "ok") && r.controles.some((c) => c.rotulo === "documento" && c.nombre === "copia" && c.estado === "ok");
  const d = r.hoja.documento, b64 = ok && paquete && paquete.archivos && d ? paquete.archivos[d.objeto] : null;
  if (typeof b64 !== "string" || !dicho(d.copia)) return null;
  const caja = el("div", null, { margin: "12px 0" });
  caja.className = "no-imprimir";
  const b = el("button", TEXTOS.boton, { font: "inherit", fontWeight: "600", color: "#fff", background: "var(--verde)",
    border: "0", borderRadius: "6px", padding: "8px 16px", cursor: "pointer" });
  b.type = "button";
  b.addEventListener("click", () => {
    let crudo;
    try { crudo = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)); } catch { return; }
    const url = URL.createObjectURL(new Blob([crudo], { type: "application/octet-stream" }));
    const a = el("a");
    a.href = url;
    a.download = d.copia;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  });
  const nota = parrafo(TEXTOS.botonNota, "nota");
  nota.style.margin = "6px 0 0";
  caja.append(b, nota);
  return caja;
}

export function mostrarDocumento(r, t, paquete) {
  const partes = [];
  for (const [x, clase] of [[t.titulo, "titulo-hoja"], [t.presentacion, "nota"], [t.pregunta, "pregunta"]]) if (dicho(x)) partes.push(parrafo(x, clase));
  partes.push(...lista(t.definicion).map((x) => parrafo(x, "hecho")));
  for (const x of [t.hecho, t.acompana]) if (dicho(x)) partes.push(parrafo(x, "hecho"));
  const b = boton(r, paquete), col = lista(t.columnas), cel = lista(t.celdas);
  if (b) partes.push(b);
  if (col.length && col.length === cel.length) partes.push(datos(col, cel));
  const notas = lista(t.notas);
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
  for (const x of [t.comprobar, t.alcance]) if (dicho(x)) partes.push(parrafo(x, "nota"));
  return partes;
}
