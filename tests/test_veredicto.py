# -*- coding: utf-8 -*-
"""Pruebas del veredicto, de la categoria y de la base legal, sin red.

Se sustituyen las tres funciones que salen a internet por dobles de prueba,
asi que estas pruebas corren en cualquier maquina y en cualquier momento.

Desde la raiz del repo:

    python -m unittest
"""

import contextlib
import datetime as dt
import io
import unittest

import verificar


HOY = dt.date.today()


def fecha(dias):
    return (HOY + dt.timedelta(days=dias)).isoformat() + "T00:00:00.000"


def fila(**kw):
    """Una fila del dataset con los campos que usa la herramienta."""
    base = {
        "rsynso": "NSOC00001-20CO",
        "producto": "PRODUCTO GENERICO",
        "titular": "TITULAR DE PRUEBA S.A.S.",
        "estadoregistro": "Vigente",
        "fechavencimiento": fecha(1500),
        "fechaexpedicion": fecha(-1000),
        "grupo": "COSMETICOS",
        "modalidad": "IMPORTAR Y VENDER",
        "usos": "",
        "expediente": "12345",
        "nivelriesgo": "",
        "nombredireccion": "DIRECCIÓN DE COSMÉTICOS",
    }
    base.update(kw)
    return base


class Base(unittest.TestCase):
    """Deja las fuentes externas en cero y permite fijar sus respuestas."""

    def setUp(self):
        self.filas_cod = []
        self.nivel = None
        self.filas_nombre = []
        self.alertas = []
        self.originales = (
            verificar.buscar_por_codigo,
            verificar.buscar_por_nombre,
            verificar.buscar_alertas,
            verificar.buscar_marca_suplemento,
        )

        def falso_codigo(cod):
            return list(self.filas_cod), self.nivel, "rsynso = prueba"

        def falso_nombre(consulta, tokens):
            return list(self.filas_nombre), "prueba"

        def falsas_alertas(terminos, identidad=None, producto=None, titular=None):
            return list(self.alertas), list(terminos), {}

        verificar.buscar_por_codigo = falso_codigo
        verificar.buscar_por_nombre = falso_nombre
        verificar.buscar_alertas = falsas_alertas
        verificar.buscar_marca_suplemento = lambda registro: None

    def tearDown(self):
        (verificar.buscar_por_codigo,
         verificar.buscar_por_nombre,
         verificar.buscar_alertas,
         verificar.buscar_marca_suplemento) = self.originales

    def evaluar(self, consulta, **kw):
        kw.setdefault("sin_alertas", True)
        return verificar.evaluar(consulta, **kw)


class TestReglaDura(Base):
    """Verde solo con el numero de registro verificado. Nada autodeclarado."""

    def test_nombre_que_coincide_literal_no_es_verde(self):
        # El caso real del 2026-12-16.
        self.filas_nombre = [fila(
            rsynso="NSOC00643-20CO",
            producto="SERUM VITAMINA C",
            titular="LUISA CHIMA S.A.S.",
        )]
        res = self.evaluar("serum vitamina c")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "AVERIGUA")
        self.assertEqual(res["via_confirmacion"], "nombre")
        self.assertIn("NSOC00643-20CO", " ".join(res["motivos"]))

    def test_nunca_verde_por_nombre_en_varios_nombres_genericos(self):
        for nombre in ("shampoo", "eau de parfum", "eye shadow",
                       "bloqueador solar", "crema facial"):
            self.filas_nombre = [fila(producto=nombre.upper())]
            res = self.evaluar(nombre)
            self.assertNotEqual(res["semaforo"], "verde",
                                "%s no puede salir verde por nombre" % nombre)

    def test_titular_no_llega_a_verde(self):
        # El titular lo escribe el usuario: es autodeclaracion, no evidencia.
        self.filas_nombre = [fila(
            rsynso="NSOC00643-20CO",
            producto="SERUM VITAMINA C",
            titular="LUISA CHIMA S.A.S.",
        )]
        res = self.evaluar("serum vitamina c", titular="LUISA CHIMA S.A.S.")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "AVERIGUA")
        self.assertEqual(res["via_confirmacion"], "titular")
        self.assertIn("Solo el número llega a verde", " ".join(res["motivos"]))

    def test_titular_con_registro_vencido_sigue_amarillo(self):
        self.filas_nombre = [fila(
            producto="SERUM VITAMINA C",
            titular="LUISA CHIMA S.A.S.",
            estadoregistro="Vencido",
            fechavencimiento=fecha(-400),
        )]
        res = self.evaluar("serum vitamina c", titular="LUISA CHIMA S.A.S.")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertIn("ya no cubriría el producto", " ".join(res["motivos"]))

    def test_ningun_camino_autodeclarado_es_verde(self):
        self.filas_nombre = [fila(
            rsynso="NSOC00643-20CO",
            producto="SERUM VITAMINA C",
            titular="LUISA CHIMA S.A.S.",
        )]
        for consulta, extra in (
            ("serum vitamina c", {}),
            ("serum vitamina c", {"titular": "LUISA CHIMA S.A.S."}),
            ("serum vitamina c", {"titular": "luisa chima sas"}),
            ("serum vitamina c", {"tipo_forzado": "cosmetico"}),
        ):
            res = self.evaluar(consulta, **extra)
            self.assertNotEqual(
                res["semaforo"], "verde",
                "%s con %s no puede ser verde: nada autodeclarado lo es"
                % (consulta, extra))

    def test_numero_vigente_es_verde(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318")]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318")
        self.assertEqual(res["semaforo"], "verde")
        self.assertEqual(res["estado"], "CUBIERTO")
        self.assertEqual(res["via_confirmacion"], "numero")

    def test_numero_vencido_es_rojo(self):
        self.filas_cod = [fila(
            rsynso="INVIMA 2015DM-0012731",
            estadoregistro="Vencido",
            fechavencimiento=fecha(-300),
        )]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2015DM-0012731")
        self.assertEqual(res["semaforo"], "rojo")
        self.assertEqual(res["estado"], "NO_VIGENTE")

    def test_codigo_que_no_existe_es_amarillo(self):
        # El semaforo dice lo que se encontro: un codigo ausente no prueba nada.
        self.filas_cod = []
        res = self.evaluar("C-1234")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "NO_ENCONTRADO")

    def test_numero_con_titular_que_no_coincide_no_da_verde(self):
        # Un registro vigente a nombre de otra empresa sostiene que ese registro
        # existe, no que cubra este producto. Amarillo, con el candidato a la
        # vista y la instruccion de confirmar el numero.
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               titular="MEDI VARIC PRODUCTS S.A.S.")]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318", titular="OTRO IMPORTADOR LTDA")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "AVERIGUA")
        self.assertTrue(any("no coincide con el importador" in a
                            for a in res["avisos"]))
        texto = " ".join(res["motivos"])
        self.assertIn("INVIMA 2022DM-0026318", texto)
        self.assertIn("MEDI VARIC PRODUCTS S.A.S", texto)
        self.assertIn("OTRO IMPORTADOR LTDA", texto)
        self.assertIn("pasa a verde", texto)

    def test_numero_vencido_con_titular_que_no_coincide_es_amarillo(self):
        # Un registro vencido de otra empresa no prueba nada sobre este producto:
        # el estado se muestra, pero el rojo seria una afirmacion falsa.
        self.filas_cod = [fila(rsynso="INVIMA 2015DM-0012731",
                               titular="OTRA EMPRESA S.A.S.",
                               estadoregistro="Vencido",
                               fechavencimiento=fecha(-300))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2015DM-0012731", titular="OTRO IMPORTADOR LTDA")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "AVERIGUA")
        texto = " ".join(res["motivos"])
        self.assertIn("INVIMA 2015DM-0012731", texto)
        self.assertIn("Vencido", texto)
        self.assertIn("OTRO IMPORTADOR LTDA", texto)
        self.assertIn("no dice nada sobre tu producto", texto)
        # El motivo principal es la discrepancia de titular, no la fecha.
        self.assertIn("tú indicaste", res["motivos"][0])
        self.assertIn("OTRA EMPRESA S.A.S", res["motivos"][0])
        self.assertNotIn("renovación", texto)
        self.assertNotIn("renueves", texto)

    def test_por_vencer_con_titular_distinto_la_discrepancia_manda(self):
        # El amarillo es el mismo, pero el usuario no puede leer primero "está
        # por vencer": creeria que el registro es suyo. Manda la discrepancia, y
        # no se le recomienda renovar un registro que no esta a su nombre.
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               titular="MEDI VARIC PRODUCTS S.A.S.",
                               fechavencimiento=fecha(30))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318", titular="OTRO IMPORTADOR LTDA")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "POR_VENCER")
        self.assertIn("otro importador", res["motivos"][0])
        self.assertIn("OTRO IMPORTADOR LTDA", res["motivos"][0])
        self.assertIn("MEDI VARIC PRODUCTS S.A.S", res["motivos"][0])
        texto = " ".join(res["motivos"])
        self.assertNotIn("renovación", texto)
        self.assertNotIn("tramite la renovación", texto)
        self.assertIn("Detalle secundario", texto)

    def test_por_vencer_con_titular_que_coincide_si_recomienda_renovar(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               titular="MEDI VARIC PRODUCTS S.A.S.",
                               fechavencimiento=fecha(30))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318",
                           titular="MEDI VARIC PRODUCTS S.A.S.")
        self.assertEqual(res["estado"], "POR_VENCER")
        self.assertIn("renovación", " ".join(res["motivos"]))

    def test_vigente_con_fecha_pasada_muestra_la_contradiccion(self):
        # 27.132 filas del dataset dicen 'Vigente' con la fecha ya pasada. Ni
        # dias negativos ni "por vencer": la contradiccion del dataset.
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               estadoregistro="Vigente",
                               fechavencimiento=fecha(-300))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "CONTRADICCION_FECHA")
        self.assertEqual(res["motivo_principal"], "contradiccion_fecha")
        self.assertIn("ya pasó", res["resumen"])
        self.assertNotIn("por vencer", res["resumen"].lower())
        texto = " ".join(res["motivos"])
        self.assertIn("hace 300 días", texto)
        self.assertIn("contradicción del dataset", texto)
        self.assertNotIn("-300", texto)
        self.assertNotIn("por vencer", texto.lower())
        self.assertNotIn("renovación", texto)

    def test_fecha_pasada_con_titular_distinto_no_dice_por_vencer(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               titular="MEDI VARIC PRODUCTS S.A.S.",
                               fechavencimiento=fecha(-300))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318", titular="OTRO IMPORTADOR LTDA")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "CONTRADICCION_FECHA")
        self.assertEqual(res["motivo_principal"], "titular")
        self.assertNotIn("por vencer", res["resumen"].lower())
        self.assertIn("ya pasó", res["resumen"])
        texto = " ".join(res["motivos"])
        self.assertIn("hace 300 días", texto)
        self.assertNotIn("-300", texto)
        self.assertNotIn("renovación", texto)

    def test_numero_vencido_con_titular_que_coincide_es_rojo(self):
        # El numero del producto consultado esta vencido: eso si es evidencia.
        self.filas_cod = [fila(rsynso="INVIMA 2015DM-0012731",
                               titular="MEDI VARIC PRODUCTS S.A.S.",
                               estadoregistro="Vencido",
                               fechavencimiento=fecha(-300))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2015DM-0012731",
                           titular="MEDI VARIC PRODUCTS S.A.S.")
        self.assertEqual(res["semaforo"], "rojo")
        self.assertEqual(res["estado"], "NO_VIGENTE")

    def test_numero_con_titular_que_coincide_da_verde(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               titular="MEDI VARIC PRODUCTS S.A.S.")]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318",
                           titular="MEDI VARIC PRODUCTS S.A.S.")
        self.assertEqual(res["semaforo"], "verde")
        self.assertEqual(res["estado"], "CUBIERTO")
        self.assertFalse(any("no coincide con el importador" in a
                             for a in res["avisos"]))

    def test_numero_que_vence_pronto_es_amarillo(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               fechavencimiento=fecha(30))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "POR_VENCER")

    def test_nombre_con_registro_vencido_nunca_es_rojo(self):
        # Regla: una coincidencia de nombre con un registro vencido es amarilla
        # y el estado del candidato se muestra aparte. Rojo afirmaria que ese
        # registro es del producto.
        self.filas_nombre = [fila(
            rsynso="NSOC05381-21CO",
            producto="SERUM VITAMINA C",
            titular="OTRA EMPRESA S.A.S.",
            estadoregistro="Vencido",
            fechavencimiento=fecha(-800),
        )]
        res = self.evaluar("serum vitamina c")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "AVERIGUA")
        self.assertTrue(any(m.startswith("Estado del registro candidato")
                            for m in res["motivos"]))


class TestMotivoPrincipal(Base):
    """Cual de las señales manda, para quien lee solo el JSON."""

    def test_titular_distinto_es_el_motivo_principal(self):
        # Los tres caminos en que el titular declarado no coincide.
        casos = [
            (fecha(1500), None),      # vigente y limpio -> AVERIGUA
            (fecha(30), None),        # por vencer
            (fecha(-300), None),      # vencido
        ]
        for vence, _ in casos:
            self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                                   titular="MEDI VARIC PRODUCTS S.A.S.",
                                   fechavencimiento=vence)]
            self.nivel = "exacta"
            res = self.evaluar("INVIMA 2022DM-0026318",
                               titular="OTRO IMPORTADOR LTDA")
            self.assertEqual(res["motivo_principal"], "titular", vence)
            self.assertIn(res["estado"], ("AVERIGUA", "POR_VENCER", "CONTRADICCION_FECHA"))

    def test_contradiccion_fecha_tiene_estado_y_motivo_propio(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               estadoregistro="Vigente",
                               fechavencimiento=fecha(-300))]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318")
        self.assertEqual(res["estado"], "CONTRADICCION_FECHA")
        self.assertEqual(res["motivo_principal"], "contradiccion_fecha")
        self.assertEqual(res["semaforo"], "amarillo")

    def test_sin_titular_declarado_el_motivo_principal_es_el_de_siempre(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318")]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318")
        self.assertEqual(res["motivo_principal"], "registro")

        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               fechavencimiento=fecha(30))]
        res = self.evaluar("INVIMA 2022DM-0026318")
        self.assertEqual(res["motivo_principal"], "vencimiento")

        self.filas_cod = [fila(rsynso="INVIMA 2015DM-0012731",
                               estadoregistro="Vencido",
                               fechavencimiento=fecha(-300))]
        res = self.evaluar("INVIMA 2015DM-0012731")
        self.assertEqual(res["motivo_principal"], "vencimiento")

        self.filas_cod = []
        self.nivel = None
        res = self.evaluar("Lullabites")
        self.assertEqual(res["motivo_principal"], "sin_evidencia")

        res = self.evaluar("organizador de cocina")
        self.assertEqual(res["motivo_principal"], "categoria")

    def alerta(self, coincidencia="producto"):
        return [{
            "numero": "157-2026", "titulo": "ECHO FREE", "direccion": "",
            "tipo": "Alerta sanitaria", "fecha": "29-05-2026",
            "motivo": "Producto fraudulento", "url": "",
            "termino_buscado": "echo free", "coincidencia": coincidencia,
        }]

    def test_una_alerta_manda_sobre_el_titular(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               titular="MEDI VARIC PRODUCTS S.A.S.")]
        self.nivel = "exacta"
        self.alertas = self.alerta()
        res = self.evaluar("INVIMA 2022DM-0026318",
                           titular="OTRO IMPORTADOR LTDA", sin_alertas=False)
        self.assertEqual(res["estado"], "ALERTA")
        self.assertEqual(res["motivo_principal"], "alerta")

    def test_el_campo_nuevo_no_rompe_los_que_ya_existian(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318")]
        self.nivel = "exacta"
        res = self.evaluar("INVIMA 2022DM-0026318")
        for campo in ("semaforo", "estado", "resumen", "motivos", "avisos",
                      "registros", "alertas", "categoria", "base_legal"):
            self.assertIn(campo, res)
        self.assertEqual(res["semaforo"], "verde")
        self.assertEqual(res["estado"], "CUBIERTO")


class TestEstados(Base):
    """Cada situacion que antes se aplastaba en tres colores."""

    def test_carillas_por_nombre_es_advertencia_no_prohibicion(self):
        # Por palabras del nombre no se afirma una prohibicion: rojo solo con
        # evidencia sobre el producto consultado.
        res = self.evaluar("carillas dentales")
        self.assertEqual(res["estado"], "PROHIBICION_POR_CONFIRMAR")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertIn("214 de 2022", res["base_legal"]["norma"])
        self.assertIn("008 de 2025", res["base_legal"]["tramite"])
        self.assertTrue(any("advertencia y no una prohibición confirmada" in m
                            for m in res["motivos"]))

    def test_carillas_con_tipo_odontologico_es_prohibicion_confirmada(self):
        res = self.evaluar("carillas dentales", tipo_forzado="odontologico")
        self.assertEqual(res["estado"], "PROHIBIDO_PAUTAR")
        self.assertEqual(res["semaforo"], "rojo")
        self.assertEqual(res["categoria"]["origen"], "tipo")
        # La salida no puede leerse como un hecho verificado sobre el producto:
        # dice la premisa, que es el tipo declarado.
        texto = " ".join(res["motivos"])
        self.assertIn("Según el tipo que declaraste, odontologico", texto)
        self.assertIn("La premisa es tu declaración", texto)
        self.assertIn("según el tipo que declaraste", res["resumen"])

    def test_carillas_con_tipo_otro_queda_en_amarillo_con_discrepancia(self):
        # El tipo declarado manda para la exencion, pero no limpia la
        # prohibicion: el resultado explica la discrepancia.
        res = self.evaluar("carillas dentales", tipo_forzado="otro")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "PROHIBICION_POR_CONFIRMAR")
        self.assertTrue(any("Declaraste «otro»" in m for m in res["motivos"]))

    def test_carillas_con_tipo_cosmetico_queda_en_amarillo(self):
        res = self.evaluar("carillas dentales", tipo_forzado="cosmetico")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertTrue(any("Declaraste «cosmetico»" in m for m in res["motivos"]))

    def test_champu_mascotas_con_tipo_veterinario_sigue_amarillo(self):
        res = self.evaluar("champu para mascotas", tipo_forzado="veterinario")
        self.assertEqual(res["estado"], "OTRA_AUTORIDAD")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["categoria"]["autoridad"], "ICA")

    def test_champu_mascotas_con_tipo_cosmetico_avisa_discrepancia(self):
        res = self.evaluar("champu para mascotas", tipo_forzado="cosmetico")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertTrue(any("Declaraste «cosmetico»" in m for m in res["motivos"]))

    def test_champu_mascotas_con_tipo_otro_no_da_verde(self):
        res = self.evaluar("champu para mascotas", tipo_forzado="otro")
        self.assertNotEqual(res["semaforo"], "verde")
        self.assertEqual(res["estado"], "OTRA_AUTORIDAD")

    def test_carillas_de_pestanas_no_son_dispositivo_bucal(self):
        res = self.evaluar("carillas de pestañas")
        self.assertNotEqual(res["estado"], "PROHIBIDO_PAUTAR")

    def test_champu_de_mascotas_es_otra_autoridad(self):
        res = self.evaluar("champu para mascotas")
        self.assertEqual(res["estado"], "OTRA_AUTORIDAD")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["categoria"]["autoridad"], "ICA")
        self.assertIn("54 de 2020", res["base_legal"]["norma"])

    def test_mueble_da_verde_con_categoria_razon_y_norma(self):
        # "No requiere registro" es verde cuando la categoria esta en la tabla de
        # ambito y la norma dice que el INVIMA no la vigila.
        res = self.evaluar("organizador de cocina")
        self.assertEqual(res["estado"], "NO_REQUIERE")
        self.assertEqual(res["semaforo"], "verde")
        self.assertEqual(res["categoria"]["categoria"], "MUEBLES Y HOGAR")
        texto = " ".join(res["motivos"])
        self.assertIn("categoría MUEBLES Y HOGAR", texto)
        self.assertIn("Fuera del ámbito del INVIMA según", texto)
        self.assertIn("457", texto)

    def test_el_verde_dice_de_donde_sale_la_categoria(self):
        # El verde tiene que decir sobre que se apoya: aqui la categoria sale
        # del nombre del producto, y el motivo lo dice con esas palabras.
        res = self.evaluar("organizador de cocina")
        self.assertEqual(res["estado"], "NO_REQUIERE")
        texto = " ".join(res["motivos"])
        self.assertIn("identificada por el nombre del producto", texto)
        self.assertIn("Si tu producto tiene un componente sanitario, verifícalo",
                      texto)
        self.assertNotIn("dato del registro", texto)

    def test_zapatero_es_mueble_y_da_verde(self):
        res = self.evaluar("zapatero de 10 niveles")
        self.assertEqual(res["estado"], "NO_REQUIERE")
        self.assertEqual(res["categoria"]["categoria"], "MUEBLES Y HOGAR")

    def test_categoria_dudosa_sigue_amarilla(self):
        res = self.evaluar("Lullabites")
        self.assertEqual(res["estado"], "AVERIGUA")
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["categoria"]["categoria"], "DESCONOCIDA")

    def test_categoria_sanitaria_nunca_da_no_requiere(self):
        for nombre in ("crema facial", "gomitas para dormir", "rodillera",
                       "bloqueador solar", "detergente", "insecticida",
                       "cerveza artesanal", "ibuprofeno", "creatina"):
            res = self.evaluar(nombre)
            self.assertNotEqual(res["estado"], "NO_REQUIERE", nombre)
            self.assertNotEqual(res["semaforo"], "verde", nombre)

    def alerta(self, coincidencia="producto"):
        return [{
            "numero": "157-2026", "titulo": "ECHO FREE", "direccion": "",
            "tipo": "Alerta sanitaria", "fecha": "29-05-2026",
            "motivo": "Producto fraudulento", "url": "",
            "termino_buscado": "echo free", "coincidencia": coincidencia,
        }]

    def test_alerta_por_nombre_no_da_rojo(self):
        # La coincidencia es solo del nombre: puede ser otra marca. Amarillo, con
        # la alerta mostrada aparte y la instruccion de confirmar el numero.
        self.alertas = self.alerta()
        res = self.evaluar("echo free", sin_alertas=False)
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "ALERTA_POR_CONFIRMAR")
        self.assertTrue(any("puede tratarse de otra marca" in m
                            for m in res["motivos"]))
        self.assertTrue(any("Pide el número de registro" in m
                            for m in res["motivos"]))

    def test_el_bloque_de_alertas_sale_antes_de_los_motivos(self):
        # El dato que el usuario tiene que ver primero va arriba, con su propio
        # encabezado, y no se repite mas abajo.
        self.alertas = self.alerta()
        res = self.evaluar("echo free", sin_alertas=False)
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            verificar.imprimir(res, usar_color=False)
        texto = salida.getvalue()
        self.assertLess(texto.index("ALERTAS SANITARIAS"), texto.index("POR QUÉ"))
        self.assertIn("Se muestra aparte, no como veredicto", texto)
        self.assertEqual(texto.count("ALERTAS SANITARIAS"), 1)

    def test_el_bloque_de_alerta_verificada_dice_que_pesa_mas(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               producto="ECHO FREE")]
        self.nivel = "exacta"
        self.alertas = self.alerta()
        res = self.evaluar("INVIMA 2022DM-0026318", sin_alertas=False)
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            verificar.imprimir(res, usar_color=False)
        self.assertIn("Coincide con el código verificado", salida.getvalue())

    def test_el_bloque_de_la_alerta_que_coincide_trae_numero_y_motivo(self):
        self.alertas = self.alerta()
        res = self.evaluar("echo free", sin_alertas=False)
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            verificar.imprimir(res, usar_color=False)
        texto = salida.getvalue()
        bloque = texto.split("POR QUÉ")[0]
        self.assertIn("157-2026", bloque)
        self.assertIn("Producto fraudulento", bloque)
        self.assertIn("coincide con el producto", bloque)

    def test_solo_parecido_de_texto_no_abre_el_bloque_de_arriba(self):
        # Una alerta que el buscador devolvio por parecido no es una alerta
        # sobre este producto: va abajo, como pista, y no mueve el estado.
        self.alertas = self.alerta("relacionada")
        res = self.evaluar("echo free", sin_alertas=False)
        self.assertNotIn(res["estado"], ("ALERTA", "ALERTA_POR_CONFIRMAR"))
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            verificar.imprimir(res, usar_color=False)
        texto = salida.getvalue()
        self.assertNotIn("ALERTAS SANITARIAS", texto)
        self.assertIn("ALERTAS RELACIONADAS", texto)
        self.assertIn("no son este producto", texto)

    def test_la_categoria_del_candidato_dice_no_verificada(self):
        # La categoria que sale del registro candidato no es un dato de este
        # producto, y la linea lo dice con el registro del que salio.
        self.filas_nombre = [fila(rsynso="NSOC11111-20CO",
                                  producto="CREMA HIDRATANTE",
                                  grupo="COSMETICOS",
                                  nombredireccion="DIRECCIÓN DE COSMÉTICOS")]
        res = self.evaluar("crema hidratante")
        self.assertEqual(res["categoria"]["origen"], "candidato")
        self.assertEqual(res["categoria"]["registro_candidato"], "NSOC11111-20CO")
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            verificar.imprimir(res, usar_color=False)
        lineas = [l for l in salida.getvalue().splitlines()
                  if l.startswith("CATEGORÍA")]
        self.assertEqual(len(lineas), 1)
        self.assertIn("no verificada para tu producto", lineas[0])
        self.assertIn("NSOC11111-20CO", lineas[0])

    def test_alerta_por_titular_sin_codigo_es_amarilla(self):
        self.alertas = self.alerta("titular")
        res = self.evaluar("echo free", sin_alertas=False)
        self.assertEqual(res["semaforo"], "amarillo")
        self.assertEqual(res["estado"], "ALERTA_POR_CONFIRMAR")

    def test_alerta_con_codigo_verificado_es_rojo(self):
        self.filas_cod = [fila(rsynso="INVIMA 2022DM-0026318",
                               producto="ECHO FREE")]
        self.nivel = "exacta"
        self.alertas = self.alerta()
        res = self.evaluar("INVIMA 2022DM-0026318", sin_alertas=False)
        self.assertEqual(res["semaforo"], "rojo")
        self.assertEqual(res["estado"], "ALERTA")

    def test_categoria_sale_del_dato_no_de_la_adivinanza(self):
        # "gafas de aumento" no esta en ninguna lista de palabras: la categoria
        # sale de la direccion del INVIMA del registro encontrado.
        self.filas_nombre = [fila(
            rsynso="INVIMA 2025DM-0031581",
            producto="GAFAS DE LECTURA",
            usos="PARA AUMENTO DE LA VISION",
            grupo="MEDICO QUIRURGICOS",
            nivelriesgo="I",
            nombredireccion="DIRECCIÓN DE DISPOSITIVOS MÉDICOS",
        )]
        res = self.evaluar("gafas de aumento")
        self.assertEqual(res["categoria"]["categoria"], "DISPOSITIVO MEDICO")
        # La categoria sale de un registro candidato, no de un dato verificado
        # para el producto consultado, y la salida tiene que decirlo.
        self.assertEqual(res["categoria"]["origen"], "candidato")
        self.assertEqual(res["categoria"]["registro_candidato"],
                         "INVIMA 2025DM-0031581")
        self.assertTrue(any("no de un dato verificado para tu producto" in a
                            for a in res["avisos"]))
        self.assertEqual(res["categoria"]["autoridad"], "INVIMA")
        self.assertEqual(res["registros"][0]["clase"], "I")
        self.assertIn("4725 de 2005", res["base_legal"]["norma"])

    def test_categoria_de_cosmetica_con_bloqueador(self):
        self.filas_nombre = [fila(
            rsynso="NSOC31204-24CO",
            producto="BLOQUEADOR SOLAR SPF50+",
            titular="BRAND & SOLUTIONS SAS",
        )]
        res = self.evaluar("bloqueador solar")
        self.assertEqual(res["categoria"]["categoria"], "COSMETICO")
        self.assertIn("219 de 1998", res["base_legal"]["norma"])
        self.assertIn("3132 de 1998", res["base_legal"]["extra"])


class TestSalida(unittest.TestCase):
    """La salida con color no puede reventar."""

    def test_colorear_acepta_nombres_y_codigos_ansi(self):
        # En una terminal usar_color es True. Antes _c() solo aceptaba nombres
        # de COLORES y lanzaba KeyError con NEGRITA y TENUE.
        for color in ("verde", "amarillo", "rojo",
                      verificar.NEGRITA, verificar.TENUE):
            texto = verificar._c("x", color, True)
            self.assertIn("x", texto)
            self.assertTrue(texto.startswith("\x1b["))
        self.assertEqual(verificar._c("x", "verde", False), "x")


class TestInvariantes(unittest.TestCase):
    """Propiedades que no pueden romperse nunca."""

    def test_todo_estado_tiene_color_valido(self):
        for estado, (color, _) in verificar.ESTADOS.items():
            self.assertIn(color, ("verde", "amarillo", "rojo"),
                          "%s tiene color invalido" % estado)

    def test_solo_dos_estados_son_verdes(self):
        verdes = sorted(e for e, (c, _) in verificar.ESTADOS.items()
                        if c == "verde")
        self.assertEqual(verdes, ["CUBIERTO", "NO_REQUIERE"])

    def test_toda_categoria_no_vigilada_tiene_razon_y_norma(self):
        for clave, amb in verificar.AMBITO_INVIMA.items():
            if amb.get("vigilado") is False:
                self.assertTrue(amb.get("razon"), "%s sin razon" % clave)
                base = verificar.BASE_LEGAL.get(clave) or {}
                self.assertTrue(base.get("norma"), "%s sin norma" % clave)

    def test_toda_categoria_no_vigilada_se_puede_identificar(self):
        # Cada categoria no vigilada tiene al menos una palabra que la delata, y
        # clasificar esa palabra da esa categoria y no otra.
        for clave, palabras in verificar.PALABRAS_NO_VIGILADAS:
            cat = verificar.clasificar_categoria(palabras[0])
            self.assertEqual(cat["categoria"], clave, palabras[0])
            self.assertFalse(cat["requiere_registro"], palabras[0])

    def test_toda_categoria_tiene_base_legal(self):
        for nombre in verificar.BASE_LEGAL:
            self.assertTrue(verificar.BASE_LEGAL[nombre].get("norma")
                            or verificar.BASE_LEGAL[nombre].get("extra"),
                            "%s no tiene ni norma ni nota" % nombre)

    def test_toda_direccion_mapea_a_categoria(self):
        for direccion, clave in verificar.DIRECCION_A_CATEGORIA.items():
            self.assertIn(clave, verificar.BASE_LEGAL,
                          "%s apunta a %s sin base legal" % (direccion, clave))


if __name__ == "__main__":
    unittest.main()
