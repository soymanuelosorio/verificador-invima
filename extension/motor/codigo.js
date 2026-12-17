// Busqueda por codigo: formas, SoQL, clasificacion de filas y deduplicado.
// Port de formas_codigo, where_codigo_exacto, where_codigo_prefijo,
// clasificar_codigo, _dedupe y buscar_por_codigo de verificar.py.

import { API_RS, CAMPOS, EXPR_CANON } from "./constantes.js";
import { canonCrudo, partirCodigo } from "./normalizar.js";
import { normalizar } from "./texto.js";

export function formasCodigo(cod) {
  const formas = [];
  for (const f of [cod.canon, cod.base]) {
    for (const g of [f, f ? `INVIMA${f}` : null]) {
      if (g && !formas.includes(g)) formas.push(g);
    }
  }
  return formas;
}

export function whereCodigoExacto(cod) {
  return formasCodigo(cod).map((f) => `${EXPR_CANON} = '${f}'`).join(" or ");
}

export function whereCodigoPrefijo(cod) {
  const b = cod.base;
  return `${EXPR_CANON} like '${b}%' or ${EXPR_CANON} like 'INVIMA${b}%'`;
}

export function clasificarCodigo(filas, cod) {
  const exactas = [];
  const otras = [];
  for (const f of filas) {
    const [baseR, revR] = partirCodigo(canonCrudo(f.rsynso || ""));
    if (baseR !== cod.base) continue;
    if (revR === cod.revision || revR === null || cod.revision === null) {
      exactas.push(f);
    } else {
      otras.push(f);
    }
  }
  return { exactas, otras };
}

// El dataset repite filas por rol del titular: una por registro+producto+titular.
export function dedupe(filas) {
  const vistos = new Set();
  const salida = [];
  for (const f of filas) {
    const clave = [
      (f.rsynso || "").trim().toUpperCase(),
      normalizar(f.producto || ""),
      normalizar(f.titular || ""),
    ].join("\u0000");
    if (vistos.has(clave)) continue;
    vistos.add(clave);
    salida.push(f);
  }
  return salida;
}

// Devuelve { filas, nivel: "exacta" | "otra_revision" | null, consulta }.
export async function buscarPorCodigo(cod, http) {
  let consulta = whereCodigoExacto(cod);
  let filas = await http.socrata(API_RS, {
    $where: consulta,
    $select: CAMPOS,
    $limit: 200,
  });
  let { exactas, otras } = clasificarCodigo(filas, cod);
  if (exactas.length) return { filas: dedupe(exactas), nivel: "exacta", consulta };
  if (otras.length) return { filas: dedupe(otras), nivel: "otra_revision", consulta };

  consulta = whereCodigoPrefijo(cod);
  filas = await http.socrata(API_RS, {
    $where: consulta,
    $select: CAMPOS,
    $limit: 200,
  });
  ({ exactas, otras } = clasificarCodigo(filas, cod));
  if (exactas.length) return { filas: dedupe(exactas), nivel: "exacta", consulta };
  if (otras.length) return { filas: dedupe(otras), nivel: "otra_revision", consulta };
  return { filas: [], nivel: null, consulta };
}
