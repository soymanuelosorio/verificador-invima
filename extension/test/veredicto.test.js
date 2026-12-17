// Grupo A: veredicto por numero de registro. Port de los casos de
// tests/test_veredicto.py y tests/test_decision.py que caen en este camino.

import { test } from "node:test";
import assert from "node:assert/strict";

import { crearMotor } from "../motor/index.js";
import { AMBITO_INVIMA, BASE_LEGAL, DIRECCION_A_CATEGORIA, ESTADOS } from "../motor/constantes.js";
import { fecha, fetchDeDataset, fila } from "./arnes.js";

async function evaluar(consulta, opciones = {}, filas = []) {
  const fetchFalso = fetchDeDataset(filas);
  const motor = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null });
  const res = await motor.evaluar(consulta, opciones);
  return { res, consultas: fetchFalso.consultas };
}

test("numero vigente es verde", async () => {
  const { res } = await evaluar("INVIMA 2022DM-0026318", {}, [fila({ rsynso: "INVIMA 2022DM-0026318" })]);
  assert.equal(res.semaforo, "verde");
  assert.equal(res.estado, "CUBIERTO");
  assert.equal(res.viaConfirmacion, "numero");
});

test("numero vencido es rojo", async () => {
  const { res } = await evaluar("INVIMA 2015DM-0012731", {}, [
    fila({ rsynso: "INVIMA 2015DM-0012731", estadoregistro: "Vencido", fechavencimiento: fecha(-300) }),
  ]);
  assert.equal(res.semaforo, "rojo");
  assert.equal(res.estado, "NO_VIGENTE");
});

test("codigo que no existe es amarillo", async () => {
  const { res } = await evaluar("C-1234");
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "NO_ENCONTRADO");
});

test("el codigo se busca normalizado", async () => {
  const { consultas } = await evaluar("L-003897 R1", {}, [
    fila({ rsynso: "L-003897 R1", estadoregistro: "Vencido", fechavencimiento: fecha(-300) }),
  ]);
  assert.match(consultas[0].$where, /L003897R1/);
});

test("otra revision marca aviso", async () => {
  const { res } = await evaluar("L 000532 R1", {}, [fila({ rsynso: "L- 000532 R2" })]);
  assert.equal(res.via, "codigo_otra_revision");
  assert.ok(res.avisos.some((a) => a.toLowerCase().includes("revisi")), res.avisos.join(" | "));
});

test("numero con titular que no coincide no da verde", async () => {
  const { res } = await evaluar(
    "INVIMA 2022DM-0026318",
    { titular: "OTRO IMPORTADOR LTDA" },
    [fila({ rsynso: "INVIMA 2022DM-0026318", titular: "MEDI VARIC PRODUCTS S.A.S." })],
  );
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "AVERIGUA");
  assert.ok(res.avisos.some((a) => a.includes("no coincide con el importador")));
  const texto = res.motivos.join(" ");
  assert.ok(texto.includes("INVIMA 2022DM-0026318"));
  assert.ok(texto.includes("MEDI VARIC PRODUCTS S.A.S"));
  assert.ok(texto.includes("OTRO IMPORTADOR LTDA"));
  assert.ok(texto.includes("pasa a verde"));
});

test("numero vencido con titular que no coincide es amarillo", async () => {
  const { res } = await evaluar(
    "INVIMA 2015DM-0012731",
    { titular: "OTRO IMPORTADOR LTDA" },
    [
      fila({
        rsynso: "INVIMA 2015DM-0012731",
        titular: "OTRA EMPRESA S.A.S.",
        estadoregistro: "Vencido",
        fechavencimiento: fecha(-300),
      }),
    ],
  );
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "AVERIGUA");
  const texto = res.motivos.join(" ");
  assert.ok(texto.includes("INVIMA 2015DM-0012731"));
  assert.ok(texto.includes("Vencido"));
  assert.ok(texto.includes("OTRO IMPORTADOR LTDA"));
  assert.ok(texto.includes("no dice nada sobre tu producto"));
  assert.ok(res.motivos[0].includes("tú indicaste"));
  assert.ok(res.motivos[0].includes("OTRA EMPRESA S.A.S"));
  assert.ok(!texto.includes("renovación"));
  assert.ok(!texto.includes("renueves"));
});

test("por vencer con titular distinto: la discrepancia manda", async () => {
  const { res } = await evaluar(
    "INVIMA 2022DM-0026318",
    { titular: "OTRO IMPORTADOR LTDA" },
    [
      fila({
        rsynso: "INVIMA 2022DM-0026318",
        titular: "MEDI VARIC PRODUCTS S.A.S.",
        fechavencimiento: fecha(30),
      }),
    ],
  );
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "POR_VENCER");
  assert.ok(res.motivos[0].includes("otro importador"));
  assert.ok(res.motivos[0].includes("OTRO IMPORTADOR LTDA"));
  assert.ok(res.motivos[0].includes("MEDI VARIC PRODUCTS S.A.S"));
  const texto = res.motivos.join(" ");
  assert.ok(!texto.includes("renovación"));
  assert.ok(texto.includes("Detalle secundario"));
});

test("por vencer con titular que coincide si recomienda renovar", async () => {
  const { res } = await evaluar(
    "INVIMA 2022DM-0026318",
    { titular: "MEDI VARIC PRODUCTS S.A.S." },
    [
      fila({
        rsynso: "INVIMA 2022DM-0026318",
        titular: "MEDI VARIC PRODUCTS S.A.S.",
        fechavencimiento: fecha(30),
      }),
    ],
  );
  assert.equal(res.estado, "POR_VENCER");
  assert.ok(res.motivos.join(" ").includes("renovación"));
});

test("vigente con fecha pasada muestra la contradiccion", async () => {
  const { res } = await evaluar("INVIMA 2022DM-0026318", {}, [
    fila({ rsynso: "INVIMA 2022DM-0026318", estadoregistro: "Vigente", fechavencimiento: fecha(-300) }),
  ]);
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "POR_VENCER");
  assert.ok(res.resumen.includes("ya pasó"));
  assert.ok(!res.resumen.toLowerCase().includes("por vencer"));
  const texto = res.motivos.join(" ");
  assert.ok(texto.includes("hace 300 días"));
  assert.ok(texto.includes("contradicción del dataset"));
  assert.ok(!texto.includes("-300"));
  assert.ok(!texto.toLowerCase().includes("por vencer"));
  assert.ok(!texto.includes("renovación"));
});

test("fecha pasada con titular distinto no dice por vencer", async () => {
  const { res } = await evaluar(
    "INVIMA 2022DM-0026318",
    { titular: "OTRO IMPORTADOR LTDA" },
    [
      fila({
        rsynso: "INVIMA 2022DM-0026318",
        titular: "MEDI VARIC PRODUCTS S.A.S.",
        fechavencimiento: fecha(-300),
      }),
    ],
  );
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "POR_VENCER");
  assert.ok(!res.resumen.toLowerCase().includes("por vencer"));
  assert.ok(res.resumen.includes("ya pasó"));
  const texto = res.motivos.join(" ");
  assert.ok(texto.includes("hace 300 días"));
  assert.ok(!texto.includes("-300"));
  assert.ok(!texto.includes("renovación"));
});

test("numero vencido con titular que coincide es rojo", async () => {
  const { res } = await evaluar(
    "INVIMA 2015DM-0012731",
    { titular: "MEDI VARIC PRODUCTS S.A.S." },
    [
      fila({
        rsynso: "INVIMA 2015DM-0012731",
        titular: "MEDI VARIC PRODUCTS S.A.S.",
        estadoregistro: "Vencido",
        fechavencimiento: fecha(-300),
      }),
    ],
  );
  assert.equal(res.semaforo, "rojo");
  assert.equal(res.estado, "NO_VIGENTE");
});

test("numero con titular que coincide da verde", async () => {
  const { res } = await evaluar(
    "INVIMA 2022DM-0026318",
    { titular: "MEDI VARIC PRODUCTS S.A.S." },
    [fila({ rsynso: "INVIMA 2022DM-0026318", titular: "MEDI VARIC PRODUCTS S.A.S." })],
  );
  assert.equal(res.semaforo, "verde");
  assert.equal(res.estado, "CUBIERTO");
  assert.ok(!res.avisos.some((a) => a.includes("no coincide con el importador")));
});

test("numero que vence pronto es amarillo", async () => {
  const { res } = await evaluar("INVIMA 2022DM-0026318", {}, [
    fila({ rsynso: "INVIMA 2022DM-0026318", fechavencimiento: fecha(30) }),
  ]);
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "POR_VENCER");
});

test("motivo principal: titular distinto en los tres caminos", async () => {
  const casos = [
    { vence: fecha(1500), esperado: "AVERIGUA" },
    { vence: fecha(30), esperado: "POR_VENCER" },
    { vence: fecha(-300), esperado: "AVERIGUA" },
  ];
  for (const c of casos) {
    const { res } = await evaluar(
      "INVIMA 2022DM-0026318",
      { titular: "OTRO IMPORTADOR LTDA" },
      [
        fila({
          rsynso: "INVIMA 2022DM-0026318",
          titular: "MEDI VARIC PRODUCTS S.A.S.",
          fechavencimiento: c.vence,
        }),
      ],
    );
    assert.equal(res.motivoPrincipal, "titular", c.vence);
    assert.ok(["AVERIGUA", "POR_VENCER"].includes(res.estado));
  }
});

test("motivo principal sin titular es el de siempre", async () => {
  const uno = await evaluar("INVIMA 2022DM-0026318", {}, [fila({ rsynso: "INVIMA 2022DM-0026318" })]);
  assert.equal(uno.res.motivoPrincipal, "registro");

  const dos = await evaluar("INVIMA 2022DM-0026318", {}, [
    fila({ rsynso: "INVIMA 2022DM-0026318", fechavencimiento: fecha(30) }),
  ]);
  assert.equal(dos.res.motivoPrincipal, "vencimiento");

  const tres = await evaluar("INVIMA 2015DM-0012731", {}, [
    fila({ rsynso: "INVIMA 2015DM-0012731", estadoregistro: "Vencido", fechavencimiento: fecha(-300) }),
  ]);
  assert.equal(tres.res.motivoPrincipal, "vencimiento");

  const cuatro = await evaluar("C-1234");
  assert.equal(cuatro.res.motivoPrincipal, "sin_registro");
});

test("la categoria sale del dato del registro, no de adivinar", async () => {
  const { res } = await evaluar("INVIMA 2022DM-0026318", {}, [
    fila({
      rsynso: "INVIMA 2022DM-0026318",
      grupo: "MEDICO QUIRURGICOS",
      nombredireccion: "DIRECCIÓN DE DISPOSITIVOS MÉDICOS",
    }),
  ]);
  assert.equal(res.categoria.origen, "dato");
  assert.equal(res.categoria.categoria, "DISPOSITIVO MEDICO");
  assert.equal(res.categoria.requiereRegistro, true);
});

test("el tipo declarado no limpia una prohibicion", async () => {
  const { res } = await evaluar("C-1234", { tipo: "odontologico" });
  assert.equal(res.semaforo, "rojo");
  assert.equal(res.estado, "PROHIBIDO_PAUTAR");
  assert.ok(res.motivos.join(" ").includes("Según el tipo que declaraste"));
});

test("un producto de uso animal va a otra autoridad", async () => {
  const { res } = await evaluar("C-1234", { tipo: "veterinario" });
  assert.equal(res.estado, "OTRA_AUTORIDAD");
  assert.equal(res.semaforo, "amarillo");
  assert.ok(res.resumen.includes("ICA"));
});

test("el resultado trae los campos del contrato", async () => {
  const { res } = await evaluar("INVIMA 2022DM-0026318", {}, [fila({ rsynso: "INVIMA 2022DM-0026318" })]);
  for (const campo of [
    "consulta", "fechaConsulta", "motorVersion", "tipo", "via", "viaConfirmacion",
    "semaforo", "estado", "motivoPrincipal", "resumen", "motivos", "avisos",
    "registros", "categoria", "baseLegal", "alertas", "alertasConsultadas",
    "fuentes", "normalizado", "busqueda", "terminosBusqueda", "estrategiaBusqueda",
    "consultasApi", "origenResultado", "cacheGuardadoEn", "errores", "atribucion",
  ]) {
    assert.ok(campo in res, `falta ${campo}`);
  }
  assert.equal(res.semaforo, "verde");
  assert.equal(res.estado, "CUBIERTO");
});

test("invariantes: todo estado tiene color valido y solo dos son verdes", () => {
  const validos = new Set(["verde", "amarillo", "rojo"]);
  for (const [estado, [color]] of Object.entries(ESTADOS)) {
    assert.ok(validos.has(color), estado);
  }
  const verdes = Object.entries(ESTADOS).filter(([, [color]]) => color === "verde").map(([e]) => e);
  assert.deepEqual(verdes.sort(), ["CUBIERTO", "NO_REQUIERE"]);
});

test("invariantes: toda categoria no vigilada tiene razon y norma", () => {
  for (const [nombre, amb] of Object.entries(AMBITO_INVIMA)) {
    if (amb.vigilado) continue;
    assert.ok(amb.razon, nombre);
    const base = BASE_LEGAL[nombre];
    assert.ok(base && base.norma, nombre);
  }
});

test("invariantes: toda categoria tiene base legal y toda direccion mapea", () => {
  for (const nombre of Object.keys(AMBITO_INVIMA)) {
    assert.ok(BASE_LEGAL[nombre], nombre);
  }
  for (const [direccion, clave] of Object.entries(DIRECCION_A_CATEGORIA)) {
    assert.ok(clave, direccion);
    assert.ok(BASE_LEGAL[clave], `${direccion} -> ${clave}`);
  }
});
