# -*- coding: utf-8 -*-
"""Normalizacion de la consulta. Sin red: solo funciones puras."""
import unittest

from verificar import (MAX_LARGO_CODIGO, normalizar_consulta, partir_codigo)


class TestPartirCodigo(unittest.TestCase):
    def test_sin_revision(self):
        self.assertEqual(partir_codigo("SD20170003989"), ("SD20170003989", None))

    def test_con_revision(self):
        self.assertEqual(partir_codigo("SD20170003989R1"), ("SD20170003989", 1))
        self.assertEqual(partir_codigo("L000648R1"), ("L000648", 1))
        self.assertEqual(partir_codigo("2023M0013758R2"), ("2023M0013758", 2))

    def test_revision_sin_ceros(self):
        self.assertEqual(partir_codigo("L000532R02"), ("L000532", 2))

    def test_no_confunde_revision_con_codigo(self):
        self.assertEqual(partir_codigo("NSOC7593416CO"), ("NSOC7593416CO", None))
        self.assertEqual(partir_codigo("RSA0021382016"), ("RSA0021382016", None))
        self.assertEqual(partir_codigo("R2"), ("R2", None))
        self.assertEqual(partir_codigo(""), (None, None))


class TestNormalizarConsulta(unittest.TestCase):
    def canon(self, texto):
        c = normalizar_consulta(texto)["codigo"]
        return c["base"], c["revision"]

    def test_formas_del_mismo_codigo_son_iguales(self):
        for texto in ("C 1234", "C-1234", "C1234", "c.1234", " C  1234 ", "INVIMA C 1234"):
            self.assertEqual(self.canon(texto), ("C1234", None), texto)

    def test_codigo_con_espacio_interno(self):
        self.assertEqual(self.canon("L-003897 R1"), ("L003897", 1))
        self.assertEqual(self.canon("L 003897"), ("L003897", None))
        self.assertEqual(self.canon("L- 000648 R-1"), ("L000648", 1))
        self.assertEqual(self.canon("L- 000532 R2"), ("L000532", 2))

    def test_prefijo_invima_opcional(self):
        self.assertEqual(self.canon("INVIMA 2001C-000002"), ("2001C000002", None))
        self.assertEqual(self.canon("2001C-000002"), ("2001C000002", None))
        self.assertEqual(self.canon("INVIMA 2022DM-0026318"), ("2022DM0026318", None))
        self.assertEqual(self.canon("INVIMA C - 033768"), ("C033768", None))

    def test_ceros_a_la_izquierda_se_conservan(self):
        self.assertNotEqual(self.canon("C 033768"), self.canon("C 33768"))

    def test_nombres_no_se_destrozan(self):
        self.assertEqual(self.canon("Creatina 5000mg"), ("CREATINA5000MG", None))
        self.assertEqual(self.canon("Cargador 3000 mAh"), ("CARGADOR3000MAH", None))
        self.assertEqual(self.canon("REF 3129"), ("REF3129", None))

    def test_codigo_largo_no_se_busca(self):
        n = normalizar_consulta("rodillera con soporte metalico ref 3129")
        self.assertFalse(n["codigo"]["se_busca"])
        self.assertIn("mide", n["codigo"]["motivo_salto"])

    def test_codigo_corto_si_se_busca(self):
        self.assertTrue(normalizar_consulta("Echo Free")["codigo"]["se_busca"])

    def test_limite_de_largo(self):
        self.assertEqual(MAX_LARGO_CODIGO, 25)
        justo = "A" * (MAX_LARGO_CODIGO - 4) + "1234"
        self.assertTrue(normalizar_consulta(justo)["codigo"]["se_busca"])
        largo = "A" * (MAX_LARGO_CODIGO - 3) + "1234"
        self.assertFalse(normalizar_consulta(largo)["codigo"]["se_busca"])

    def test_tokens_de_nombre_sin_cambios(self):
        n = normalizar_consulta("Creatina 5000mg")
        self.assertEqual(n["nombre"]["tokens"], ["creatina", "5000mg"])
        self.assertEqual(normalizar_consulta("C 1234")["nombre"]["tokens"], [])
        self.assertEqual(normalizar_consulta("REF 3129")["nombre"]["tokens"], [])

    def test_acentos(self):
        self.assertEqual(self.canon("Colágeno 10000 mg"), ("COLAGENO10000MG", None))
        self.assertEqual(self.canon("Jabón de tocador"), ("JABONDETOCADOR", None))


if __name__ == "__main__":
    unittest.main()
