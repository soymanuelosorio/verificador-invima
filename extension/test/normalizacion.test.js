// Grupo A: normalizacion de la consulta. Port de tests/test_normalizacion.py.
// Sin red: solo funciones puras.

import { test } from "node:test";
import assert from "node:assert/strict";

import { MAX_LARGO_CODIGO } from "../motor/constantes.js";
import { normalizarConsulta, partirCodigo } from "../motor/normalizar.js";

const canon = (texto) => {
  const c = normalizarConsulta(texto).codigo;
  return [c.base, c.revision];
};

test("partirCodigo: sin revision", () => {
  assert.deepEqual(partirCodigo("SD20170003989"), ["SD20170003989", null]);
});

test("partirCodigo: con revision", () => {
  assert.deepEqual(partirCodigo("SD20170003989R1"), ["SD20170003989", 1]);
  assert.deepEqual(partirCodigo("L000648R1"), ["L000648", 1]);
  assert.deepEqual(partirCodigo("2023M0013758R2"), ["2023M0013758", 2]);
});

test("partirCodigo: revision sin ceros", () => {
  assert.deepEqual(partirCodigo("L000532R02"), ["L000532", 2]);
});

test("partirCodigo: no confunde revision con codigo", () => {
  assert.deepEqual(partirCodigo("NSOC7593416CO"), ["NSOC7593416CO", null]);
  assert.deepEqual(partirCodigo("RSA0021382016"), ["RSA0021382016", null]);
  assert.deepEqual(partirCodigo("R2"), ["R2", null]);
  assert.deepEqual(partirCodigo(""), [null, null]);
});

test("normalizar: las formas del mismo codigo son iguales", () => {
  for (const texto of ["C 1234", "C-1234", "C1234", "c.1234", " C  1234 ", "INVIMA C 1234"]) {
    assert.deepEqual(canon(texto), ["C1234", null], texto);
  }
});

test("normalizar: codigo con espacio interno", () => {
  assert.deepEqual(canon("L-003897 R1"), ["L003897", 1]);
  assert.deepEqual(canon("L 003897"), ["L003897", null]);
  assert.deepEqual(canon("L- 000648 R-1"), ["L000648", 1]);
  assert.deepEqual(canon("L- 000532 R2"), ["L000532", 2]);
});

test("normalizar: prefijo INVIMA opcional", () => {
  assert.deepEqual(canon("INVIMA 2001C-000002"), ["2001C000002", null]);
  assert.deepEqual(canon("2001C-000002"), ["2001C000002", null]);
  assert.deepEqual(canon("INVIMA 2022DM-0026318"), ["2022DM0026318", null]);
  assert.deepEqual(canon("INVIMA C - 033768"), ["C033768", null]);
});

test("normalizar: ceros a la izquierda se conservan", () => {
  assert.notDeepEqual(canon("C 033768"), canon("C 33768"));
});

test("normalizar: nombres no se destrozan", () => {
  assert.deepEqual(canon("Creatina 5000mg"), ["CREATINA5000MG", null]);
  assert.deepEqual(canon("Cargador 3000 mAh"), ["CARGADOR3000MAH", null]);
  assert.deepEqual(canon("REF 3129"), ["REF3129", null]);
});

test("normalizar: codigo largo no se busca", () => {
  const n = normalizarConsulta("rodillera con soporte metalico ref 3129");
  assert.equal(n.codigo.seBusca, false);
  assert.match(n.codigo.motivoSalto, /mide/);
});

test("normalizar: codigo corto si se busca", () => {
  assert.equal(normalizarConsulta("Echo Free").codigo.seBusca, true);
});

test("normalizar: limite de largo", () => {
  assert.equal(MAX_LARGO_CODIGO, 25);
  const justo = "A".repeat(MAX_LARGO_CODIGO - 4) + "1234";
  assert.equal(normalizarConsulta(justo).codigo.seBusca, true);
  const largo = "A".repeat(MAX_LARGO_CODIGO - 3) + "1234";
  assert.equal(normalizarConsulta(largo).codigo.seBusca, false);
});

test("normalizar: tokens de nombre sin cambios", () => {
  const n = normalizarConsulta("Creatina 5000mg");
  assert.deepEqual(n.nombre.tokens, ["creatina", "5000mg"]);
  assert.deepEqual(normalizarConsulta("C 1234").nombre.tokens, []);
  assert.deepEqual(normalizarConsulta("REF 3129").nombre.tokens, []);
});

test("normalizar: acentos", () => {
  assert.deepEqual(canon("Colágeno 10000 mg"), ["COLAGENO10000MG", null]);
  assert.deepEqual(canon("Jabón de tocador"), ["JABONDETOCADOR", null]);
});
