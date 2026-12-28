// motor/ventanilla/cli.mjs — la ventanilla por linea de comandos (Node 18+).
// La usan los workflows motor-hoja y motor-primera para comprobar el paquete con
// el MISMO codigo que la pagina. Consulta la red como un navegador: el repo publico y tres
// exploradores de Bitcoin.
//
//   node motor/ventanilla/cli.mjs paquete.json [sha256-de-la-hoja]
//
// Codigo de salida: 0 COMPROBADA, PENDIENTE, INCOMPLETA o PARCIAL (se dice en
// el log); 1 NO_COMPROBADA o paquete ilegible; 2 parametros.
import { readFile } from "node:fs/promises";
import { webcrypto } from "node:crypto";
import { verificarPaquete, VERSION } from "./verificar.mjs";

// Node 18 no trae globalThis.crypto sin bandera (llega en Node 19).
if (!globalThis.crypto) globalThis.crypto = webcrypto;

const [ruta, sha] = process.argv.slice(2);
if (!ruta) {
  console.log("✗ uso: node motor/ventanilla/cli.mjs paquete.json [sha256-de-la-hoja]");
  process.exit(2);
}
const MARCA = { ok: "✓", falla: "✗", pendiente: "…", no_consultado: "?", no_comprobable: "~", info: "ℹ" };
let paquete;
try {
  paquete = JSON.parse(await readFile(ruta, "utf8"));
} catch (e) {
  console.log(`✗ no pude leer el paquete: ${e.message}`);
  process.exit(1);
}
const r = await verificarPaquete(paquete, { shaEsperado: sha });
console.log("=".repeat(66));
console.log(`  GUARISMO — Ventanilla (${VERSION}) · Node ${process.version}`);
console.log("=".repeat(66));
for (const c of r.controles) {
  console.log(`   ${MARCA[c.estado] || "?"} [${c.rotulo}] ${c.texto}`);
  if (c.detalle) console.log(`        ${c.detalle}`);
}
console.log();
console.log(`   VEREDICTO: ${r.veredicto}`);
console.log("=".repeat(66));
process.exit(r.veredicto === "NO_COMPROBADA" ? 1 : 0);
