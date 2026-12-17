// Busqueda por nombre y puntaje de candidatos.
// Port de _consulta_like, _buscar_texto, buscar_por_nombre y puntuar.

import { API_RS, CAMPOS, MAX_CANDIDATOS } from "./constantes.js";
import { dedupe } from "./codigo.js";
import { normalizar } from "./texto.js";

function consultaLike(tokens) {
  return tokens.map((t) => `upper(producto) like '%${t.toUpperCase()}%'`).join(" and ");
}

// Texto completo de Socrata ($q): usa el indice, es la mas rapida.
async function buscarTexto(tokens, http) {
  const datos = await http.socrata(
    API_RS,
    { $q: tokens.join(" "), $select: CAMPOS, $limit: MAX_CANDIDATOS },
    { reintentos: 1 },
  );
  return datos;
}

/**
 * Candidatos por nombre, de la forma mas barata a la mas cara:
 *   1) texto completo con todos los terminos
 *   2) texto completo con el termino mas largo
 *   3) LIKE con todos los terminos, y se va relajando
 *   4) LIKE por prefijo de 5 letras
 * Una estrategia que falla no tumba la consulta completa.
 */
export async function buscarPorNombre(consulta, tokens, http) {
  if (!tokens.length) return { filas: [], estrategia: "sin tokens" };
  const orden = tokens.slice().sort((a, b) => b.length - a.length);

  let filas = [];
  try {
    filas = await buscarTexto(orden.slice(0, 6), http);
  } catch (_e) {
    filas = [];
  }
  if (filas.length) {
    return { filas: dedupe(filas), estrategia: `texto completo (${orden.slice(0, 6).join(" ")})` };
  }

  try {
    filas = await buscarTexto(orden.slice(0, 1), http);
  } catch (_e) {
    filas = [];
  }
  if (filas.length) {
    return { filas: dedupe(filas), estrategia: `texto completo (${orden[0]})` };
  }

  const intentos = [];
  if (orden.length >= 3) intentos.push(["todos los terminos", orden.slice(0, 4)]);
  if (orden.length >= 2) intentos.push(["dos terminos", orden.slice(0, 2)]);
  intentos.push(["un termino", orden.slice(0, 1)]);

  for (const [etiqueta, grupo] of intentos) {
    try {
      filas = await http.socrata(API_RS, {
        $where: consultaLike(grupo),
        $select: CAMPOS,
        $limit: MAX_CANDIDATOS,
      });
    } catch (_e) {
      continue;
    }
    if (filas.length) return { filas: dedupe(filas), estrategia: etiqueta };
  }

  const raiz = orden[0].slice(0, 5);
  if (raiz.length >= 4) {
    try {
      filas = await http.socrata(API_RS, {
        $where: `upper(producto) like '%${raiz.toUpperCase()}%'`,
        $select: CAMPOS,
        $limit: MAX_CANDIDATOS,
      });
    } catch (_e) {
      filas = [];
    }
    if (filas.length) return { filas: dedupe(filas), estrategia: `prefijo '${raiz}'` };
  }
  return { filas: [], estrategia: "sin resultados" };
}

/**
 * Compara la consulta contra un candidato. 'confirmada' solo con una prueba
 * real de que es el mismo producto (frase literal o referencia), nunca por
 * parecido de categoria.
 */
export function puntuar(consultaNorm, tokensQ, refs, fila) {
  const producto = fila.producto || "";
  const textoNorm = normalizar(
    [producto, fila.titular || "", fila.usos || "", fila.modalidad || ""].join(" "),
  );
  const toksC = new Set(textoNorm.split(" "));

  const cubiertos = tokensQ.filter((t) => toksC.has(t));
  const cobertura = tokensQ.length ? cubiertos.length / tokensQ.length : 0;

  const frase = Boolean(consultaNorm) && normalizar(producto).includes(consultaNorm);

  const refsEncontradas = [];
  for (const r of refs) {
    if (r && (textoNorm.includes(r) || producto.toUpperCase().includes(String(r).toUpperCase()))) {
      refsEncontradas.push(r);
    }
  }

  // Un solo termino cubierto de varios no basta: 'echo free' contra "PECHO DE
  // PAVO ... FAT FREE" cubre 'free' por azar.
  const suficiente =
    (tokensQ.length === 1 && cobertura === 1) ||
    cobertura > 0.5 ||
    (cubiertos.length >= 2 && cobertura >= 0.5);

  let identidad = "descartable";
  if (frase || refsEncontradas.length) identidad = "confirmada";
  else if (suficiente && cobertura > 0) identidad = "parcial";

  return {
    cobertura: Math.round(cobertura * 100) / 100,
    terminosCubiertos: cubiertos,
    fraseLiteral: frase,
    referencias: refsEncontradas,
    identidad,
  };
}
