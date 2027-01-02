// motor/ventanilla/conjunto-pagina.mjs — COMO SE VE LA CARATULA DE UN CONJUNTO EN LA PAGINA. Testigo: PAGINACONJUNTO.
// Archivo aparte, con un enganche chico en index.html. No comprueba nada: DIBUJA. Cada palabra de la caratula sale
// de hoja.texto, que la ventanilla ya rehizo y comparo. Cada hoja es una ficha con su veredicto y un boton que la
// muestra entera, con el dibujo de siempre y sin volver a comprobarla.

import { resultadosDe } from "./conjunto.mjs";

export const TEXTOS = {
  comprobada: "La carátula nombra las hojas que trae el paquete, y lo que dice cada una coincide con su prueba, hasta el sello en Bitcoin. Abajo se puede ver cada hoja con su detalle y sus límites.",
  parcial: "Lo que se pudo revisar coincide. Hay por lo menos una hoja con una parte que con su paquete no se puede comprobar; abajo dice cuál.",
  faltoConsulta: " Además, en alguna faltó una consulta afuera de este navegador (el repositorio público de Guarismo o los exploradores de Bitcoin): hasta hacerla, la comprobación de los sellos no está completa. Se puede volver a intentar más tarde.",
  pendiente: " Además, algún sello todavía espera su confirmación en Bitcoin.",
  noComprobada: "La carátula o por lo menos una de las hojas no coincide con su prueba. Abajo dice cuál.",
  grupos: { conjunto: "Las hojas del paquete" },
  grupoHoja: "Hoja {n}",
  ficha: "Hoja {n}",
  veredicto: { COMPROBADA: "✅ Comprobada", PENDIENTE: "🕓 Sello pendiente", INCOMPLETA: "⚠️ Incompleta", PARCIAL: "⚠️ Con una parte que no se puede comprobar", NO_COMPROBADA: "❌ NO comprobada" },
  boton: "Ver la hoja {n}",
  volver: "Volver a la carátula",
  notas: "Notas",
};

export const esConjunto = (r) => Boolean(r && r.hoja && typeof r.hoja === "object" && r.hoja.esquema === "guarismo.hoja/2" && r.hoja.tipo === "conjunto");
export function cartelConjunto(r, paquete) {
  if (!esConjunto(r)) return null;
  if (r.veredicto === "COMPROBADA") return ["✅", "Hojas comprobadas", TEXTOS.comprobada];
  if (r.veredicto === "PARCIAL") {        // lo que falto puede estar adentro de una hoja: se mira en todas
    const hay = (e) => [r, ...(resultadosDe(paquete) || []).map((x) => x.r)].some((x) => x.controles.some((c) => c.estado === e));
    return ["⚠️", "Comprobadas en parte", TEXTOS.parcial + (hay("no_consultado") ? TEXTOS.faltoConsulta : "") + (hay("pendiente") ? TEXTOS.pendiente : "")];
  }
  return r.veredicto === "NO_COMPROBADA" ? ["❌", "Conjunto NO comprobado", TEXTOS.noComprobada] : null;
}
export function tituloGrupoConjunto(rotulo) {
  if (Object.hasOwn(TEXTOS.grupos, rotulo)) return TEXTOS.grupos[rotulo];
  const m = /^hoja (\d+)$/.exec(rotulo);
  return m ? TEXTOS.grupoHoja.replace("{n}", m[1]) : null;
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
export function botonConjunto(texto, al) {
  const b = el("button", texto, { font: "inherit", fontWeight: "600", color: "#fff", background: "var(--verde)", border: "0", borderRadius: "6px", padding: "8px 16px", cursor: "pointer" });
  b.type = "button";
  b.className = "no-imprimir";
  b.addEventListener("click", al);
  return b;
}

// abrir(i): muestra la hoja i. Sin resultados (la caratula no cerro) no hay botones.
export function mostrarConjunto(r, t, paquete, abrir) {
  const partes = [], hechos = resultadosDe(paquete), col = lista(t.columnas), filas = Array.isArray(t.filas) ? t.filas : [];
  for (const [x, clase] of [[t.titulo, "titulo-hoja"], [t.presentacion, "nota"], [t.pregunta, "pregunta"]]) if (dicho(x)) partes.push(parrafo(x, clase));
  partes.push(...lista(t.definicion).map((x) => parrafo(x, "hecho")));
  filas.forEach((f, i) => {
    const caja = el("section", null, { borderTop: "1px solid var(--linea)", padding: "12px 0" }), cab = el("div", null, { display: "flex", flexWrap: "wrap", gap: "4px 16px", justifyContent: "space-between", alignItems: "baseline" });
    const h = el("h3", TEXTOS.ficha.replace("{n}", f[0]), { margin: "0", fontSize: "1rem" }), v = hechos ? hechos[i].r.veredicto : null;
    cab.append(h);
    if (v) cab.append(el("span", TEXTOS.veredicto[v] ?? TEXTOS.veredicto.NO_COMPROBADA, { fontWeight: "600", fontSize: ".9rem" }));
    const dl = el("dl", null, { margin: "8px 0", display: "grid", gap: "8px" });
    col.slice(1).forEach((c, k) => {
      const par = el("div", null, { minWidth: "0" }), dd = el("dd", f[k + 1], { margin: "0", fontSize: ".93rem", overflowWrap: "anywhere" });
      if (k === col.length - 2) Object.assign(dd.style, { fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace", fontSize: ".82rem", wordBreak: "break-all" });
      par.append(el("dt", c, { fontSize: ".78rem", color: "var(--gris)" }), dd);
      dl.append(par);
    });
    caja.append(cab, dl);
    if (hechos) caja.append(botonConjunto(TEXTOS.boton.replace("{n}", f[0]), () => abrir(i)));
    partes.push(caja);
  });
  const notas = lista(t.notas);
  if (notas.length) {
    const h = el("h3", TEXTOS.notas);
    h.className = "parte";
    partes.push(h, ...notas.map((x) => parrafo(x, "nota")));
  }
  for (const x of [t.comprobar, t.alcance]) if (dicho(x)) partes.push(parrafo(x, "nota"));
  return partes;
}
