# -*- coding: utf-8 -*-
"""Pruebas de parece_registro: nombres de producto vs numeros de registro.

Sin red. Desde la raiz del repo: python -m unittest
"""

import unittest

import verificar


class TestPareceRegistro(unittest.TestCase):
    def test_nombres_de_catalogo_no_son_registro(self):
        nombres = (
            "Creatina 5000mg",
            "Multivitaminico 2000 mg",
            "Audifonos 5000 mAh",
            "Mini ventilador 2024",
            "Cargador 3000 mAh",
            "Crema A10 2024",
        )
        for nombre in nombres:
            self.assertFalse(
                verificar.parece_registro(nombre),
                "%s no es un numero de registro" % nombre,
            )

    def test_formatos_de_registro_documentados(self):
        # README, el docstring de parece_registro y las variantes de
        # buscar_por_registro (anio+DM, revision -R1, SD sin guion, DM suelto).
        registros = (
            "SD2017-0003989",
            "INVIMA 2022DM-0026318",
            "invima 2022dm-0026318",
            "C-1234",
            "2022DM-0026318",
            "SD2017-0003989-R1",
            "SD20170003989",
            "DM-0026318",
        )
        for registro in registros:
            self.assertTrue(
                verificar.parece_registro(registro),
                "%s es un numero de registro" % registro,
            )

    def test_referencia_de_catalogo_no_es_registro(self):
        self.assertFalse(verificar.parece_registro("REF 3129"))


if __name__ == "__main__":
    unittest.main()
