// Grupo A: consulta por codigo. Port de tests/test_busqueda_codigo.py.
// Sin red: formas de la consulta y clasificacion de filas.

import { test } from "node:test";
import assert from "node:assert/strict";

import { EXPR_CANON } from "../motor/constantes.js";
import {
  clasificarCodigo,
  formasCodigo,
  whereCodigoExacto,
  whereCodigoPrefijo,
} from "../motor/codigo.js";
import { normalizarConsulta } from "../motor/normalizar.js";

const cod = (texto) => normalizarConsulta(texto).codigo;

test("formas: sin revision, dos formas", () => {
  assert.deepEqual(formasCodigo(cod("SD2017-0003989")), [
    "SD20170003989",
    "INVIMASD20170003989",
  ]);
});

test("formas: con revision, cuatro formas", () => {
  assert.deepEqual(formasCodigo(cod("L-003897 R1")), [
    "L003897R1",
    "INVIMAL003897R1",
    "L003897",
    "INVIMAL003897",
  ]);
});

test("where exacto usa el canon normalizado", () => {
  const w = whereCodigoExacto(cod("C 1234"));
  assert.equal(w, `${EXPR_CANON} = 'C1234' or ${EXPR_CANON} = 'INVIMAC1234'`);
});

test("where prefijo", () => {
  const w = whereCodigoPrefijo(cod("L 003897"));
  assert.equal(w, `${EXPR_CANON} like 'L003897%' or ${EXPR_CANON} like 'INVIMAL003897%'`);
});

test("where no lleva separadores del usuario", () => {
  for (const texto of ["C 1234", "C-1234", "INVIMA C - 033768", "L-003897 R1"]) {
    const w = whereCodigoExacto(cod(texto));
    for (const f of formasCodigo(cod(texto))) assert.ok(w.includes(f), f);
    assert.ok(!w.split("'")[1].includes(" "), w);
  }
});

test("clasificar: exacta ignora separadores del dataset", () => {
  const { exactas, otras } = clasificarCodigo(
    [{ rsynso: "INVIMA 2001C-000002" }],
    cod("2001C 000002"),
  );
  assert.equal(exactas.length, 1);
  assert.deepEqual(otras, []);
});

test("clasificar: codigo con espacio interno", () => {
  const { exactas, otras } = clasificarCodigo([{ rsynso: "L-003897 R1" }], cod("L-003897 R1"));
  assert.equal(exactas.length, 1);
  assert.deepEqual(otras, []);
});

test("clasificar: otra revision", () => {
  const { exactas, otras } = clasificarCodigo([{ rsynso: "L- 000532 R2" }], cod("L 000532 R1"));
  assert.deepEqual(exactas, []);
  assert.equal(otras.length, 1);
});

test("clasificar: sin revision encuentra la revision registrada", () => {
  const { exactas, otras } = clasificarCodigo([{ rsynso: "L- 000532 R2" }], cod("L 000532"));
  assert.equal(exactas.length, 1);
  assert.deepEqual(otras, []);
});

test("clasificar: descarta codigos que solo comparten prefijo", () => {
  const filas = [{ rsynso: "INVIMA 2011L-0005322" }, { rsynso: "NSOC12343-22CO" }];
  const { exactas, otras } = clasificarCodigo(filas, cod("L 000532"));
  assert.deepEqual([exactas, otras], [[], []]);
});

test("clasificar: no confunde C1234 con NSOC12343", () => {
  const { exactas, otras } = clasificarCodigo([{ rsynso: "NSOC12343-22CO" }], cod("C 1234"));
  assert.deepEqual([exactas, otras], [[], []]);
});
