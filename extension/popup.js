import { CLAVE_TOKEN, URL_DATASET } from "./claves.js";
import { crearMotor } from "./motor/index.js";
import {
  ETIQUETAS_TIPO,
  NOTA_PRIVACIDAD_CACHE,
  NOTA_TOKEN,
  URL_DATASET as URL_DATASET_MODELO,
  armarError,
  armarVista,
  decidirPanelToken,
  fraccionProgreso,
  textoDiasParaVencer,
  textoProgreso,
  validarEntrada,
} from "./popup-model.js";

const PRESUPUESTO_MS = 40000;

function almacenamientoChrome() {
  const local = globalThis.chrome?.storage?.local;
  if (!local) return null;
  return {
    async get(clave) {
      return local.get(clave);
    },
    async set(clave, valor) {
      await local.set({ [clave]: valor });
    },
    async remove(clave) {
      await local.remove(clave);
    },
    async keys() {
      const todo = await local.get(null);
      return Object.keys(todo || {});
    },
  };
}

// Una sola instancia: el lector de rowsUpdatedAt memoriza 24 h y no se
// vuelve a pedir el metadata en cada consulta de esta ventana.
const motor = crearMotor({
  almacenamiento: almacenamientoChrome(),
  presupuestoMs: PRESUPUESTO_MS,
});

const $ = (id) => document.getElementById(id);

let controlador = null;

function storageLocal() {
  return globalThis.chrome?.storage?.local || null;
}

function nodo(tag, attrs = {}, texto) {
  const el = document.createElement(tag);
  for (const [clave, valor] of Object.entries(attrs)) {
    if (clave === "hidden") el.hidden = Boolean(valor);
    else if (valor != null) el.setAttribute(clave, String(valor));
  }
  if (texto != null) el.textContent = texto;
  return el;
}

function enlaceSeguro(href, texto) {
  const a = nodo("a", { target: "_blank", rel: "noopener noreferrer" }, texto);
  if (typeof href === "string" && /^https:\/\//.test(href)) a.href = href;
  return a;
}

function llenarTipos() {
  const select = $("tipo");
  for (const item of ETIQUETAS_TIPO) {
    const opcion = nodo("option", { value: item.valor }, item.etiqueta);
    select.append(opcion);
  }
}

function mostrarProgreso(evento) {
  $("progreso").hidden = false;
  $("progreso-texto").textContent = textoProgreso(evento);
  $("barra-relleno").style.width = `${Math.round(fraccionProgreso(evento) * 100)}%`;
}

function ocultarProgreso() {
  $("progreso").hidden = true;
  $("cancelar").hidden = true;
  $("consultar").disabled = false;
}

function limpiarPaneles() {
  $("error").hidden = true;
  $("error").replaceChildren();
  $("resultado").hidden = true;
  $("resultado").replaceChildren();
}

function aplicarPanelToken(codigo) {
  const decision = decidirPanelToken(codigo);
  const panel = $("panel-token");
  if (decision === "mostrar") {
    panel.hidden = false;
    panel.open = true;
    return;
  }
  if (decision === "ocultar") {
    panel.hidden = true;
    panel.open = false;
  }
}

function mostrarError(vista) {
  aplicarPanelToken(vista.codigo);
  if (!vista.visible) return;
  const caja = $("error");
  caja.hidden = false;
  caja.replaceChildren();
  caja.append(nodo("p", {}, vista.mensaje));
  if (vista.enlaceDataset) {
    caja.append(enlaceSeguro(vista.enlaceDataset, "Abrir el dataset en datos.gov.co"));
  }
  if (vista.reintentar) {
    const boton = nodo("button", { id: "reintentar", type: "button", class: "secundario" }, "Reintentar");
    boton.addEventListener("click", () => consultar({ usarCache: true }));
    caja.append(boton);
  }
  if (vista.ofrecerToken) {
    caja.append(nodo("p", {}, "Puedes pegar un token de datos.gov.co y lanzar una consulta nueva."));
  }
}

function lineaMeta(etiqueta, valor) {
  const p = nodo("p", { class: "registro-meta" });
  p.append(nodo("strong", {}, `${etiqueta}: `));
  p.append(document.createTextNode(valor));
  return p;
}

function pintarRegistro(registro) {
  const item = nodo("li");
  const titulo = nodo("p", {});
  titulo.append(nodo("strong", {}, registro.registro || "(sin número)"));
  if (registro.estado) titulo.append(document.createTextNode(` · ${registro.estado}`));
  item.append(titulo);
  if (registro.producto) item.append(nodo("p", {}, registro.producto));
  if (registro.titular) item.append(lineaMeta("Titular", registro.titular));
  if (registro.fechaVencimiento) item.append(lineaMeta("Vence", registro.fechaVencimiento));
  const dias = textoDiasParaVencer(registro.diasParaVencer);
  if (dias != null) item.append(lineaMeta("Días para vencer", dias));
  if (registro.grupo) item.append(lineaMeta("Grupo", registro.grupo));
  if (registro.clase) item.append(lineaMeta("Clase de riesgo", registro.clase));
  if (registro.marca) item.append(lineaMeta("Marca", registro.marca));
  if (registro.identidad) item.append(lineaMeta("Identidad", registro.identidad));
  if (registro.contradiccion) item.append(lineaMeta("Contradicción", registro.contradiccion));
  return item;
}

function pintarResultado(resultado, titularDeclarado) {
  const vista = armarVista(resultado, {
    titularDeclarado,
    fechaDataset,
    ahora: new Date(),
  });
  const caja = $("resultado");
  caja.hidden = false;
  caja.replaceChildren();

  const cabeza = nodo("p", {});
  const semaforo = nodo(
    "span",
    { class: `semaforo semaforo-${vista.semaforo || "amarillo"}` },
    (vista.semaforo || "").toUpperCase(),
  );
  cabeza.append(semaforo);
  cabeza.append(nodo("span", { class: "estado" }, vista.estado || ""));
  caja.append(cabeza);
  caja.append(nodo("p", { class: "resumen" }, vista.resumen));

  if (vista.recordatorioProveedor) {
    caja.append(nodo("p", { class: "recordatorio" }, vista.recordatorioProveedor));
  }

  if (vista.motivos.length) {
    caja.append(nodo("h2", {}, "Por qué"));
    const lista = nodo("ol", { class: "motivos" });
    for (const motivo of vista.motivos) lista.append(nodo("li", {}, motivo));
    caja.append(lista);
  }

  if (vista.alertas) {
    const bloque = nodo("div", { class: "bloque-alertas", role: "note" });
    bloque.append(nodo("p", { class: "bloque-alertas-texto" }, vista.alertas.texto));
    bloque.append(enlaceSeguro(vista.alertas.href, "Abrir el buscador oficial de alertas sanitarias"));
    caja.append(bloque);
  }

  if (vista.cache) {
    const cache = nodo("div", { class: "cache" });
    cache.append(nodo("p", {}, vista.cache.texto));
    const boton = nodo("button", { id: "reconsultar", type: "button", class: "secundario" }, vista.cache.boton);
    boton.addEventListener("click", () => consultar({ usarCache: vista.cache.usarCache }));
    cache.append(boton);
    caja.append(cache);
  }

  if (vista.avisos.length) {
    caja.append(nodo("h2", {}, "Avisos"));
    const lista = nodo("ul", { class: "avisos" });
    for (const aviso of vista.avisos) lista.append(nodo("li", {}, aviso));
    caja.append(lista);
  }

  if (vista.registros.length) {
    caja.append(nodo("h2", {}, "Registros"));
    const lista = nodo("ol", { class: "registros" });
    for (const registro of vista.registros) lista.append(pintarRegistro(registro));
    caja.append(lista);
  }

  if (vista.candidatosPorNombre?.length) {
    caja.append(nodo("h2", {}, "Candidatos por nombre"));
    const lista = nodo("ul", { class: "candidatos" });
    for (const candidato of vista.candidatosPorNombre) {
      lista.append(nodo("li", {}, [
        candidato.registro,
        candidato.producto,
        candidato.titular,
        candidato.identidad,
      ].filter(Boolean).join(" · ")));
    }
    caja.append(lista);
  }

  if (vista.descartados) {
    const total = vista.descartados.total ?? "";
    const ejemplo = vista.descartados.ejemplo ? ` Ejemplo: ${vista.descartados.ejemplo}` : "";
    caja.append(nodo("p", {}, `Descartados: ${total}.${ejemplo}`));
  }

  if (vista.baseLegal && (vista.baseLegal.norma || vista.baseLegal.extra || vista.baseLegal.tramite)) {
    caja.append(nodo("h2", {}, "Base legal"));
    const legal = nodo("div", { class: "legal" });
    if (vista.baseLegal.norma) legal.append(lineaMeta("Norma", vista.baseLegal.norma));
    if (vista.baseLegal.tramite) legal.append(nodo("p", {}, vista.baseLegal.tramite));
    if (vista.baseLegal.extra) legal.append(nodo("p", {}, vista.baseLegal.extra));
    if (vista.baseLegal.verificada) legal.append(lineaMeta("Verificada", vista.baseLegal.verificada));
    if (vista.baseLegal.fuente) legal.append(enlaceSeguro(vista.baseLegal.fuente, vista.baseLegal.fuente));
    caja.append(legal);
  }

  caja.append(nodo("h2", {}, "Fuente de los registros"));
  caja.append(enlaceSeguro(vista.enlaceRegistros, vista.enlaceRegistros));

  const diagnostico = nodo("details", { class: "diagnostico" });
  diagnostico.append(nodo("summary", {}, "Diagnóstico"));
  diagnostico.append(lineaMeta("Motivo principal", String(vista.diagnostico.motivoPrincipal ?? "")));
  diagnostico.append(lineaMeta("Motor", String(vista.diagnostico.motorVersion ?? "")));
  diagnostico.append(lineaMeta("Origen", String(vista.diagnostico.origenResultado ?? "")));
  const consultas = vista.diagnostico.consultasApi.length
    ? vista.diagnostico.consultasApi.join("; ")
    : "ninguna";
  diagnostico.append(lineaMeta("Consultas", consultas));
  caja.append(diagnostico);

  if (vista.errores.length) {
    diagnostico.append(nodo("h3", {}, "Avisos internos"));
    for (const error of vista.errores) {
      diagnostico.append(nodo("p", {}, error.mensaje));
    }
  }

  $("fecha-dataset").textContent = vista.atribucion.fechaDataset;
  $("enlace-fuente").textContent = vista.atribucion.texto;
  $("enlace-fuente").href = vista.atribucion.href || URL_DATASET_MODELO;
}

async function leerStorage(clave) {
  const storage = storageLocal();
  if (!storage) return undefined;
  const todo = await storage.get(clave);
  return todo ? todo[clave] : undefined;
}

async function cargarToken() {
  $("nota-token").textContent = NOTA_TOKEN;
  const token = await leerStorage(CLAVE_TOKEN);
  $("estado-token").textContent = token
    ? "Hay un token guardado en este navegador."
    : "No hay token guardado. La consulta funciona sin él.";
}

async function guardarToken() {
  const storage = storageLocal();
  const valor = $("token").value.trim();
  if (!storage) return;
  if (!valor) {
    $("estado-token").textContent = "Pega un token antes de guardarlo.";
    return;
  }
  await storage.set({ [CLAVE_TOKEN]: valor });
  $("token").value = "";
  $("estado-token").textContent = "Token guardado en este navegador.";
}

async function borrarCacheLocal() {
  await motor.limpiarCache();
  $("estado-cache").textContent = "Caché local borrada.";
}

async function borrarToken() {
  const storage = storageLocal();
  if (!storage) return;
  await storage.remove(CLAVE_TOKEN);
  $("token").value = "";
  $("estado-token").textContent = "Token borrado de este navegador.";
}

async function consultar({ usarCache }) {
  const validacion = validarEntrada($("consulta").value);
  if (!validacion.ok) {
    limpiarPaneles();
    mostrarError(armarError({ codigo: validacion.codigo }));
    return;
  }
  const tipo = $("tipo").value || null;
  const titular = $("titular").value.trim() || null;

  controlador?.abort();
  controlador = new AbortController();
  $("consultar").disabled = true;
  $("cancelar").hidden = false;
  $("error").hidden = true;
  $("error").replaceChildren();
  mostrarProgreso({ fase: "normalizando", paso: 0, total: 1, detalle: "Preparando" });

  try {
    const token = (await leerStorage(CLAVE_TOKEN)) || null;
    const resultado = await motor.evaluar(validacion.consulta, {
      tipo,
      titular,
      alertas: false,
      usarCache,
      presupuestoMs: PRESUPUESTO_MS,
      token,
      senal: controlador.signal,
      onProgreso: (evento) => mostrarProgreso(evento),
    });
    $("resultado").hidden = true;
    pintarResultado(resultado, titular);
  } catch (error) {
    const vista = armarError(error);
    if (!vista.visible) return;
    $("resultado").hidden = true;
    $("resultado").replaceChildren();
    mostrarError(vista);
  } finally {
    $("consultar").disabled = false;
    $("cancelar").hidden = true;
    $("progreso").hidden = true;
    controlador = null;
  }
}

function arrancar() {
  llenarTipos();
  const panelToken = $("panel-token");
  panelToken.hidden = true;
  panelToken.open = false;
  $("nota-token").textContent = NOTA_TOKEN;
  $("nota-cache").textContent = NOTA_PRIVACIDAD_CACHE;
  $("enlace-fuente").href = URL_DATASET;
  $("formulario").addEventListener("submit", (evento) => {
    evento.preventDefault();
    consultar({ usarCache: true });
  });
  $("cancelar").addEventListener("click", () => controlador?.abort());
  $("guardar-token").addEventListener("click", () => guardarToken());
  $("borrar-token").addEventListener("click", () => borrarToken());
  $("borrar-cache").addEventListener("click", () => borrarCacheLocal());
  cargarToken();
}

arrancar();
