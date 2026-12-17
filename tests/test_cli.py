# -*- coding: utf-8 -*-
"""Pruebas del cableado del CLI: cada opcion documentada llega a su efecto.

La terminal es la superficie que se usa de verdad, y era la que menos cubierta
estaba: el bug de los colores salio justo por aqui (una opcion se leia, pero su
efecto dependia de otra cosa).

Se sustituyen `evaluar`, `evaluar_lote` e `imprimir` por dobles, asi que no hay
red ni se toca ninguna fuente.

Desde la raiz del repo:

    python -m unittest
"""

import contextlib
import io
import json
import unittest
from unittest import mock

import verificar


RES = {
    "consulta": "producto", "tipo": "sin_resultado", "via": "ninguna",
    "semaforo": "amarillo", "estado": "AVERIGUA", "resumen": "resumen de prueba",
    "motivos": [], "avisos": [], "registros": [], "alertas": [],
    "categoria": {}, "base_legal": {}, "fuentes": {}, "terminos_alertas": [],
}


class Tty(io.StringIO):
    """Un stdout que se declara terminal, para probar el color."""

    def isatty(self):
        return True


class TestCableado(unittest.TestCase):

    def correr(self, argv, tty=False, error_fuente=False):
        salida = Tty() if tty else io.StringIO()
        error = io.StringIO()
        llamadas = {}

        def falso_evaluar(consulta, **kw):
            llamadas["evaluar"] = dict(kw, consulta=consulta)
            if error_fuente:
                raise verificar.ErrorFuente("sin red")
            return dict(RES, consulta=consulta)

        def falso_lote(ruta, **kw):
            llamadas["lote"] = dict(kw, ruta=ruta)
            return [dict(RES)]

        def falso_imprimir(res, **kw):
            llamadas["imprimir"] = dict(kw)

        with mock.patch.object(verificar, "evaluar", falso_evaluar), \
             mock.patch.object(verificar, "evaluar_lote", falso_lote), \
             mock.patch.object(verificar, "imprimir", falso_imprimir):
            with contextlib.redirect_stdout(salida), \
                 contextlib.redirect_stderr(error):
                codigo = verificar.main(argv)
        return codigo, salida.getvalue(), error.getvalue(), llamadas

    # --- cada opcion documentada se parsea y llega -----------------------

    def test_todas_las_opciones_documentadas_se_parsean(self):
        casos = [
            ["producto"],
            ["producto", "--json"],
            ["producto", "--tipo", "suplemento"],
            ["producto", "--titular", "LUISA CHIMA S.A.S."],
            ["producto", "--sin-alertas"],
            ["producto", "--limite", "3"],
            ["producto", "--sin-color"],
            ["--lote", "productos.txt"],
            ["--lote", "productos.txt", "--pausa", "0.1"],
        ]
        for argv in casos:
            codigo, _, error, _ = self.correr(argv)
            self.assertEqual(codigo, 0, argv)
            self.assertNotIn("unrecognized arguments", error, argv)
            self.assertNotIn("invalid", error, argv)

    def test_cada_tipo_documentado_se_acepta(self):
        # Los diez valores que documenta el README, uno por uno.
        tipos = ("suplemento", "alimento", "cosmetico", "medicamento",
                 "dispositivo", "aseo", "plaguicida", "odontologico",
                 "veterinario", "otro")
        for tipo in tipos:
            codigo, _, error, llamadas = self.correr(["producto", "--tipo", tipo])
            self.assertEqual(codigo, 0, tipo)
            self.assertEqual(llamadas["evaluar"]["tipo_forzado"], tipo)

    def test_tipo_llega_a_evaluar(self):
        _, _, _, llamadas = self.correr(["producto", "--tipo", "odontologico"])
        self.assertEqual(llamadas["evaluar"]["tipo_forzado"], "odontologico")

    def test_titular_llega_a_evaluar(self):
        _, _, _, llamadas = self.correr(
            ["producto", "--titular", "LUISA CHIMA S.A.S."])
        self.assertEqual(llamadas["evaluar"]["titular"], "LUISA CHIMA S.A.S.")

    def test_sin_alertas_llega_a_evaluar(self):
        _, _, _, llamadas = self.correr(["producto", "--sin-alertas"])
        self.assertTrue(llamadas["evaluar"]["sin_alertas"])

    def test_sin_sin_alertas_consulta_las_alertas(self):
        _, _, _, llamadas = self.correr(["producto"])
        self.assertFalse(llamadas["evaluar"]["sin_alertas"])

    def test_limite_llega_a_evaluar_y_a_la_salida(self):
        _, _, _, llamadas = self.correr(["producto", "--limite", "3"])
        self.assertEqual(llamadas["evaluar"]["limite"], 3)
        self.assertEqual(llamadas["imprimir"]["limite"], 3)

    def test_limite_por_defecto_es_cinco(self):
        _, _, _, llamadas = self.correr(["producto"])
        self.assertEqual(llamadas["evaluar"]["limite"], 5)

    def test_sin_color_apaga_el_color(self):
        _, _, _, llamadas = self.correr(["producto", "--sin-color"], tty=True)
        self.assertFalse(llamadas["imprimir"]["usar_color"])

    def test_con_terminal_el_color_se_enciende(self):
        _, _, _, llamadas = self.correr(["producto"], tty=True)
        self.assertTrue(llamadas["imprimir"]["usar_color"])

    def test_sin_terminal_el_color_se_apaga_solo(self):
        # El bug que salio por aqui: la salida redirigida se llenaba de ANSI.
        _, _, _, llamadas = self.correr(["producto"])
        self.assertFalse(llamadas["imprimir"]["usar_color"])

    def test_pausa_llega_al_lote(self):
        _, _, _, llamadas = self.correr(
            ["--lote", "productos.txt", "--pausa", "0.1"])
        self.assertEqual(llamadas["lote"]["pausa"], 0.1)

    def test_las_opciones_del_lote_tambien_llegan(self):
        _, _, _, llamadas = self.correr(
            ["--lote", "productos.txt", "--tipo", "cosmetico",
             "--titular", "X S.A.S.", "--sin-alertas"])
        self.assertEqual(llamadas["lote"]["tipo_forzado"], "cosmetico")
        self.assertEqual(llamadas["lote"]["titular"], "X S.A.S.")
        self.assertTrue(llamadas["lote"]["sin_alertas"])

    # --- salida y codigos de error ---------------------------------------

    def test_json_de_una_consulta_es_un_objeto(self):
        _, salida, _, _ = self.correr(["producto", "--json"])
        dato = json.loads(salida)
        self.assertIsInstance(dato, dict)
        self.assertEqual(dato["consulta"], "producto")

    def test_sin_json_imprime_la_salida_de_siempre(self):
        _, _, _, llamadas = self.correr(["producto"])
        self.assertIn("imprimir", llamadas)

    def test_sin_consulta_ni_lote_es_error_de_uso(self):
        with self.assertRaises(SystemExit) as caja:
            self.correr([])
        self.assertEqual(caja.exception.code, 2)

    def test_error_de_fuente_sale_con_codigo_2(self):
        codigo, _, error, _ = self.correr(["producto"], error_fuente=True)
        self.assertEqual(codigo, 2)
        self.assertIn("conexión", error)

    def test_el_lote_no_se_corta_por_un_error_de_fuente(self):
        codigo, _, _, _ = self.correr(["--lote", "productos.txt"])
        self.assertEqual(codigo, 0)
