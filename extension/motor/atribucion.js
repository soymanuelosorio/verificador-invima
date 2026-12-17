// Atribucion obligatoria del dataset (terminos de Datos Abiertos).
//
// Tres condiciones: el texto "Fuente: Portal de Datos Abiertos www.datos.gov.co",
// la fecha de ultima actualizacion del dataset, y no alterar los metadatos.
//
// La fecha NO se inventa: sale de rowsUpdatedAt del metadata publico del dataset
// (https://www.datos.gov.co/api/views/ui32-p9f2.json), que responde con CORS
// abierto. Si esa consulta falla, el campo queda en null y el popup no muestra
// fecha: antes ninguno que uno falso.

import { URL_FUENTE_RS, URL_METADATA_RS } from "./constantes.js";

export const TEXTO_ATRIBUCION = "Fuente: Portal de Datos Abiertos www.datos.gov.co";
export const LICENCIA =
  "Creative Commons Attribution | Share Alike 4.0 International (CC BY-SA 4.0)";
export const NOTA_METADATOS = "Los metadatos del dataset no se alteran.";

const VIGENCIA_METADATA_MS = 24 * 60 * 60 * 1000;

function fechaDeEpoch(segundos) {
  const d = new Date(segundos * 1000);
  if (Number.isNaN(d.getTime())) return null;
  const dos = (n) => String(n).padStart(2, "0");
  return `${d.getUTCFullYear()}-${dos(d.getUTCMonth() + 1)}-${dos(d.getUTCDate())}`;
}

/**
 * Lee la fecha de ultima actualizacion del dataset. Memoriza el resultado para
 * no pedir el metadata en cada consulta. Devuelve { actualizadoEn, fuente, error }.
 */
export function crearLectorActualizacion({ ahora = () => Date.now() } = {}) {
  let memo = null;

  return async function leer(http) {
    if (memo && ahora() - memo.cuando < VIGENCIA_METADATA_MS) return memo.valor;
    let valor;
    try {
      const meta = await http.getJson(URL_METADATA_RS);
      const epoch = Number(meta && meta.rowsUpdatedAt);
      const fecha = Number.isFinite(epoch) && epoch > 0 ? fechaDeEpoch(epoch) : null;
      valor = {
        actualizadoEn: fecha,
        fuente: fecha ? "rowsUpdatedAt del metadata del dataset (Socrata)" : null,
        error: fecha ? null : "el metadata no trae rowsUpdatedAt legible",
      };
    } catch (e) {
      valor = { actualizadoEn: null, fuente: null, error: e };
    }
    memo = { cuando: ahora(), valor };
    return valor;
  };
}

export function atribucion(consultadoEn, actualizacion) {
  return {
    texto: TEXTO_ATRIBUCION,
    url: URL_FUENTE_RS,
    licencia: LICENCIA,
    actualizadoEn: actualizacion ? actualizacion.actualizadoEn : null,
    actualizadoFuente: actualizacion ? actualizacion.fuente : null,
    consultadoEn,
    nota: NOTA_METADATOS,
  };
}
