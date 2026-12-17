// Paridad contra el Python: las mismas respuestas guardadas, el mismo Resultado.
//
// Grupo C del contrato. Cada caso corre el motor contra las respuestas que el
// Python recibio y compara campo por campo, con las exclusiones declaradas:
// los campos nuevos del contrato y lo que depende de la busqueda por nombre
// (etapa dos), que en el Python se consulta en la misma pasada y solo agrega
// informacion, nunca cambia un veredicto.

import { test } from "node:test";
import assert from "node:assert/strict";

import { crearMotor } from "../motor/index.js";
import {
  casosDeParidad,
  comparar,
  exclusionesDe,
  fetchDeFixture,
  traducir,
} from "./arnes.js";

const casos = casosDeParidad();

test("hay fixtures de paridad guardados", () => {
  assert.ok(casos.length >= 8, `solo ${casos.length} casos`);
});

for (const caso of casos) {
  test(`paridad con el Python: ${caso.caso}`, async () => {
    const motor = crearMotor({ fetchImpl: fetchDeFixture(caso), almacenamiento: null });
    const obtenido = await motor.evaluar(caso.consulta, {
      tipo: caso.opciones.tipo ?? null,
      titular: caso.opciones.titular ?? null,
    });
    const esperado = traducir(caso.esperado);
    const fuera = exclusionesDe(caso.esperado);
    const diferencias = comparar(esperado, obtenido, fuera);
    assert.deepEqual(diferencias, [], `\n${diferencias.join("\n")}`);
  });
}
