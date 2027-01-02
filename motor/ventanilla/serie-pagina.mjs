// motor/ventanilla/serie-pagina.mjs — COMO SE VE LA HOJA "SERIE ENTERA A UNA FECHA" EN LA PAGINA.
// Testigo: PAGINASERIE. Archivo aparte, con un enganche chico en index.html. No comprueba nada: DIBUJA. Cada
// palabra de la hoja sale de hoja.texto, que la ventanilla ya rehizo y comparo. El boton guarda el archivo
// que la ventanilla REHIZO desde la captura (serie.mjs). Sale solo si su huella dio bien, la hoja no quedo NO
// comprobada y el sello se vio publicado: sin eso, el paquete podria ser un invento que cierra consigo mismo.

import { archivoDeSerie } from "./serie.mjs";

export const TEXTOS = {
  comprobada: "La serie, la captura y el texto de la hoja coinciden con lo que Guarismo guardó y selló, hasta el sello en Bitcoin. Si «serie.csv» llegó por separado, esta página no lo revisó. El detalle y sus límites están abajo.",
  grupos: { archivo: "El archivo «serie.csv»", "captura 1": "La captura" },
  notas: "Notas",
  boton: "Guardar «serie.csv»",
  botonNota: "Es el archivo que la hoja nombra por su huella. Esta página lo armó con la captura que trae el paquete. No revisa otro «serie.csv» que haya llegado por separado: para eso hay que comparar su huella con la de la hoja.",
};

export const esSerie = (r) => Boolean(r && r.hoja && typeof r.hoja === "object" && r.hoja.esquema === "guarismo.hoja/2" && r.hoja.tipo === "serie");
export const cartelSerie = (r) => (esSerie(r) && r.veredicto === "COMPROBADA" ? ["✅", "Hoja comprobada", TEXTOS.comprobada] : null);
export const tituloGrupoSerie = (rotulo) => (Object.hasOwn(TEXTOS.grupos, rotulo) ? TEXTOS.grupos[rotulo] : null);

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
const ANCHOS = new Set([1, 8]), FIJO = { fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace", fontSize: ".82rem", wordBreak: "break-all" };

function datos(columnas, celdas) {
  const dl = el("dl", null, { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 15em), 1fr))", gap: "8px 20px", margin: "12px 0", borderTop: "1px solid var(--linea)", paddingTop: "12px" });
  columnas.forEach((c, i) => {
    const par = el("div", null, { minWidth: "0", gridColumn: ANCHOS.has(i) ? "1 / -1" : "" }), dd = el("dd", celdas[i], { margin: "0", fontSize: ".93rem", overflowWrap: "anywhere" });
    if (i === 8) Object.assign(dd.style, FIJO);
    par.append(el("dt", c, { fontSize: ".78rem", color: "var(--gris)" }), dd);
    dl.append(par);
  });
  return dl;
}

function boton(r, paquete) {
  const pub = r.controles.filter((c) => c.nombre === "publicado");
  const crudo = r.veredicto === "NO_COMPROBADA" || !pub.length || pub.some((c) => c.estado !== "ok") ? null : archivoDeSerie(paquete);
  if (!crudo) return null;
  const caja = el("div", null, { margin: "12px 0" });
  caja.className = "no-imprimir";
  const b = el("button", TEXTOS.boton, { font: "inherit", fontWeight: "600", color: "#fff", background: "var(--verde)", border: "0", borderRadius: "6px", padding: "8px 16px", cursor: "pointer" });
  b.type = "button";
  b.addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([crudo], { type: "text/csv" })), a = el("a");
    a.href = url;
    a.download = "serie.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  });
  const nota = parrafo(TEXTOS.botonNota, "nota");
  nota.style.margin = "6px 0 0";
  caja.append(b, nota);
  return caja;
}

export function mostrarSerie(r, t, paquete) {
  const partes = [];
  for (const [x, clase] of [[t.titulo, "titulo-hoja"], [t.presentacion, "nota"], [t.pregunta, "pregunta"]]) if (dicho(x)) partes.push(parrafo(x, clase));
  for (const x of [...lista(t.definicion), t.hecho, t.acompana]) if (dicho(x)) partes.push(parrafo(x, "hecho"));
  const b = boton(r, paquete), col = lista(t.columnas), cel = lista(t.celdas);
  if (b) partes.push(b);
  if (col.length && col.length === cel.length) partes.push(datos(col, cel));
  const o = t.origen && typeof t.origen === "object" ? t.origen : {}, d = el("div");
  d.className = "origen";
  d.append(...["fuente", "capturada_de", "clase", "descarga", "sello"].map((k) => dicho(o[k])).filter(Boolean).map((x) => parrafo(x)));
  partes.push(d);
  const notas = lista(t.notas);
  if (notas.length) {
    const h = el("h3", TEXTOS.notas);
    h.className = "parte";
    partes.push(h, ...notas.map((x) => parrafo(x, "nota")));
  }
  for (const x of [t.comprobar, t.alcance]) if (dicho(x)) partes.push(parrafo(x, "nota"));
  return partes;
}
