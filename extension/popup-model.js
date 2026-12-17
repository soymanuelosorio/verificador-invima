/**
 * Estado, textos y reglas del popup. Puro: no toca el DOM ni Chrome.
 * Las pruebas de node cubren cada regla de la v1 desde aquí.
 */

import {
  ALIAS_TIPO,
  TIPOS_DOCUMENTADOS,
  URL_ALERTAS_MANUAL,
  URL_DATASET,
} from "./claves.js";

export { URL_ALERTAS_MANUAL, URL_DATASET, TIPOS_DOCUMENTADOS, ALIAS_TIPO };

export const TEXTO_FUENTE = "Fuente: Portal de Datos Abiertos www.datos.gov.co";

export const TEXTO_SIN_ALERTAS = "No se consultaron alertas sanitarias";

export const TEXTO_RECORDATORIO_PROVEEDOR =
  "Confirma el número con el proveedor.";

export const NOTA_PRIVACIDAD_CACHE =
  "La caché se guarda solo en este navegador. Borrarla no cambia nada en el portal ni en el dataset.";

export const NOTA_TOKEN =
  "Opcional. Se guarda solo en este navegador, en la clave config:socrataAppToken, y se envía como encabezado X-App-Token únicamente a www.datos.gov.co cuando lanzas una consulta nueva.";

export const FECHA_DATASET_NO_DISPONIBLE = "Fecha del dataset no disponible";

/** Los 11 estados y el color que les corresponde. El popup no inventa otro. */
export const COLOR_POR_ESTADO = {
  CUBIERTO: "verde",
  NO_REQUIERE: "verde",
  POR_VENCER: "amarillo",
  NO_ENCONTRADO: "amarillo",
  AVERIGUA: "amarillo",
  OTRA_AUTORIDAD: "amarillo",
  NO_VIGENTE: "rojo",
  ALERTA: "rojo",
  ALERTA_POR_CONFIRMAR: "amarillo",
  PROHIBIDO_PAUTAR: "rojo",
  PROHIBICION_POR_CONFIRMAR: "amarillo",
};

export const FASES_PROGRESO = [
  "normalizando",
  "codigo",
  "nombre",
  "categoria",
  "alertas",
  "listo",
];

const ETIQUETAS_FASE = {
  normalizando: "Normalizando la consulta",
  codigo: "Buscando por número de registro",
  nombre: "Buscando por nombre",
  categoria: "Clasificando la categoría",
  alertas: "Revisando alertas",
  listo: "Listo",
};

export const ETIQUETAS_TIPO = [
  { valor: "", etiqueta: "Automático / sin especificar" },
  { valor: "suplemento", etiqueta: "Suplemento" },
  { valor: "alimento", etiqueta: "Alimento" },
  { valor: "cosmetico", etiqueta: "Cosmético" },
  { valor: "medicamento", etiqueta: "Medicamento" },
  { valor: "dispositivo", etiqueta: "Dispositivo médico" },
  { valor: "aseo", etiqueta: "Aseo" },
  { valor: "plaguicida", etiqueta: "Plaguicida" },
  { valor: "odontologico", etiqueta: "Odontológico" },
  { valor: "veterinario", etiqueta: "Veterinario" },
  { valor: "otro", etiqueta: "Otro" },
];

export const MENSAJES = {
  E_RED: "No hay conexión con el portal. Revisa tu red y vuelve a intentar.",
  E_TIEMPO: "La consulta tardó demasiado. Vuelve a intentar.",
  E_5XX: "El portal está fallando ahora. Vuelve a intentar en un momento.",
  E_403:
    "El portal rechazó esta consulta. Volver a intentar no lo arregla: prueba con otro número o espera un rato.",
  E_429: "Se agotó la cuota del portal.",
  E_RESPUESTA: "El portal respondió algo que no se pudo leer. Si sigue pasando, avísame.",
  E_HTML_CAMBIO: "El buscador de alertas cambió de formato; no se pudo leer.",
  E_ETAPA:
    "Esto parece un nombre de producto. La búsqueda por nombre llega en la etapa dos; por ahora pega el número de registro.",
  E_OPCION: "Ese tipo de producto no está en la lista.",
  E_ENTRADA: "Escribe un número de registro o el nombre del producto.",
};

const REINTENTA = new Set(["E_RED", "E_TIEMPO", "E_5XX"]);

const MESES = [
  "enero",
  "febrero",
  "marzo",
  "abril",
  "mayo",
  "junio",
  "julio",
  "agosto",
  "septiembre",
  "octubre",
  "noviembre",
  "diciembre",
];

export function validarEntrada(texto) {
  if (!texto || !String(texto).trim()) {
    return { ok: false, codigo: "E_ENTRADA", mensaje: MENSAJES.E_ENTRADA };
  }
  return { ok: true, consulta: String(texto).trim() };
}

/**
 * Traduce un ErrorMotor a lo que el popup muestra.
 * El texto sale de MENSAJES, no del mensaje que traiga el motor:
 * la v1 tiene una frase fija por código.
 * E_403 no se reintenta y no ofrece token.
 * E_429 no se reintenta y sí ofrece el campo del token.
 * E_CACHE no se muestra y no interrumpe.
 * E_CANCELADO tampoco: lo provocó el propio popup al abortar.
 */
/**
 * El panel del token no existe en la pantalla hasta un 429.
 * Un 403 lo esconde aunque ya se hubiera mostrado.
 */
export function decidirPanelToken(codigo) {
  if (codigo === "E_429") return "mostrar";
  if (codigo === "E_403") return "ocultar";
  return "sin-cambio";
}

export function armarError(error) {
  const codigo = error && error.codigo ? error.codigo : "E_RESPUESTA";
  if (codigo === "E_CACHE" || codigo === "E_CANCELADO") {
    return {
      codigo,
      visible: false,
      interrumpe: false,
      mensaje: "",
      reintentar: false,
      ofrecerToken: false,
      enlaceDataset: null,
    };
  }
  const mensaje = MENSAJES[codigo] || MENSAJES.E_RESPUESTA;
  return {
    codigo,
    visible: true,
    interrumpe: true,
    mensaje,
    reintentar: REINTENTA.has(codigo),
    ofrecerToken: codigo === "E_429",
    enlaceDataset: codigo === "E_403" ? URL_DATASET : null,
  };
}

export function erroresVisibles(errores) {
  return (errores || [])
    .map((error) => armarError(error))
    .filter((vista) => vista.visible);
}

export function textoProgreso(evento) {
  if (!evento) return "";
  const base = ETIQUETAS_FASE[evento.fase] || String(evento.fase || "");
  const cuenta =
    evento.total > 0 && evento.paso != null
      ? ` (${evento.paso}/${evento.total})`
      : "";
  const detalle = evento.detalle ? ` — ${evento.detalle}` : "";
  return `${base}${cuenta}${detalle}`;
}

export function fraccionProgreso(evento) {
  if (!evento || !evento.total) return 0;
  const n = Math.min(Math.max(evento.paso / evento.total, 0), 1);
  return n;
}

/**
 * Edad de las filas guardadas (cacheGuardadoEn / datosCrudosDe).
 * No es la hora del recálculo ni los días de un registro.
 */
export function textoConsultadoHace(iso, ahora = new Date()) {
  const t = new Date(iso).getTime();
  if (!iso || Number.isNaN(t)) return "Datos consultados hace un momento";
  const seg = Math.max(0, Math.floor((ahora.getTime() - t) / 1000));
  if (seg < 60) return "Datos consultados hace un momento";
  const min = Math.floor(seg / 60);
  if (min < 60) {
    return `Datos consultados hace ${min} ${min === 1 ? "minuto" : "minutos"}`;
  }
  const horas = Math.floor(min / 60);
  if (horas < 24) {
    return `Datos consultados hace ${horas} ${horas === 1 ? "hora" : "horas"}`;
  }
  const dias = Math.floor(horas / 24);
  return `Datos consultados hace ${dias} ${dias === 1 ? "día" : "días"}`;
}

/**
 * Fecha de última actualización del dataset, tomada de rowsUpdatedAt.
 * Si llega el objeto cacheado, se lee rowsUpdatedAt y se ignora obtenidoEn:
 * esa otra fecha es de la descarga, no del dataset.
 * America/Bogota es UTC−5 todo el año.
 */
export function textoFechaDataset(valor) {
  const crudo =
    valor && typeof valor === "object" && !(valor instanceof Date)
      ? valor.rowsUpdatedAt
      : valor;
  // El motor entrega actualizadoEn como calendario YYYY-MM-DD (UTC del
  // rowsUpdatedAt). Se muestra ese día, sin correrlo a la zona local.
  if (typeof crudo === "string") {
    const calendario = crudo.trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (calendario) {
      const dia = Number(calendario[3]);
      const mes = MESES[Number(calendario[2]) - 1];
      return `Última actualización del dataset: ${dia} de ${mes} de ${calendario[1]}`;
    }
  }
  const fecha = interpretarInstante(crudo);
  if (!fecha) return FECHA_DATASET_NO_DISPONIBLE;
  const bogota = new Date(fecha.getTime() - 5 * 60 * 60 * 1000);
  const dia = bogota.getUTCDate();
  const mes = MESES[bogota.getUTCMonth()];
  const anio = bogota.getUTCFullYear();
  return `Última actualización del dataset: ${dia} de ${mes} de ${anio}`;
}

function interpretarInstante(crudo) {
  if (typeof crudo === "number" && Number.isFinite(crudo)) {
    const ms = Math.abs(crudo) > 1e12 ? crudo : crudo * 1000;
    const d = new Date(ms);
    return Number.isNaN(d.getTime()) ? null : d;
  }
  if (typeof crudo === "string" && crudo.trim()) {
    const d = new Date(crudo.trim());
    return Number.isNaN(d.getTime()) ? null : d;
  }
  return null;
}

/**
 * El número se muestra tal cual llega, también si es negativo.
 * No se convierte en "hace N días".
 */
export function textoDiasParaVencer(dias) {
  if (dias == null || dias === "") return null;
  return String(dias);
}

/**
 * Arma la vista de un Resultado.
 * opciones.titularDeclarado: lo que el usuario escribió, o vacío.
 * opciones.fechaDataset: rowsUpdatedAt crudo, o el objeto cacheado.
 * opciones.ahora: reloj inyectable para la edad de la caché.
 */
export function armarVista(resultado, opciones = {}) {
  const titular = String(opciones.titularDeclarado || "").trim();
  const ahora = opciones.ahora || new Date();
  const semaforo = resultado.semaforo;
  const estado = resultado.estado;
  const recordatorio =
    semaforo === "verde" && estado === "CUBIERTO" && !titular;
  const sinAlertas = resultado.alertasConsultadas === false;
  const desdeCache = resultado.origenResultado === "cache";

  return {
    semaforo,
    estado,
    resumen: resultado.resumen ?? "",
    motivos: [...(resultado.motivos || [])],
    recordatorioProveedor: recordatorio ? TEXTO_RECORDATORIO_PROVEEDOR : null,
    afirmaPertenencia: false,
    alertas: sinAlertas
      ? {
          prominente: true,
          texto: TEXTO_SIN_ALERTAS,
          href: URL_ALERTAS_MANUAL,
        }
      : null,
    cache: desdeCache
      ? {
          // cacheGuardadoEn es la fila más antigua que se usó, no la hora
          // del recálculo (fechaConsulta es el día en que se muestra).
          texto: textoConsultadoHace(resultado.cacheGuardadoEn, ahora),
          guardadoEn: resultado.cacheGuardadoEn || null,
          datosCrudosDe: resultado.datosCrudosDe || null,
          usarCache: false,
          boton: "Volver a consultar",
        }
      : null,
    borrarCache: {
      boton: "Borrar caché local",
      nota: NOTA_PRIVACIDAD_CACHE,
    },
    avisos: [...(resultado.avisos || [])],
    registros: resultado.registros || [],
    candidatosPorNombre: resultado.candidatosPorNombre || null,
    descartados: resultado.descartados || null,
    baseLegal: resultado.baseLegal || null,
    enlaceRegistros: resultado.fuentes?.registros || URL_DATASET,
    errores: erroresVisibles(resultado.errores),
    diagnostico: {
      consultasApi: resultado.consultasApi || [],
      motivoPrincipal: resultado.motivoPrincipal ?? null,
      motorVersion: resultado.motorVersion ?? null,
      origenResultado: resultado.origenResultado ?? null,
    },
    atribucion: {
      texto: resultado.atribucion?.texto || TEXTO_FUENTE,
      href: resultado.atribucion?.url || URL_DATASET,
      fechaDataset: textoFechaDataset(
        resultado.atribucion?.actualizadoEn ?? opciones.fechaDataset,
      ),
    },
    token: { nota: NOTA_TOKEN, clave: "config:socrataAppToken" },
  };
}
