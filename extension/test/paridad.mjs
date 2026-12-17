import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { TIPOS_DOCUMENTADOS, ALIAS_TIPO } from "../claves.js";
import { COLOR_POR_ESTADO } from "../popup-model.js";
import * as motor from "../motor/index.js";
import { aContrato, diferencias, snakeACamel } from "./mapa.mjs";

const AQUI = dirname(fileURLToPath(import.meta.url));
const RAIZ = join(AQUI, "..", "..");
const RUNNER = join(AQUI, "python_runner.py");
const ES_STUB = motor.ES_STUB === true;

const CLAVES_UI32 = [
  "rsynso",
  "producto",
  "titular",
  "estadoregistro",
  "fechavencimiento",
  "fechaexpedicion",
  "grupo",
  "modalidad",
  "usos",
  "expediente",
  "nivelriesgo",
  "nombredireccion",
];

function correr(pedido) {
  return new Promise((resolve, reject) => {
    const hijo = spawn("python3", [RUNNER], { cwd: RAIZ });
    let salida = "";
    let error = "";
    hijo.stdout.on("data", (dato) => {
      salida += dato;
    });
    hijo.stderr.on("data", (dato) => {
      error += dato;
    });
    hijo.on("error", reject);
    hijo.on("close", (codigo) => {
      if (codigo !== 0) {
        reject(new Error(error || salida || `python_runner salió ${codigo}`));
        return;
      }
      try {
        resolve(JSON.parse(salida));
      } catch (fallo) {
        reject(new Error(`JSON inválido del runner: ${fallo.message}\n${salida.slice(0, 400)}`));
      }
    });
    hijo.stdin.write(JSON.stringify(pedido));
    hijo.stdin.end();
  });
}

let grupoACache;
function grupoA() {
  if (!grupoACache) grupoACache = correr({ op: "grupo-a" });
  return grupoACache;
}

export async function compararCaso(caso, evaluar = motor.evaluar) {
  const resultado = await evaluar(caso.consulta, {
    tipo: caso.tipo ?? null,
    titular: caso.titular ?? null,
    alertas: false,
    usarCache: false,
    dobles: caso.dobles,
  });
  return diferencias(aContrato(caso.resultado), resultado);
}

test("el mapeo snake_case → camelCase y las dos exclusiones", () => {
  assert.equal(snakeACamel("fecha_consulta"), "fechaConsulta");
  assert.equal(snakeACamel("dias_para_vencer"), "diasParaVencer");
  assert.equal(snakeACamel("se_busca"), "seBusca");
  assert.equal(snakeACamel("se_busco"), "seBusco");
  assert.equal(snakeACamel("via_confirmacion"), "viaConfirmacion");
  assert.equal(snakeACamel("motivo_principal"), "motivoPrincipal");
  assert.equal(snakeACamel("cache_guardado_en"), "cacheGuardadoEn");
  assert.equal(snakeACamel("alertas_consultadas"), "alertasConsultadas");

  const python = {
    fecha_consulta: "2026-12-17",
    motivo_principal: "sin_evidencia",
    registros: [{ dias_para_vencer: -300, fecha_vencimiento: "2026-02-20" }],
    busqueda: { codigo: { se_busco: false, motivo_salto: "largo" } },
  };
  const camel = aContrato(python);
  assert.equal(camel.fechaConsulta, "2026-12-17");
  assert.equal(camel.registros[0].diasParaVencer, -300);
  assert.equal(camel.busqueda.codigo.seBusco, false);
  assert.equal(camel.alertasConsultadas, false);
  assert.deepEqual(camel.errores, []);

  const js = structuredClone(camel);
  js.motorVersion = "js";
  js.origenResultado = "cache";
  js.cacheGuardadoEn = "2026-12-17T00:00:00.000Z";
  camel.motorVersion = "py";
  camel.origenResultado = "red";
  camel.cacheGuardadoEn = null;
  assert.deepEqual(diferencias(camel, js), []);

  js.semaforo = "rojo";
  camel.semaforo = "amarillo";
  assert.deepEqual(
    diferencias(camel, js).map((item) => item.ruta),
    ["semaforo"],
  );
});

test("compararCaso ignora versión y caché cuando el doble devuelve el mismo Resultado", async () => {
  const python = {
    consulta: "ejemplo",
    semaforo: "amarillo",
    estado: "AVERIGUA",
    resumen: "igual",
    motivos: ["uno"],
    alertas: [],
  };
  const caso = {
    consulta: "ejemplo",
    tipo: null,
    titular: null,
    dobles: { codigo: [], nombre: [], marca: [] },
    resultado: python,
  };
  const evaluar = async () => {
    const vista = aContrato(python);
    vista.motorVersion = "distinto";
    vista.origenResultado = "cache";
    vista.cacheGuardadoEn = "2026-01-01T00:00:00.000Z";
    return vista;
  };
  assert.deepEqual(await compararCaso(caso, evaluar), []);
});

test("el runner fuerza alertas apagadas y devuelve un Resultado", async () => {
  const salida = await correr({
    op: "evaluar",
    consulta: "Cargador 3000 mAh",
    sin_alertas: false,
    dobles: {
      codigo: [{ filas: [], nivel: null, consulta: "rsynso = prueba" }],
      nombre: [{ filas: [], estrategia: "prueba" }],
      marca: [],
    },
  });
  assert.equal(salida.ok, true);
  assert.equal(salida.sin_alertas, true);
  assert.equal(salida.alertas_forzadas_apagadas, true);
  assert.equal(salida.resultado.semaforo, "verde");
  assert.equal(salida.resultado.estado, "NO_REQUIERE");
  assert.deepEqual(salida.resultado.alertas, []);
  assert.equal(aContrato(salida.resultado).alertasConsultadas, false);
});

test("las claves de tipo y los colores coinciden con verificar.py", async () => {
  const salida = await correr({ op: "tipos" });
  assert.deepEqual(salida.documentados, TIPOS_DOCUMENTADOS);
  assert.deepEqual(salida.alias, ALIAS_TIPO);
  assert.deepEqual(
    Object.keys(salida.mapa).sort(),
    [...TIPOS_DOCUMENTADOS, ...ALIAS_TIPO].sort(),
  );
  assert.deepEqual(salida.estados, COLOR_POR_ESTADO);
});

test("grupo A son 94 casos puros, B son 35 y D son 5", async () => {
  const informe = await grupoA();
  assert.equal(informe.ok, true);
  assert.equal(informe.sin_alertas, true);
  assert.equal(informe.alertas_forzadas_apagadas, true);
  assert.equal(informe.grupos.A, 94);
  assert.equal(informe.grupos.B, 35);
  assert.equal(informe.grupos.D, 5);
  assert.equal(informe.grupos["?"], 0);
  assert.equal(informe.ids.B.filter((id) => id.includes("test_cli")).length, 18);
  assert.equal(informe.ids.B.filter((id) => id.includes("test_lote")).length, 17);
  assert.deepEqual(informe.fallaron, []);
  assert.equal(informe.pasaron, 94);
  assert.ok(informe.casos.length > 0);
  for (const caso of informe.casos) {
    assert.equal(caso.sin_alertas, true);
    assert.deepEqual(caso.resultado.alertas, []);
    assert.equal(Object.hasOwn(caso.resultado, "terminos_alertas"), false);
  }
});

test(
  "grupo A compara el Resultado campo a campo con el motor JS",
  { skip: ES_STUB ? "ES_STUB: cambia el export de extension/motor/index.js por el motor de Manuel" : false },
  async () => {
    const informe = await grupoA();
    const fallos = [];
    for (const caso of informe.casos) {
      const diffs = await compararCaso(caso);
      if (diffs.length) {
        fallos.push({ id: `${caso.id}#${caso.n}`, diffs: diffs.slice(0, 8) });
      }
    }
    for (const norma of informe.normalizaciones) {
      const js = motor.normalizarConsulta(norma.consulta);
      const diffs = diferencias(aContrato(norma.resultado), js);
      if (diffs.length) {
        fallos.push({ id: `normalizar ${norma.id}#${norma.n}`, diffs: diffs.slice(0, 8) });
      }
    }
    assert.deepEqual(fallos, []);
  },
);

test("grupo C trae filas crudas de ejemplo de los dos datasets", () => {
  const registros = JSON.parse(readFileSync(join(AQUI, "fixtures", "ui32-p9f2.ejemplo.json"), "utf8"));
  const suplementos = JSON.parse(readFileSync(join(AQUI, "fixtures", "uqkt-7tia.ejemplo.json"), "utf8"));
  assert.ok(Array.isArray(registros) && registros.length >= 1);
  assert.ok(Array.isArray(suplementos) && suplementos.length >= 1);
  for (const clave of CLAVES_UI32) assert.equal(Object.hasOwn(registros[0], clave), true, clave);
  for (const clave of ["registro_sanitario", "marca", "presentacioncomercial", "expediente"]) {
    assert.equal(Object.hasOwn(suplementos[0], clave), true, clave);
  }
});

test(
  "grupo D corre contra la API real si INVIMA_VIVO=1 y el motor no es el stub",
  {
    skip: process.env.INVIMA_VIVO === "1" && !ES_STUB
      ? false
      : "opt-in: INVIMA_VIVO=1 y el motor real enchufado en extension/motor/index.js",
  },
  async () => {
    const consultas = [
      "L-003897 R1",
      "INVIMA 2001C-000002",
      "SD2017-0003989",
      "C 1234",
      "serum vitamina c",
    ];
    const fallos = [];
    for (const consulta of consultas) {
      const salida = await correr({ op: "evaluar", consulta, en_vivo: true });
      const js = await motor.evaluar(consulta, { alertas: false, usarCache: false });
      const diffs = diferencias(aContrato(salida.resultado), js);
      if (diffs.length) fallos.push({ consulta, diffs: diffs.slice(0, 8) });
    }
    assert.deepEqual(fallos, []);
  },
);
