// Marca y presentacion del dataset de suplementos dietarios.
// Port de buscar_marca_suplemento. Si falla, no tumba el veredicto: devuelve null.

import { API_SUP } from "./constantes.js";
import { escaparSoql } from "./texto.js";

export async function buscarMarcaSuplemento(registro, http) {
  const reg = escaparSoql(registro);
  if (!reg) return null;
  try {
    const filas = await http.socrata(API_SUP, {
      $where: `upper(registro_sanitario) like '%${reg}%'`,
      $limit: 3,
    });
    if (!filas.length) return null;
    const f = filas[0];
    return {
      marca: f.marca === undefined ? null : f.marca,
      presentacion: f.presentacioncomercial === undefined ? null : f.presentacioncomercial,
      expediente: f.expediente === undefined ? null : f.expediente,
    };
  } catch (_e) {
    return null;
  }
}
