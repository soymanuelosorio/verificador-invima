import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { cabecerasSocrata, CLAVE_TOKEN, TIPOS_DOCUMENTADOS } from "../claves.js";
import { almacenamientoMemoria, crearMotor, VERSION } from "../motor/index.js";
import {
  COLOR_POR_ESTADO,
  ETIQUETAS_TIPO,
  FECHA_DATASET_NO_DISPONIBLE,
  MENSAJES,
  TEXTO_FUENTE,
  TEXTO_SIN_ALERTAS,
  URL_ALERTAS_MANUAL,
  URL_DATASET,
  armarError,
  armarVista,
  decidirPanelToken,
  textoDiasParaVencer,
  textoFechaDataset,
  validarEntrada,
} from "../popup-model.js";
import { empaquetar, listarArchivosRuntime, revisarRuntime } from "../scripts/empaquetar.mjs";

const AQUI = dirname(fileURLToPath(import.meta.url));
const EXT = join(AQUI, "..");
const HOST_PROHIBIDO = "investigacionsanitaria.invima.gov.co";
const SALVEDAD =
  "Esta herramienta orienta la verificación. No sustituye la consulta oficial del INVIMA ni autoriza la venta o la pauta.";

function plano(texto) {
  return texto.replace(/\s+/g, " ").trim();
}

function leer(relativo) {
  return readFileSync(join(EXT, relativo), "utf8");
}

function resultadoMinimo(extra = {}) {
  return {
    consulta: "ejemplo",
    fechaConsulta: "2026-12-17",
    motorVersion: "0.0.0-test",
    tipo: "sin_resultado",
    via: "ninguna",
    viaConfirmacion: "nombre",
    semaforo: "amarillo",
    estado: "AVERIGUA",
    motivoPrincipal: "sin_evidencia",
    resumen: "Resumen de prueba",
    motivos: ["primero", "segundo"],
    avisos: [],
    registros: [],
    categoria: {
      categoria: "DESCONOCIDA",
      requiereRegistro: null,
      senales: [],
      autoridad: "INVIMA",
      prohibidoPautar: false,
      prohibicionConfirmada: false,
      discrepancia: null,
      origen: "palabras",
      ambito: null,
      baseLegal: { norma: "", tramite: "", extra: "", fuente: "" },
    },
    baseLegal: { norma: "", tramite: "", extra: "", fuente: "" },
    alertas: [],
    alertasConsultadas: false,
    fuentes: { registros: URL_DATASET, alertas: URL_ALERTAS_MANUAL },
    normalizado: {},
    busqueda: { codigo: {}, nombre: {} },
    terminosBusqueda: [],
    estrategiaBusqueda: "",
    consultasApi: ["rsynso (prueba)"],
    origenResultado: "red",
    cacheGuardadoEn: null,
    errores: [],
    ...extra,
  };
}

function textosVista(vista) {
  return JSON.stringify(vista);
}

test("el manifiesto es MV3 y solo pide storage y www.datos.gov.co", () => {
  const manifiesto = JSON.parse(leer("manifest.json"));
  assert.equal(manifiesto.manifest_version, 3);
  assert.equal(manifiesto.name, "Verificador de registro sanitario");
  assert.equal(
    manifiesto.description,
    "Herramienta independiente sin afiliación al INVIMA para consultar registros sanitarios en el Portal de Datos Abiertos www.datos.gov.co.",
  );
  assert.match(manifiesto.description, /sin afiliación al INVIMA/);
  assert.equal(manifiesto.action.default_title, "Verificador de registro sanitario");
  assert.equal(manifiesto.action.default_popup, "popup.html");
  assert.deepEqual(manifiesto.permissions, ["storage"]);
  assert.deepEqual(manifiesto.host_permissions, ["https://www.datos.gov.co/*"]);
  assert.equal(JSON.stringify(manifiesto).includes(HOST_PROHIBIDO), false);
  for (const tamano of [16, 32, 48, 128]) {
    const ruta = `icons/icon-${tamano}.png`;
    assert.equal(manifiesto.icons[String(tamano)], ruta);
    assert.equal(manifiesto.action.default_icon[String(tamano)], ruta);
    const buf = readFileSync(join(EXT, ruta));
    assert.equal(buf.subarray(0, 8).toString("hex"), "89504e470d0a1a0a");
    assert.equal(buf.readUInt32BE(16), tamano);
    assert.equal(buf.readUInt32BE(20), tamano);
  }
  assert.equal(leer("icons/icon.svg").includes("<svg"), true);
});

test("el runtime no pide el host de alertas ni lo consulta", () => {
  const fuentes = ["popup.js", "popup-model.js", "claves.js", "motor/http.js", "motor/index.js"];
  const junto = fuentes.map(leer).join("\n");
  assert.equal(/fetch\([^)]*investigacionsanitaria/.test(junto), false);
  assert.match(leer("popup.js"), /alertas:\s*false/);
  assert.match(leer("claves.js"), /URL_ALERTAS_MANUAL/);
  assert.match(leer("popup-model.js"), /No se consultaron alertas sanitarias/);
});

test("los 11 estados usan solo verde, amarillo y rojo", () => {
  assert.equal(Object.keys(COLOR_POR_ESTADO).length, 11);
  assert.deepEqual(
    new Set(Object.values(COLOR_POR_ESTADO)),
    new Set(["verde", "amarillo", "rojo"]),
  );
  for (const [estado, color] of Object.entries(COLOR_POR_ESTADO)) {
    const vista = armarVista(
      resultadoMinimo({ estado, semaforo: color, resumen: `tal cual ${estado}` }),
    );
    assert.equal(vista.estado, estado);
    assert.equal(vista.semaforo, color);
    assert.equal(vista.resumen, `tal cual ${estado}`);
  }
});

test("los motivos se muestran en el orden recibido", () => {
  const vista = armarVista(resultadoMinimo({ motivos: ["primero", "segundo", "tercero"] }));
  assert.deepEqual(vista.motivos, ["primero", "segundo", "tercero"]);
});

test("verde CUBIERTO sin titular recuerda confirmar con el proveedor", () => {
  const vista = armarVista(
    resultadoMinimo({ semaforo: "verde", estado: "CUBIERTO", resumen: "Registro verificado y vigente" }),
    { titularDeclarado: "  " },
  );
  assert.match(vista.recordatorioProveedor, /proveedor/);
  assert.match(vista.recordatorioProveedor, /número/);
  assert.equal(/pertenece/i.test(vista.recordatorioProveedor), false);
  assert.equal(vista.afirmaPertenencia, false);
});

test("verde con titular declarado no agrega el recordatorio de proveedor", () => {
  const vista = armarVista(
    resultadoMinimo({ semaforo: "verde", estado: "CUBIERTO" }),
    { titularDeclarado: "TITULAR DE EJEMPLO S.A.S." },
  );
  assert.equal(vista.recordatorioProveedor, null);
});

test("NO_REQUIERE verde no usa el recordatorio del registro", () => {
  const vista = armarVista(resultadoMinimo({ semaforo: "verde", estado: "NO_REQUIERE" }));
  assert.equal(vista.recordatorioProveedor, null);
});

test("alertasConsultadas false muestra el aviso y el enlace manual", () => {
  const vista = armarVista(resultadoMinimo({ alertasConsultadas: false, alertas: [] }));
  assert.equal(vista.alertas.prominente, true);
  assert.equal(vista.alertas.texto, TEXTO_SIN_ALERTAS);
  assert.equal(vista.alertas.texto, "No se consultaron alertas sanitarias");
  assert.equal(vista.alertas.href, URL_ALERTAS_MANUAL);
  assert.equal(HOST_PROHIBIDO.includes("invima.gov.co"), true);
  const texto = textosVista(vista);
  assert.equal(/no se encontraron alertas/i.test(texto), false);
  assert.equal(/sin alertas/i.test(texto), false);
  assert.equal(/ninguna alerta/i.test(texto), false);
});

test("con alertas consultadas no se dice que no hubo", () => {
  const vista = armarVista(resultadoMinimo({ alertasConsultadas: true, alertas: [] }));
  assert.equal(vista.alertas, null);
  const texto = textosVista(vista);
  assert.equal(/no se encontraron alertas/i.test(texto), false);
  assert.equal(/sin alertas/i.test(texto), false);
});

test("E_403 no se reintenta y no ofrece token; E_429 sí ofrece token y tampoco se reintenta", () => {
  const e403 = armarError({ codigo: "E_403", mensaje: "otro texto" });
  assert.equal(e403.mensaje, MENSAJES.E_403);
  assert.equal(e403.reintentar, false);
  assert.equal(e403.ofrecerToken, false);
  assert.equal(e403.enlaceDataset, URL_DATASET);
  assert.match(e403.mensaje, /Volver a intentar no lo arregla/);

  const e429 = armarError({ codigo: "E_429", mensaje: "otro texto" });
  assert.equal(e429.mensaje, "Se agotó la cuota del portal.");
  assert.equal(e429.reintentar, false);
  assert.equal(e429.ofrecerToken, true);
  assert.equal(e429.enlaceDataset, null);
});

test("E_ETAPA, E_RED, E_TIEMPO y E_5XX usan la frase de la v1", () => {
  assert.equal(armarError({ codigo: "E_ETAPA" }).mensaje, MENSAJES.E_ETAPA);
  assert.equal(armarError({ codigo: "E_ETAPA" }).reintentar, false);
  for (const codigo of ["E_RED", "E_TIEMPO", "E_5XX"]) {
    const vista = armarError({ codigo, mensaje: "ignorado" });
    assert.equal(vista.mensaje, MENSAJES[codigo]);
    assert.equal(vista.reintentar, true);
    assert.equal(vista.ofrecerToken, false);
  }
});

test("E_CACHE no se muestra y no interrumpe", () => {
  const vista = armarError({ codigo: "E_CACHE", mensaje: "no leer caché" });
  assert.equal(vista.visible, false);
  assert.equal(vista.interrumpe, false);
  assert.equal(vista.mensaje, "");
  const resultado = armarVista(resultadoMinimo({
    errores: [{ codigo: "E_CACHE", mensaje: "falló la caché" }],
  }));
  assert.deepEqual(resultado.errores, []);
});

test("la entrada vacía se rechaza antes de consultar y un nombre sí pasa", () => {
  assert.equal(validarEntrada("  ").ok, false);
  assert.equal(validarEntrada("").mensaje, MENSAJES.E_ENTRADA);
  assert.equal(validarEntrada("SD2017-0003989").ok, true);
  assert.equal(validarEntrada(" serum vitamina c ").consulta, "serum vitamina c");
});

test("la caché dice hace cuánto y ofrece volver a consultar sin usarla", () => {
  const ahora = new Date("2026-12-17T15:00:00.000Z");
  const vista = armarVista(
    resultadoMinimo({
      origenResultado: "cache",
      cacheGuardadoEn: "2026-12-17T14:55:00.000Z",
    }),
    { ahora },
  );
  assert.equal(vista.cache.texto, "Datos consultados hace 5 minutos");
  assert.equal(vista.cache.guardadoEn, "2026-12-17T14:55:00.000Z");
  assert.equal(vista.cache.boton, "Volver a consultar");
  assert.equal(vista.cache.usarCache, false);
  assert.match(vista.borrarCache.boton, /Borrar caché local/);
  assert.match(vista.borrarCache.nota, /solo en este navegador/);
});

test("la atribución usa la fecha del dataset y no la de la consulta", () => {
  const sinFecha = armarVista(resultadoMinimo(), { fechaDataset: null });
  assert.equal(sinFecha.atribucion.texto, TEXTO_FUENTE);
  assert.equal(sinFecha.atribucion.texto, "Fuente: Portal de Datos Abiertos www.datos.gov.co");
  assert.equal(sinFecha.atribucion.href, URL_DATASET);
  assert.equal(sinFecha.atribucion.fechaDataset, FECHA_DATASET_NO_DISPONIBLE);

  const conObtenido = armarVista(resultadoMinimo(), {
    fechaDataset: { rowsUpdatedAt: null, obtenidoEn: "2026-12-17T12:00:00.000Z" },
    ahora: new Date("2026-12-17T12:00:00.000Z"),
  });
  assert.equal(conObtenido.atribucion.fechaDataset, FECHA_DATASET_NO_DISPONIBLE);

  assert.equal(
    textoFechaDataset(1735689600),
    "Última actualización del dataset: 31 de diciembre de 2024",
  );
});

test("un día negativo se muestra tal cual", () => {
  assert.equal(textoDiasParaVencer(-300), "-300");
  assert.equal(textoDiasParaVencer(0), "0");
  assert.equal(textoDiasParaVencer(null), null);
});

test("el selector tiene las 10 claves y la opción automática", () => {
  assert.equal(ETIQUETAS_TIPO[0].etiqueta, "Automático / sin especificar");
  assert.deepEqual(
    ETIQUETAS_TIPO.slice(1).map((item) => item.valor),
    TIPOS_DOCUMENTADOS,
  );
  assert.equal(TIPOS_DOCUMENTADOS.length, 10);
});

test("el bloque de alertas no va en letra chica", () => {
  const css = leer("popup.css");
  const bloque = css.match(/\.bloque-alertas\s*\{([^}]+)\}/);
  assert.ok(bloque);
  assert.match(bloque[1], /font-size:\s*16px/);
  assert.match(bloque[1], /font-weight:\s*700/);
});

test("el panel del token nace oculto y solo un 429 lo muestra", () => {
  const html = leer("popup.html");
  assert.match(html, /<details id="panel-token" hidden>/);
  assert.equal(/<details id="panel-token"[^>]*open/.test(html), false);
  assert.match(leer("popup.css"), /#panel-token\[hidden\]\s*\{[^}]*display:\s*none\s*!important/);
  assert.equal(decidirPanelToken("E_429"), "mostrar");
  assert.equal(decidirPanelToken("E_403"), "ocultar");
  assert.equal(decidirPanelToken("E_RED"), "sin-cambio");
  assert.equal(armarError({ codigo: "E_429" }).ofrecerToken, true);
  assert.equal(armarError({ codigo: "E_403" }).ofrecerToken, false);
  const popup = leer("popup.js");
  assert.match(popup, /decidirPanelToken/);
  assert.match(popup, /panel\.hidden = false/);
  assert.match(popup, /panel\.hidden = true/);
  assert.match(leer("popup.html"), /Verificador de registro sanitario/);
  assert.match(leer("popup.html"), /sin afiliación al INVIMA/);
});

test("el pie del popup ya trae la fuente y la fecha no disponible", () => {
  const html = leer("popup.html");
  assert.match(html, /Fuente: Portal de Datos Abiertos www\.datos\.gov\.co/);
  assert.match(html, new RegExp(URL_DATASET.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
  assert.match(html, /Fecha del dataset no disponible/);
  assert.match(html, /Borrar caché local/);
  assert.match(leer("popup.js"), /limpiarCache/);
});

test("la salvedad de verificación va junto a la independencia, en el popup, la ficha y el README", () => {
  const html = leer("popup.html");
  const cabecera = html.match(/<header class="cabecera">[\s\S]*?<\/header>/);
  assert.ok(cabecera, "falta la cabecera del popup");
  assert.match(cabecera[0], /sin afiliación al INVIMA/);
  assert.equal(plano(cabecera[0]).includes(SALVEDAD), true);
  assert.ok(
    cabecera[0].indexOf("sin afiliación al INVIMA") < cabecera[0].indexOf("orienta la verificación"),
    "la salvedad va después de la línea de independencia",
  );
  assert.match(html, /id="salvedad-verificacion"/);

  const ficha = plano(leer("STORE_LISTING.md"));
  assert.equal(ficha.includes(SALVEDAD), true);
  assert.match(ficha, /sin afiliación al INVIMA/);

  const readme = plano(leer("README.md"));
  assert.equal(readme.includes(SALVEDAD), true);
  assert.match(readme, /sin afiliación al INVIMA/);
});

test("fuera de la salvedad no se promete resultado definitivo ni autorización de venta", () => {
  const fuentes = [
    "popup.html",
    "popup.js",
    "popup-model.js",
    "claves.js",
    "motor/motor.js",
    "STORE_LISTING.md",
    "README.md",
  ];
  for (const relativo of fuentes) {
    const sinSalvedad = plano(leer(relativo)).split(SALVEDAD).join("");
    assert.equal(/definitiv/i.test(sinSalvedad), false, `${relativo}: resultado definitivo`);
    assert.equal(/autoriza la (venta|comercializaci)/i.test(sinSalvedad), false, `${relativo}: autoriza la venta`);
    assert.equal(/permiso de venta/i.test(sinSalvedad), false, `${relativo}: permiso de venta`);
  }
});

test("el token solo se encabeza hacia www.datos.gov.co", () => {
  assert.equal(CLAVE_TOKEN, "config:socrataAppToken");
  assert.deepEqual(
    cabecerasSocrata("https://www.datos.gov.co/resource/ui32-p9f2.json", "abc"),
    { "X-App-Token": "abc" },
  );
  assert.deepEqual(
    cabecerasSocrata("https://www.datos.gov.co/api/views/ui32-p9f2.json", ""),
    {},
  );
  assert.deepEqual(
    cabecerasSocrata("https://datos.gov.co/resource/ui32-p9f2.json", "abc"),
    {},
  );
  assert.deepEqual(
    cabecerasSocrata(`https://${HOST_PROHIBIDO}/alertas-sanitarias`, "abc"),
    {},
  );
});

test("la fecha del dataset no se sustituye por la de la consulta", () => {
  const vista = armarVista(
    resultadoMinimo({
      fechaConsulta: "2026-12-17",
      atribucion: {
        texto: TEXTO_FUENTE,
        url: URL_DATASET,
        actualizadoEn: "2026-06-15",
      },
    }),
    { fechaDataset: "2020-01-01" },
  );
  assert.equal(vista.atribucion.fechaDataset, "Última actualización del dataset: 15 de junio de 2026");
  assert.equal(vista.atribucion.texto, TEXTO_FUENTE);
});

test("E_CANCELADO no se muestra", () => {
  const vista = armarError({ codigo: "E_CANCELADO", mensaje: "Consulta cancelada." });
  assert.equal(vista.visible, false);
  assert.equal(vista.interrumpe, false);
  assert.equal(vista.mensaje, "");
});

test("el popup usa el motor real, el presupuesto y el token guardado", async () => {
  assert.equal(VERSION, "1.1.0-e2");
  assert.equal(leer("motor/index.js").includes("stub.js"), false);
  const popup = leer("popup.js");
  assert.match(popup, /const PRESUPUESTO_MS = 40000/);
  assert.match(popup, /presupuestoMs:\s*PRESUPUESTO_MS/);
  assert.match(popup, /token,/);
  assert.match(popup, /CLAVE_TOKEN/);
  assert.equal(/fetch\(/.test(popup), false);
  assert.equal(popup.includes("Consulta cancelada"), false);

  const almacenamiento = almacenamientoMemoria({
    "cache:rs:X": { filas: [] },
    "config:socrataAppToken": "secreto",
  });
  const motor = crearMotor({
    almacenamiento,
    fetchImpl: async () => {
      throw new Error("no debe salir a la red");
    },
  });
  await motor.limpiarCache();
  assert.deepEqual(await almacenamiento.keys(), ["config:socrataAppToken"]);

  await assert.rejects(
    motor.evaluar("   ", { presupuestoMs: 40000, token: null }),
    (error) => error.codigo === "E_ENTRADA",
  );
  await assert.rejects(
    motor.evaluar("crema", { tipo: "zapato", presupuestoMs: 40000 }),
    (error) => error.codigo === "E_OPCION",
  );
  const control = new AbortController();
  control.abort();
  await assert.rejects(
    motor.evaluar("C-1234", { senal: control.signal, presupuestoMs: 40000, token: "abc" }),
    (error) => error.codigo === "E_CANCELADO",
  );
});

test("el empaquetado valida permisos y deja fuera pruebas y docs", async () => {
  const errores = await revisarRuntime();
  assert.deepEqual(errores, []);
  const runtime = await listarArchivosRuntime();
  for (const necesario of ["manifest.json", "popup.js", "motor/motor.js", "motor/nombre.js", "motor/atribucion.js", "icons/icon-128.png"]) {
    assert.equal(runtime.includes(necesario), true, necesario);
  }
  for (const prohibido of ["README.md", "STORE_LISTING.md", "COMO-PROBAR.md", "package.json", "test/paridad.test.js", "scripts/empaquetar.mjs", "icons/icon.svg", "motor/stub.js"]) {
    assert.equal(runtime.includes(prohibido), false, prohibido);
  }
  const informe = await empaquetar();
  assert.deepEqual(informe.archivos.map((archivo) => archivo.nombre), runtime);
  const listado = execFileSync("python3", ["-m", "zipfile", "-l", informe.ruta], { encoding: "utf8" });
  for (const nombre of runtime) assert.match(listado, new RegExp(nombre.replace(/[.]/g, "\\.")));
  assert.equal(listado.includes("README.md"), false);
  assert.equal(listado.includes("STORE_LISTING.md"), false);
  assert.equal(listado.includes("package.json"), false);
  assert.equal(listado.includes("paridad.test.js"), false);
  assert.equal(listado.includes("icon.svg"), false);
  assert.equal(listado.includes("COMO-PROBAR.md"), false);
});
