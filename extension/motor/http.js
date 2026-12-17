// Acceso HTTP con los codigos de error del contrato.
//
// Reglas que no se negocian:
//   - 403 es consulta rechazada: NO se reintenta.
//   - 429 es cuota agotada: NO se reintenta, y es el unico caso en que se
//     ofrece el token.
//   - Solo se reintenta E_RED, E_TIEMPO y E_5XX, dos veces, con 1,5 s y 3 s.

export const CODIGOS = {
  RED: "E_RED",
  TIEMPO: "E_TIEMPO",
  RECHAZADA: "E_403",
  CUOTA: "E_429",
  SERVIDOR: "E_5XX",
  RESPUESTA: "E_RESPUESTA",
  HTML: "E_HTML_CAMBIO",
  ETAPA: "E_ETAPA",
  OPCION: "E_OPCION",
  ENTRADA: "E_ENTRADA",
  CACHE: "E_CACHE",
  CANCELADO: "E_CANCELADO",
};

const MENSAJES = {
  E_RED: "No hay conexión con el portal. Revisa tu red y vuelve a intentar.",
  E_TIEMPO: "La consulta tardó demasiado. Vuelve a intentar.",
  E_403: "El portal rechazó esta consulta. Volver a intentar no lo arregla: prueba con otro número o espera un rato.",
  E_429: "Se agotó la cuota del portal. Puedes pegar tu token de datos.gov.co para seguir consultando.",
  E_5XX: "El portal está fallando ahora. Vuelve a intentar en un momento.",
  E_RESPUESTA: "El portal respondió algo que no se pudo leer. Si sigue pasando, avísame.",
  E_HTML_CAMBIO: "El buscador de alertas cambió de formato; no se pudo leer.",
  E_ENTRADA: "Escribe un número de registro o el nombre del producto.",
  E_CACHE: "No se pudo usar el caché local.",
  E_CANCELADO: "Consulta cancelada.",
};

export class ErrorMotor extends Error {
  constructor({ codigo, mensaje = null, host = null, http = null, reintentable = false, sugerencia = null, detalle = null }) {
    super(mensaje || MENSAJES[codigo] || codigo);
    this.name = "ErrorMotor";
    this.codigo = codigo;
    this.mensaje = mensaje || MENSAJES[codigo] || codigo;
    this.host = host;
    this.http = http;
    this.reintentable = reintentable;
    this.sugerencia = sugerencia;
    this.detalle = detalle;
  }

  toJSON() {
    return {
      codigo: this.codigo,
      mensaje: this.mensaje,
      host: this.host,
      http: this.http,
      reintentable: this.reintentable,
      sugerencia: this.sugerencia,
      detalle: this.detalle,
    };
  }
}

export const UA = "verificador-invima-extension/1.0 (herramienta personal de verificacion; Colombia)";

// El token solo viaja al origen exacto del portal. Se compara el origen ya
// parseado, nunca el texto de la URL: una URL como
// https://www.datos.gov.co.ejemplo.com tambien "contiene" datos.gov.co.
export const ORIGEN_DATOS = "https://www.datos.gov.co";

export function origenDe(url) {
  try {
    return new URL(url).origin;
  } catch (_e) {
    return null;
  }
}

// Una peticion lleva el token si hay token y el origen es el del portal.
// Esta es la unica puerta: la usan las cabeceras y la politica de redirecciones.
export function llevaToken(url, token) {
  return Boolean(token) && origenDe(url) === ORIGEN_DATOS;
}

// A donde apuntaba una redireccion, para poder decirlo en el error.
function destinoRedireccion(respuesta) {
  try {
    const destino = respuesta.headers && respuesta.headers.get ? respuesta.headers.get("location") : null;
    return destino ? `redirigia a ${destino}` : null;
  } catch (_e) {
    return null;
  }
}

function esperar(ms) {
  return new Promise((listo) => setTimeout(listo, ms));
}

/**
 * Crea la capa HTTP. `fetchImpl` se inyecta para poder probar sin red.
 * Devuelve { getTexto, getJson, socrata, pedidos }.
 */
export function crearHttp(opciones = {}) {
  const {
    fetchImpl = globalThis.fetch,
    token = null,
    timeoutMs = 30000,
    presupuestoMs = 40000,
    senal = null,
    ahora = () => Date.now(),
    dormir = esperar,
  } = opciones;

  const pedidos = [];
  const arranque = ahora();

  function cabeceras(url, acepta) {
    const h = { "User-Agent": UA, Accept: acepta };
    if (llevaToken(url, token)) h["X-App-Token"] = token;
    return h;
  }

  function conParametros(url, params) {
    if (!params || !Object.keys(params).length) return url;
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) q.append(k, String(v));
    return `${url}?${q.toString()}`;
  }

  async function unaVez(url, acepta) {
    if (senal && senal.aborted) {
      throw new ErrorMotor({ codigo: CODIGOS.CANCELADO, host: new URL(url).host });
    }
    const host = new URL(url).host;
    const restante = presupuestoMs - (ahora() - arranque);
    if (restante <= 0) {
      throw new ErrorMotor({ codigo: CODIGOS.TIEMPO, host, reintentable: false });
    }
    const corte = new AbortController();
    const temporizador = setTimeout(() => corte.abort(), Math.min(timeoutMs, restante));
    const alCancelar = () => corte.abort();
    if (senal) senal.addEventListener("abort", alCancelar, { once: true });
    const conToken = llevaToken(url, token);
    const pedido = { headers: cabeceras(url, acepta), signal: corte.signal };
    // Una peticion con token no sigue redirecciones: un 3xx podria llevar la
    // cabecera a otro host. Con "manual" la respuesta 3xx se ve y se trata como
    // fallo, en vez de que el cliente la siga por su cuenta.
    if (conToken) pedido.redirect = "manual";
    let respuesta;
    try {
      respuesta = await fetchImpl(url, pedido);
    } catch (e) {
      if (senal && senal.aborted) {
        throw new ErrorMotor({ codigo: CODIGOS.CANCELADO, host, detalle: String(e) });
      }
      const esTiempo = e && (e.name === "AbortError" || e.name === "TimeoutError");
      throw new ErrorMotor({
        codigo: esTiempo ? CODIGOS.TIEMPO : CODIGOS.RED,
        host,
        reintentable: true,
        detalle: String((e && e.message) || e),
      });
    } finally {
      clearTimeout(temporizador);
      if (senal) senal.removeEventListener("abort", alCancelar);
    }

    pedidos.push({ url, estado: respuesta.status });
    if (!respuesta.ok) {
      const estado = respuesta.status;
      if (conToken && estado >= 300 && estado < 400) {
        throw new ErrorMotor({
          codigo: CODIGOS.RESPUESTA,
          host,
          http: estado,
          reintentable: false,
          mensaje: `El portal intentó redirigir la consulta a otro sitio (HTTP ${estado}). Por seguridad no se siguió la redirección.`,
          sugerencia: "No reintentes con el token puesto: si sigue pasando, avísame.",
          detalle: destinoRedireccion(respuesta),
        });
      }
      if (estado === 403) {
        throw new ErrorMotor({
          codigo: CODIGOS.RECHAZADA,
          host,
          http: 403,
          reintentable: false,
          sugerencia: "No es cuota: reintentar no lo arregla.",
          detalle: await leerCuerpo(respuesta),
        });
      }
      if (estado === 429) {
        throw new ErrorMotor({
          codigo: CODIGOS.CUOTA,
          host,
          http: 429,
          reintentable: false,
          sugerencia: "Configura el token de datos.gov.co.",
          detalle: await leerCuerpo(respuesta),
        });
      }
      if (estado >= 500) {
        throw new ErrorMotor({
          codigo: CODIGOS.SERVIDOR,
          host,
          http: estado,
          reintentable: true,
          detalle: await leerCuerpo(respuesta),
        });
      }
      throw new ErrorMotor({
        codigo: CODIGOS.RESPUESTA,
        host,
        http: estado,
        reintentable: false,
        mensaje: `El portal no reconoció la consulta (HTTP ${estado}).`,
        detalle: await leerCuerpo(respuesta),
      });
    }
    return respuesta.text();
  }

  async function leerCuerpo(respuesta) {
    try {
      return (await respuesta.text()).slice(0, 500);
    } catch (_e) {
      return null;
    }
  }

  async function getTexto(url, params = null, acepta = "application/json", opcionesPedido = {}) {
    const { reintentos = 2 } = opcionesPedido;
    const completa = conParametros(url, params);
    let ultimo = null;
    for (let intento = 0; intento <= reintentos; intento += 1) {
      try {
        return await unaVez(completa, acepta);
      } catch (e) {
        if (!(e instanceof ErrorMotor) || !e.reintentable) throw e;
        ultimo = e;
        if (intento < reintentos) await dormir(1500 * (intento + 1));
      }
    }
    throw ultimo;
  }

  async function getJson(url, params = null, opcionesPedido = {}) {
    const crudo = await getTexto(url, params, "application/json", opcionesPedido);
    try {
      return JSON.parse(crudo);
    } catch (e) {
      throw new ErrorMotor({
        codigo: CODIGOS.RESPUESTA,
        host: new URL(url).host,
        reintentable: false,
        detalle: String(e && e.message),
      });
    }
  }

  // Respuesta del dataset: una lista de objetos. Cualquier otra forma es error.
  async function socrata(base, params, opcionesPedido = {}) {
    const datos = await getJson(base, params, opcionesPedido);
    if (!Array.isArray(datos)) {
      throw new ErrorMotor({
        codigo: CODIGOS.RESPUESTA,
        host: new URL(base).host,
        reintentable: false,
        detalle: "la respuesta no es una lista",
      });
    }
    return datos;
  }

  return { getTexto, getJson, socrata, pedidos, token };
}
