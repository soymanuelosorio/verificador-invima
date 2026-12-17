// STUB TEMPORAL: reemplazar por el motor JS de Manuel
//
// Este archivo no calcula veredictos. Devuelve un Resultado con la forma
// del contrato para que el popup y las pruebas corran hoy. El motor real
// se enchufa cambiando el export de ./index.js.

import { PREFIJO_CACHE, tipoAceptado } from "../claves.js";

export const ES_STUB = true;

export const VERSION = "0.0.0-stub";

function errorMotor(codigo, extras = {}) {
  return {
    codigo,
    mensaje: extras.mensaje || codigo,
    host: extras.host ?? "www.datos.gov.co",
    http: extras.http ?? null,
    reintentable: Boolean(extras.reintentable),
    sugerencia: extras.sugerencia || "",
    detalle: extras.detalle || "",
  };
}

function fechaHoy(ahora = new Date()) {
  const y = ahora.getFullYear();
  const m = String(ahora.getMonth() + 1).padStart(2, "0");
  const d = String(ahora.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

/**
 * Forma vacía a propósito. No normaliza como verificar.py:
 * esa lógica es del motor real.
 */
export function normalizarConsulta(consulta) {
  const crudo = String(consulta ?? "").trim();
  return {
    crudo,
    codigo: {
      base: null,
      revision: null,
      canon: null,
      seBusca: false,
      motivoSalto: "stub temporal: la normalización real llega con el motor JS",
    },
    nombre: { tokens: [], refs: [] },
  };
}

export async function consultarPorCodigo(codigoNormalizado) {
  return { filas: [], nivel: null, consulta: codigoNormalizado ?? null };
}

export async function consultarPorNombre(consulta, tokens) {
  return { filas: [], estrategia: "stub" };
}

export async function buscarMarcaSuplemento(registro) {
  return null;
}

export async function limpiarCache() {
  const storage = globalThis.chrome?.storage?.local;
  if (!storage || typeof storage.get !== "function") return;
  const todo = await storage.get(null);
  const claves = Object.keys(todo || {}).filter((k) => k.startsWith(PREFIJO_CACHE));
  if (claves.length && typeof storage.remove === "function") {
    await storage.remove(claves);
  }
}

function cancelado() {
  return errorMotor("E_CANCELADO", {
    mensaje: "Consulta cancelada.",
    reintentable: false,
    detalle: "abort",
    host: "",
  });
}

function baseLegalVacia() {
  return { norma: "", tramite: "", extra: "", fuente: "" };
}

/**
 * Resultado de demostración. Siempre amarillo y con el resumen en claro:
 * no es un veredicto del INVIMA. No sale a la red.
 */
function resultadoStub(consulta, norm) {
  const legal = baseLegalVacia();
  return {
    consulta,
    fechaConsulta: fechaHoy(),
    motorVersion: VERSION,
    tipo: "sin_resultado",
    via: "ninguna",
    viaConfirmacion: "nombre",
    semaforo: "amarillo",
    estado: "AVERIGUA",
    motivoPrincipal: "sin_evidencia",
    resumen: "El motor de veredicto todavía no está conectado. Esto no es una verificación.",
    motivos: [
      "Falta el motor JS. Lo que ves lo produce un stub para probar la extensión, no un concepto del INVIMA.",
    ],
    avisos: [
      "STUB TEMPORAL: reemplazar por el motor JS de Manuel. No se consultó el portal.",
    ],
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
      baseLegal: legal,
    },
    baseLegal: legal,
    alertas: [],
    alertasConsultadas: false,
    fuentes: {
      registros:
        "https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2",
      alertas: "https://investigacionsanitaria.invima.gov.co/alertas-sanitarias",
    },
    normalizado: norm,
    busqueda: {
      codigo: {
        base: norm.codigo.base,
        revision: norm.codigo.revision,
        canon: norm.codigo.canon,
        seBusco: false,
        motivoSalto: norm.codigo.motivoSalto,
        nivel: null,
        coincidencias: 0,
        consulta: null,
      },
      nombre: {
        tokens: [],
        estrategia: "stub",
        confirmadas: 0,
        parciales: 0,
        descartados: 0,
      },
    },
    terminosBusqueda: [],
    estrategiaBusqueda: "stub",
    consultasApi: ["stub: sin consulta de red"],
    origenResultado: "red",
    cacheGuardadoEn: null,
    errores: [],
  };
}

/**
 * @param {string} consulta
 * @param {object} [opciones]
 * @param {string|null} [opciones.tipo]
 * @param {string|null} [opciones.titular]
 * @param {boolean} [opciones.alertas]  v1: false. El stub no consulta alertas.
 * @param {boolean} [opciones.usarCache]
 * @param {(evento:{fase:string,paso:number,total:number,detalle?:string})=>void|null} [opciones.onProgreso]
 * @param {AbortSignal|null} [opciones.senal]
 * @param {object} [opciones.dobles]  El motor real debe honrarlo en las pruebas. El stub lo ignora.
 */
export async function evaluar(consulta, opciones = {}) {
  const tipo = opciones.tipo ?? null;
  const senal = opciones.senal ?? null;
  const onProgreso = typeof opciones.onProgreso === "function" ? opciones.onProgreso : null;

  if (senal?.aborted) throw cancelado();

  if (!consulta || !String(consulta).trim()) {
    throw errorMotor("E_ENTRADA", {
      mensaje: "Escribe un número de registro o el nombre del producto.",
      reintentable: false,
      host: "",
    });
  }
  if (!tipoAceptado(tipo)) {
    throw errorMotor("E_OPCION", {
      mensaje: "Ese tipo de producto no está en la lista.",
      reintentable: false,
      detalle: String(tipo),
      host: "",
    });
  }

  const fases = [
    ["normalizando", "Preparando la consulta"],
    ["codigo", "Buscando el número"],
    ["categoria", "Leyendo la categoría"],
    ["listo", "Listo"],
  ];
  const norm = normalizarConsulta(consulta);
  for (let i = 0; i < fases.length; i += 1) {
    if (senal?.aborted) throw cancelado();
    const [fase, detalle] = fases[i];
    if (onProgreso) onProgreso({ fase, paso: i + 1, total: fases.length, detalle });
  }

  await consultarPorCodigo(norm.codigo);
  await consultarPorNombre(norm.crudo, norm.nombre.tokens);
  await buscarMarcaSuplemento(null);

  return resultadoStub(String(consulta).trim(), norm);
}
