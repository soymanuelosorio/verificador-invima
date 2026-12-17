// Normalizacion de la consulta. Port de _canon_crudo, partir_codigo y
// normalizar_consulta de verificar.py.

import { MAX_LARGO_CODIGO } from "./constantes.js";
import { extraerReferencias, sinAcentos, tokensSignificativos } from "./texto.js";

const RE_REVISION = /^(.*?[0-9])R0*([0-9]{1,3})$/;
const RE_NO_ALNUM = /[^A-Z0-9]+/g;

export function canonCrudo(texto) {
  let t = sinAcentos(texto || "").toUpperCase().trim();
  t = t.replace(/^INVIMA/, "");
  return t.replace(RE_NO_ALNUM, "");
}

// "L000532R2" -> ["L000532", 2];  "R2" -> ["R2", null]
export function partirCodigo(canon) {
  if (!canon) return [null, null];
  const m = RE_REVISION.exec(canon);
  if (m) return [m[1], parseInt(m[2], 10)];
  return [canon, null];
}

export function normalizarConsulta(texto) {
  const crudo = String(texto == null ? "" : texto).trim();
  const [base, revision] = partirCodigo(canonCrudo(crudo));
  const canon = base ? base + (revision !== null ? `R${revision}` : "") : null;
  const seBusca = Boolean(base) && base.length <= MAX_LARGO_CODIGO;
  let motivoSalto = null;
  if (!base) {
    motivoSalto = "la consulta no tiene letras ni numeros";
  } else if (!seBusca) {
    motivoSalto =
      `el codigo normalizado tiene ${base.length} caracteres y el mas largo ` +
      `del dataset mide ${MAX_LARGO_CODIGO}`;
  }
  return {
    crudo,
    codigo: { base, revision, canon, seBusca, motivoSalto },
    nombre: { tokens: tokensSignificativos(crudo), refs: extraerReferencias(crudo) },
  };
}
