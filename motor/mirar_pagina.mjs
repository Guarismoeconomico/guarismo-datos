// Abre la ventanilla en Chrome, espera a que diga su veredicto y escribe la pagina tal como quedo.
// Lo usan los ensayos manuales de las hojas nuevas. Uso: node motor/mirar_pagina.mjs <direccion> > pagina.html
// Salida: 0 = hubo veredicto · 4 = paso el tiempo sin veredicto, o Chrome no contesto.
// Sin dependencias: habla con Chrome por su puerto de control (Node 22 o mas nuevo trae WebSocket).
// Antes se usaba --dump-dom con --virtual-time-budget: con ese reloj adelantado Chrome se colgaba (2-ene-2027).
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const direccion = process.argv[2], TOPE = 100_000, ESPERANDO = ["", "Preparando la comprobación…", "Comprobando…"];
if (!/^http:\/\/127\.0\.0\.1:\d+\//.test(direccion || "")) { console.error("falta la direccion local"); process.exit(2); }
const perfil = mkdtempSync(join(tmpdir(), "mirar-"));
const chrome = spawn("google-chrome", ["--headless=new", "--no-sandbox", "--disable-gpu", "--window-size=1280,900", "--no-first-run",
  "--disable-background-networking", `--user-data-dir=${perfil}`, "--remote-debugging-port=0", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const salir = (codigo, motivo) => { if (motivo) console.error(motivo); chrome.kill("SIGKILL"); process.exitCode = codigo; setTimeout(() => process.exit(codigo), 300); };
const limite = setTimeout(() => salir(4, "paso el tiempo sin veredicto"), TOPE);
const pausa = (ms) => new Promise((r) => setTimeout(r, ms));

try {
  const puerto = await new Promise((si, no) => {
    let t = ""; chrome.on("error", no); chrome.on("exit", () => no(new Error("Chrome se cerro")));
    chrome.stderr.on("data", (d) => { t += d; const m = /DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)\//.exec(t); if (m) si(m[1]); });
  });
  const hojas = await (await fetch(`http://127.0.0.1:${puerto}/json/list`)).json();
  const ws = new WebSocket(hojas.find((h) => h.type === "page").webSocketDebuggerUrl);
  await new Promise((si, no) => { ws.onopen = si; ws.onerror = () => no(new Error("sin conexion con Chrome")); });
  let n = 0; const esperan = new Map();
  ws.onmessage = (m) => { const r = JSON.parse(m.data); if (esperan.has(r.id)) { esperan.get(r.id)(r); esperan.delete(r.id); } };
  const pedir = (method, params = {}) => new Promise((si) => { esperan.set(++n, si); ws.send(JSON.stringify({ id: n, method, params })); });
  const leer = async (expression) => (await pedir("Runtime.evaluate", { expression, returnByValue: true })).result?.result?.value;
  await pedir("Page.navigate", { url: direccion });
  let titulo = "";
  while (ESPERANDO.includes(titulo)) { await pausa(300); titulo = (await leer("document.getElementById('titulo')?.textContent")) ?? ""; }
  await pausa(500); // el resto de la pagina se dibuja junto con el veredicto
  const html = await leer("document.documentElement.outerHTML");
  clearTimeout(limite);
  process.stdout.write(html + "\n", () => salir(0));
} catch { clearTimeout(limite); salir(4, "Chrome no contesto"); } // sin el texto del error: el log es publico
