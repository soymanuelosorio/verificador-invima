# -*- coding: utf-8 -*-
"""
Semaforo cuando la coincidencia es por nombre y no por codigo. Sin red (mock).

Un nombre no es una prueba: el registro puede ser de otro producto o de otra
empresa. Verde solo con el codigo verificado; una coincidencia de nombre, aunque
sea exacta, queda en amarillo.
"""
import os
import unittest
from unittest import mock

import verificar


def fila(rsynso, producto, titular, estado="Vigente",
         vence="2099-01-01T00:00:00.000", grupo="COSMETICOS"):
    return {"rsynso": rsynso, "producto": producto, "titular": titular,
            "estadoregistro": estado, "fechavencimiento": vence,
            "fechaexpedicion": "2020-01-01T00:00:00.000", "grupo": grupo,
            "modalidad": "", "usos": "", "expediente": "1", "nivelriesgo": ""}


class TestNombreNoDaVerde(unittest.TestCase):
    def correr(self, consulta, filas_cod=(), nivel=None, filas_nom=(),
               estrategia="texto completo (serum)"):
        with mock.patch("verificar.buscar_por_codigo",
                        return_value=(list(filas_cod), nivel, "rsynso = x")), \
             mock.patch("verificar.buscar_por_nombre",
                        return_value=(list(filas_nom), estrategia)):
            return verificar.evaluar(consulta, sin_alertas=True)

    def test_serum_vitamina_c_no_da_verde(self):
        """Caso real del 2026-12-16: 'serum vitamina c' confirmaba por frase
        literal un registro de otra empresa (NSOC05381-21CO, GRUPO ESTETICO
        CB S.A.S.) y respondia VERDE."""
        res = self.correr("serum vitamina c", filas_nom=[
            fila("NSOC05381-21CO", "SERUM VITAMINA C", "GRUPO ESTETICO CB S.A.S.")])
        self.assertEqual((res["tipo"], res["via"]), ("nombre", "nombre_confirmada"))
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "AVERIGUA")
        self.assertEqual(res["via_confirmacion"], "nombre")
        texto = " ".join(res["motivos"])
        self.assertNotIn("El producto coincide con el registro", texto)
        self.assertTrue(any("número" in m for m in res["motivos"]))
        # El estado del registro candidato se muestra aparte, no como veredicto.
        self.assertTrue(any(m.startswith("Estado del registro candidato")
                            for m in res["motivos"]))

    def test_nombres_genericos_de_cosmetico_no_dan_verde(self):
        casos = (("serum vitamina c", "SERUM VITAMINA C"),
                 ("crema facial", "CREMA FACIAL"),
                 ("agua micelar", "AGUA MICELAR"))
        for consulta, producto in casos:
            res = self.correr(consulta, filas_nom=[
                fila("NSOC05381-21CO", producto, "OTRA EMPRESA S.A.S.")])
            self.assertEqual(res["via"], "nombre_confirmada", consulta)
            self.assertNotEqual(res["semaforo"], "verde", consulta)

    def test_nombre_confirmado_no_vigente_no_da_verde(self):
        res = self.correr("serum vitamina c", filas_nom=[
            fila("NSOC05381-21CO", "SERUM VITAMINA C", "OTRA EMPRESA S.A.S.",
                 estado="Vencido", vence="2020-01-01T00:00:00.000")])
        self.assertNotEqual(res["semaforo"], "verde")

    def test_codigo_verificado_sigue_dando_verde(self):
        res = self.correr("SD2017-0003989", filas_cod=[
            fila("SD2017-0003989", "BIOTINA + ZINC", "SOLARVIT COLOMBIA S.A.S.")],
            nivel="exacta")
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("registro", "codigo", "verde"))

    def test_categoria_no_regulada_por_palabras_no_da_verde(self):
        # La categoria sale de palabras del nombre, no de un dato del registro:
        # no es concluyente, asi que no llega a verde.
        res = self.correr("Cargador 3000 mAh")
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("sin_resultado", "ninguna", "amarillo"))
        self.assertEqual(res["categoria"]["origen"], "palabras")


VIVO = os.environ.get("INVIMA_VIVO") == "1"


@unittest.skipUnless(VIVO, "define INVIMA_VIVO=1 para correr contra la API")
class TestVivoNombre(unittest.TestCase):
    def test_serum_vitamina_c_no_da_verde(self):
        res = verificar.evaluar("serum vitamina c", sin_alertas=True)
        self.assertNotEqual(res["semaforo"], "verde")


if __name__ == "__main__":
    unittest.main()
