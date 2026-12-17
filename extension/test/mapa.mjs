/**
 * Pasa el JSON de verificar.py (snake_case) al Resultado del contrato
 * (camelCase) y compara campo a campo.
 *
 * Se excluyen solo motorVersion y los campos de caché origenResultado y
 * cacheGuardadoEn: el motor JS y la extensión los llenan por su cuenta.
 *
 * verificar.py no emite alertas_consultadas ni errores cuando la consulta
 * resuelve. Con las alertas forzadas a apagadas, el arnés completa esos
 * dos campos si faltan: false y []. No inventa ningún campo del veredicto.
 */

const EXCLUSIONES = new Set(["motorVersion", "origenResultado", "cacheGuardadoEn"]);

export function snakeACamel(clave) {
  return String(clave).replace(/_([a-z0-9])/g, (_, letra) => letra.toUpperCase());
}

export function mapear(valor) {
  if (Array.isArray(valor)) return valor.map(mapear);
  if (valor && typeof valor === "object") {
    const salida = {};
    for (const [clave, contenido] of Object.entries(valor)) {
      salida[snakeACamel(clave)] = mapear(contenido);
    }
    return salida;
  }
  return valor;
}

export function aContrato(resultadoPython) {
  const camel = mapear(resultadoPython);
  if (!Object.prototype.hasOwnProperty.call(camel, "alertasConsultadas")) {
    camel.alertasConsultadas = false;
  }
  if (!Object.prototype.hasOwnProperty.call(camel, "errores")) {
    camel.errores = [];
  }
  return camel;
}

function sinExclusiones(valor) {
  if (!valor || typeof valor !== "object" || Array.isArray(valor)) return valor;
  const copia = { ...valor };
  for (const clave of EXCLUSIONES) delete copia[clave];
  return copia;
}

function diff(python, js, ruta) {
  if (Object.is(python, js)) return [];
  const ambosObjetos =
    python !== null &&
    js !== null &&
    typeof python === "object" &&
    typeof js === "object";
  if (!ambosObjetos) {
    return [{ ruta: ruta || "(raíz)", python, js }];
  }
  if (Array.isArray(python) || Array.isArray(js)) {
    if (!Array.isArray(python) || !Array.isArray(js)) {
      return [{ ruta: ruta || "(raíz)", python, js }];
    }
    const salida = [];
    const n = Math.max(python.length, js.length);
    for (let i = 0; i < n; i += 1) {
      salida.push(...diff(python[i], js[i], `${ruta}[${i}]`));
    }
    return salida;
  }
  const salida = [];
  const claves = new Set([...Object.keys(python), ...Object.keys(js)]);
  for (const clave of [...claves].sort()) {
    const camino = ruta ? `${ruta}.${clave}` : clave;
    if (!Object.prototype.hasOwnProperty.call(python, clave)) {
      salida.push({ ruta: camino, python: undefined, js: js[clave] });
    } else if (!Object.prototype.hasOwnProperty.call(js, clave)) {
      salida.push({ ruta: camino, python: python[clave], js: undefined });
    } else {
      salida.push(...diff(python[clave], js[clave], camino));
    }
  }
  return salida;
}

export function diferencias(python, js) {
  return diff(sinExclusiones(python), sinExclusiones(js), "");
}

export { EXCLUSIONES };
