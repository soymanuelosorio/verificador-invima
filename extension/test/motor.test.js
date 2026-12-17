// Contrato del motor: errores, alertas apagadas, atribucion, cache y progreso.

import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

import { almacenamientoMemoria, crearMotor } from "../motor/index.js";
import { ErrorMotor, crearHttp, llevaToken, origenDe } from "../motor/http.js";
import { TEXTO_ATRIBUCION } from "../motor/atribucion.js";
import { FIXTURES, fecha, fetchDeDataset, fila, leerJson } from "./arnes.js";

const METADATA = fs.readFileSync(path.join(FIXTURES, "metadata.json"), "utf8");

function contador(fetchBase) {
  let llamadas = 0;
  const envuelto = async (...args) => {
    llamadas += 1;
    return fetchBase(...args);
  };
  return { fetch: envuelto, llamadas: () => llamadas };
}

async function esperarError(promesa) {
  try {
    await promesa;
  } catch (e) {
    return e;
  }
  throw new Error("se esperaba un ErrorMotor y no hubo error");
}

test("403: consulta rechazada, sin reintento", async () => {
  const c = contador(async () => ({ ok: false, status: 403, text: async () => "no" }));
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento: null, dormir: async () => {} });
  const e = await esperarError(motor.evaluar("C-1234"));
  assert.ok(e instanceof ErrorMotor);
  assert.equal(e.codigo, "E_403");
  assert.equal(e.reintentable, false);
  assert.equal(c.llamadas(), 1, "no puede reintentar un 403");
  assert.match(e.mensaje, /rechazó/);
});

test("429: cuota agotada, sin reintento y con el token como sugerencia", async () => {
  const c = contador(async () => ({ ok: false, status: 429, text: async () => "cuota" }));
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento: null, dormir: async () => {} });
  const e = await esperarError(motor.evaluar("C-1234"));
  assert.equal(e.codigo, "E_429");
  assert.equal(e.reintentable, false);
  assert.equal(c.llamadas(), 1, "no puede reintentar un 429");
  assert.match(e.sugerencia, /token/);
});

test("el token se envia solo cuando se configura", async () => {
  const cabeceras = [];
  const fetchFalso = async (url, opts) => {
    cabeceras.push(opts.headers);
    if (url.includes("/api/views/")) return { ok: true, status: 200, text: async () => METADATA };
    return { ok: true, status: 200, text: async () => "[]" };
  };
  const sinToken = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null });
  await sinToken.evaluar("C-1234");
  assert.ok(!("X-App-Token" in cabeceras[0]));

  cabeceras.length = 0;
  const conToken = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null, token: "abc123" });
  await conToken.evaluar("C-1234");
  assert.equal(cabeceras[0]["X-App-Token"], "abc123");
});

test("el token no sale hacia un origen parecido", async () => {
  // El token es del usuario: no puede viajar a un host que solo se parece.
  const parecidos = [
    "https://www.datos.gov.co.ejemplo.com/resource/ui32-p9f2.json",
    "https://datos.gov.co/resource/ui32-p9f2.json",
    "http://www.datos.gov.co/resource/ui32-p9f2.json",
    "https://ejemplo.com/www.datos.gov.co/resource/ui32-p9f2.json",
    "https://www.datos.gov.co@ejemplo.com/resource/ui32-p9f2.json",
  ];
  const cabeceras = [];
  const fetchFalso = async (url, opts) => {
    cabeceras.push({ url, headers: opts.headers });
    return { ok: true, status: 200, text: async () => "[]" };
  };
  const http = crearHttp({ fetchImpl: fetchFalso, token: "secreto", dormir: async () => {} });
  for (const url of parecidos) {
    await http.getJson(url);
  }
  assert.equal(cabeceras.length, parecidos.length);
  for (const c of cabeceras) {
    assert.ok(!("X-App-Token" in c.headers), `no debe llevar token: ${c.url}`);
  }
});

test("el token si sale hacia el origen exacto", async () => {
  const cabeceras = [];
  const fetchFalso = async (url, opts) => {
    cabeceras.push(opts.headers);
    return { ok: true, status: 200, text: async () => "[]" };
  };
  const http = crearHttp({ fetchImpl: fetchFalso, token: "secreto", dormir: async () => {} });
  await http.getJson("https://www.datos.gov.co/resource/ui32-p9f2.json");
  await http.getJson("https://www.datos.gov.co/api/views/ui32-p9f2.json");
  assert.equal(cabeceras.length, 2);
  for (const h of cabeceras) assert.equal(h["X-App-Token"], "secreto");
});

test("el origen se compara parseado, no por texto", () => {
  assert.equal(origenDe("https://www.datos.gov.co/resource/x.json?a=1"), "https://www.datos.gov.co");
  assert.equal(origenDe("https://www.datos.gov.co.ejemplo.com/x"), "https://www.datos.gov.co.ejemplo.com");
  assert.equal(origenDe("no es una url"), null);
  assert.equal(llevaToken("https://www.datos.gov.co/resource/x.json", "tk"), true);
  assert.equal(llevaToken("https://www.datos.gov.co.ejemplo.com/x", "tk"), false);
  assert.equal(llevaToken("https://www.datos.gov.co/resource/x.json", null), false);
});

test("con token, una redireccion no se sigue y se trata como fallo", async () => {
  const pedidos = [];
  const fetchFalso = async (url, opts) => {
    pedidos.push({ url, opts });
    if (url.includes("/api/views/")) return { ok: true, status: 200, text: async () => METADATA };
    return {
      ok: false,
      status: 302,
      headers: { get: (n) => (String(n).toLowerCase() === "location" ? "https://otro-sitio.ejemplo.com/recoge" : null) },
      text: async () => "",
    };
  };
  const motor = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null, token: "tk-123", dormir: async () => {} });
  const e = await esperarError(motor.evaluar("C-1234"));
  assert.ok(e instanceof ErrorMotor);
  assert.equal(e.codigo, "E_RESPUESTA");
  assert.equal(e.http, 302);
  assert.equal(e.reintentable, false, "un redirect no se reintenta");
  assert.match(e.mensaje, /redirigir/);
  assert.match(e.detalle, /otro-sitio\.ejemplo\.com/, "el error dice a donde apuntaba");
  const conToken = pedidos.filter((p) => p.opts.headers["X-App-Token"] === "tk-123");
  assert.ok(conToken.length >= 1, "la peticion si llevaba el token");
  for (const p of conToken) {
    assert.equal(p.opts.redirect, "manual", "con token no se siguen redirecciones");
  }
  assert.equal(pedidos.filter((p) => p.url.includes("/resource/")).length, 1, "no puede haber una segunda peticion detras del redirect");
});

test("sin token, la peticion no cambia de politica de redirecciones", async () => {
  const pedidos = [];
  const fetchFalso = async (url, opts) => {
    pedidos.push({ url, opts });
    if (url.includes("/api/views/")) return { ok: true, status: 200, text: async () => METADATA };
    return { ok: true, status: 200, text: async () => "[]" };
  };
  const motor = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null, dormir: async () => {} });
  await motor.evaluar("C-1234");
  assert.ok(pedidos.length >= 1);
  for (const p of pedidos) {
    assert.equal(p.opts.headers["X-App-Token"], undefined);
    assert.equal(p.opts.redirect, undefined, "sin token se deja el comportamiento de siempre");
  }
});

test("redirect manual en el fetch real: el 302 se ve y no se sigue", async () => {
  const http = await import("node:http");
  const servidor = http.createServer((req, res) => {
    if (req.url === "/va") {
      res.writeHead(302, { Location: "/alla" });
      res.end();
      return;
    }
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end("[]");
  });
  await new Promise((listo) => servidor.listen(0, "127.0.0.1", listo));
  const { port } = servidor.address();
  try {
    const manual = await fetch(`http://127.0.0.1:${port}/va`, { redirect: "manual" });
    assert.equal(manual.status, 302, "con manual el 3xx se ve");
    assert.equal(manual.headers.get("location"), "/alla");
    const normal = await fetch(`http://127.0.0.1:${port}/va`);
    assert.equal(normal.status, 200, "sin manual el cliente lo sigue: por eso hace falta la politica");
  } finally {
    await new Promise((listo) => servidor.close(listo));
  }
});

test("fallo de red: dos reintentos y E_RED", async () => {
  const c = contador(async () => {
    throw new TypeError("fetch failed");
  });
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento: null, dormir: async () => {} });
  const e = await esperarError(motor.evaluar("C-1234"));
  assert.equal(e.codigo, "E_RED");
  assert.equal(e.reintentable, true);
  assert.equal(c.llamadas(), 3, "un intento y dos reintentos");
});

test("tiempo de espera: E_TIEMPO", async () => {
  const fetchLento = (url, opts) =>
    new Promise((_listo, rechazar) => {
      opts.signal.addEventListener("abort", () => {
        const e = new Error("abortado");
        e.name = "AbortError";
        rechazar(e);
      });
    });
  const motor = crearMotor({
    fetchImpl: fetchLento,
    almacenamiento: null,
    dormir: async () => {},
    timeoutMs: 20,
  });
  const e = await esperarError(motor.evaluar("C-1234"));
  assert.equal(e.codigo, "E_TIEMPO");
  assert.equal(e.reintentable, true);
});

test("respuesta que no es lista: E_RESPUESTA", async () => {
  const fetchFalso = async (url) =>
    url.includes("/api/views/")
      ? { ok: true, status: 200, text: async () => METADATA }
      : { ok: true, status: 200, text: async () => '{"no":"es lista"}' };
  const motor = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null });
  const e = await esperarError(motor.evaluar("C-1234"));
  assert.equal(e.codigo, "E_RESPUESTA");
  assert.equal(e.reintentable, false);
});

test("entrada vacia o sin letras ni numeros: E_ENTRADA", async () => {
  const motor = crearMotor({ fetchImpl: async () => ({ ok: true, status: 200, text: async () => "[]" }), almacenamiento: null });
  for (const consulta of ["", "   ", "!!!", "¿?"]) {
    const e = await esperarError(motor.evaluar(consulta));
    assert.equal(e.codigo, "E_ENTRADA", consulta);
  }
});

test("tipo fuera de la lista: E_OPCION", async () => {
  const motor = crearMotor({ fetchImpl: async () => ({ ok: true, status: 200, text: async () => "[]" }), almacenamiento: null });
  const e = await esperarError(motor.evaluar("C-1234", { tipo: "inventado" }));
  assert.equal(e.codigo, "E_OPCION");
});

test("una consulta por nombre da veredicto, no E_ETAPA", async () => {
  const filas = [fila({ rsynso: "NSOC00643-20CO", producto: "SERUM VITAMINA C", titular: "LUISA CHIMA S.A.S." })];
  const motor = crearMotor({ fetchImpl: fetchDeDataset(filas), almacenamiento: null });
  const res = await motor.evaluar("serum vitamina c");
  assert.equal(res.tipo, "nombre");
  assert.equal(res.via, "nombre_confirmada");
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "AVERIGUA");
  assert.equal(res.viaConfirmacion, "nombre");
});

test("alertas: no se pueden encender en esta version", async () => {
  const motor = crearMotor({ fetchImpl: fetchDeDataset([]), almacenamiento: null });
  const e = await esperarError(motor.evaluar("C-1234", { alertas: true }));
  assert.equal(e.codigo, "E_ETAPA");
  assert.match(e.mensaje, /alertas/i);
});

test("el resultado siempre dice que no se consultaron alertas", async () => {
  const motor = crearMotor({ fetchImpl: fetchDeDataset([]), almacenamiento: null });
  const res = await motor.evaluar("C-1234");
  assert.equal(res.alertasConsultadas, false);
  assert.deepEqual(res.alertas, []);
  assert.equal(res.alertasConsultadas, false);
});

test("atribucion: texto obligatorio y fecha de ultima actualizacion", async () => {
  const motor = crearMotor({ fetchImpl: fetchDeDataset([]), almacenamiento: null });
  const res = await motor.evaluar("C-1234");
  assert.equal(res.atribucion.texto, TEXTO_ATRIBUCION);
  assert.equal(res.atribucion.texto, "Fuente: Portal de Datos Abiertos www.datos.gov.co");
  const meta = JSON.parse(METADATA);
  const esperada = new Date(meta.rowsUpdatedAt * 1000).toISOString().slice(0, 10);
  assert.equal(res.atribucion.actualizadoEn, esperada);
  assert.match(res.atribucion.actualizadoFuente, /rowsUpdatedAt/);
  assert.equal(res.atribucion.consultadoEn, res.fechaConsulta);
  assert.ok(res.atribucion.licencia.includes("CC BY-SA"));
});

test("si el metadata falla, la fecha queda en null y el veredicto sigue", async () => {
  const fetchFalso = async (url) => {
    if (url.includes("/api/views/")) return { ok: false, status: 500, text: async () => "boom" };
    return { ok: true, status: 200, text: async () => "[]" };
  };
  const motor = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null, dormir: async () => {} });
  const res = await motor.evaluar("C-1234");
  assert.equal(res.atribucion.actualizadoEn, null);
  assert.equal(res.atribucion.texto, TEXTO_ATRIBUCION);
  assert.equal(res.estado, "NO_ENCONTRADO");
  assert.equal(res.errores.length, 1);
  assert.match(res.errores[0].mensaje, /última actualización/);
});

test("progreso: fases en orden", async () => {
  const fases = [];
  const motor = crearMotor({ fetchImpl: fetchDeDataset([]), almacenamiento: null });
  await motor.evaluar("C-1234", { onProgreso: (e) => fases.push(e.fase) });
  assert.deepEqual(fases, ["normalizando", "codigo", "categoria", "listo"]);
});

test("la cache guarda filas: el segundo pedido no toca la red y recalcula", async () => {
  const c = contador(fetchDeDataset([fila({ rsynso: "C-1234" })]));
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento });

  const uno = await motor.evaluar("C-1234");
  assert.equal(uno.origenResultado, "red");
  assert.ok(uno.datosCrudosDe.codigo, "la primera vez las filas son de ahora");
  const llamadasUno = c.llamadas();

  const dos = await motor.evaluar("C-1234");
  assert.equal(dos.origenResultado, "cache");
  assert.ok(dos.cacheGuardadoEn);
  assert.equal(c.llamadas(), llamadasUno, "con filas en cache no se toca la red");
  assert.equal(dos.estado, uno.estado);
  assert.equal(dos.semaforo, uno.semaforo);
});

test("las filas se reusan aunque cambie el tipo, y el veredicto se recalcula", async () => {
  const c = contador(fetchDeDataset([]));
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento });
  const uno = await motor.evaluar("C-1234");
  assert.equal(uno.estado, "NO_ENCONTRADO");
  const trasUno = c.llamadas();

  const dos = await motor.evaluar("C-1234", { tipo: "odontologico" });
  assert.equal(c.llamadas(), trasUno, "las filas son las mismas: no se vuelve a consultar");
  assert.equal(dos.estado, "PROHIBIDO_PAUTAR", "pero el veredicto se recalcula con el tipo");
  assert.equal(dos.semaforo, "rojo");
});

test("las filas de la cache vencen a las 24 horas", async () => {
  let reloj = Date.parse("2026-12-17T10:00:00Z");
  const c = contador(fetchDeDataset([]));
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento, ahora: () => reloj });
  await motor.evaluar("C-1234");
  const trasUno = c.llamadas();

  reloj += 23 * 60 * 60 * 1000;
  assert.equal((await motor.evaluar("C-1234")).origenResultado, "cache");

  reloj += 2 * 60 * 60 * 1000;
  assert.equal((await motor.evaluar("C-1234")).origenResultado, "red");
  assert.ok(c.llamadas() > trasUno);
});

test("la cache guarda filas, no veredictos", async () => {
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({
    fetchImpl: fetchDeDataset([fila({ rsynso: "C-1234" })]),
    almacenamiento,
  });
  await motor.evaluar("C-1234");
  const claves = await almacenamiento.keys();
  const guardado = (await almacenamiento.get(claves[0]))[claves[0]];
  assert.ok(Array.isArray(guardado.filas), "guarda las filas crudas");
  assert.equal(guardado.semaforo, undefined, "no guarda el semaforo");
  assert.equal(guardado.estado, undefined, "no guarda el estado");
  assert.equal(guardado.motivos, undefined, "no guarda los motivos");
});

test("un registro vencido no se sirve como vigente", async () => {
  // El defecto que motivo el cambio: con el veredicto guardado, dos meses
  // despues seguia diciendo "quedan 31 dias".
  let reloj = new Date(2026, 0, 1, 12, 0, 0).getTime();
  const filas = [fila({ rsynso: "C-1234", fechavencimiento: "2026-02-01T00:00:00.000" })];
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({
    fetchImpl: fetchDeDataset(filas),
    almacenamiento,
    ahora: () => reloj,
  });

  const enero = await motor.evaluar("C-1234");
  assert.equal(enero.estado, "POR_VENCER");
  assert.ok(enero.motivos.join(" ").includes("quedan 31 días"));

  reloj = new Date(2026, 2, 1, 12, 0, 0).getTime();
  const marzo = await motor.evaluar("C-1234");
  const texto = marzo.motivos.join(" ");
  assert.ok(!texto.includes("quedan 31 días"), "no puede repetir el texto viejo");
  assert.ok(texto.includes("ya pasó"), texto);
  assert.equal(marzo.estado, "POR_VENCER");
  assert.equal(marzo.semaforo, "amarillo");
});

test("la entrada a la ventana de aviso de 90 dias se recalcula", async () => {
  let reloj = new Date(2026, 0, 1, 12, 0, 0).getTime();
  const filas = [fila({ rsynso: "C-1234", fechavencimiento: "2026-04-02T00:00:00.000" })];
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({
    fetchImpl: fetchDeDataset(filas),
    almacenamiento,
    ahora: () => reloj,
  });

  const enero = await motor.evaluar("C-1234");
  assert.equal(enero.estado, "CUBIERTO", "faltan 91 dias");
  assert.equal(enero.semaforo, "verde");

  reloj = new Date(2026, 0, 2, 11, 0, 0).getTime();
  const despues = await motor.evaluar("C-1234");
  assert.equal(despues.origenResultado, "cache");
  assert.equal(despues.estado, "POR_VENCER", "faltan 90 dias: entro en la ventana");
  assert.equal(despues.semaforo, "amarillo");
  assert.ok(despues.motivos.join(" ").includes("renovación"));
});

test("cache: un fallo no se guarda", async () => {
  const c = contador(async () => ({ ok: false, status: 403, text: async () => "no" }));
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento, dormir: async () => {} });
  await esperarError(motor.evaluar("C-1234"));
  await esperarError(motor.evaluar("C-1234"));
  assert.equal(c.llamadas(), 2);
});

test("cache: usarCache false consulta igual", async () => {
  const c = contador(fetchDeDataset([]));
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({ fetchImpl: c.fetch, almacenamiento });
  await motor.evaluar("C-1234");
  const trasUno = c.llamadas();
  const res = await motor.evaluar("C-1234", { usarCache: false });
  assert.equal(res.origenResultado, "red");
  assert.ok(c.llamadas() > trasUno);
});

test("limpiarCache borra solo lo que empieza por cache:", async () => {
  const almacenamiento = almacenamientoMemoria({ "otra:cosa": 1 });
  const motor = crearMotor({ fetchImpl: fetchDeDataset([]), almacenamiento });
  await motor.evaluar("C-1234");
  const claves = await almacenamiento.keys();
  assert.ok(claves.some((k) => k.startsWith("cache:")));
  await motor.limpiarCache();
  const despues = await almacenamiento.keys();
  assert.deepEqual(despues, ["otra:cosa"]);
});

test("el motor no toca chrome ni el DOM", () => {
  const fuente = fs.readFileSync(new URL("../motor/motor.js", import.meta.url), "utf8");
  // Nada de llamar a la API de Chrome ni al DOM; el almacenamiento entra por
  // parametro y el fetch tambien.
  assert.ok(!/\bchrome\.\w+\s*\(/.test(fuente), "no debe llamar a chrome.*");
  assert.ok(!/\bdocument\./.test(fuente), "no debe tocar el DOM");
  assert.ok(!/\bwindow\./.test(fuente), "no debe usar window");
});

test("el cache guarda con la version del motor", async () => {
  const almacenamiento = almacenamientoMemoria();
  const motor = crearMotor({ fetchImpl: fetchDeDataset([]), almacenamiento });
  await motor.evaluar("C-1234");
  const claves = await almacenamiento.keys();
  assert.ok(claves[0].startsWith("cache:rs:"), claves[0]);
  const caja = await almacenamiento.get(claves[0]);
  assert.equal(caja[claves[0]].motorVersion, motor.VERSION);
  assert.equal(caja[claves[0]].ttlSegundos, 86400);
  assert.ok(Array.isArray(caja[claves[0]].filas));
});

test("una fecha de fixture no depende del reloj del equipo", () => {
  // El motor calcula los dias con la fecha local; la prueba fija el contrato.
  assert.match(fecha(0), /^\d{4}-\d{2}-\d{2}T00:00:00\.000$/);
});

test("leerJson devuelve los fixtures de paridad", () => {
  const uno = leerJson(path.join(FIXTURES, "codigo_vigente.json"));
  assert.equal(uno.caso, "codigo_vigente");
  assert.ok(uno.esperado.semaforo);
});
