# -*- coding: utf-8 -*-
"""Consulta por codigo: formas de la consulta y clasificacion de filas. Sin red."""
import unittest

from verificar import (_EXPR_CANON, clasificar_codigo, formas_codigo,
                       normalizar_consulta, where_codigo_exacto,
                       where_codigo_prefijo)


def cod(texto):
    return normalizar_consulta(texto)["codigo"]


class TestFormas(unittest.TestCase):
    def test_sin_revision_dos_formas(self):
        self.assertEqual(formas_codigo(cod("SD2017-0003989")),
                         ["SD20170003989", "INVIMASD20170003989"])

    def test_con_revision_cuatro_formas(self):
        self.assertEqual(formas_codigo(cod("L-003897 R1")),
                         ["L003897R1", "INVIMAL003897R1", "L003897", "INVIMAL003897"])

    def test_where_exacto_usa_el_canon_normalizado(self):
        w = where_codigo_exacto(cod("C 1234"))
        self.assertEqual(w, "%s = 'C1234' or %s = 'INVIMAC1234'" % (_EXPR_CANON, _EXPR_CANON))

    def test_where_prefijo(self):
        w = where_codigo_prefijo(cod("L 003897"))
        self.assertEqual(w, "%s like 'L003897%%' or %s like 'INVIMAL003897%%'" % (_EXPR_CANON, _EXPR_CANON))

    def test_where_no_lleva_separadores_del_usuario(self):
        for texto in ("C 1234", "C-1234", "INVIMA C - 033768", "L-003897 R1"):
            w = where_codigo_exacto(cod(texto))
            for f in formas_codigo(cod(texto)):
                self.assertIn(f, w)
            self.assertNotIn(" ", w.split("'")[1])


class TestClasificar(unittest.TestCase):
    def test_exacta_ignora_separadores_del_dataset(self):
        exactas, otras = clasificar_codigo([{"rsynso": "INVIMA 2001C-000002"}], cod("2001C 000002"))
        self.assertEqual(len(exactas), 1)
        self.assertEqual(otras, [])

    def test_codigo_con_espacio_interno(self):
        exactas, otras = clasificar_codigo([{"rsynso": "L-003897 R1"}], cod("L-003897 R1"))
        self.assertEqual(len(exactas), 1)
        self.assertEqual(otras, [])

    def test_otra_revision(self):
        filas = [{"rsynso": "L- 000532 R2"}]
        exactas, otras = clasificar_codigo(filas, cod("L 000532 R1"))
        self.assertEqual(exactas, [])
        self.assertEqual(len(otras), 1)

    def test_sin_revision_encuentra_la_revision_registrada(self):
        filas = [{"rsynso": "L- 000532 R2"}]
        exactas, otras = clasificar_codigo(filas, cod("L 000532"))
        self.assertEqual(len(exactas), 1)
        self.assertEqual(otras, [])

    def test_descarta_codigos_que_solo_comparten_prefijo(self):
        filas = [{"rsynso": "INVIMA 2011L-0005322"}, {"rsynso": "NSOC12343-22CO"}]
        exactas, otras = clasificar_codigo(filas, cod("L 000532"))
        self.assertEqual((exactas, otras), ([], []))

    def test_no_confunde_c1234_con_nsoc12343(self):
        filas = [{"rsynso": "NSOC12343-22CO"}]
        exactas, otras = clasificar_codigo(filas, cod("C 1234"))
        self.assertEqual((exactas, otras), ([], []))


if __name__ == "__main__":
    unittest.main()
