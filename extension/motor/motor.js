// Motor del verificador: veredicto por numero de registro y por nombre.
//
// No toca el DOM ni la API de Chrome: el almacenamiento y el fetch entran por
// parametro, asi que se prueba sin navegador.

import {
  DIAS_AVISO_VENCIMIENTO,
  ESTADOS,
  MAPA_TIPO,
  NORMA_AMBITO,
  URL_ALERTAS,
  URL_FUENTE_RS,
} from "./constantes.js";
import { buscarPorCodigo } from "./codigo.js";
import { clasificarCategoria, legible } from "./categoria.js";
import { buscarPorNombre, puntuar } from "./nombre.js";
import { filaARegistro } from "./registro.js";
import { normalizarConsulta } from "./normalizar.js";
import { buscarMarcaSuplemento } from "./suplementos.js";
import { atribucion, crearLectorActualizacion } from "./atribucion.js";
import { CODIGOS, ErrorMotor, crearHttp } from "./http.js";
import { fmtFecha, hoyLocal, normalizar, tokensSignificativos } from "./texto.js";

export const VERSION = "1.1.0-e2";

const TTL_FILAS_MS = 24 * 60 * 60 * 1000;

const MOTIVO_POR_ESTADO = {
  ALERTA: "alerta",
  ALERTA_POR_CONFIRMAR: "alerta",
  PROHIBIDO_PAUTAR: "prohibicion",
  PROHIBICION_POR_CONFIRMAR: "prohibicion",
  CUBIERTO: "registro",
  NO_VIGENTE: "vencimiento",
  POR_VENCER: "vencimiento",
  NO_ENCONTRADO: "sin_registro",
  NO_REQUIERE: "categoria",
  OTRA_AUTORIDAD: "categoria",
  AVERIGUA: "sin_evidencia",
};

// Almacenamiento en memoria con la misma forma que chrome.storage.local.
export function almacenamientoMemoria(inicial = {}) {
  const datos = new Map(Object.entries(inicial));
  return {
    async get(clave) {
      return datos.has(clave) ? { [clave]: datos.get(clave) } : {};
    },
    async set(clave, valor) {
      datos.set(clave, valor);
    },
    async remove(clave) {
      datos.delete(clave);
    },
    async keys() {
      return [...datos.keys()];
    },
    _datos: datos,
  };
}

function mejor(registros, identidades) {
  const pool = registros.filter((r) => identidades.includes(r.identidad));
  if (!pool.length) return null;
  const vigentes = pool.filter((r) => r.vigente);
  if (vigentes.length) {
    vigentes.sort((a, b) => {
      const ca = a.contradiccion ? 1 : 0;
      const cb = b.contradiccion ? 1 : 0;
      if (ca !== cb) return ca - cb;
      const da = a.diasParaVencer === null ? 99999 : a.diasParaVencer;
      const db = b.diasParaVencer === null ? 99999 : b.diasParaVencer;
      return da - db;
    });
    return vigentes[0];
  }
  return pool[0];
}

function vigenteLimpio(r) {
  return (
    r.vigente &&
    !r.contradiccion &&
    (r.diasParaVencer === null || r.diasParaVencer > DIAS_AVISO_VENCIMIENTO)
  );
}

function motivoNada(res) {
  const b = res.busqueda || {};
  const c = b.codigo || {};
  if (c.seBusco) {
    const tokens = ((b.nombre || {}).tokens || []).join(", ") || "ninguno";
    return (
      `No aparece ningún registro para «${res.consulta}» en el dataset del INVIMA: se ` +
      `buscó el código ${c.canon} en la columna rsynso y el nombre con los términos ` +
      `[${tokens}].`
    );
  }
  return (
    `No aparece ningún registro para «${res.consulta}» en el dataset del INVIMA ` +
    `(búsqueda por nombre: ${res.estrategiaBusqueda}).`
  );
}

export function crearMotor(opciones = {}) {
  const {
    almacenamiento = null,
    fetchImpl = globalThis.fetch,
    ahora = () => Date.now(),
    dormir = (ms) => new Promise((listo) => setTimeout(listo, ms)),
    token = null,
    timeoutMs = 30000,
    presupuestoMs = 40000,
  } = opciones;

  const leerActualizacion = crearLectorActualizacion({ ahora });

  // La cache guarda las filas crudas del dataset, no el veredicto: el veredicto
  // se recalcula siempre con la fecha del dia en que se muestra. Si se guardara
  // el veredicto, un registro que vence manana se mostraria vigente hasta que
  // venciera la cache.
  function claveFilasCodigo(cod) {
    return `cache:rs:${cod.canon}`;
  }
  function claveFilasNombre(tokens) {
    return `cache:nm:${tokens.join("+")}`;
  }

  async function evaluar(consulta, opcionesEval = {}) {
    const {
      tipo = null,
      titular = null,
      alertas = false,
      usarCache = true,
      onProgreso = null,
      senal = null,
      token: tokenLlamada,
      presupuestoMs: presupuestoLlamada,
    } = opcionesEval;
    // El popup manda el presupuesto y el token en cada consulta. Si no vienen,
    // quedan los del crearMotor. El token no se lee de chrome.storage: lo
    // guarda el popup y lo pasa aquí.
    const tokenPedido = tokenLlamada === undefined ? token : tokenLlamada;
    const presupuestoPedido = presupuestoLlamada === undefined ? presupuestoMs : presupuestoLlamada;

    const avisar = (fase, paso, total, detalle = null) => {
      if (typeof onProgreso === "function") onProgreso({ fase, paso, total, detalle });
    };

    if (typeof consulta !== "string" || !consulta.trim()) {
      throw new ErrorMotor({ codigo: CODIGOS.ENTRADA });
    }
    if (tipo && !(normalizar(tipo) in MAPA_TIPO)) {
      throw new ErrorMotor({
        codigo: CODIGOS.OPCION,
        mensaje: `Ese tipo de producto no está en la lista: ${tipo}.`,
      });
    }
    if (alertas) {
      // La politica del INVIMA exige autorizacion previa para capturar su sitio
      // y no la tenemos: las alertas no se consultan.
      throw new ErrorMotor({
        codigo: CODIGOS.ETAPA,
        mensaje: "Las alertas sanitarias no se consultan en esta versión.",
        sugerencia: "El veredicto se calcula solo con el dataset de registros.",
      });
    }

    const norm = normalizarConsulta(consulta);
    const cod = norm.codigo;
    const tokens = norm.nombre.tokens;
    const refs = norm.nombre.refs;
    const hoy = hoyLocal(new Date(ahora()));

    if (!cod.seBusca && !tokens.length) {
      throw new ErrorMotor({
        codigo: CODIGOS.ENTRADA,
        mensaje: cod.motivoSalto || "La consulta no tiene letras ni números.",
      });
    }

    const pasos = 3 + (tokens.length ? 1 : 0) + (cod.seBusca ? 1 : 0);
    avisar("normalizando", 1, pasos);
    let paso = 1;

    const http = crearHttp({
      fetchImpl,
      token: tokenPedido,
      senal,
      ahora,
      dormir,
      timeoutMs,
      presupuestoMs: presupuestoPedido,
    });
    // De donde salieron las filas de cada busqueda: "red" o "cache".
    const procedencia = { codigo: null, nombre: null };
    const res = {
      consulta: norm.crudo,
      fechaConsulta: fmtFecha(hoy),
      motorVersion: VERSION,
      tipo: null,
      via: null,
      viaConfirmacion: null,
      semaforo: null,
      estado: null,
      motivoPrincipal: null,
      resumen: "",
      motivos: [],
      avisos: [],
      registros: [],
      categoria: null,
      baseLegal: null,
      alertas: [],
      alertasConsultadas: false,
      fuentes: { registros: URL_FUENTE_RS, alertas: URL_ALERTAS },
      normalizado: norm,
      busqueda: null,
      terminosBusqueda: tokens,
      estrategiaBusqueda: "sin tokens",
      consultasApi: [],
      origenResultado: "red",
      cacheGuardadoEn: null,
      datosCrudosDe: { codigo: null, nombre: null },
      errores: [],
      atribucion: null,
    };
    if (refs.length) res.referenciasDetectadas = [...refs].sort();

    // ---- busqueda por codigo ----
    let filasCod = [];
    let nivel = null;
    let consultaSoql = null;
    if (cod.seBusca) {
      paso += 1;
      avisar("codigo", paso, pasos, cod.canon);
      const guardado = await leerFilas(usarCache ? claveFilasCodigo(cod) : null);
      if (guardado) {
        filasCod = guardado.filas;
        nivel = guardado.nivel;
        consultaSoql = guardado.consulta;
        res.datosCrudosDe.codigo = guardado.guardadoEn;
        procedencia.codigo = "cache";
        res.consultasApi.push(`rsynso (${consultaSoql}) [filas en cache]`);
      } else {
        const busqueda = await buscarPorCodigo(cod, http);
        filasCod = busqueda.filas;
        nivel = busqueda.nivel;
        consultaSoql = busqueda.consulta;
        res.consultasApi.push(`rsynso (${consultaSoql})`);
        procedencia.codigo = "red";
        res.datosCrudosDe.codigo = await guardarFilas(claveFilasCodigo(cod), {
          filas: filasCod,
          nivel,
          consulta: consultaSoql,
        });
      }
    }

    // ---- busqueda por nombre ----
    let filasNom = [];
    let estrategia = "sin tokens";
    if (tokens.length) {
      paso += 1;
      avisar("nombre", paso, pasos);
      const guardado = await leerFilas(usarCache ? claveFilasNombre(tokens) : null);
      if (guardado) {
        filasNom = guardado.filas;
        estrategia = guardado.estrategia;
        res.datosCrudosDe.nombre = guardado.guardadoEn;
        procedencia.nombre = "cache";
        res.consultasApi.push(`busqueda por nombre (${estrategia}) [filas en cache]`);
      } else {
        const busqueda = await buscarPorNombre(norm.crudo, tokens, http);
        filasNom = busqueda.filas;
        estrategia = busqueda.estrategia;
        res.consultasApi.push(`busqueda por nombre (${estrategia})`);
        procedencia.nombre = "red";
        res.datosCrudosDe.nombre = await guardarFilas(claveFilasNombre(tokens), {
          filas: filasNom,
          estrategia,
        });
      }
    }
    res.estrategiaBusqueda = estrategia;

    const regsCod = filasCod.map((f) => ({ ...filaARegistro(f, hoy), identidad: "confirmada" }));

    const consultaNorm = tokens.join(" ");
    let regsNom = filasNom.map((f) => ({
      ...filaARegistro(f, hoy),
      ...puntuar(consultaNorm, tokens, refs, f),
    }));

    if (titular) {
      // El titular lo declara el usuario: afina el candidato, no es evidencia.
      const objetivo = new Set(tokensSignificativos(titular));
      for (const r of regsNom) {
        const toks = new Set(tokensSignificativos(r.titular));
        const comunes = [...objetivo].filter((t) => toks.has(t)).length;
        if (objetivo.size && toks.size && comunes / objetivo.size >= 0.8) {
          r.identidad = "confirmada";
          r.confirmadoPor = "titular";
        }
      }
      if (regsNom.some((r) => r.confirmadoPor === "titular")) res.titularConfirmado = titular;
    }

    const descartados = regsNom.filter((r) => r.identidad === "descartable");
    if (descartados.length) {
      res.descartados = {
        total: descartados.length,
        ejemplo: (descartados[0].producto || "").slice(0, 110),
      };
    }
    regsNom = regsNom.filter((r) => r.identidad !== "descartable");
    const rango = (r) => (r.identidad === "confirmada" ? 0 : r.identidad === "parcial" ? 1 : 2);
    regsNom.sort((a, b) => {
      const ra = rango(a);
      const rb = rango(b);
      if (ra !== rb) return ra - rb;
      if (b.cobertura !== a.cobertura) return b.cobertura - a.cobertura;
      const va = a.vigente ? 0 : 1;
      const vb = b.vigente ? 0 : 1;
      return va - vb;
    });

    const confirmadas = regsNom.filter((r) => r.identidad === "confirmada");
    const parciales = regsNom.filter((r) => r.identidad === "parcial");

    if (nivel === "exacta" || nivel === "otra_revision") {
      res.tipo = "registro";
      res.via = nivel === "exacta" ? "codigo" : "codigo_otra_revision";
      res.registroConsultado = cod.canon;
      res.registros = regsCod.slice().sort((a, b) => {
        const va = a.vigente ? 0 : 1;
        const vb = b.vigente ? 0 : 1;
        if (va !== vb) return va - vb;
        const da = a.diasParaVencer === null ? -99999 : -a.diasParaVencer;
        const db = b.diasParaVencer === null ? -99999 : -b.diasParaVencer;
        if (da !== db) return da - db;
        if (a.registro !== b.registro) return a.registro < b.registro ? -1 : 1;
        if (a.producto !== b.producto) return a.producto < b.producto ? -1 : 1;
        return 0;
      });
      if (nivel === "otra_revision") {
        const r0 = res.registros[0];
        const rev = (r0.registro || "").match(/R0*(\d{1,3})$/);
        res.avisos.push(
          `El registro ${r0.registro} aparece en el dataset con la revisión R${rev ? parseInt(rev[1], 10) : ""}; se usa esa fila.`,
        );
      }
      res.candidatosPorNombre = confirmadas.slice(0, 3).map((r) => ({
        registro: r.registro,
        producto: (r.producto || "").slice(0, 90),
        titular: r.titular,
        identidad: r.identidad,
      }));
      if (res.candidatosPorNombre.length) {
        const c0 = res.candidatosPorNombre[0];
        res.avisos.push(
          `El nombre también coincide con el registro ${c0.registro} (${c0.producto}). Se usó el código.`,
        );
      }
    } else if (confirmadas.length) {
      res.tipo = "nombre";
      res.via = "nombre_confirmada";
      res.registros = regsNom;
      res.totalCandidatos = regsNom.length;
    } else if (parciales.length) {
      res.tipo = "nombre";
      res.via = "nombre_candidatos";
      res.registros = regsNom;
      res.totalCandidatos = regsNom.length;
    } else {
      res.tipo = "sin_resultado";
      res.via = "ninguna";
      res.registros = [];
    }

    res.busqueda = {
      codigo: {
        base: cod.base,
        revision: cod.revision,
        canon: cod.canon,
        seBusco: cod.seBusca,
        motivoSalto: cod.motivoSalto,
        nivel,
        coincidencias: regsCod.length,
        consulta: consultaSoql,
      },
      nombre: {
        tokens,
        estrategia,
        confirmadas: confirmadas.length,
        parciales: parciales.length,
        descartados: descartados.length,
      },
    };

    // ---- marca (solo suplementos: el dataset principal no la trae) ----
    for (const r of res.registros.slice(0, 2)) {
      if ((r.grupo || "").toUpperCase().includes("SUPLEMENTO") && r.registro) {
        const extra = await buscarMarcaSuplemento(r.registro, http);
        if (extra && extra.marca) {
          r.marca = extra.marca;
          res.consultasApi.push("marca en dataset de suplementos");
        }
      }
    }

    // ---- categoria ----
    const esCodigo = res.via === "codigo" || res.via === "codigo_otra_revision";
    let rCat = mejor(res.registros, ["confirmada"]);
    if (!rCat || !(rCat.direccion || rCat.grupo)) rCat = mejor(res.registros, ["parcial"]);
    if (!rCat || !(rCat.direccion || rCat.grupo)) {
      rCat = res.registros.find((c) => c.direccion || c.grupo) || null;
    }
    let cat;
    if (esCodigo && res.registros.length) {
      const r0 = res.registros[0];
      cat = clasificarCategoria(norm.crudo, {
        forzada: tipo,
        grupo: r0.grupo,
        direccion: r0.direccion,
        esCodigo: true,
      });
    } else if (rCat) {
      cat = clasificarCategoria(norm.crudo, { forzada: tipo, grupo: rCat.grupo, direccion: rCat.direccion });
      if (cat.origen === "candidato") cat.registroCandidato = rCat.registro;
    } else {
      cat = clasificarCategoria(norm.crudo, { forzada: tipo });
    }
    res.categoria = cat;
    if (cat.origen === "candidato") {
      res.avisos.push(
        `La categoría ${legible(cat.categoria)} sale del registro candidato ${cat.registroCandidato || ""}, no de un dato verificado para tu producto.`,
      );
    }

    // ---- titular declarado contra el numero de registro ----
    let titularDiscrepa = false;
    if (titular && esCodigo && res.registros.length) {
      const objetivo = new Set(tokensSignificativos(titular));
      let coincide = false;
      for (const r of res.registros) {
        const toks = new Set(tokensSignificativos(r.titular));
        const comunes = [...objetivo].filter((t) => toks.has(t)).length;
        if (objetivo.size && toks.size && comunes / objetivo.size >= 0.8) coincide = true;
      }
      if (!coincide) {
        titularDiscrepa = true;
        res.avisos.push(
          `El titular del registro (${res.registros[0].titular}) no coincide con el importador que indicaste (${titular}). Puede que ese número sea de otro producto o de otro importador: confírmalo antes de usarlo.`,
        );
      }
    }

    // ---- semaforo ----
    const mejorConf = mejor(res.registros, ["confirmada"]);
    const mejorParc = mejor(res.registros, ["parcial"]);
    const requiere = cat.requiereRegistro;
    const prohibido = Boolean(cat.prohibidoPautar);
    const autoridad = cat.autoridad || "INVIMA";
    const via = esCodigo ? "numero" : res.titularConfirmado ? "titular" : "nombre";
    res.viaConfirmacion = via;
    res.baseLegal = cat.baseLegal;

    const poner = (estado, resumen) => {
      res.estado = estado;
      res.semaforo = ESTADOS[estado][0];
      res.resumen = resumen;
    };

    paso += 1;
    avisar("categoria", paso, pasos);

    if (prohibido && cat.prohibicionConfirmada) {
      const tipoTxt = cat.tipoDeclarado || "odontológico";
      poner("PROHIBIDO_PAUTAR", "No se puede pautar según el tipo que declaraste");
      res.motivos.push(
        `Según el tipo que declaraste, ${tipoTxt}, la Resolución 214 de 2022 (artículo 31) prohíbe la publicidad de estos dispositivos y la Circular Externa 008 de 2025 lo confirma: no debe existir ningún tipo de publicidad dirigida al público general. La premisa es tu declaración, no una verificación del producto.`,
      );
      res.motivos.push(
        "Pautarlo no es un problema de registro: es un problema de publicidad. Si en realidad es un kit para el consumidor y no un dispositivo sobre medida, entonces es dispositivo médico y exige registro.",
      );
      if (cat.discrepancia) res.motivos.push(cat.discrepancia);
    } else if (prohibido) {
      poner("PROHIBICION_POR_CONFIRMAR", "Puede ser un producto que no se puede pautar: confírmalo");
      res.motivos.push(
        "El nombre del producto apunta a un dispositivo bucal sobre medida. La Resolución 214 de 2022 (artículo 31) prohíbe expresamente su publicidad y la Circular Externa 008 de 2025 lo confirma: no debe existir ningún tipo de publicidad dirigida al público general.",
      );
      res.motivos.push(
        "Pero esa clasificación sale del nombre, no de un dato del producto: por eso es una advertencia y no una prohibición confirmada. Si es un kit de carillas para el consumidor y no un dispositivo sobre medida, entonces es dispositivo médico y exige registro.",
      );
      if (cat.discrepancia) res.motivos.push(cat.discrepancia);
      res.avisos.push(
        "Confirma con el proveedor si es sobre medida (con prescripción) o un kit de venta libre (con registro). Mientras no lo sepas, no lo pautes.",
      );
    } else if (autoridad !== "INVIMA" && !mejorConf) {
      poner("OTRA_AUTORIDAD", `Lo vigila el ${autoridad}, no el INVIMA`);
      res.motivos.push(
        "El producto es de uso animal: los cosméticos de uso veterinario se registran ante el ICA (Resolución 54 de 2020 y Resolución 1578 de 2022), no ante el INVIMA.",
      );
      res.motivos.push(
        "Que no aparezca en el dataset del INVIMA no dice nada sobre su legalidad: esa verificación hay que hacerla en el ICA.",
      );
      if (cat.discrepancia) res.motivos.push(cat.discrepancia);
    } else if (esCodigo && res.registros.length) {
      resolverPorCodigo(res, { titular, titularDiscrepa, poner });
    } else {
      resolverPorNombre(res, { consulta: norm.crudo, mejorConf, mejorParc, requiere, via, cat, poner });
    }

    // ---- avisos del camino por nombre ----
    if ((res.via === "nombre_confirmada" || res.via === "nombre_candidatos") && res.registros.length) {
      const sinConf = res.registros.filter((r) => r.identidad !== "confirmada");
      if (sinConf.length) {
        res.avisos.push(
          "Ningún candidato tiene coincidencia confirmada: el dataset no trae " +
            "marca ni referencia comercial, así que un nombre de catálogo de " +
            "dropshipping casi nunca coincide palabra por palabra.",
        );
      }
    }

    // ---- motivo principal ----
    let motivo = MOTIVO_POR_ESTADO[res.estado] || "sin_evidencia";
    if (titularDiscrepa && (res.estado === "AVERIGUA" || res.estado === "POR_VENCER")) {
      motivo = "titular";
    }
    res.motivoPrincipal = motivo;

    // ---- atribucion ----
    const actualizacion = await leerActualizacion(http);
    res.atribucion = atribucion(res.fechaConsulta, actualizacion);
    if (actualizacion.error) {
      res.errores.push({
        codigo: actualizacion.error.codigo || CODIGOS.RESPUESTA,
        mensaje: "No se pudo leer la fecha de última actualización del dataset.",
        host: "www.datos.gov.co",
        http: actualizacion.error.http || null,
        reintentable: false,
        sugerencia: null,
        detalle:
          actualizacion.error.detalle ||
          String(actualizacion.error.message || actualizacion.error),
      });
    }

    // Si alguna de las filas vino de cache, el resultado lo dice.
    const fechasCache = [];
    for (const clave of ["codigo", "nombre"]) {
      if (procedencia[clave] === "cache" && res.datosCrudosDe[clave]) {
        fechasCache.push(res.datosCrudosDe[clave]);
      }
    }
    if (fechasCache.length) {
      res.origenResultado = "cache";
      res.cacheGuardadoEn = fechasCache.sort()[0];
    }
    avisar("listo", pasos, pasos);
    return res;
  }

  function resolverPorCodigo(res, { titular, titularDiscrepa, poner }) {
    const r = res.registros[0];
    if (vigenteLimpio(r) && titularDiscrepa) {
      poner("AVERIGUA", "El número existe pero está a nombre de otro importador: confírmalo antes de usarlo");
      res.motivos.push(
        `El registro ${r.registro} está ${r.estado.toLowerCase()}, vence el ${r.fechaVencimiento} y su titular es ${r.titular.replace(/\.$/, "")}; tú indicaste ${titular}. Puede ser el número de otra referencia o de otro importador, y entonces no cubre tu producto.`,
      );
      res.motivos.push(
        "Pide al proveedor el número de registro del producto que vas a vender y compáralo con el titular que aparece en el dataset. Si coincide, el veredicto pasa a verde.",
      );
      return;
    }
    if (vigenteLimpio(r)) {
      poner("CUBIERTO", "Registro verificado y vigente");
      res.motivos.push(
        `El registro ${r.registro} está Vigente, vence el ${r.fechaVencimiento} (${r.diasParaVencer} días) y el titular es ${r.titular.replace(/\.$/, "")}.`,
      );
      res.motivos.push(
        "Confirmado por número de registro: es la única vía que llega a verde. Queda un paso humano: que ese número sea el del producto que vas a vender y no el de una referencia parecida.",
      );
      return;
    }
    if (r.vigente && titularDiscrepa) {
      const dias = r.diasParaVencer;
      if (dias !== null && dias < 0) {
        poner("POR_VENCER", "El número es de otro importador y su fecha ya pasó: confírmalo antes de usarlo");
      } else {
        poner("POR_VENCER", "El número está por vencer y a nombre de otro importador: confírmalo antes de usarlo");
      }
      res.motivos.push(
        `El titular del registro es ${r.titular.replace(/\.$/, "")} y tú indicaste ${titular}. Eso pesa más que la fecha: puede ser el número de otra referencia o de otro importador, y entonces no cubre tu producto.`,
      );
      res.motivos.push(
        "Pide al proveedor el número de registro del producto que vas a vender y compáralo con el titular del dataset. Si es otro número y está vigente, el veredicto cambia.",
      );
      if (dias !== null && dias < 0) {
        res.motivos.push(
          `Detalle secundario: la fecha de vencimiento de ese registro ya pasó (${r.fechaVencimiento}, hace ${-dias} días) y el dataset lo sigue marcando 'Vigente'. No es tu registro y la fecha ya pasó: primero confirma de quién es el número.`,
        );
      } else if (dias !== null && dias <= DIAS_AVISO_VENCIMIENTO) {
        res.motivos.push(
          `Detalle secundario: ese registro vence el ${r.fechaVencimiento} (quedan ${dias} días). No renueves ni tramites nada sobre un registro que no está a tu nombre: primero confirma de quién es el número.`,
        );
      }
      if (r.contradiccion) {
        res.motivos.push(
          `Además, el registro figura Vigente pero ${r.contradiccion}. El dataset puede ir desfasado frente al estado real: confirma en el buscador del INVIMA.`,
        );
      }
      return;
    }
    if (r.vigente && r.diasParaVencer !== null && r.diasParaVencer < 0) {
      poner("POR_VENCER", "El dataset dice 'Vigente' pero la fecha de vencimiento ya pasó");
      res.motivos.push(
        `La fecha de vencimiento ya pasó (${r.fechaVencimiento}, hace ${-r.diasParaVencer} días) y el dataset todavía lo marca 'Vigente'. Es una contradicción del dataset, no una prueba de que el registro siga vigente: confírmalo en el buscador del INVIMA antes de pautar.`,
      );
      return;
    }
    if (r.vigente) {
      poner("POR_VENCER", "Registro vigente pero con algo que revisar");
      if (r.contradiccion) {
        res.motivos.push(
          `El registro figura Vigente pero ${r.contradiccion}. El dataset puede ir desfasado frente al estado real: confirma en el buscador del INVIMA.`,
        );
      }
      if (r.diasParaVencer !== null && r.diasParaVencer <= DIAS_AVISO_VENCIMIENTO) {
        res.motivos.push(
          `Vence el ${r.fechaVencimiento}: quedan ${r.diasParaVencer} días. Si vas a pautar, que el titular tramite la renovación ya.`,
        );
      }
      return;
    }
    if (titularDiscrepa) {
      poner("AVERIGUA", "El número existe pero está a nombre de otro importador y no está vigente: confírmalo antes de usarlo");
      res.motivos.push(
        `El registro ${r.registro} figura '${r.estado}' (vencimiento ${r.fechaVencimiento}) y su titular es ${r.titular.replace(/\.$/, "")}; tú indicaste ${titular}. Un registro no vigente de otra empresa no dice nada sobre tu producto.`,
      );
      res.motivos.push(
        "Pide al proveedor el número de registro del producto que vas a vender: si es otro número y está vigente, el veredicto cambia. Mientras no lo sepas, no lo pautes.",
      );
      return;
    }
    poner("NO_VIGENTE", `Registro ${r.estado.toLowerCase()}`);
    res.motivos.push(
      `El registro ${r.registro} está en estado '${r.estado}' (vencimiento ${r.fechaVencimiento}, titular ${r.titular}). Un registro no vigente no cubre el producto: no se puede pautar.`,
    );
  }

  function resolverPorNombre(res, { consulta, mejorConf, mejorParc, requiere, via, cat, poner }) {
    const soloCodigo = res.tipo === "sin_resultado" && !(res.busqueda?.nombre?.tokens || []).length;
    if (soloCodigo) {
      const canon = res.busqueda?.codigo?.canon || consulta;
      poner("NO_ENCONTRADO", `El código ${canon} no aparece en el dataset del INVIMA`);
      res.motivos.push(motivoNada(res));
      res.motivos.push(
        "Un código que no aparece puede estar mal copiado, ser de otro trámite o ser nuevo y no estar aún en el dataset. Pide el número completo al proveedor y confírmalo en el buscador del INVIMA antes de usarlo.",
      );
      return;
    }
    if (mejorConf && via === "titular") {
      const r = mejorConf;
      poner("AVERIGUA", "El registro parece de tu importador: confirma el número");
      res.motivos.push(
        `El registro ${r.registro} (${(r.producto || "").slice(0, 90)}) está en estado ${r.estado} y su titular coincide con el importador que declaraste: ${r.titular}.`,
      );
      if (!vigenteLimpio(r)) {
        res.motivos.push(
          `Ojo: ese registro vence el ${r.fechaVencimiento} y está en estado ${r.estado}. Aunque fuera el tuyo, ya no cubriría el producto.`,
        );
      }
      res.motivos.push(
        "Pero el titular lo escribiste tú y nadie lo verificó: eso no prueba que ese registro cubra el producto que vas a vender. Pide el número de registro al proveedor y consúltalo. Solo el número llega a verde.",
      );
      return;
    }
    if (mejorConf) {
      const r = mejorConf;
      poner("AVERIGUA", "Solo coincide el nombre: averigua más");
      res.motivos.push(
        `El nombre de la consulta aparece en el registro ${r.registro} (${(r.producto || "").slice(0, 90)}), titular ${r.titular}.`,
      );
      res.motivos.push(
        `Estado del registro candidato: ${r.estado}, vence ${r.fechaVencimiento}. Se muestra aparte a propósito: ese registro no está probado como el de tu producto, así que no convierte el resultado en rojo.`,
      );
      res.motivos.push(
        "Una coincidencia de nombre no prueba que el registro cubra tu producto: el dataset no trae marca en casi ninguna categoría, así que los nombres genéricos coinciden con registros de terceros. Pide el número al proveedor y consúltalo.",
      );
      res.avisos.push(
        "Nunca se afirma que el producto tiene registro cuando solo coincide el nombre. Con el número en la mano la respuesta es definitiva.",
      );
      return;
    }
    if (mejorParc) {
      poner("AVERIGUA", "Candidatos parecidos, ninguno confirmado");
      res.motivos.push(
        `Hay ${res.registros.length} registros parecidos en la categoría (ver candidatos), pero ninguno se puede confirmar como este producto: no coincide el nombre completo, ni la marca, ni la referencia.`,
      );
      if (requiere) {
        res.motivos.push(
          `La categoría ${legible(cat.categoria)} exige registro sanitario. Pide el número al proveedor: sin él no se puede cerrar la verificación.`,
        );
      }
      return;
    }
    if (requiere === true) {
      poner("NO_ENCONTRADO", "No aparece registro para este nombre");
      res.motivos.push(motivoNada(res));
      res.motivos.push(
        `La categoría ${legible(cat.categoria)} exige registro sanitario (señal detectada: '${(cat.senales || []).join(", ") || "por el nombre"}'). Que no aparezca no prueba que no lo tenga: puede estar registrado con otro nombre comercial o a nombre del importador. Pide el número al proveedor; si no lo consigues, no lo pautes.`,
      );
      return;
    }
    if (requiere === false && (cat.ambito || {}).vigilado === false) {
      // Unico verde que no viene de un codigo: la categoria esta en la tabla de
      // ambito y la norma dice que el INVIMA no la vigila.
      const amb = cat.ambito;
      const deDonde =
        {
          dato: "identificada por un dato del registro",
          tipo: "indicada por el usuario con --tipo",
        }[cat.origen] || "identificada por el nombre del producto";
      poner("NO_REQUIERE", "No requiere registro del INVIMA");
      res.motivos.push(
        `No requiere registro: categoría ${legible(cat.categoria)}, ${deDonde}. ${amb.razon || ""}`,
      );
      res.motivos.push(`Fuera del ámbito del INVIMA según ${amb.norma || NORMA_AMBITO}.`);
      if (amb.autoridad && amb.autoridad !== "ninguna autoridad sanitaria") {
        res.motivos.push(`Lo vigila el ${amb.autoridad}.`);
      }
      res.motivos.push("Si tu producto tiene un componente sanitario, verifícalo.");
      return;
    }
    if (requiere === false) {
      poner("AVERIGUA", "Categoría no concluyente: averigua más");
      res.motivos.push(
        `No aparece registro y la categoría estimada es ${legible(cat.categoria)}, que no está en la tabla de ámbito del INVIMA (señal detectada: '${(cat.senales || []).join(", ") || "por el nombre"}').`,
      );
      return;
    }
    poner("AVERIGUA", "Sin registro y sin categoría clara");
    res.motivos.push(motivoNada(res));
    res.motivos.push(
      "El nombre no dice qué tipo de producto es, así que no puedo saber si necesita registro. Si es suplemento, alimento, cosmético, medicamento o dispositivo médico, sí lo necesita: usa --tipo para forzar la categoría (por ejemplo --tipo suplemento).",
    );
  }

  async function leerFilas(clave) {
    if (!clave || !almacenamiento) return null;
    try {
      const caja = await almacenamiento.get(clave);
      const guardado = caja && caja[clave];
      if (!guardado) return null;
      if (guardado.motorVersion !== VERSION) return null;
      const edad = ahora() - new Date(guardado.guardadoEn).getTime();
      if (!(edad >= 0 && edad < guardado.ttlSegundos * 1000)) return null;
      return guardado;
    } catch (_e) {
      return null;
    }
  }

  async function guardarFilas(clave, datos) {
    const guardadoEn = new Date(ahora()).toISOString();
    if (!almacenamiento) return guardadoEn;
    try {
      await almacenamiento.set(clave, {
        ...datos,
        guardadoEn,
        ttlSegundos: Math.round(TTL_FILAS_MS / 1000),
        motorVersion: VERSION,
      });
    } catch (_e) {
      // El cache no interrumpe el veredicto.
    }
    return guardadoEn;
  }

  async function limpiarCache() {
    if (!almacenamiento) return;
    try {
      const claves = await almacenamiento.keys();
      for (const c of claves) {
        if (String(c).startsWith("cache:")) await almacenamiento.remove(c);
      }
    } catch (_e) {
      // Nada que hacer: el popup lo reintenta.
    }
  }

  return { evaluar, normalizarConsulta, limpiarCache, VERSION };
}
