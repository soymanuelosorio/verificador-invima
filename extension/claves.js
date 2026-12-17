/**
 * Claves y orígenes compartidos por el popup y el motor.
 *
 * El token de Socrata vive solo en chrome.storage.local. Se manda como
 * X-App-Token únicamente al host exacto www.datos.gov.co, y solo cuando
 * el motor lanza una consulta. Nunca a otro dominio.
 */

export const CLAVE_TOKEN = "config:socrataAppToken";

/** Prefijo de las entradas de caché que borra limpiarCache(). */
export const PREFIJO_CACHE = "cache:";

/**
 * Metadato cacheado del dataset ui32-p9f2.
 * Se guarda el valor crudo de rowsUpdatedAt, no la fecha de la consulta
 * ni la fecha del build.
 */
export const CLAVE_FECHA_DATASET = "meta:ui32-p9f2:rowsUpdatedAt";

export const URL_DATASET =
  "https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2";

export const URL_METADATA_DATASET =
  "https://www.datos.gov.co/api/views/ui32-p9f2.json";

export const URL_ALERTAS_MANUAL =
  "https://investigacionsanitaria.invima.gov.co/alertas-sanitarias";

/** Las 10 claves de `tipo` documentadas en el contrato. */
export const TIPOS_DOCUMENTADOS = [
  "suplemento",
  "alimento",
  "cosmetico",
  "medicamento",
  "dispositivo",
  "aseo",
  "plaguicida",
  "odontologico",
  "veterinario",
  "otro",
];

/**
 * Alias que el motor acepta además de las claves documentadas.
 * No se muestran en el selector: el selector usa solo las 10 claves.
 */
export const ALIAS_TIPO = [
  "bebida",
  "suplementos",
  "alimentos",
  "cosmetica",
  "dental",
  "no aplica",
  "ninguna",
  "na",
];

const HOST_TOKEN = "www.datos.gov.co";

/**
 * Encabezados para una consulta a Socrata.
 * Devuelve X-App-Token solo si hay token y el host es exactamente
 * www.datos.gov.co. Cualquier otro host, incluido datos.gov.co sin www
 * y el buscador de alertas, sale sin ese encabezado.
 */
export function cabecerasSocrata(url, token) {
  let host = "";
  try {
    host = new URL(url).hostname;
  } catch {
    return {};
  }
  if (host !== HOST_TOKEN) return {};
  if (!token) return {};
  return { "X-App-Token": token };
}

export function tipoAceptado(tipo) {
  if (tipo == null || String(tipo).trim() === "") return true;
  const clave = String(tipo).trim().toLowerCase();
  return TIPOS_DOCUMENTADOS.includes(clave) || ALIAS_TIPO.includes(clave);
}
