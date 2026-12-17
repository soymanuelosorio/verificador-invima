# -*- coding: utf-8 -*-
"""Pruebas de --lote, sin red.

`evaluar` se sustituye por un doble, asi que estas pruebas no dependen de las
fuentes ni de la red.

Desde la raiz del repo:

    python -m unittest
"""

import contextlib
import io
import os
import stat
import tempfile
import unittest
from unittest import mock

import verificar


def resumen(semaforo, estado):
    return {"consulta": "", "semaforo": semaforo, "estado": estado,
            "resumen": "resumen de prueba", "motivos": [], "avisos": [],
            "registros": [], "alertas": [], "categoria": {}}


class TestLote(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="lote-")

    def tearDown(self):
        for nombre in os.listdir(self.dir):
            ruta = os.path.join(self.dir, nombre)
            try:
                os.chmod(ruta, stat.S_IRUSR | stat.S_IWUSR)
            except OSError:
                pass
            os.remove(ruta)
        os.rmdir(self.dir)

    def escribir(self, contenido, modo=None):
        ruta = os.path.join(self.dir, "productos.txt")
        with io.open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
        if modo is not None:
            os.chmod(ruta, modo)
        return ruta

    def correr(self, ruta, **kw):
        kw.setdefault("pausa", 0)
        kw.setdefault("usar_color", False)
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            resultados = verificar.evaluar_lote(ruta, **kw)
        return resultados, salida.getvalue()

    def test_lee_un_archivo_en_solo_lectura(self):
        ruta = self.escribir("crema facial\nserum\n", modo=stat.S_IRUSR)
        with mock.patch.object(verificar, "evaluar",
                               return_value=resumen("amarillo", "AVERIGUA")):
            resultados, _ = self.correr(ruta)
        self.assertEqual(len(resultados), 2)

    def test_una_salida_por_producto(self):
        ruta = self.escribir("uno\ndos\ntres\n")
        with mock.patch.object(verificar, "evaluar",
                               return_value=resumen("amarillo", "AVERIGUA")):
            resultados, salida = self.correr(ruta)
        self.assertEqual(len(resultados), 3)
        self.assertIn("[1/3] uno", salida)
        self.assertIn("[2/3] dos", salida)
        self.assertIn("[3/3] tres", salida)
        for marca in ("[1/3]", "[2/3]", "[3/3]"):
            self.assertEqual(salida.count(marca), 1)

    def test_archivo_vacio_no_falla(self):
        ruta = self.escribir("")
        with mock.patch.object(verificar, "evaluar",
                               return_value=resumen("verde", "CUBIERTO")):
            resultados, salida = self.correr(ruta)
        self.assertEqual(resultados, [])
        self.assertIn("0 producto(s)", salida)

    def test_linea_malformada_no_tumba_el_lote(self):
        # Una linea con comillas, saltos raros y caracteres que no son ASCII
        # tiene que llegar tal cual a evaluar, sin romper el lote.
        raro = 'producto "raro" <script> 100% ñandú 🧪'
        ruta = self.escribir("crema facial\n" + raro + "\n")
        vistos = []

        def falso(consulta, **kw):
            vistos.append(consulta)
            return resumen("amarillo", "AVERIGUA")

        with mock.patch.object(verificar, "evaluar", side_effect=falso):
            resultados, _ = self.correr(ruta)
        self.assertEqual(len(resultados), 2)
        self.assertEqual(vistos[1], raro)

    def test_ignora_vacias_y_comentarios(self):
        ruta = self.escribir("# catalogo de prueba\n\ncrema facial\n\n   \nserum\n")
        with mock.patch.object(verificar, "evaluar",
                               return_value=resumen("amarillo", "AVERIGUA")):
            resultados, _ = self.correr(ruta)
        self.assertEqual(len(resultados), 2)

    def test_resume_los_conteos(self):
        ruta = self.escribir("uno\ndos\ntres\n")
        respuestas = [resumen("verde", "CUBIERTO"),
                      resumen("amarillo", "AVERIGUA"),
                      resumen("rojo", "ALERTA")]
        with mock.patch.object(verificar, "evaluar", side_effect=respuestas):
            _, salida = self.correr(ruta)
        self.assertIn("3 producto(s): 1 verde, 1 amarillo, 1 rojo", salida)

    def test_un_error_de_fuente_no_corta_el_lote(self):
        ruta = self.escribir("uno\ndos\n")

        def falso(consulta, **kw):
            if consulta == "uno":
                raise verificar.ErrorFuente("sin red")
            return resumen("verde", "CUBIERTO")

        with mock.patch.object(verificar, "evaluar", side_effect=falso):
            resultados, salida = self.correr(ruta)
        self.assertEqual(len(resultados), 2)
        self.assertIn("error", resultados[0])
        self.assertIn("error: sin red", salida)


if __name__ == "__main__":
    unittest.main()
