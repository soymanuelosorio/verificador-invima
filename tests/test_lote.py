# -*- coding: utf-8 -*-
"""Pruebas de --lote, sin red.

`evaluar` se sustituye por un doble, asi que estas pruebas no dependen de las
fuentes ni de la red.

Desde la raiz del repo:

    python -m unittest
"""

import contextlib
import io
import json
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


class TestLoteJson(unittest.TestCase):
    """--json con --lote: un objeto por linea, y el archivo no se toca."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="lotejson-")
        self.ruta = os.path.join(self.dir, "productos.txt")

    def tearDown(self):
        for nombre in os.listdir(self.dir):
            os.remove(os.path.join(self.dir, nombre))
        os.rmdir(self.dir)

    def escribir(self, contenido):
        with io.open(self.ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
        return self.ruta

    def correr(self, argv, falla=None):
        def falso_evaluar(consulta, **kw):
            if falla and consulta == falla:
                raise verificar.ErrorFuente("sin red")
            return dict(resumen("amarillo", "AVERIGUA"), consulta=consulta)

        salida, error = io.StringIO(), io.StringIO()
        with mock.patch.object(verificar, "evaluar", falso_evaluar):
            with contextlib.redirect_stdout(salida), \
                 contextlib.redirect_stderr(error):
                codigo = verificar.main(argv)
        return codigo, salida.getvalue(), error.getvalue()

    def test_un_objeto_por_linea(self):
        self.escribir("uno\ndos\ntres\n")
        codigo, salida, _ = self.correr(["--lote", self.ruta, "--json",
                                         "--pausa", "0"])
        self.assertEqual(codigo, 0)
        lineas = [l for l in salida.splitlines() if l.strip()]
        self.assertEqual(len(lineas), 3)
        objetos = [json.loads(l) for l in lineas]
        self.assertEqual([o["consulta"] for o in objetos], ["uno", "dos", "tres"])

    def test_cada_linea_es_un_json_valido_por_si_sola(self):
        # Nada de arreglos ni de objetos partidos: cada linea se procesa sola,
        # que es lo que necesita un bucle o jq.
        self.escribir("uno\ndos\n")
        _, salida, _ = self.correr(["--lote", self.ruta, "--json", "--pausa", "0"])
        for linea in salida.splitlines():
            if not linea.strip():
                continue
            dato = json.loads(linea)
            self.assertIsInstance(dato, dict)
            self.assertIn("consulta", dato)
        self.assertFalse(salida.strip().startswith("["))

    def test_el_progreso_no_ensucia_la_salida(self):
        self.escribir("uno\ndos\n")
        _, salida, error = self.correr(["--lote", self.ruta, "--json",
                                        "--pausa", "0"])
        self.assertNotIn("[1/2]", salida)
        self.assertNotIn("producto(s):", salida)
        self.assertIn("[1/2]", error)

    def test_el_archivo_de_entrada_queda_intacto(self):
        contenido = "# comentario\nuno\ndos\n"
        self.escribir(contenido)
        with io.open(self.ruta, "rb") as f:
            antes = f.read()
        self.correr(["--lote", self.ruta, "--json", "--pausa", "0"])
        with io.open(self.ruta, "rb") as f:
            despues = f.read()
        self.assertEqual(antes, despues)

    def test_un_error_de_fuente_es_un_objeto_mas(self):
        self.escribir("uno\ndos\n")
        _, salida, _ = self.correr(["--lote", self.ruta, "--json", "--pausa", "0"],
                                   falla="dos")
        objetos = [json.loads(l) for l in salida.splitlines() if l.strip()]
        self.assertEqual(len(objetos), 2)
        self.assertEqual(objetos[0]["consulta"], "uno")
        self.assertEqual(objetos[1]["consulta"], "dos")
        self.assertIn("error", objetos[1])
        self.assertNotIn("semaforo", objetos[1])


class TestLoteFallos(unittest.TestCase):
    """Un fallo de consulta no es un amarillo, y el codigo de salida lo dice."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="lotefallos-")
        self.ruta = os.path.join(self.dir, "productos.txt")

    def tearDown(self):
        for nombre in os.listdir(self.dir):
            os.remove(os.path.join(self.dir, nombre))
        os.rmdir(self.dir)

    def escribir(self, contenido):
        with io.open(self.ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
        return self.ruta

    def correr(self, contenido, fallan):
        self.escribir(contenido)

        def falso_evaluar(consulta, **kw):
            if consulta in fallan:
                raise verificar.ErrorFuente("sin red")
            return dict(resumen("verde", "NO_REQUIERE"), consulta=consulta)

        salida, error = io.StringIO(), io.StringIO()
        with mock.patch.object(verificar, "evaluar", falso_evaluar):
            with contextlib.redirect_stdout(salida), \
                 contextlib.redirect_stderr(error):
                codigo = verificar.main(["--lote", self.ruta, "--pausa", "0"])
        return codigo, salida.getvalue(), error.getvalue()

    def test_si_todos_fallan_el_codigo_es_2(self):
        codigo, salida, _ = self.correr("uno\ndos\n", fallan=("uno", "dos"))
        self.assertEqual(codigo, 2)
        self.assertIn("2 producto(s)", salida)
        self.assertIn("0 evaluado(s)", salida)
        self.assertIn("2 fallido(s) sin evaluar", salida)

    def test_los_fallos_no_se_cuentan_como_amarillos(self):
        _, salida, _ = self.correr("uno\ndos\n", fallan=("uno", "dos"))
        self.assertIn("0 amarillo", salida)

    def test_si_alguno_falla_el_codigo_es_2(self):
        codigo, salida, _ = self.correr("uno\ndos\n", fallan=("dos",))
        self.assertEqual(codigo, 2)
        self.assertIn("2 producto(s)", salida)
        self.assertIn("1 evaluado(s)", salida)
        self.assertIn("1 verde", salida)
        self.assertIn("1 fallido(s) sin evaluar", salida)

    def test_si_ninguno_falla_el_codigo_es_0(self):
        codigo, salida, _ = self.correr("uno\ndos\n", fallan=())
        self.assertEqual(codigo, 0)
        self.assertIn("2 producto(s): 2 verde, 0 amarillo, 0 rojo", salida)
        self.assertNotIn("fallido", salida)

    def test_el_resumen_no_cuenta_los_fallos_como_productos(self):
        self.escribir("uno\ndos\n")

        def falso_evaluar(consulta, **kw):
            if consulta == "dos":
                raise verificar.ErrorFuente("sin red")
            return dict(resumen("rojo", "NO_VIGENTE"), consulta=consulta)

        salida = io.StringIO()
        with mock.patch.object(verificar, "evaluar", falso_evaluar):
            with contextlib.redirect_stdout(salida):
                resultados = verificar.evaluar_lote(self.ruta, pausa=0,
                                                    usar_color=False)
        texto = salida.getvalue()
        self.assertEqual(len(resultados), 2)
        self.assertIn("error", resultados[1])
        self.assertIn("1 evaluado(s)", texto)
        self.assertIn("1 rojo", texto)
        self.assertIn("0 amarillo", texto)
        self.assertIn("1 fallido(s) sin evaluar", texto)
