// Grupo A: veredicto por nombre. Port de los casos de nombre de
// tests/test_semaforo_nombre.py, tests/test_decision.py y
// tests/test_veredicto.py.

import { test } from "node:test";
import assert from "node:assert/strict";

import { crearMotor } from "../motor/index.js";
import { fetchDeDataset, fila } from "./arnes.js";

async function evaluar(consulta, opciones = {}, filas = []) {
  const fetchFalso = fetchDeDataset(filas);
  const motor = crearMotor({ fetchImpl: fetchFalso, almacenamiento: null });
  const res = await motor.evaluar(consulta, opciones);
  return { res, consultas: fetchFalso.consultas };
}

const serum = [
  fila({
    rsynso: "NSOC00643-20CO",
    producto: "SERUM VITAMINA C",
    titular: "LUISA CHIMA S.A.S.",
    nombredireccion: "DIRECCIÓN DE COSMÉTICOS",
    grupo: "COSMETICOS",
  }),
];

test("nombre que coincide literal no es verde", async () => {
  const { res } = await evaluar("serum vitamina c", {}, serum);
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "AVERIGUA");
  assert.equal(res.viaConfirmacion, "nombre");
  assert.ok(res.motivos.join(" ").includes("NSOC00643-20CO"));
});

test("ningun nombre generico da verde", async () => {
  for (const nombre of ["shampoo", "eau de parfum", "eye shadow", "bloqueador solar", "crema facial"]) {
    const { res } = await evaluar(nombre, {}, [fila({ producto: nombre.toUpperCase() })]);
    assert.notEqual(res.semaforo, "verde", `${nombre} no puede salir verde por nombre`);
    assert.equal(res.estado, "AVERIGUA", nombre);
  }
});

test("el titular declarado no llega a verde", async () => {
  const { res } = await evaluar("serum vitamina c", { titular: "LUISA CHIMA S.A.S." }, serum);
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "AVERIGUA");
  assert.equal(res.viaConfirmacion, "titular");
  assert.equal(res.titularConfirmado, "LUISA CHIMA S.A.S.");
  assert.ok(res.resumen.includes("confirma el número"));
});

test("sin codigo y sin nombre decide la categoria", async () => {
  const { res } = await evaluar("Creatina 5000mg");
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "NO_ENCONTRADO");
  assert.equal(res.categoria.categoria, "SUPLEMENTO DIETARIO");
});

test("un mueble da verde con razon y norma", async () => {
  const { res } = await evaluar("organizador de cocina");
  assert.equal(res.estado, "NO_REQUIERE");
  assert.equal(res.semaforo, "verde");
  assert.equal(res.categoria.categoria, "MUEBLES Y HOGAR");
  const texto = res.motivos.join(" ");
  assert.ok(texto.includes("Fuera del ámbito del INVIMA según"));
  assert.ok(texto.includes("Ley 9 de 1979"));
});

test("el zapatero es mueble y da verde", async () => {
  const { res } = await evaluar("zapatero de 10 niveles");
  assert.equal(res.estado, "NO_REQUIERE");
  assert.equal(res.categoria.categoria, "MUEBLES Y HOGAR");
});

test("el verde dice de donde sale la categoria", async () => {
  const { res } = await evaluar("organizador de cocina");
  const texto = res.motivos.join(" ");
  assert.ok(texto.includes("identificada por el nombre del producto"));
  assert.ok(texto.includes("Si tu producto tiene un componente sanitario, verifícalo"));
  assert.ok(!texto.includes("dato del registro"));
});

test("categoria dudosa sigue amarilla", async () => {
  const { res } = await evaluar("Lullabites");
  assert.equal(res.estado, "AVERIGUA");
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.categoria.categoria, "DESCONOCIDA");
});

test("carillas por nombre es advertencia, no prohibicion", async () => {
  const { res } = await evaluar("carillas dentales");
  assert.equal(res.estado, "PROHIBICION_POR_CONFIRMAR");
  assert.equal(res.semaforo, "amarillo");
});

test("carillas con tipo odontologico es prohibicion confirmada", async () => {
  const { res } = await evaluar("carillas dentales", { tipo: "odontologico" });
  assert.equal(res.estado, "PROHIBIDO_PAUTAR");
  assert.equal(res.semaforo, "rojo");
  assert.ok(res.motivos[0].includes("Según el tipo que declaraste"));
  assert.ok(res.motivos[0].includes("La premisa es tu declaración"));
});

test("carillas con tipo otro quedan en amarillo con discrepancia", async () => {
  const { res } = await evaluar("carillas dentales", { tipo: "otro" });
  assert.equal(res.estado, "PROHIBICION_POR_CONFIRMAR");
  assert.equal(res.semaforo, "amarillo");
  assert.ok(res.motivos.join(" ").includes("Declaraste"));
});

test("champu de mascotas es otra autoridad", async () => {
  const { res } = await evaluar("champu para mascotas");
  assert.equal(res.estado, "OTRA_AUTORIDAD");
  assert.equal(res.semaforo, "amarillo");
  assert.ok(res.resumen.includes("ICA"));
});

test("champu con tipo cosmetico avisa la discrepancia", async () => {
  const { res } = await evaluar("champu para mascotas", { tipo: "cosmetico" });
  assert.equal(res.semaforo, "amarillo");
  assert.ok(res.motivos.join(" ").includes("Declaraste"));
});

test("una categoria sanitaria nunca da no requiere", async () => {
  for (const nombre of [
    "crema facial", "gomitas para dormir", "rodillera", "bloqueador solar",
    "detergente", "insecticida", "cerveza artesanal", "ibuprofeno", "creatina",
  ]) {
    const { res } = await evaluar(nombre);
    assert.notEqual(res.estado, "NO_REQUIERE", nombre);
    assert.notEqual(res.semaforo, "verde", nombre);
  }
});

test("el codigo gana sobre el nombre y deja el candidato a la vista", async () => {
  // El nombre del codigo tambien coincide con el registro: gana el codigo y el
  // candidato queda a la vista, con su aviso.
  const filas = [fila({ rsynso: "INVIMA 2022DM-0026318", producto: "INVIMA 2022DM" })];
  const { res } = await evaluar("INVIMA 2022DM-0026318", {}, filas);
  assert.equal(res.tipo, "registro");
  assert.equal(res.via, "codigo");
  assert.equal(res.registros.length, 1);
  assert.equal(res.candidatosPorNombre.length, 1);
  assert.ok(res.avisos.some((a) => a.includes("El nombre también coincide con el registro")));
});

test("un nombre largo no consulta el lado codigo", async () => {
  const { consultas } = await evaluar("rodillera con soporte metalico ref 3129");
  assert.equal(consultas.filter((c) => c.$where && c.$where.includes("rsynso")).length, 0);
});

test("una referencia sin codigo es amarillo", async () => {
  const { res } = await evaluar("REF 3129");
  assert.equal(res.semaforo, "amarillo");
  assert.equal(res.estado, "NO_ENCONTRADO");
});

test("los candidatos descartables se cuentan aparte", async () => {
  const filas = [fila({ rsynso: "NSOC1-20CO", producto: "PAQUETE DE CUBIERTA PARA SONDA" })];
  const { res } = await evaluar("zapato de cuero", {}, filas);
  assert.equal(res.estado, "NO_REQUIERE");
  assert.ok(res.descartados, "el candidato que no comparte nada se descarta");
  assert.equal(res.descartados.total, 1);
});
