// Texto y fechas. Port literal de verificar.py (sin_acentos, normalizar,
// tokens_de, tokens_significativos, extraer_referencias, fecha_iso, fmt_fecha).

import { STOPWORDS } from "./constantes.js";

const PALABRAS_VACIAS = new Set(STOPWORDS);

export function sinAcentos(texto) {
  if (!texto) return "";
  return String(texto).normalize("NFKD").replace(/\p{M}/gu, "");
}

export function normalizar(texto) {
  const limpio = sinAcentos(texto).toLowerCase().replace(/[^a-z0-9]+/g, " ");
  return limpio.replace(/\s+/g, " ").trim();
}

export function tokensDe(texto) {
  return normalizar(texto).split(" ").filter(Boolean);
}

export function tokensSignificativos(texto) {
  const salida = [];
  for (const t of tokensDe(texto)) {
    if (PALABRAS_VACIAS.has(t)) continue;
    if (t.length < 3) continue;
    if (/^\d+$/.test(t)) continue;
    salida.push(t);
  }
  return salida;
}

export function extraerReferencias(texto) {
  const refs = new Set();
  const base = sinAcentos(texto).toLowerCase();
  const reUno = /\b(?:ref|referencia|mod|modelo)\.?\s*[:#-]?\s*([a-z0-9][a-z0-9-]{2,})/g;
  const reDos = /\b(\d{3,})\b/g;
  let m;
  while ((m = reUno.exec(base)) !== null) refs.add(m[1]);
  while ((m = reDos.exec(sinAcentos(texto))) !== null) refs.add(m[1]);
  return [...refs].filter((r) => r.length >= 3).sort();
}

// Fecha como {y, m, d} o null. Equivale a fecha_iso().
export function fechaIso(valor) {
  if (!valor) return null;
  const texto = String(valor).trim();
  let m = /^(\d{4})-(\d{2})-(\d{2})/.exec(texto);
  if (m) {
    const f = { y: +m[1], m: +m[2], d: +m[3] };
    return fechaValida(f) ? f : null;
  }
  m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(texto);
  if (m) {
    const f = { y: +m[3], m: +m[2], d: +m[1] };
    return fechaValida(f) ? f : null;
  }
  return null;
}

function fechaValida({ y, m, d }) {
  const dt = new Date(Date.UTC(y, m - 1, d));
  return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d;
}

export function fmtFecha(f) {
  if (!f) return "sin fecha";
  const dos = (n) => String(n).padStart(2, "0");
  return `${f.y}-${dos(f.m)}-${dos(f.d)}`;
}

// Hoy, en fecha local del equipo, como {y, m, d}.
export function hoyLocal(ahora = new Date()) {
  return { y: ahora.getFullYear(), m: ahora.getMonth() + 1, d: ahora.getDate() };
}

// Días de a menos b, igual que (a - b).days en Python.
export function diasEntre(a, b) {
  const ua = Date.UTC(a.y, a.m - 1, a.d);
  const ub = Date.UTC(b.y, b.m - 1, b.d);
  return Math.round((ua - ub) / 86400000);
}

export function escaparSoql(texto) {
  return sinAcentos(String(texto)).toUpperCase().replace(/[^A-Z0-9-]/g, "");
}
