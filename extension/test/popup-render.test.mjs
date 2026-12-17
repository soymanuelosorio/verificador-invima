/**
 * Carga el popup real (html + css + js) en Chrome headless y pulsa Consultar
 * con respuestas simuladas de datos.gov.co. Sin red y sin token.
 */
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { mkdtemp, rm } from "node:fs/promises";
import test from "node:test";
import { fileURLToPath } from "node:url";

const RAIZ = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");

// Chrome no vive en la misma ruta en todas las máquinas. Se puede fijar con
// CHROME_PATH; si no, se buscan las rutas habituales y después el PATH.
const RUTAS_CHROME = [
  "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable",
  "/usr/local/bin/google-chrome",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
  "/snap/bin/chromium",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
];
const NOMBRES_CHROME = [
  "google-chrome",
  "google-chrome-stable",
  "chromium",
  "chromium-browser",
  "chrome",
];

function esEjecutable(ruta) {
  try {
    fs.accessSync(ruta, fs.constants.X_OK);
    return true;
  } catch {
    return false;
  }
}

function chromeEnElPath() {
  const carpetas = (process.env.PATH || "").split(path.delimiter).filter(Boolean);
  for (const carpeta of carpetas) {
    for (const nombre of NOMBRES_CHROME) {
      const ruta = path.join(carpeta, nombre);
      if (esEjecutable(ruta)) return ruta;
    }
  }
  return null;
}

function resolverChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  for (const ruta of RUTAS_CHROME) {
    if (esEjecutable(ruta)) return ruta;
  }
  return chromeEnElPath();
}

const CHROME = resolverChrome();
const TEXTO_SALVEDAD =
  "Esta herramienta orienta la verificación. No sustituye la consulta oficial del INVIMA ni autoriza la venta o la pauta.";
const TEXTO_ALERTAS = "No se consultaron alertas sanitarias";
const TEXTO_403 = "El portal rechazó esta consulta. Volver a intentar no lo arregla: prueba con otro número o espera un rato.";
const TEXTO_429 = "Se agotó la cuota del portal.";

const FILA_VERDE = {
  rsynso: "SD2017-0003989",
  producto: "SUPLEMENTO DE PRUEBA",
  titular: "TITULAR DE PRUEBA S.A.S.",
  estadoregistro: "Vigente",
  fechavencimiento: "2099-06-01T00:00:00.000",
  fechaexpedicion: "2020-01-01T00:00:00.000",
  grupo: "SUPLEMENTO DIETARIO",
  modalidad: "IMPORTAR Y VENDER",
  usos: "",
  expediente: "1",
  nivelriesgo: "",
  nombredireccion: "DIRECCIÓN DE ALIMENTOS Y BEBIDAS",
  rol: "",
  nombrerol: "TITULAR",
  vidautil: "",
};
const FILA_SERUM = {
  rsynso: "NSOC00643-20CO",
  producto: "SERUM VITAMINA C",
  titular: "LUISA CHIMA S.A.S.",
  estadoregistro: "Vigente",
  fechavencimiento: "2099-06-01T00:00:00.000",
  fechaexpedicion: "2020-01-01T00:00:00.000",
  grupo: "COSMETICOS",
  modalidad: "",
  usos: "",
  expediente: "2",
  nivelriesgo: "",
  nombredireccion: "DIRECCIÓN DE COSMÉTICOS",
  rol: "",
  nombrerol: "TITULAR",
  vidautil: "",
};

const TIPOS = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".json": "application/json",
};

function puertoLibre() {
  return new Promise((resolve, reject) => {
    const servidor = net.createServer();
    servidor.once("error", reject);
    servidor.listen(0, "127.0.0.1", () => {
      const { port } = servidor.address();
      servidor.close(() => resolve(port));
    });
  });
}

function servir() {
  const servidor = http.createServer((req, res) => {
    const url = new URL(req.url, "http://127.0.0.1");
    const relativo = decodeURIComponent(url.pathname).replace(/^\/+/, "") || "popup.html";
    const archivo = path.join(RAIZ, relativo);
    if (!archivo.startsWith(RAIZ) || !fs.existsSync(archivo) || fs.statSync(archivo).isDirectory()) {
      res.writeHead(404);
      res.end("no");
      return;
    }
    res.writeHead(200, { "Content-Type": TIPOS[path.extname(archivo)] || "application/octet-stream" });
    fs.createReadStream(archivo).pipe(res);
  });
  return new Promise((resolve) => {
    servidor.listen(0, "127.0.0.1", () => resolve(servidor));
  });
}

function cuerpoSimulado(modo, url) {
  const u = decodeURIComponent(url);
  if (modo === "403" || modo === "429") return { status: modo === "403" ? 403 : 429, body: "{}" };
  if (u.includes("/api/views/")) {
    return { status: 200, body: JSON.stringify({ rowsUpdatedAt: 1718409600 }) };
  }
  if (u.includes("uqkt-7tia")) return { status: 200, body: "[]" };
  const esNombre = u.includes("$q=") || u.includes("%24q=") || u.includes("upper(producto)");
  const esCodigo = (u.includes("$where") || u.includes("%24where")) && !esNombre;
  if (modo === "verde" && esCodigo) return { status: 200, body: JSON.stringify([FILA_VERDE]) };
  if (modo === "nombre" && esNombre) return { status: 200, body: JSON.stringify([FILA_SERUM]) };
  return { status: 200, body: "[]" };
}

class Sesion {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
    this.eventos = new Map();
    this.errores = [];
    ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const espera = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) espera.reject(new Error(JSON.stringify(msg.error)));
        else espera.resolve(msg.result);
        return;
      }
      if (msg.method === "Fetch.requestPaused") {
        this.cumplir(msg.params).catch((error) => this.errores.push(String(error)));
      }
      if (msg.method === "Runtime.exceptionThrown") {
        const d = msg.params.exceptionDetails || {};
        const texto = d.exception?.description || d.text || "exception";
        this.errores.push(texto);
      }
      const lista = this.eventos.get(msg.method) || [];
      lista.forEach((fn) => fn(msg.params));
    });
  }

  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  async cumplir(params) {
    const url = params.request.url;
    if (!url.includes("datos.gov.co")) {
      await this.send("Fetch.continueRequest", { requestId: params.requestId });
      return;
    }
    const { status, body } = cuerpoSimulado(this.modo, url);
    const frase = { 200: "OK", 403: "Forbidden", 429: "Too Many Requests" }[status] || "OK";
    await this.send("Fetch.fulfillRequest", {
      requestId: params.requestId,
      responseCode: status,
      responsePhrase: frase,
      responseHeaders: [
        { name: "Content-Type", value: "application/json" },
        { name: "Access-Control-Allow-Origin", value: "*" },
      ],
      body: Buffer.from(body).toString("base64"),
    });
  }
}

async function esperarJson(url) {
  const limite = Date.now() + 8000;
  while (Date.now() < limite) {
    try {
      const resp = await fetch(url);
      if (resp.ok) return resp.json();
    } catch {
      // Chrome todavía no abrió el puerto.
    }
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error(`Chrome no respondió en ${url}`);
}

async function abrirNavegador() {
  if (!CHROME) {
    throw new Error(
      "No se encontró Chrome para las pruebas de render: define CHROME_PATH o instala google-chrome.",
    );
  }
  const puerto = await puertoLibre();
  const perfil = await mkdtemp(path.join(os.tmpdir(), "popup-chrome-"));
  const proc = spawn(CHROME, [
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu",
    "--disable-dev-shm-usage",
    `--remote-debugging-port=${puerto}`,
    `--user-data-dir=${perfil}`,
    "about:blank",
  ], { stdio: "ignore" });
  const version = await esperarJson(`http://127.0.0.1:${puerto}/json/version`);
  const navegador = new WebSocket(version.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    navegador.addEventListener("open", resolve);
    navegador.addEventListener("error", reject);
  });
  return { proc, perfil, puerto, navegador };
}

async function nuevaPagina(navegador, puerto, url) {
  const creado = await new Promise((resolve, reject) => {
    const id = 1;
    const ws = navegador;
    const onMsg = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id !== id) return;
      ws.removeEventListener("message", onMsg);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolve(msg.result);
    };
    ws.addEventListener("message", onMsg);
    ws.send(JSON.stringify({ id, method: "Target.createTarget", params: { url: "about:blank" } }));
  });
  const lista = await (await fetch(`http://127.0.0.1:${puerto}/json/list`)).json();
  const pagina = lista.find((item) => item.id === creado.targetId);
  const ws = new WebSocket(pagina.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve);
    ws.addEventListener("error", reject);
  });
  const sesion = new Sesion(ws);
  sesion.modo = "verde";
  await sesion.send("Page.enable");
  await sesion.send("Runtime.enable");
  await sesion.send("Fetch.enable", { patterns: [{ urlPattern: "*" }] });
  await sesion.send("Page.addScriptToEvaluateOnNewDocument", {
    source: `window.__fallos = [];
      window.addEventListener("error", (e) => window.__fallos.push(String(e.message)));
      window.addEventListener("unhandledrejection", (e) => window.__fallos.push(String(e.reason && e.reason.message || e.reason)));`,
  });
  await sesion.send("Page.navigate", { url });
  await esperar(sesion, `document.readyState === "complete" && document.querySelector("h1")`);
  return sesion;
}

function esperar(sesion, expresion, ms = 8000) {
  const limite = Date.now() + ms;
  return (async () => {
    while (Date.now() < limite) {
      const r = await sesion.send("Runtime.evaluate", { expression: expresion, returnByValue: true });
      if (r.result?.value) return r.result.value;
      await new Promise((ok) => setTimeout(ok, 50));
    }
    throw new Error(`tiempo esperando: ${expresion}`);
  })();
}

async function leer(sesion) {
  const r = await sesion.send("Runtime.evaluate", {
    expression: `(() => {
      const panel = document.getElementById("panel-token");
      const cs = getComputedStyle(panel);
      const rect = panel.getBoundingClientRect();
      const visible = cs.display !== "none" && cs.visibility !== "hidden" && rect.height > 0 && rect.width > 0;
      const resultado = document.getElementById("resultado");
      const fecha = document.getElementById("fecha-dataset");
      const salvedad = document.getElementById("salvedad-verificacion");
      const estiloSalvedad = salvedad ? getComputedStyle(salvedad) : null;
      return {
        salvedad: salvedad
          ? {
              texto: salvedad.textContent.trim(),
              visible:
                estiloSalvedad.display !== "none" &&
                estiloSalvedad.visibility !== "hidden" &&
                salvedad.getBoundingClientRect().height > 0,
            }
          : null,
        errores: window.__fallos || [],
        cdp: [],
        semaforo: document.querySelector(".semaforo")?.textContent || "",
        estado: document.querySelector(".estado")?.textContent || "",
        resumen: document.querySelector(".resumen")?.textContent || "",
        alertas: document.querySelector(".bloque-alertas-texto")?.textContent || "",
        avisos: [...document.querySelectorAll(".avisos li")].map((li) => li.textContent),
        texto: document.body.innerText,
        fecha: fecha ? fecha.textContent : "",
        resultadoOculto: resultado.hidden,
        errorTexto: document.getElementById("error").innerText,
        errorOculto: document.getElementById("error").hidden,
        panel: { hidden: panel.hidden, open: panel.open, display: cs.display, visible },
      };
    })()`,
    returnByValue: true,
  });
  const valor = r.result.value;
  valor.errores = [...valor.errores, ...sesion.errores];
  return valor;
}

async function consultar(sesion, texto) {
  await sesion.send("Runtime.evaluate", {
    expression: `      document.getElementById("consulta").value = ${JSON.stringify(texto)};
      document.getElementById("consultar").click();`,
  });
  await esperar(sesion, `!document.getElementById("resultado").hidden || !document.getElementById("error").hidden`);
  return leer(sesion);
}

const servidor = await servir();
const base = `http://127.0.0.1:${servidor.address().port}/popup.html`;
const chrome = await abrirNavegador();

test.after(async () => {
  chrome.navegador.close();
  chrome.proc.kill();
  servidor.close();
  await rm(chrome.perfil, { recursive: true, force: true }).catch(() => {});
});

test("consultar pinta veredicto, fecha y aviso de alertas sin ReferenceError", async () => {
  const casos = [
    { modo: "verde", consulta: "SD2017-0003989", semaforo: "VERDE", estado: "CUBIERTO" },
    { modo: "nombre", consulta: "serum vitamina c", semaforo: "AMARILLO", estado: "AVERIGUA" },
    { modo: "vacio", consulta: "C 1234", semaforo: "AMARILLO", estado: "NO_ENCONTRADO" },
  ];
  for (const caso of casos) {
    const sesion = await nuevaPagina(chrome.navegador, chrome.puerto, base);
    sesion.modo = caso.modo;
    const visto = await consultar(sesion, caso.consulta);
    sesion.ws.close();
    assert.deepEqual(visto.errores, [], `${caso.consulta}: ${JSON.stringify(visto.errores)}`);
    assert.equal(visto.resultadoOculto, false, caso.consulta);
    assert.equal(visto.semaforo, caso.semaforo, caso.consulta);
    assert.equal(visto.estado, caso.estado, caso.consulta);
    assert.ok(visto.resumen.length > 0, caso.consulta);
    assert.equal(visto.alertas, TEXTO_ALERTAS, caso.consulta);
    assert.equal(visto.salvedad?.texto, TEXTO_SALVEDAD, caso.consulta);
    assert.equal(visto.salvedad?.visible, true, caso.consulta);
    assert.equal(/definitiva/i.test(visto.texto), false, `${caso.consulta}: el popup no promete un resultado definitivo`);
    if (caso.modo === "nombre") {
      assert.ok(
        visto.avisos.some((aviso) =>
          aviso.includes("Nunca se afirma que el producto tiene registro cuando solo coincide el nombre."),
        ),
        `avisos del caso por nombre: ${JSON.stringify(visto.avisos)}`,
      );
    }
    assert.match(visto.fecha, /^Última actualización del dataset: 15 de junio de 2024$/, caso.consulta);
  }
});

test("el panel del token sigue oculto al abrir, oculto en 403 y visible solo en 429", async () => {
  const sesion = await nuevaPagina(chrome.navegador, chrome.puerto, base);
  const inicial = await leer(sesion);
  assert.equal(inicial.salvedad?.texto, TEXTO_SALVEDAD);
  assert.equal(inicial.salvedad?.visible, true);
  assert.equal(inicial.panel.visible, false);
  assert.equal(inicial.panel.hidden, true);
  assert.equal(inicial.panel.display, "none");
  assert.deepEqual(inicial.errores, []);

  sesion.modo = "403";
  const tras403 = await consultar(sesion, "C-1234");
  assert.equal(tras403.panel.visible, false);
  assert.equal(tras403.panel.display, "none");
  assert.match(tras403.errorTexto, new RegExp(TEXTO_403.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
  assert.deepEqual(tras403.errores, []);

  sesion.modo = "429";
  const tras429 = await consultar(sesion, "C-1234");
  assert.equal(tras429.panel.visible, true);
  assert.equal(tras429.panel.hidden, false);
  assert.equal(tras429.panel.open, true);
  assert.match(tras429.errorTexto, new RegExp(TEXTO_429.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
  assert.deepEqual(tras429.errores, []);

  sesion.modo = "403";
  const otraVez = await consultar(sesion, "C-1234");
  assert.equal(otraVez.panel.visible, false);
  assert.equal(otraVez.panel.hidden, true);
  assert.equal(otraVez.panel.display, "none");
  assert.match(otraVez.errorTexto, /rechazó/);
  assert.deepEqual(otraVez.errores, []);
  sesion.ws.close();
});
