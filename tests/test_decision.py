# -*- coding: utf-8 -*-
"""Decision: que via gana y que semaforo sale. Sin red (mock de las dos busquedas)."""
import unittest
from unittest import mock

import verificar


def fila(rsynso, estado="Vigente", vence="2099-01-01T00:00:00.000",
         producto="PRODUCTO DE PRUEBA", titular="TITULAR S.A.S", grupo="COSMETICOS"):
    return {"rsynso": rsynso, "producto": producto, "titular": titular,
            "estadoregistro": estado, "fechavencimiento": vence,
            "fechaexpedicion": "2020-01-01T00:00:00.000", "grupo": grupo,
            "modalidad": "", "usos": "", "expediente": "1", "nivelriesgo": ""}


class TestDecision(unittest.TestCase):
    def correr(self, consulta, filas_cod=(), nivel=None, filas_nom=(), estrategia="sin tokens"):
        with mock.patch("verificar.buscar_por_codigo",
                        return_value=(list(filas_cod), nivel, "rsynso = x")) as bc, \
             mock.patch("verificar.buscar_por_nombre",
                        return_value=(list(filas_nom), estrategia)) as bn:
            res = verificar.evaluar(consulta, sin_alertas=True)
        return res, bc, bn

    # --- codigo encontrado: gana siempre ---
    def test_codigo_vigente_es_verde(self):
        res, bc, bn = self.correr("SD2017-0003989", filas_cod=[fila("SD2017-0003989")], nivel="exacta")
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("registro", "codigo", "verde"))
        self.assertEqual(bc.call_args[0][0]["base"], "SD20170003989")

    def test_codigo_vencido_es_rojo(self):
        res, _, _ = self.correr("INVIMA 2001C-000002",
                                filas_cod=[fila("INVIMA 2001C-000002", "Vencido", "2020-01-01T00:00:00.000")],
                                nivel="exacta")
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("registro", "codigo", "rojo"))

    def test_codigo_con_espacio_interno(self):
        res, bc, _ = self.correr("L-003897 R1",
                                 filas_cod=[fila("L-003897 R1", "Vencido", "2020-01-01T00:00:00.000")],
                                 nivel="exacta")
        cod = bc.call_args[0][0]
        self.assertEqual((cod["base"], cod["revision"]), ("L003897", 1))
        self.assertEqual(res["semaforo"], "rojo")

    def test_nivel_exacto_sin_filas_no_lanza_index_error(self):
        res, _, _ = self.correr("SD2017-0003989", filas_cod=[], nivel="exacta")
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("registro", "codigo", "amarillo"))
        self.assertEqual(res["estado"], "AVERIGUA")
        self.assertEqual(res["registros"], [])
        self.assertIn("coincidencia exacta", res["resumen"])

    def test_otra_revision_marca_aviso(self):
        res, _, _ = self.correr("L 000532 R1", filas_cod=[fila("L- 000532 R2")], nivel="otra_revision")
        self.assertEqual(res["via"], "codigo_otra_revision")
        self.assertTrue(any("revisi" in a.lower() for a in res["avisos"]))

    # --- codigo no encontrado: decide el nombre ---
    def test_sin_codigo_y_sin_nombre_usa_la_categoria(self):
        res, bc, bn = self.correr("Creatina 5000mg")
        self.assertEqual(bc.call_args[0][0]["base"], "CREATINA5000MG")
        self.assertEqual(bn.call_args[0][1], ["creatina", "5000mg"])
        # No aparecer no es evidencia de nada: amarillo, no rojo. La categoria
        # exige registro, pero la ausencia no prueba que no lo tenga.
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("sin_resultado", "ninguna", "amarillo"))
        self.assertEqual(res["estado"], "NO_ENCONTRADO")
        self.assertEqual(res["categoria"]["categoria"], "SUPLEMENTO DIETARIO")

    def test_cargador_no_regulado_es_verde(self):
        # "No requiere registro" es verde cuando la categoria esta en la tabla de
        # ambito del INVIMA, y la salida muestra la razon y la norma.
        res, bc, _ = self.correr("Cargador 3000 mAh")
        self.assertEqual(bc.call_args[0][0]["base"], "CARGADOR3000MAH")
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("sin_resultado", "ninguna", "verde"))
        self.assertEqual(res["estado"], "NO_REQUIERE")
        self.assertEqual(res["categoria"]["categoria"], "ELECTRONICA DE CONSUMO")
        self.assertTrue(any("Fuera del ámbito del INVIMA según" in m
                            for m in res["motivos"]))
        self.assertTrue(any("identificada por el nombre del producto" in m
                            for m in res["motivos"]))

    def test_consulta_solo_codigo_inexistente_es_amarillo(self):
        res, bc, bn = self.correr("C 1234")
        self.assertEqual(bc.call_args[0][0]["base"], "C1234")
        bn.assert_not_called()          # sin tokens de nombre, no se busca por nombre
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("sin_resultado", "ninguna", "amarillo"))

    def test_las_tres_formas_de_c1234_son_la_misma_consulta(self):
        bases = set()
        for texto in ("C 1234", "C-1234", "C1234"):
            res, bc, _ = self.correr(texto)
            bases.add(bc.call_args[0][0]["base"])
            self.assertEqual(res["via"], "ninguna")
        self.assertEqual(bases, {"C1234"})

    def test_referencia_sin_codigo_es_amarillo(self):
        res, bc, bn = self.correr("REF 3129")
        self.assertEqual(bc.call_args[0][0]["base"], "REF3129")
        bn.assert_not_called()
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("sin_resultado", "ninguna", "amarillo"))

    def test_codigo_largo_no_consulta_el_lado_codigo(self):
        res, bc, bn = self.correr("rodillera con soporte metalico ref 3129")
        bc.assert_not_called()
        self.assertTrue(bn.called)

    # --- aparece en ambos ---
    def test_codigo_y_nombre_gana_el_codigo(self):
        res, _, _ = self.correr(
            "C 1234 rodillera",
            filas_cod=[fila("C-1234")], nivel="exacta",
            filas_nom=[fila("C-1234", producto="RODILLERA ABIERTA")])
        self.assertEqual((res["tipo"], res["via"]), ("registro", "codigo"))
        self.assertEqual(len(res["registros"]), 1)   # no se mezclan los candidatos
        self.assertTrue(res["candidatos_por_nombre"])


if __name__ == "__main__":
    unittest.main()
