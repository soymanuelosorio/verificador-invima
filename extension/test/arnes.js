// Arnes de las pruebas: fetch falso sobre respuestas guardadas, traduccion del
// Resultado del Python al contrato y comparacion campo por campo.

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = path.dirname(fileURLToPath(import.meta.url));
export const FIXTURES = path.join(AQUI, "fixtures");

export function leerJson(ruta) {
  return JSON.parse(fs.readFileSync(ruta, "utf8"));
}

export function casosDeParidad() {
  return fs
    .readdirSync(FIXTURES)
    .filter((f) => f.endsWith(".json") && f !== "metadata.json")
    .map((f) => leerJson(path.join(FIXTURES, f)))
    .sort((a, b) => (a.caso < b.caso ? -1 : 1));
}

function respuesta(cuerpo, estado = 200) {
  return {
    ok: estado >= 200 && estado < 300,
    status: estado,
    text: async () => cuerpo,
    json: async () => JSON.parse(cuerpo),
  };
}

function mismoParametros(a, b) {
  const ka = Object.keys(a).sort();
  const kb = Object.keys(b).sort();
  if (ka.length !== kb.length) return false;
  return ka.every((k, i) => k === kb[i] && String(a[k]) === String(b[k]));
}

/**
 * fetch que contesta con las respuestas guardadas del caso. El metadata del
 * dataset se contesta siempre con el archivo metadata.json.
 */
export function fetchDeFixture(fixture) {
  const metadata = fs.readFileSync(path.join(FIXTURES, "metadata.json"), "utf8");
  const usadas = new Set();
  const fetchFalso = async (url) => {
    const [base, consulta] = url.split("?");
    if (base.includes("/api/views/")) return respuesta(metadata);
    const params = Object.fromEntries(new URLSearchParams(consulta || ""));
    for (let i = 0; i < fixture.respuestas.length; i += 1) {
      const r = fixture.respuestas[i];
      if (r.url !== base) continue;
      if (!mismoParametros(r.params || {}, params)) continue;
      usadas.add(i);
      return respuesta(r.cuerpo);
    }
    throw new Error(`respuesta no guardada para ${base} ${JSON.stringify(params)}`);
  };
  fetchFalso.usadas = usadas;
  return fetchFalso;
}

/** fetch de cola: contesta en orden, con lo que le den. */
export function fetchDeCola(items) {
  let i = 0;
  return async () => {
    if (i >= items.length) throw new Error("fetchDeCola sin respuestas");
    const item = items[i];
    i += 1;
    if (item && item.estado) return respuesta(item.cuerpo || "", item.estado);
    if (typeof item === "string") return respuesta(item);
    return respuesta(JSON.stringify(item));
  };
}

const MAPA_REGISTRO = {
  fecha_expedicion: "fechaExpedicion",
  fecha_vencimiento: "fechaVencimiento",
  dias_para_vencer: "diasParaVencer",
  confirmado_por: "confirmadoPor",
  terminos_cubiertos: "terminosCubiertos",
  frase_literal: "fraseLiteral",
};

const MAPA_CATEGORIA = {
  requiere_registro: "requiereRegistro",
  prohibido_pautar: "prohibidoPautar",
  prohibicion_confirmada: "prohibicionConfirmada",
  base_legal: "baseLegal",
  registro_candidato: "registroCandidato",
  tipo_declarado: "tipoDeclarado",
};

function traducirObjeto(obj, mapa) {
  const salida = {};
  for (const [k, v] of Object.entries(obj || {})) salida[mapa[k] || k] = v;
  return salida;
}

/** Convierte el Resultado del Python (snake_case) al contrato (camelCase). */
export function traducir(esperado) {
  const r = { ...esperado };
  const mapa = {
    fecha_consulta: "fechaConsulta",
    via_confirmacion: "viaConfirmacion",
    motivo_principal: "motivoPrincipal",
    base_legal: "baseLegal",
    consultas_api: "consultasApi",
    terminos_busqueda: "terminosBusqueda",
    referencias_detectadas: "referenciasDetectadas",
    estrategia_busqueda: "estrategiaBusqueda",
    registro_consultado: "registroConsultado",
    candidatos_por_nombre: "candidatosPorNombre",
    total_candidatos: "totalCandidatos",
    titular_confirmado: "titularConfirmado",
    terminos_alertas: "terminosAlertas",
    alertas_totales_por_termino: "alertasTotalesPorTermino",
  };
  for (const [viejo, nuevo] of Object.entries(mapa)) {
    if (viejo in r) {
      r[nuevo] = r[viejo];
      delete r[viejo];
    }
  }
  if (Array.isArray(r.registros)) r.registros = r.registros.map((x) => traducirObjeto(x, MAPA_REGISTRO));
  if (r.categoria) r.categoria = traducirObjeto(r.categoria, MAPA_CATEGORIA);
  if (r.normalizado) {
    r.normalizado = {
      crudo: r.normalizado.crudo,
      codigo: traducirObjeto(r.normalizado.codigo, { se_busca: "seBusca", motivo_salto: "motivoSalto" }),
      nombre: r.normalizado.nombre,
    };
  }
  if (r.busqueda) {
    r.busqueda = {
      codigo: traducirObjeto(r.busqueda.codigo, { se_busco: "seBusco", motivo_salto: "motivoSalto" }),
      nombre: r.busqueda.nombre,
    };
  }
  return r;
}

const SIEMPRE_FUERA = new Set([
  "motorVersion",
  "origenResultado",
  "cacheGuardadoEn",
  "datosCrudosDe",
  "atribucion",
  "alertasConsultadas",
  "errores",
]);

/**
 * Exclusiones de la paridad: solo los campos que el Python no tiene (los nuevos
 * del contrato). Con la etapa dos, la busqueda por nombre tambien se compara.
 */
export function exclusionesDe(_esperado) {
  return new Set(SIEMPRE_FUERA);
}

const AVISO_NOMBRE = /^El nombre también coincide con el registro/;

/** Diferencias entre el esperado (ya traducido) y el resultado del port. */
export function comparar(esperado, obtenido, fuera = new Set(), ruta = "", salida = []) {
  if (salida.length > 40) return salida;
  const clave = ruta.split(".").pop();
  if (ruta && fuera.has(clave)) return salida;

  if (Array.isArray(esperado) && Array.isArray(obtenido)) {
    if (clave === "avisos") {
      const a = esperado.filter((x) => !AVISO_NOMBRE.test(x));
      const b = obtenido.filter((x) => !AVISO_NOMBRE.test(x));
      if (JSON.stringify(a) !== JSON.stringify(b)) {
        salida.push(`${ruta}: avisos distintos\n  py: ${JSON.stringify(a)}\n  js: ${JSON.stringify(b)}`);
      }
      return salida;
    }
    if (esperado.length !== obtenido.length) {
      salida.push(`${ruta}: largo ${esperado.length} != ${obtenido.length}`);
      return salida;
    }
    esperado.forEach((v, i) => comparar(v, obtenido[i], fuera, `${ruta}[${i}]`, salida));
    return salida;
  }

  if (esperado && typeof esperado === "object" && !Array.isArray(esperado)) {
    const claves = new Set([...Object.keys(esperado), ...Object.keys(obtenido || {})]);
    for (const k of claves) {
      if (fuera.has(k)) continue;
      comparar(esperado[k], (obtenido || {})[k], fuera, ruta ? `${ruta}.${k}` : k, salida);
    }
    return salida;
  }

  if (JSON.stringify(esperado) !== JSON.stringify(obtenido)) {
    salida.push(`${ruta || "(raiz)"}: ${JSON.stringify(esperado)} != ${JSON.stringify(obtenido)}`);
  }
  return salida;
}

/** Fecha ISO con desplazamiento en dias, como la usa el Python en las pruebas. */
export function fecha(dias) {
  const hoy = new Date();
  const d = new Date(Date.UTC(hoy.getFullYear(), hoy.getMonth(), hoy.getDate() + dias));
  const dos = (n) => String(n).padStart(2, "0");
  return `${d.getUTCFullYear()}-${dos(d.getUTCMonth() + 1)}-${dos(d.getUTCDate())}T00:00:00.000`;
}

/** Fila del dataset con los campos que usa la herramienta. */
export function fila(campos = {}) {
  return {
    rsynso: "NSOC00001-20CO",
    producto: "PRODUCTO GENERICO",
    titular: "TITULAR DE PRUEBA S.A.S.",
    estadoregistro: "Vigente",
    fechavencimiento: fecha(1500),
    fechaexpedicion: fecha(-1000),
    grupo: "COSMETICOS",
    modalidad: "IMPORTAR Y VENDER",
    usos: "",
    expediente: "12345",
    nivelriesgo: "",
    nombredireccion: "DIRECCIÓN DE COSMÉTICOS",
    ...campos,
  };
}

/**
 * fetch que contesta el dataset con las filas dadas, el de suplementos con lo
 * que se le pase y el metadata con el archivo guardado. Guarda cada $where que
 * se pidio, para poder comprobar la consulta enviada.
 */
export function fetchDeDataset(filas, opciones = {}) {
  const { suplementos = [], metadata = null } = opciones;
  const consultas = [];
  const fetchFalso = async (url) => {
    const [base, consulta] = url.split("?");
    const params = Object.fromEntries(new URLSearchParams(consulta || ""));
    if (base.includes("/api/views/")) {
      const cuerpo = metadata || fs.readFileSync(path.join(FIXTURES, "metadata.json"), "utf8");
      return respuesta(cuerpo);
    }
    if (base.includes("uqkt-7tia")) return respuesta(JSON.stringify(suplementos));
    consultas.push(params);
    return respuesta(JSON.stringify(filas));
  };
  fetchFalso.consultas = consultas;
  return fetchFalso;
}
