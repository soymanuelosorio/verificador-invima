# -*- coding: utf-8 -*-
"""Contra la API real. Solo con INVIMA_VIVO=1."""
import os
import unittest

import verificar

ARRIBA = os.environ.get("INVIMA_VIVO") == "1"


@unittest.skipUnless(ARRIBA, "define INVIMA_VIVO=1 para correr contra la API")
class TestVivo(unittest.TestCase):
    def correr(self, consulta):
        return verificar.evaluar(consulta, sin_alertas=True)

    def test_codigo_con_espacio_interno_existe(self):
        res = self.correr("L-003897 R1")
        self.assertEqual((res["tipo"], res["via"]), ("registro", "codigo"))
        self.assertEqual(res["registros"][0]["registro"], "L-003897 R1")

    def test_codigo_con_invima_y_separadores(self):
        res = self.correr("INVIMA 2001C-000002")
        self.assertEqual(res["via"], "codigo")

    def test_suplemento_vigente(self):
        res = self.correr("SD2017-0003989")
        self.assertEqual((res["tipo"], res["via"], res["semaforo"]),
                         ("registro", "codigo", "verde"))

    def test_codigo_que_no_existe_no_arrastra_registros_ajenos(self):
        res = self.correr("C 1234")
        self.assertEqual(res["tipo"], "sin_resultado")
        self.assertEqual(res["registros"], [])
