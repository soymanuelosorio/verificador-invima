#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verificar.py - Verificador de registro sanitario INVIMA para productos de dropshipping.

Consulta el dataset publico del INVIMA en datos.gov.co y el listado oficial de
alertas sanitarias, y devuelve un semaforo (VERDE / AMARILLO / ROJO) con el motivo.

Uso:
    python verificar.py "rodillera con soporte metalico ref 3129"
    python verificar.py "SD2017-0003989"
    python verificar.py "Lullabites" --tipo suplemento
    python verificar.py "Echo Free" --json

Solo usa la biblioteca estandar de Python 3.8+. Sin dependencias externas.
"""

import argparse
import datetime as dt
import html as htmlmod
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

# --------------------------------------------------------------------------
# Fuentes de datos
# --------------------------------------------------------------------------

# Dataset "INFORMACION SOBRE RS Y NSO VIGENTES Y VENCIDAS" (id ui32-p9f2).
# 1.406.496 filas al 2026-12-14. Registros sanitarios (RS) y notificaciones
# sanitarias obligatorias (NSO) de todas las categorias vigiladas por el INVIMA.
API_RS = "https://www.datos.gov.co/resource/ui32-p9f2.json"
URL_FUENTE_RS = (
    "https://www.datos.gov.co/Salud-y-Protecci-n-Social/"
    "INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2"
)

# Dataset "REGISTROS SANITARIOS DE SUPLEMENTOS DIETARIOS" (id uqkt-7tia).
# 8.588 filas. Se usa solo para enriquecer con MARCA cuando el registro
# encontrado es un suplemento dietario: el dataset principal no trae marca.
API_SUP = "https://www.datos.gov.co/resource/uqkt-7tia.json"

# Buscador oficial de alertas sanitarias del INVIMA (Odoo). Acepta ?q= y
# devuelve HTML con las tarjetas de resultados.
URL_ALERTAS = "https://investigacionsanitaria.invima.gov.co/alertas-sanitarias"

UA = "verificador-invima/1.0 (herramienta personal de verificacion; Colombia)"
DIAS_AVISO_VENCIMIENTO = 90
MAX_CANDIDATOS = 300

STOPWORDS = {
    "con", "sin", "para", "por", "de", "del", "la", "el", "los", "las", "un",
    "una", "unos", "unas", "y", "o", "u", "en", "al", "a", "su", "sus", "que",
    "ref", "referencia", "referencias", "modelo", "model", "marca", "talla",
    "color", "colores", "pza", "pzas", "pcs", "und", "unidades", "unidad",
    "nuevo", "nueva", "original", "originales", "envio", "gratis", "pack",
    "combo", "set", "kit", "tipo", "the", "and", "for", "with",
}

# Categorias vigiladas por el INVIMA y palabras que las delatan en el nombre
# comercial de un producto de dropshipping.
CATEGORIAS = [
    ("SUPLEMENTO DIETARIO", [
        "suplemento", "suplementos", "gomita", "gomitas", "gummy", "gummies",
        "colageno", "creatina", "ashwagandha", "melatonina", "biotina",
        "vitamina", "vitaminas", "multivitaminico", "omega", "proteina",
        "whey", "capsula", "capsulas", "pastilla", "pastillas", "tableta",
        "magnesio", "zinc", "probiotico", "probioticos", "detox", "quemador",
        "quemador de grasa", "adelgazante", "l-carnitina", "carnitina",
        "aminoacido", "aminoacidos", "jengibre", "moringa", "macas", "maca",
        "dormir", "sleep", "relajante", "energizante", "antioxidante",
    ]),
    ("MEDICAMENTO", [
        "medicamento", "farmaco", "analgesico", "antiinflamatorio",
        "ibuprofeno", "acetaminofen", "diclofenaco", "naproxeno", "jarabe",
        "antibiotico", "antigripal", "laxante", "antiacido", "omperazol",
        "omeprazol", "loratadina", "cetirizina", "suero oral", "gotas",
    ]),
    ("ALIMENTO Y BEBIDA", [
        "alimento", "alimentos", "bebida", "bebidas", "te ", "cafe", "miel",
        "snack", "chocolate", "panela", "condimento", "especia", "harina",
        "aceite de coco", "avena", "granola", "barra de cereal", "nectar",
        "jugo", "infusion", "aromatizante",
    ]),
    ("BEBIDA ALCOHOLICA", [
        "cerveza", "vinos", "vino", "aguardiente", "ron", "whisky", "whiskey",
        "tequila", "vodka", "licor", "champana", "aperitivo", "bebida alcoholica",
    ]),
    ("COSMETICO", [
        "crema", "cremas", "serum", "jabon", "champu", "shampoo", "labial",
        "bloqueador", "bloqueadores", "fps", "spf", "bronceador",
        "pestanas", "cejas", "esmalte", "manicure", "pedicure",
        "maquillaje", "perfume", "locion", "mascarilla", "protector solar",
        "blush", "rubor", "delineador", "rimel", "polvo compacto", "base de maquillaje",
        "aceite corporal", "balsamo", "desodorante", "tinte", "keratina",
        "alisado", "antiarrugas", "facial", "corporal", "unguento", "vaselina",
    ]),
    ("DISPOSITIVO MEDICO", [
        "rodillera", "rodilleras", "faja", "fajas", "correa", "correas",
        "ortesis", "protesis", "soporte ortopedico", "ortopedico", "ortopedica",
        "corset", "munequera", "tobillera", "cabestrillo", "cuello ortopedico",
        "glucometro", "tensiometro", "termometro", "nebulizador", "oximetro",
        "baston", "muletas", "silla de ruedas", "medias de compresion",
        "media de compresion", "tensor", "electroestimulador", "masajeador",
        "estimulador muscular", "mascarilla quirurgica", "tapabocas",
        "lentes de contacto", "audifono", "plantilla ortopedica", "fisioterapia",
        # Gafas y lentes: corrigen un defecto visual, y eso las vuelve
        # dispositivo medico (Decreto 4725 de 2005; Concepto 2038222 de 2018).
        "gafas", "gafa", "anteojos", "anteojo", "lentes", "lente",
        "gafas de aumento", "gafas de lectura", "gafas de sol", "monofocal",
        "bifocal", "progresivo", "opticos", "optometria",
        "andadera", "inmovilizador",
    ]),
    ("ASEO Y LIMPIEZA", [
        "detergente", "limpiador", "desinfectante", "quitamanchas", "blanqueador",
        "lavaloza", "suavizante", "ambientador", "limpiavidrios", "jabon en polvo",
    ]),
    ("PLAGUICIDA", [
        "insecticida", "raticida", "repelente", "fungicida", "herbicida",
        "matamoscas", "trampa para ratas", "veneno",
    ]),
]

# Ambito de competencia del INVIMA.
#
# No se decide por parecido: se decide por norma. La Ley 9 de 1979 (articulo
# 457) enumera los productos que requieren registro sanitario, el Decreto 1290
# de 1994 fija las funciones del INVIMA y su propia lista de productos
# vigilados dice cuales son. Lo que no esta en esa lista queda fuera de su
# competencia, y por eso "no requiere registro" puede afirmarse.
#
# Cada categoria de producto, vigilada o no, lleva aqui su razon y su norma.
# Una categoria que no este en esta tabla NO puede producir NO_REQUIERE.
FUENTE_AMBITO = "https://www.invima.gov.co/productos-vigilados"
NORMA_AMBITO = ("Ley 9 de 1979, artículo 457 (productos que requieren registro "
                "sanitario) y Decreto 1290 de 1994, artículo 4 (funciones del "
                "INVIMA)")

AMBITO_INVIMA = {
    # --- Vigilados por el INVIMA ---
    "ALIMENTO Y BEBIDA": {"vigilado": True},
    "BEBIDA ALCOHOLICA": {"vigilado": True},
    "COSMETICO": {"vigilado": True},
    "DISPOSITIVO MEDICO": {"vigilado": True},
    "MEDICAMENTO": {"vigilado": True},
    "SUPLEMENTO DIETARIO": {"vigilado": True},
    "ASEO Y LIMPIEZA": {"vigilado": True},
    "PLAGUICIDA": {"vigilado": True},
    "ODONTOLOGICO SOBRE MEDIDA": {"vigilado": True},
    "COSMETICO VETERINARIO": {"vigilado": False, "autoridad": "ICA",
                              "razon": ("Un cosmético de uso veterinario no es "
                                        "producto de consumo humano: lo registra "
                                        "el ICA, no el INVIMA."),
                              "norma": "Resolución 54 de 2020 del ICA",
                              "fuente": "https://www.ica.gov.co"},

    # --- Fuera del ambito del INVIMA ---
    "MUEBLES Y HOGAR": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("Un mueble o un artículo de hogar no es un producto de uso o "
                  "consumo humano con efecto sobre la salud, y no está en la "
                  "lista de productos que requieren registro sanitario."),
    },
    "TEXTIL Y CALZADO": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("La ropa, el calzado y los accesorios de vestir no son "
                  "productos sanitarios y no están en la lista de productos que "
                  "requieren registro sanitario."),
    },
    "FERRETERIA Y HERRAMIENTAS": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("Una herramienta o un artículo de ferretería no es un producto "
                  "de uso o consumo humano con efecto sobre la salud."),
    },
    "ELECTRONICA DE CONSUMO": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("Un aparato electrónico de consumo no es un producto sanitario. "
                  "Su seguridad eléctrica es un reglamento técnico, no un "
                  "registro sanitario."),
    },
    "JUGUETES": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("Un juguete sin componente sanitario no requiere registro del "
                  "INVIMA: su seguridad se cubre con reglamento técnico."),
    },
    "VEHICULOS Y ACCESORIOS": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("Un vehículo o un accesorio de vehículo no es un producto de "
                  "uso o consumo humano con efecto sobre la salud."),
    },
    "ACCESORIOS DE MASCOTA": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("Un accesorio para mascota (cama, comedero, correa) no es "
                  "alimento ni cosmético de uso animal, así que no requiere "
                  "registro sanitario."),
    },
    "PAPELERIA Y OFICINA": {
        "vigilado": False,
        "autoridad": "ninguna autoridad sanitaria",
        "razon": ("Un artículo de papelería u oficina no es un producto de uso o "
                  "consumo humano con efecto sobre la salud."),
    },
}

# Palabras que identifican cada categoria no vigilada. Se evaluan despues de
# las categorias del INVIMA: si el nombre delata una categoria sanitaria, gana
# esa, nunca esta.
PALABRAS_NO_VIGILADAS = [
    # Lo mas especifico primero: "juguete para perro" es un accesorio de
    # mascota, no un juguete.
    ("ACCESORIOS DE MASCOTA", [
        "juguete para perro", "comedero", "cama para perro", "arenero",
        "rascador",
    ]),
    ("MUEBLES Y HOGAR", [
        "organizador", "organizadores", "utensilio", "utensilios", "cocina",
        "decoracion", "lampara", "cojin", "cobija", "sabana", "cortina",
        "zapatero", "zapatera", "repisa", "estante", "mesa", "silla",
        "colchon", "almohada", "vajilla", "cubierto", "cubiertos", "olla",
        "sarten", "nevera", "microondas", "espejo", "cuadro", "alfombra",
        "closet", "armario", "perchero", "gancho", "termo", "botella",
        "vaso", "plato", "cubo", "escoba", "trapeador", "balde",
    ]),
    ("TEXTIL Y CALZADO", [
        "ropa", "camiseta", "camisa", "pantalon", "blusa", "vestido",
        "chaqueta", "zapatos", "zapato", "tenis", "botas", "sandalias",
        "bolso", "cartera", "billetera", "maleta", "morral", "gorra",
        "sombrero", "cinturon", "bufanda", "aretes", "collar", "pulsera",
        "anillo", "joyeria", "medias", "calcetines",
    ]),
    ("FERRETERIA Y HERRAMIENTAS", [
        "herramienta", "herramientas", "destornillador", "taladro", "martillo",
        "llave inglesa", "tornillo", "clavo", "tuerca", "candado",
        "cerradura", "manguera", "escalera", "carretilla", "brocha",
        "pintura", "cemento", "silicona",
    ]),
    ("ELECTRONICA DE CONSUMO", [
        "gadget", "soporte para celular", "cargador", "cable", "usb",
        "audifonos bluetooth", "audifonos inalambricos", "reloj inteligente",
        "smartwatch", "parlante", "bocina", "teclado", "mouse", "monitor",
        "tablet", "camara", "dron", "luces led", "ventilador", "power bank",
        "bateria portatil",
    ]),
    ("JUGUETES", [
        "juguete", "juguetes", "muneca", "rompecabezas", "peluche", "bloques",
        "balon", "cometa", "carro a control remoto",
    ]),
    ("VEHICULOS Y ACCESORIOS", [
        "vehiculo", "moto", "bicicleta", "llanta", "rin", "aceite de motor",
        "casco", "tapiceria", "plumillas", "repuesto", "accesorio para auto",
    ]),
    ("PAPELERIA Y OFICINA", [
        "lapiz", "cuaderno", "boligrafo", "carpeta", "agenda", "marcador",
        "resma",
    ]),
]

# --------------------------------------------------------------------------
# Estados del veredicto
#
# El semaforo tiene tres colores, pero el estado dice exactamente que se
# encontro. Regla dura: VERDE solo con el numero de registro verificado.
# Que el nombre coincida no es evidencia: el dataset no trae marca en casi
# ninguna categoria, asi que un nombre comercial generico ("SHAMPOO",
# "SERUM VITAMINA C") coincide con registros de terceros. Nada autodeclarado
# -ni el nombre, ni el titular que escribe el usuario, ni --tipo- llega a
# verde.
# --------------------------------------------------------------------------

ESTADOS = {
    "CUBIERTO":          ("verde",    "Registro verificado y vigente"),
    "NO_REQUIERE":       ("verde",    "No requiere registro del INVIMA"),
    "POR_VENCER":        ("amarillo", "Vigente pero vence pronto"),
    "CONTRADICCION_FECHA": ("amarillo", "El estado Vigente contradice la fecha de vencimiento"),
    "NO_ENCONTRADO":     ("amarillo", "No aparece registro: averigua mas"),
    "AVERIGUA":          ("amarillo", "Sin evidencia suficiente: averigua mas"),
    "OTRA_AUTORIDAD":    ("amarillo", "Lo vigila otra autoridad, no el INVIMA"),
    "NO_VIGENTE":        ("rojo",     "Registro no vigente"),
    "ALERTA":            ("rojo",     "Alerta sanitaria sobre el producto verificado"),
    "ALERTA_POR_CONFIRMAR": ("amarillo",
                             "Hay una alerta que coincide: confirma que sea tu producto"),
    "PROHIBIDO_PAUTAR":  ("rojo",     "No se puede pautar al publico general"),
    "PROHIBICION_POR_CONFIRMAR": ("amarillo",
                                  "Puede ser un producto que no se puede pautar"),
}

# Base legal por categoria. Todas las citas se verificaron contra el normograma
# del INVIMA, el Ministerio de Salud o el ICA. Si una cita no se pudo
# confirmar, queda en SIN_CITA y la salida lo dice: no se inventan normas.
BASE_LEGAL = {
    "COSMETICO": {
        "norma": ("Decreto 219 de 1998, articulo 13 (registro sanitario "
                  "obligatorio) y articulo 14 literal l (productos para el "
                  "bronceado, proteccion solar y autobronceadores)"),
        "tramite": ("Hoy se tramita como Notificacion Sanitaria Obligatoria "
                    "(NSO): Decision 833 de 2018 de la Comunidad Andina, "
                    "articulo 6."),
        "extra": ("Los protectores solares deben allegar el estudio de factor "
                  "de proteccion: Resolucion 3132 de 1998."),
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/decreto_0219_1998.htm",
    },
    "ASEO Y LIMPIEZA": {
        "norma": ("Decreto 1545 de 1998, articulo 13: los productos de aseo, "
                  "higiene y limpieza de uso domestico requieren registro "
                  "sanitario"),
        "tramite": "", "extra": "",
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/decreto_1545_1998.htm",
    },
    "DISPOSITIVO MEDICO": {
        "norma": ("Decreto 4725 de 2005: registro sanitario para dispositivos "
                  "medicos, con clasificacion por nivel de riesgo"),
        "tramite": ("Las gafas listas para leer son dispositivo medico Clase I, "
                    "con registro automatico y sin formula medica: Concepto "
                    "2038222 de 2018 del INVIMA."),
        "extra": "",
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/concepto_invima_2038222_2018.htm",
    },
    "MEDICAMENTO": {
        "norma": ("Decreto 677 de 1995: todo medicamento requiere registro "
                  "sanitario para su produccion, importacion, procesamiento, "
                  "envase, empaque, expendio y comercializacion"),
        "tramite": "",
        "extra": ("Aplica tambien a fitoterapeuticos, homeopaticos y "
                  "biologicos: el decreto cubre las preparaciones "
                  "farmaceuticas con base en recursos naturales."),
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/decreto_0677_1995.htm",
    },
    "ALIMENTO Y BEBIDA": {
        "norma": ("Decreto Ley 019 de 2012, articulo 126: los alimentos que se "
                  "fabriquen, envasen o importen para comercializacion en el "
                  "territorio nacional requieren notificacion sanitaria, "
                  "permiso sanitario o registro sanitario"),
        "tramite": ("Reglamentado por el Decreto 539 de 2014, que derogo el "
                    "Decreto 3075 de 1997."),
        "extra": "Buenas practicas: Resolucion 2674 de 2013.",
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/decreto_3075_1997.htm",
    },
    "SUPLEMENTO DIETARIO": {
        "norma": ("Decreto 3249 de 2006: regimen de registro sanitario, "
                  "fabricacion, envase, rotulado, control de calidad, "
                  "comercializacion y publicidad de los suplementos dietarios"),
        "tramite": "", "extra": "",
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/decreto_3249_2006.htm",
    },
    "BEBIDA ALCOHOLICA": {
        "norma": ("Decreto 1686 de 2012, articulo 58 (modificado por el "
                  "Decreto 162 de 2021, articulo 12): las bebidas alcoholicas "
                  "requieren registro sanitario expedido por el INVIMA"),
        "tramite": "", "extra": "",
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/decreto_1686_2012.htm",
    },
    "PLAGUICIDA": {
        "norma": ("Decreto 1843 de 1991: reglamenta el uso y manejo de "
                  "plaguicidas, incluido el registro sanitario de los de uso "
                  "domestico y en salud publica"),
        "tramite": "", "extra": "",
        "fuente": "https://normograma.invima.gov.co/normograma/compilacion/docs/decreto_1843_1991.htm",
    },
    "ODONTOLOGICO SOBRE MEDIDA": {
        "norma": ("Resolucion 214 de 2022 del Ministerio de Salud: requisitos "
                  "sanitarios de los dispositivos medicos sobre medida bucal. "
                  "No llevan registro sanitario, pero exigen prescripcion de "
                  "odontologo"),
        "tramite": ("Circular Externa 008 de 2025 del Ministerio de Salud, "
                    "literal A: regula la publicidad de los dispositivos "
                    "medicos sobre medida bucal y la restringe frente al "
                    "publico general."),
        "extra": ("Si el producto es un kit de carillas de resina para el "
                  "consumidor y no un dispositivo sobre medida, entonces es "
                  "dispositivo medico y si exige registro (Decreto 4725 de "
                  "2005). En los dos casos, pautarlo asi no es viable."),
        "fuente": "https://normograma.invima.gov.co/compilacion/docs/resolucion_minsaludps_0214_2022.htm",
        # Verificado el 2026-12-16 contra el normograma del INVIMA y el PDF del
        # Ministerio de Salud: el articulo 31 de la Resolucion 214 de 2022
        # prohibe expresamente la publicidad y la Circular Externa 008 de 2025
        # (seccion A) dice que no debe existir ningun tipo de publicidad dirigida
        # al publico general sobre estos dispositivos. Sin esta marca, la
        # prohibicion no se presenta como confirmada.
        "verificada": ("Resolución 214 de 2022, artículo 31 y Circular Externa "
                       "008 de 2025, sección A; verificadas el 2026-12-16"),
    },
    "COSMETICO VETERINARIO": {
        "norma": ("Resolucion 54 de 2020 del ICA: requisitos y procedimiento "
                  "para el registro de los cosmeticos de uso veterinario ante "
                  "el ICA, no ante el INVIMA"),
        "tramite": "Resolucion 1578 de 2022 del ICA.",
        "extra": "",
        "fuente": "https://www.ica.gov.co/areas/pecuaria/servicios/regulacion-y-control-de-medicamentos-veterinarios/registro-de-cosmeticos-de-uso-veterinario",
    },
    "NO REGULADO POR INVIMA": {
        "norma": "El INVIMA no vigila esta categoria.",
        "tramite": "",
        "extra": ("La clasificacion sale de palabras del nombre. Si el producto "
                  "es alimento, cosmetica, suplemento o dispositivo, si "
                  "requiere registro: confirmalo antes de pautar."),
        "fuente": "",
    },
    "SIN_CITA": {
        "norma": None,
        "tramite": "",
        "extra": ("No hay una norma verificada para esta categoria en esta "
                  "version de la herramienta. No se cita ninguna para no "
                  "inventarla."),
        "fuente": "",
    },
}

# Las categorias que quedan fuera del ambito del INVIMA salen con la razon y la
# norma que define ese ambito, para que la salida no afirme "no requiere" sin
# fundamento. Una sola fuente de verdad: AMBITO_INVIMA.
for _clave, _amb in AMBITO_INVIMA.items():
    if _amb.get("vigilado") is False:
        BASE_LEGAL.setdefault(_clave, {
            "norma": _amb.get("norma") or NORMA_AMBITO,
            "tramite": "",
            "extra": _amb.get("razon", ""),
            "fuente": _amb.get("fuente") or FUENTE_AMBITO,
        })

# La direccion misional del INVIMA es la fuente autoritativa de la categoria
# cuando hay un registro. Vale mas que cualquier lista de palabras.
DIRECCION_A_CATEGORIA = {
    "DIRECCION DE COSMETICOS": "COSMETICO",
    "DIRECCION DE DISPOSITIVOS MEDICOS": "DISPOSITIVO MEDICO",
    "DIRECCION DE ALIMENTOS Y BEBIDAS": "ALIMENTO Y BEBIDA",
    "DIRECCION DE MEDICAMENTOS Y PRODUCTOS BIOLOGICOS": "MEDICAMENTO",
}

GRUPO_A_CATEGORIA = {
    "COSMETICOS": "COSMETICO",
    "MEDICO QUIRURGICOS": "DISPOSITIVO MEDICO",
    "REACTIVO DIAGNOSTICO": "DISPOSITIVO MEDICO",
    "REACTIVOS IN VITRO": "DISPOSITIVO MEDICO",
    "ODONTOLOGICOS": "DISPOSITIVO MEDICO",
    "MEDICAMENTOS": "MEDICAMENTO",
    "FITOTERAPEUTICO": "MEDICAMENTO",
    "HOMEOPATICOS": "MEDICAMENTO",
    "BIOLOGICOS": "MEDICAMENTO",
    "ALIMENTOS": "ALIMENTO Y BEBIDA",
    "BEBIDAS ALCOHOLICAS": "BEBIDA ALCOHOLICA",
    "SUPLEMENTO DIETARIO": "SUPLEMENTO DIETARIO",
    "ASEO Y LIMPIEZA": "ASEO Y LIMPIEZA",
    "PLAGUICIDAS": "PLAGUICIDA",
}

# Dispositivos bucales sobre medida: se pueden fabricar y vender, no se pueden
# pautar al publico general (Resolucion 214 de 2022, Circular 008 de 2025).
# Ojo: "carilla" sola no basta. Las carillas de pestanas son cosmetico, no un
# dispositivo bucal. La regla exige una palabra dental explicita.
PALABRAS_BUCAL = [
    "dental", "dentales", "diente", "dientes", "odontologico",
    "odontologica", "bucal", "sonrisa", "protesis dental", "placa dental",
    "kit dental", "kit de carillas",
]

PALABRAS_SOBRE_MEDIDA = [
    "carilla", "carillas", "alineador", "alineadores", "protesis",
    "sobre medida", "a medida", "ferula", "placa", "corona", "coronas",
    "kit dental", "kit de carillas", "sonrisa",
]

# Productos de uso animal: los vigila el ICA, no el INVIMA.
PALABRAS_ANIMAL = [
    "mascota", "mascotas", "perro", "perros", "gato", "gatos", "canino",
    "canina", "felino", "felina", "veterinario", "veterinaria", "animal",
    "animales", "cachorro", "cachorros",
]

PALABRAS_PRODUCTO_ANIMAL = [
    "champu", "shampoo", "jabon", "crema", "locion", "perfume", "colonia",
    "alimento", "alimentos", "concentrado", "snack", "suplemento",
    "vitamina", "vitaminas", "gotas", "jarabe", "pomada", "unguento",
    "desodorante", "cepillo dental", "enjuague", "acondicionador",
]


def _contiene(texto_con_espacios, palabras):
    for p in palabras:
        if " %s " % normalizar(p) in texto_con_espacios:
            return True
    return False


def _categoria(nombre, senales, requiere=True, autoridad="INVIMA",
               prohibido=False, origen="palabras", clave=None,
               confirmada=None, discrepancia=None):
    """
    Arma el dict de categoria con su autoridad, su base legal y su origen.

    origen dice de donde salio la clasificacion: "dato" si viene de un campo
    del registro (nombredireccion, grupo), "tipo" si lo forzo el usuario y
    "palabras" si es una estimacion por el nombre. Solo "dato" es concluyente.
    """
    amb = AMBITO_INVIMA.get(clave or nombre)
    base = BASE_LEGAL.get(clave or nombre) or BASE_LEGAL["SIN_CITA"]
    if confirmada is None:
        confirmada = bool(prohibido and base.get("verificada"))
    return {
        "categoria": nombre,
        "requiere_registro": requiere,
        "senales": senales,
        "autoridad": autoridad,
        "prohibido_pautar": prohibido,
        "prohibicion_confirmada": bool(prohibido and confirmada),
        "discrepancia": discrepancia,
        "origen": origen,
        "ambito": amb,
        "base_legal": base,
    }




# --------------------------------------------------------------------------
# Utilidades de texto
# --------------------------------------------------------------------------

def sin_acentos(texto):
    """Quita tildes y diacriticos conservando las letras base."""
    if not texto:
        return ""
    descompuesto = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def normalizar(texto):
    """Minusculas, sin tildes, solo letras/numeros separados por espacio."""
    texto = sin_acentos(texto).lower()
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def tokens_de(texto):
    return [t for t in normalizar(texto).split() if t]


def tokens_significativos(texto):
    """Tokens que sirven para comparar nombres de producto."""
    salida = []
    for t in tokens_de(texto):
        if t in STOPWORDS:
            continue
        if len(t) < 3:
            continue
        if t.isdigit():
            continue
        salida.append(t)
    return salida


def extraer_referencias(texto):
    """Saca codigos de referencia tipo 'ref 3129' o 'REF-3129' del texto."""
    refs = set()
    for m in re.finditer(r"\b(?:ref|referencia|mod|modelo)\.?\s*[:#-]?\s*([a-z0-9][a-z0-9-]{2,})",
                         sin_acentos(texto).lower()):
        refs.add(m.group(1))
    for m in re.finditer(r"\b(\d{3,})\b", sin_acentos(texto)):
        refs.add(m.group(1))
    return {r for r in refs if len(r) >= 3}


def fecha_iso(valor):
    """Convierte '2027-10-23T00:00:00.000' o '23/03/2027' a date. None si no se puede."""
    if not valor:
        return None
    valor = str(valor).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", valor)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", valor)
    if m:
        try:
            return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    return None


def fmt_fecha(d):
    return d.strftime("%Y-%m-%d") if d else "sin fecha"


# --------------------------------------------------------------------------
# Acceso HTTP
# --------------------------------------------------------------------------

class ErrorFuente(Exception):
    """Falla al consultar una fuente externa."""


def http_get(url, params=None, timeout=30, reintentos=2, acepta="application/json"):
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    cabeceras = {"User-Agent": UA, "Accept": acepta}
    token = os.environ.get("SOCRATA_APP_TOKEN")
    if token and "datos.gov.co" in url:
        cabeceras["X-App-Token"] = token

    ultimo = None
    for intento in range(reintentos + 1):
        try:
            req = urllib.request.Request(url, headers=cabeceras)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            ultimo = e
            if e.code == 403:
                # datos.gov.co limita las consultas sin token: se reintenta con
                # mas espera y se explica al usuario si no alcanza.
                ultimo = ("HTTP 403: el portal esta limitando las consultas. "
                          "Espera unos segundos y vuelve a intentar, o define la "
                          "variable SOCRATA_APP_TOKEN con un token de datos.gov.co")
                time.sleep(3 + 3 * intento)
                continue
            if e.code in (400, 404):
                break
        except Exception as e:  # red, timeout, DNS
            ultimo = e
        if intento < reintentos:
            time.sleep(1.5 * (intento + 1))
    raise ErrorFuente("no se pudo consultar %s (%s)" % (url.split("?")[0], ultimo))


def socrata(base, params):
    crudo = http_get(base, params)
    try:
        datos = json.loads(crudo)
    except ValueError:
        raise ErrorFuente("respuesta no JSON de %s" % base)
    if not isinstance(datos, list):
        raise ErrorFuente("respuesta inesperada de %s" % base)
    return datos


def escapar_soql(texto):
    """Deja solo caracteres seguros para un LIKE de SoQL."""
    return re.sub(r"[^A-Z0-9\-]", "", sin_acentos(str(texto)).upper())


# --------------------------------------------------------------------------
# Normalizacion de la consulta
# --------------------------------------------------------------------------

MAX_LARGO_CODIGO = 25   # max(length(rsynso)) en ui32-p9f2, medido el 2026-12-16

_RE_REVISION = re.compile(r"^(.*?[0-9])R0*([0-9]{1,3})$")
_RE_NO_ALNUM = re.compile(r"[^A-Z0-9]+")


def _canon_crudo(texto):
    """Mayusculas, sin acentos, sin INVIMA inicial y sin separadores."""
    t = sin_acentos(texto or "").upper().strip()
    t = re.sub(r"^INVIMA", "", t)
    return _RE_NO_ALNUM.sub("", t)


def partir_codigo(canon):
    """Separa la revision final. ('L000532R2') -> ('L000532', 2)."""
    if not canon:
        return None, None
    m = _RE_REVISION.match(canon)
    if m:
        return m.group(1), int(m.group(2))
    return canon, None


def normalizar_consulta(texto):
    """
    Prepara la consulta para buscar por los dos lados. No decide nada.

    Devuelve la forma canonica del codigo (base + revision) y los terminos de
    nombre tal como los usa buscar_por_nombre. Un nombre de producto tambien
    produce una base: 'Creatina 5000mg' -> 'CREATINA5000MG'. Eso no es un
    error, es el punto: el codigo se busca y no aparece, y entonces decide el
    nombre.
    """
    crudo = (texto or "").strip()
    base, revision = partir_codigo(_canon_crudo(crudo))
    canon = None
    if base:
        canon = base + ("R%d" % revision if revision is not None else "")
    se_busca = bool(base) and len(base) <= MAX_LARGO_CODIGO
    motivo = None
    if not base:
        motivo = "la consulta no tiene letras ni numeros"
    elif not se_busca:
        motivo = ("el codigo normalizado tiene %d caracteres y el mas largo "
                  "del dataset mide %d" % (len(base), MAX_LARGO_CODIGO))
    return {
        "crudo": crudo,
        "codigo": {"base": base, "revision": revision, "canon": canon,
                   "se_busca": se_busca, "motivo_salto": motivo},
        "nombre": {"tokens": tokens_significativos(crudo),
                   "refs": sorted(extraer_referencias(crudo))},
    }


# --------------------------------------------------------------------------
# Busqueda en el dataset de registros
# --------------------------------------------------------------------------

CAMPOS = ("rsynso,producto,titular,estadoregistro,fechavencimiento,"
          "fechaexpedicion,grupo,modalidad,usos,expediente,nivelriesgo,"
          "nombredireccion,rol,nombrerol,vidautil")


def _dedupe(filas):
    """El dataset repite filas por rol del titular; deja una por registro+producto."""
    vistos = set()
    salida = []
    for f in filas:
        clave = (
            (f.get("rsynso") or "").strip().upper(),
            normalizar(f.get("producto") or ""),
            normalizar(f.get("titular") or ""),
        )
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append(f)
    return salida


_EXPR_CANON = ("replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','')")


def formas_codigo(cod):
    """Las formas con las que puede estar guardado el codigo en rsynso."""
    formas = []
    for f in (cod["canon"], cod["base"]):
        for g in (f, ("INVIMA" + f) if f else None):
            if g and g not in formas:
                formas.append(g)
    return formas


def where_codigo_exacto(cod):
    return " or ".join("%s = '%s'" % (_EXPR_CANON, f) for f in formas_codigo(cod))


def where_codigo_prefijo(cod):
    b = cod["base"]
    return "%s like '%s%%' or %s like 'INVIMA%s%%'" % (_EXPR_CANON, b, _EXPR_CANON, b)


def clasificar_codigo(filas, cod):
    """Separa las filas que son este codigo de las que son otra revision."""
    exactas, otras = [], []
    for f in filas:
        base_r, rev_r = partir_codigo(_canon_crudo(f.get("rsynso") or ""))
        if base_r != cod["base"]:
            continue
        if rev_r == cod["revision"] or rev_r is None or cod["revision"] is None:
            exactas.append(f)
        else:
            otras.append(f)
    return exactas, otras


def buscar_por_codigo(cod):
    """Busca el codigo normalizado. Devuelve (filas, nivel, consulta_usada)."""
    consulta = where_codigo_exacto(cod)
    filas = socrata(API_RS, {"$where": consulta, "$select": CAMPOS, "$limit": 200})
    exactas, otras = clasificar_codigo(filas, cod)
    if exactas:
        return _dedupe(exactas), "exacta", consulta
    if otras:
        return _dedupe(otras), "otra_revision", consulta
    consulta = where_codigo_prefijo(cod)
    filas = socrata(API_RS, {"$where": consulta, "$select": CAMPOS, "$limit": 200})
    exactas, otras = clasificar_codigo(filas, cod)
    if exactas:
        return _dedupe(exactas), "exacta", consulta
    if otras:
        return _dedupe(otras), "otra_revision", consulta
    return [], None, consulta


def _consulta_like(tokens):
    return " and ".join("upper(producto) like '%%%s%%'" % t.upper() for t in tokens)


def _buscar_texto(tokens, limite=MAX_CANDIDATOS):
    """Busqueda de texto completo de Socrata ($q): usa el indice, es la mas rapida."""
    crudo = http_get(API_RS, {
        "$q": " ".join(tokens),
        "$select": CAMPOS,
        "$limit": limite,
    }, reintentos=1)
    datos = json.loads(crudo)
    if not isinstance(datos, list):
        raise ErrorFuente("respuesta inesperada del buscador de texto")
    return datos


def buscar_por_nombre(consulta, tokens):
    """
    Busca candidatos por nombre, de la forma mas barata a la mas cara:

      1) texto completo de Socrata con todos los terminos (usa indice)
      2) texto completo con el termino mas largo
      3) LIKE con todos los terminos, y se va relajando
      4) LIKE por prefijo de 5 letras (capta variantes de escritura)

    Devuelve (filas, estrategia_usada).
    """
    if not tokens:
        return [], "sin tokens"
    orden = sorted(tokens, key=len, reverse=True)

    # Una estrategia que falla no puede tumbar la consulta completa: datos.gov.co
    # responde 403 a algunas busquedas de texto (por ejemplo "$q=echo free").
    try:
        filas = _buscar_texto(orden[:6])
    except ErrorFuente:
        filas = []
    if filas:
        return _dedupe(filas), "texto completo (%s)" % " ".join(orden[:6])
    try:
        filas = _buscar_texto(orden[:1])
    except ErrorFuente:
        filas = []
    if filas:
        return _dedupe(filas), "texto completo (%s)" % orden[0]

    intentos = []
    if len(orden) >= 3:
        intentos.append(("todos los terminos", orden[:4]))
    if len(orden) >= 2:
        intentos.append(("dos terminos", orden[:2]))
    intentos.append(("un termino", orden[:1]))

    for etiqueta, grupo in intentos:
        try:
            filas = socrata(API_RS, {
                "$where": _consulta_like(grupo),
                "$select": CAMPOS,
                "$limit": MAX_CANDIDATOS,
            })
        except ErrorFuente:
            continue
        if filas:
            return _dedupe(filas), etiqueta

    raiz = orden[0][:5]
    if len(raiz) >= 4:
        try:
            filas = socrata(API_RS, {
                "$where": "upper(producto) like '%%%s%%'" % raiz.upper(),
                "$select": CAMPOS,
                "$limit": MAX_CANDIDATOS,
            })
        except ErrorFuente:
            filas = []
        if filas:
            return _dedupe(filas), "prefijo '%s'" % raiz
    return [], "sin resultados"


def buscar_marca_suplemento(registro):
    """Trae MARCA y presentacion del dataset de suplementos dietarios."""
    reg = escapar_soql(registro)
    if not reg:
        return None
    try:
        filas = socrata(API_SUP, {
            "$where": "upper(registro_sanitario) like '%%%s%%'" % reg,
            "$limit": 3,
        })
    except ErrorFuente:
        return None
    if not filas:
        return None
    f = filas[0]
    return {
        "marca": f.get("marca"),
        "presentacion": f.get("presentacioncomercial"),
        "expediente": f.get("expediente"),
    }


# --------------------------------------------------------------------------
# Puntaje de coincidencia
# --------------------------------------------------------------------------

def puntuar(consulta_norm, tokens_q, refs, fila):
    """
    Compara la consulta contra un candidato.

    Devuelve un dict con cobertura de terminos, si la frase aparece literal,
    si alguna referencia del texto aparece en el registro, y la etiqueta de
    identidad: 'confirmada' solo cuando hay una prueba real de que es el mismo
    producto (frase literal o referencia), nunca por parecido de categoria.
    """
    producto = fila.get("producto") or ""
    texto_norm = normalizar(" ".join([
        producto,
        fila.get("titular") or "",
        fila.get("usos") or "",
        fila.get("modalidad") or "",
    ]))
    toks_c = set(texto_norm.split())

    cubiertos = [t for t in tokens_q if t in toks_c]
    cobertura = (len(cubiertos) / len(tokens_q)) if tokens_q else 0.0

    frase = bool(consulta_norm) and consulta_norm in normalizar(producto)

    refs_encontradas = []
    for r in refs:
        if r and (r in texto_norm or r.upper() in (producto or "").upper()):
            refs_encontradas.append(r)

    # Un solo termino cubierto de varios no basta: 'echo free' contra "PECHO DE
    # PAVO ... FAT FREE" cubre 'free' por azar. Se exige mas de la mitad, o al
    # menos dos terminos cuando la consulta trae varios.
    suficiente = (
        len(tokens_q) == 1 and cobertura == 1.0
        or cobertura > 0.5
        or (len(cubiertos) >= 2 and cobertura >= 0.5)
    )
    if frase or refs_encontradas:
        identidad = "confirmada"
    elif suficiente and cobertura > 0:
        identidad = "parcial"
    else:
        identidad = "descartable"

    return {
        "cobertura": round(cobertura, 2),
        "terminos_cubiertos": cubiertos,
        "frase_literal": frase,
        "referencias": refs_encontradas,
        "identidad": identidad,
    }


# --------------------------------------------------------------------------
# Clasificacion de categoria
# --------------------------------------------------------------------------

MAPA_TIPO = {
    "suplemento": "SUPLEMENTO DIETARIO", "suplementos": "SUPLEMENTO DIETARIO",
    "alimento": "ALIMENTO Y BEBIDA", "alimentos": "ALIMENTO Y BEBIDA",
    "bebida": "ALIMENTO Y BEBIDA", "cosmetico": "COSMETICO",
    "cosmetica": "COSMETICO", "medicamento": "MEDICAMENTO",
    "dispositivo": "DISPOSITIVO MEDICO", "aseo": "ASEO Y LIMPIEZA",
    "plaguicida": "PLAGUICIDA", "odontologico": "ODONTOLOGICO SOBRE MEDIDA",
    "dental": "ODONTOLOGICO SOBRE MEDIDA",
    "veterinario": "COSMETICO VETERINARIO",
    "no aplica": None, "otro": None, "ninguna": None, "na": None,
}


def _texto_discrepancia(forzada, sugerido):
    return ("Declaraste «%s», pero el nombre del producto sugiere %s. Tu "
            "declaración manda para la exención, pero no limpia la prohibición: "
            "mientras no se aclare, no lo pautes." % (forzada, sugerido))


def clasificar_categoria(texto, forzada=None, grupo=None, direccion=None,
                         es_codigo=False):
    """
    Determina la categoria del producto, la autoridad que lo vigila y sobre que
    se apoya la clasificacion.

    Orden de autoridad:
      1. el dato del registro, cuando la consulta trae un codigo (origen
         "dato": es la fuente autoritativa);
      2. el tipo que declaro el usuario con --tipo (origen "tipo"). Prevalece
         para la ruta de exención, pero no limpia una prohibición: si el nombre
         dispara una regla de categoria prohibida y el tipo no coincide, queda
         la advertencia y el motivo de la discrepancia;
      3. el grupo o la direccion de un registro candidato (origen "candidato":
         no esta verificado para el producto consultado);
      4. reglas por palabras del nombre (origen "palabras").

    Devuelve {categoria, requiere_registro, senales, autoridad,
    prohibido_pautar, prohibicion_confirmada, discrepancia, origen, ambito,
    base_legal}.
    """
    t = " %s " % normalizar(texto)
    sugerido_bucal = (_contiene(t, PALABRAS_BUCAL)
                      and _contiene(t, PALABRAS_SOBRE_MEDIDA))
    sugerido_animal = (_contiene(t, PALABRAS_ANIMAL)
                       and _contiene(t, PALABRAS_PRODUCTO_ANIMAL))

    def _bucal(origen, confirmada, discrepancia=None, senales=None):
        return _categoria("ODONTOLOGICO SOBRE MEDIDA",
                          senales or ["producto bucal sobre medida"],
                          requiere=False, prohibido=True, origen=origen,
                          confirmada=confirmada, discrepancia=discrepancia)

    def _animal(origen, discrepancia=None, senales=None):
        return _categoria("COSMETICO VETERINARIO",
                          senales or ["producto de uso animal"],
                          requiere=None, autoridad="ICA", origen=origen,
                          discrepancia=discrepancia)

    # 1. el dato del registro, cuando la consulta trae el codigo
    if es_codigo and (direccion or grupo):
        clave = None
        if direccion:
            clave = DIRECCION_A_CATEGORIA.get(normalizar(direccion).upper())
        if clave is None and grupo:
            clave = GRUPO_A_CATEGORIA.get(normalizar(grupo).upper())
        if clave:
            senal = ("dirección del INVIMA: %s" % direccion if direccion
                     else "grupo del registro: %s" % grupo)
            return _categoria(clave, [senal], origen="dato", clave=clave)

    # 2. el tipo declarado por el usuario
    if forzada:
        f = normalizar(forzada)
        if f not in MAPA_TIPO:
            return {"categoria": "DESCONOCIDA", "requiere_registro": None,
                    "senales": ["valor de --tipo no reconocido: %s" % forzada],
                    "autoridad": "INVIMA", "prohibido_pautar": False,
                    "prohibicion_confirmada": False, "discrepancia": None,
                    "origen": "tipo", "ambito": None,
                    "base_legal": BASE_LEGAL["SIN_CITA"]}
        declarado = MAPA_TIPO[f]
        if sugerido_bucal and declarado != "ODONTOLOGICO SOBRE MEDIDA":
            return _bucal("palabras", False,
                          _texto_discrepancia(forzada,
                                              "un dispositivo bucal sobre medida"))
        if sugerido_animal and declarado != "COSMETICO VETERINARIO":
            return _animal("palabras",
                           _texto_discrepancia(forzada,
                                               "un producto de uso animal"))
        if declarado is None:
            return _categoria("NO REGULADO POR INVIMA",
                              ["indicado por el usuario"], requiere=False,
                              origen="tipo")
        if declarado == "ODONTOLOGICO SOBRE MEDIDA":
            cat = _bucal("tipo", True, senales=["indicado por el usuario"])
            cat["tipo_declarado"] = forzada
            return cat
        if declarado == "COSMETICO VETERINARIO":
            return _animal("tipo", senales=["indicado por el usuario"])
        return _categoria(declarado, ["indicado por el usuario"], origen="tipo")

    # 3. sin tipo declarado: primero las dos reglas propias del nombre
    if sugerido_bucal:
        # Por palabras no se afirma una prohibicion: se advierte.
        return _bucal("palabras", False)
    if sugerido_animal:
        return _animal("palabras")

    # 4. el registro candidato, sin estar verificado para este producto
    if grupo or direccion:
        clave = None
        if direccion:
            clave = DIRECCION_A_CATEGORIA.get(normalizar(direccion).upper())
        if clave is None and grupo:
            clave = GRUPO_A_CATEGORIA.get(normalizar(grupo).upper())
        if clave:
            senal = ("dirección del INVIMA: %s" % direccion if direccion
                     else "grupo del registro: %s" % grupo)
            return _categoria(clave, [senal], origen="candidato", clave=clave)

    # 5. palabras del nombre
    for nombre, palabras in CATEGORIAS:
        for p in palabras:
            if " %s " % normalizar(p) in t:
                return _categoria(nombre, [p], origen="palabras", clave=nombre)
    for nombre, palabras in PALABRAS_NO_VIGILADAS:
        for p in palabras:
            if " %s " % normalizar(p) in t:
                return _categoria(nombre, [p], requiere=False, origen="palabras")
    return {"categoria": "DESCONOCIDA", "requiere_registro": None,
            "senales": [], "autoridad": "INVIMA", "prohibido_pautar": False,
            "prohibicion_confirmada": False, "discrepancia": None,
            "origen": "palabras", "ambito": None,
            "base_legal": BASE_LEGAL["SIN_CITA"]}


# --------------------------------------------------------------------------
# Alertas sanitarias (buscador oficial del INVIMA)
# --------------------------------------------------------------------------

RE_ARTICLE = re.compile(r'<article class="inv-lst-tarjeta(.*?)</article>', re.S)
RE_NUMERO = re.compile(r'inv-lst-numero">\s*([^<]+?)\s*</span>')
RE_TITULO = re.compile(r'inv-lst-tarjeta-titulo[^>]*>\s*<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
RE_DIRECCION = re.compile(r'inv-lst-direccion[^>]*>.*?<span>([^<]+)</span>', re.S)
RE_TAG = re.compile(r'inv-lst-tag[^>]*>([^<]+)</span>')
RE_FECHA = re.compile(r'data-oe-expression="alerta\.fecha_publicacion">([^<]+)</span>')
RE_MOTIVO = re.compile(r'</span>\s*·\s*([^<]+)</span>')
RE_TOTAL = re.compile(r'(\d+)\s+documentos?\s+para')


def _limpiar_html(trozo):
    return htmlmod.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", trozo))).strip()


def consultar_alertas(termino):
    """
    Consulta el buscador de alertas del INVIMA y devuelve las tarjetas.

    Ojo: el buscador hace coincidencia laxa (devuelve documentos que mencionan
    el termino en cualquier parte del texto, incluso con palabras parecidas),
    asi que aqui solo se extraen los datos; la clasificacion se hace despues.
    """
    try:
        crudo = http_get(URL_ALERTAS, {"q": termino}, acepta="text/html")
    except ErrorFuente as e:
        raise ErrorFuente("no se pudo consultar el buscador de alertas (%s)" % e)

    total = 0
    m = RE_TOTAL.search(_limpiar_html(crudo))
    if m:
        total = int(m.group(1))

    alertas = []
    for bloque in RE_ARTICLE.findall(crudo):
        num = RE_NUMERO.search(bloque)
        tit = RE_TITULO.search(bloque)
        if not tit:
            continue
        enlace = tit.group(1)
        titulo = _limpiar_html(tit.group(2))
        dir_m = RE_DIRECCION.search(bloque)
        tag_m = RE_TAG.search(bloque)
        fecha_m = RE_FECHA.search(bloque)
        motivo_m = RE_MOTIVO.search(bloque)
        alertas.append({
            "numero": _limpiar_html(num.group(1)) if num else "",
            "titulo": titulo,
            "direccion": _limpiar_html(dir_m.group(1)) if dir_m else "",
            "tipo": _limpiar_html(tag_m.group(1)) if tag_m else "",
            "fecha": _limpiar_html(fecha_m.group(1)) if fecha_m else "",
            "motivo": _limpiar_html(motivo_m.group(1)) if motivo_m else "",
            "url": urllib.parse.urljoin(URL_ALERTAS, enlace),
            "termino_buscado": termino,
        })
    return alertas, total


def _coincide_titulo(termino, titulo):
    """True si el termino aparece como palabra (o pegado) en el titulo."""
    t_tit = normalizar(titulo)
    t_ter = normalizar(termino)
    if not t_ter:
        return False
    if t_ter in t_tit.replace(" ", "") or (" %s " % t_ter) in (" %s " % t_tit):
        return True
    toks = [x for x in t_ter.split() if len(x) >= 3]
    if len(toks) >= 2 and all(t in t_tit.split() for t in toks):
        return True
    return False


def buscar_alertas(terminos, identidad=None, producto=None, titular=None):
    """
    Busca alertas para varios terminos y clasifica cada hallazgo:
      - 'producto': el nombre del producto (o la consulta completa) aparece en
        el titulo de la alerta
      - 'titular': el nombre del titular aparece en el titulo de la alerta
      - 'relacionada': el buscador la devolvio por parecido de texto, pero el
        titulo no coincide: sirve como pista, nunca como veredicto

    'identidad' son los terminos que representan el producto buscado tal cual
    (la consulta completa). Un termino suelto y generico como 'biotina' NO
    convierte una alerta en coincidencia: eso produce falsos positivos.
    """
    identidad = [t for t in (identidad or []) if t]
    resultados = {}
    consultados = []
    totales = {}
    for termino in terminos:
        termino = (termino or "").strip()
        if len(termino) < 3 or termino.lower() in [c.lower() for c in consultados]:
            continue
        consultados.append(termino)
        alertas, total = consultar_alertas(termino)
        totales[termino] = total
        for a in alertas:
            clave = (a["numero"], normalizar(a["titulo"])[:60])
            nivel = "relacionada"
            if producto and _coincide_titulo(producto, a["titulo"]):
                nivel = "producto"
            elif titular and _coincide_titulo(titular, a["titulo"]):
                nivel = "titular"
            elif any(_coincide_titulo(t, a["titulo"]) for t in identidad):
                nivel = "producto"
            previo = resultados.get(clave)
            if previo and previo["coincidencia"] == "producto":
                continue
            a = dict(a)
            a["coincidencia"] = nivel
            resultados[clave] = a
    orden = {"producto": 0, "titular": 1, "relacionada": 2}
    lista = sorted(resultados.values(), key=lambda x: (orden[x["coincidencia"]], x["numero"]))
    return lista, consultados, totales


# --------------------------------------------------------------------------
# Evaluacion
# --------------------------------------------------------------------------

def _fila_a_registro(fila, hoy):
    venc = fecha_iso(fila.get("fechavencimiento"))
    exp = fecha_iso(fila.get("fechaexpedicion"))
    estado = (fila.get("estadoregistro") or "").strip() or "sin estado"
    dias = (venc - hoy).days if venc else None
    es_vigente = estado.lower() == "vigente"
    contradiccion = None
    if venc is not None:
        if es_vigente and dias < 0:
            contradiccion = "el estado dice 'Vigente' pero la fecha de vencimiento ya paso"
        elif not es_vigente and dias >= 0:
            contradiccion = ("el estado dice '%s' pero la fecha de vencimiento "
                             "esta en el futuro" % estado)
    if exp and exp.year == 1900:
        exp = None
    return {
        "registro": (fila.get("rsynso") or "").strip(),
        "producto": (fila.get("producto") or "").strip(),
        "titular": (fila.get("titular") or "").strip(),
        "estado": estado,
        "vigente": es_vigente,
        "fecha_expedicion": fmt_fecha(exp),
        "fecha_vencimiento": fmt_fecha(venc),
        "dias_para_vencer": dias,
        "grupo": (fila.get("grupo") or "").strip(),
        "modalidad": (fila.get("modalidad") or "").strip(),
        "usos": (fila.get("usos") or "").strip(),
        "expediente": (fila.get("expediente") or "").strip(),
        "direccion": (fila.get("nombredireccion") or "").strip(),
        "clase": (fila.get("nivelriesgo") or "").strip(),
        "rol": (fila.get("nombrerol") or "").strip(),
        "contradiccion": contradiccion,
    }


def _mejor(registros, identidades):
    """Primer registro con identidad aceptable, prefiriendo vigentes."""
    pool = [r for r in registros if r.get("identidad") in identidades]
    if not pool:
        return None
    vigentes = [r for r in pool if r["vigente"]]
    if vigentes:
        return sorted(vigentes, key=lambda r: (r["contradiccion"] is not None,
                                              r["dias_para_vencer"] or 99999))[0]
    return pool[0]


def _motivo_nada(res):
    """Frase para cuando no apareció nada, ni por código ni por nombre."""
    b = res.get("busqueda") or {}
    c = b.get("codigo") or {}
    if c.get("se_busco"):
        return ("No aparece ningún registro para «%s» en el dataset del INVIMA: se "
                "buscó el código %s en la columna rsynso y el nombre con los términos "
                "[%s]." % (res["consulta"], c.get("canon"),
                           ", ".join((b.get("nombre") or {}).get("tokens") or []) or "ninguno"))
    return ("No aparece ningún registro para «%s» en el dataset del INVIMA "
            "(búsqueda por nombre: %s)." % (res["consulta"],
                                            res.get("estrategia_busqueda", "")))


def evaluar(consulta, tipo_forzado=None, sin_alertas=False, limite=5,
            titular=None):
    hoy = dt.date.today()
    res = {
        "consulta": consulta,
        "fecha_consulta": hoy.isoformat(),
        "tipo": None,
        "semaforo": None,
        "estado": None,
        "via_confirmacion": None,
        "base_legal": None,
        "resumen": "",
        "motivos": [],
        "categoria": None,
        "registros": [],
        "alertas": [],
        "avisos": [],
        "consultas_api": [],
        "fuentes": {
            "registros": URL_FUENTE_RS,
            "alertas": URL_ALERTAS,
        },
    }
    norm = normalizar_consulta(consulta)
    res["normalizado"] = norm
    cod = norm["codigo"]
    tokens_q = norm["nombre"]["tokens"]
    refs = set(norm["nombre"]["refs"])
    res["terminos_busqueda"] = tokens_q
    if refs:
        res["referencias_detectadas"] = sorted(refs)

    filas_cod, nivel, consulta_soql = [], None, None
    if cod["se_busca"]:
        filas_cod, nivel, consulta_soql = buscar_por_codigo(cod)
        res["consultas_api"].append("rsynso (%s)" % consulta_soql)

    filas_nom, estrategia = [], "sin tokens"
    if tokens_q:
        filas_nom, estrategia = buscar_por_nombre(consulta, tokens_q)
        res["consultas_api"].append("busqueda por nombre (%s)" % estrategia)
    res["estrategia_busqueda"] = estrategia

    regs_cod = []
    for f in filas_cod:
        r = _fila_a_registro(f, hoy)
        r["identidad"] = "confirmada"
        regs_cod.append(r)

    consulta_norm = " ".join(tokens_q)
    regs_nom = []
    for f in filas_nom:
        r = _fila_a_registro(f, hoy)
        r.update(puntuar(consulta_norm, tokens_q, refs, f))
        regs_nom.append(r)
    if titular:
        # El titular lo declara el usuario. Sirve para afinar el candidato, pero
        # no es evidencia: nada autodeclarado llega a verde.
        objetivo = set(tokens_significativos(titular))
        for r in regs_nom:
            toks = set(tokens_significativos(r["titular"]))
            if objetivo and toks and (len(objetivo & toks) / float(len(objetivo))) >= 0.8:
                r["identidad"] = "confirmada"
                r["confirmado_por"] = "titular"
        if any(r.get("confirmado_por") == "titular" for r in regs_nom):
            res["titular_confirmado"] = titular
    descartados = [r for r in regs_nom if r["identidad"] == "descartable"]
    if descartados:
        res["descartados"] = {"total": len(descartados),
                              "ejemplo": descartados[0]["producto"][:110]}
    regs_nom = [r for r in regs_nom if r["identidad"] != "descartable"]
    regs_nom.sort(key=lambda r: ({"confirmada": 0, "parcial": 1}.get(r["identidad"], 2),
                                 -r["cobertura"], 0 if r["vigente"] else 1))

    confirmadas = [r for r in regs_nom if r["identidad"] == "confirmada"]
    parciales = [r for r in regs_nom if r["identidad"] == "parcial"]

    if nivel in ("exacta", "otra_revision"):
        res["tipo"] = "registro"
        res["via"] = "codigo" if nivel == "exacta" else "codigo_otra_revision"
        res["registro_consultado"] = cod["canon"]
        res["registros"] = sorted(regs_cod, key=lambda r: (
            0 if r["vigente"] else 1,
            -(r["dias_para_vencer"] if r["dias_para_vencer"] is not None else -99999),
            r["registro"], r["producto"]))
        if nivel == "otra_revision":
            r0 = res["registros"][0]
            rev_r = partir_codigo(_canon_crudo(r0["registro"]))[1]
            res["avisos"].append(
                "El registro %s aparece en el dataset con la revisión R%s; se usa esa fila."
                % (r0["registro"], rev_r))
        res["candidatos_por_nombre"] = [
            {"registro": r["registro"], "producto": r["producto"][:90],
             "titular": r["titular"], "identidad": r["identidad"]}
            for r in confirmadas[:3]]
        if res["candidatos_por_nombre"]:
            c0 = res["candidatos_por_nombre"][0]
            res["avisos"].append(
                "El nombre también coincide con el registro %s (%s). Se usó el código."
                % (c0["registro"], c0["producto"]))
    elif confirmadas:
        res["tipo"] = "nombre"
        res["via"] = "nombre_confirmada"
        res["registros"] = regs_nom
        res["total_candidatos"] = len(regs_nom)
    elif parciales:
        res["tipo"] = "nombre"
        res["via"] = "nombre_candidatos"
        res["registros"] = regs_nom
        res["total_candidatos"] = len(regs_nom)
    else:
        res["tipo"] = "sin_resultado"
        res["via"] = "ninguna"
        res["registros"] = []

    res["busqueda"] = {
        "codigo": {"base": cod["base"], "revision": cod["revision"],
                   "canon": cod["canon"], "se_busco": cod["se_busca"],
                   "motivo_salto": cod["motivo_salto"], "nivel": nivel,
                   "coincidencias": len(regs_cod), "consulta": consulta_soql},
        "nombre": {"tokens": tokens_q, "estrategia": estrategia,
                   "confirmadas": len(confirmadas), "parciales": len(parciales),
                   "descartados": len(descartados)},
    }

    # ---- marca (solo suplementos: el dataset principal no la trae) ----
    for r in res["registros"][:2]:
        if "SUPLEMENTO" in (r.get("grupo") or "").upper() and r.get("registro"):
            extra = buscar_marca_suplemento(r["registro"])
            if extra and extra.get("marca"):
                r["marca"] = extra["marca"]
                res["consultas_api"].append("marca en dataset de suplementos")

    # ---- categoria ----
    # Una sola llamada: la precedencia (dato, tipo declarado, candidato,
    # palabras) vive en clasificar_categoria.
    es_codigo = res["via"] in ("codigo", "codigo_otra_revision")
    # La categoria del candidato se toma del mismo registro del que habla el
    # veredicto, para que la salida no cite dos registros distintos.
    r_cat = _mejor(res["registros"], ("confirmada",))
    if r_cat is None or not (r_cat.get("direccion") or r_cat.get("grupo")):
        r_cat = _mejor(res["registros"], ("parcial",))
    if r_cat is None or not (r_cat.get("direccion") or r_cat.get("grupo")):
        r_cat = None
        for cand in res["registros"]:
            if cand.get("direccion") or cand.get("grupo"):
                r_cat = cand
                break
    if es_codigo and res["registros"]:
        r0 = res["registros"][0]
        cat = clasificar_categoria(consulta, tipo_forzado,
                                   grupo=r0.get("grupo"),
                                   direccion=r0.get("direccion"),
                                   es_codigo=True)
    elif r_cat is not None:
        cat = clasificar_categoria(consulta, tipo_forzado,
                                   grupo=r_cat.get("grupo"),
                                   direccion=r_cat.get("direccion"))
        if cat.get("origen") == "candidato":
            cat["registro_candidato"] = r_cat["registro"]
    else:
        cat = clasificar_categoria(consulta, tipo_forzado)
    res["categoria"] = cat
    if cat.get("origen") == "candidato":
        res["avisos"].append(
            "La categoría %s sale del registro candidato %s, no de un dato "
            "verificado para tu producto." % (legible(cat["categoria"]),
                                              cat.get("registro_candidato", "")))

    titular_discrepa = False
    if titular and es_codigo and res["registros"]:
        objetivo = set(tokens_significativos(titular))
        coincide = False
        for r in res["registros"]:
            toks = set(tokens_significativos(r["titular"]))
            if objetivo and toks and (len(objetivo & toks) / float(len(objetivo))) >= 0.8:
                coincide = True
        if not coincide:
            titular_discrepa = True
            res["avisos"].append(
                "El titular del registro (%s) no coincide con el importador que "
                "indicaste (%s). Puede que ese número sea de otro producto o de "
                "otro importador: confírmalo antes de usarlo." % (
                    res["registros"][0]["titular"], titular))

    # ---- alertas ----
    if not sin_alertas:
        terminos = []
        if res["via"] in ("codigo", "codigo_otra_revision") and res["registros"]:
            r0 = res["registros"][0]
            terminos += tokens_significativos(r0["producto"])[:2]
            terminos += [" ".join(tokens_significativos(r0["titular"])[:2])]
        else:
            terminos.append(consulta.strip())
            pegado = re.sub(r"\s+", "", consulta.strip())
            if pegado != consulta.strip():
                terminos.append(pegado)
            sig = tokens_significativos(consulta)
            if sig:
                terminos.append(max(sig, key=len))
        producto_ref = None
        titular_ref = None
        identidad = []
        if res["via"] not in ("codigo", "codigo_otra_revision"):
            identidad = [consulta.strip(), re.sub(r"\s+", "", consulta.strip())]
        if res["registros"]:
            producto_ref = res["registros"][0]["producto"]
            titular_ref = res["registros"][0]["titular"]
        alertas, consultados, totales = buscar_alertas(
            terminos, identidad=identidad, producto=producto_ref, titular=titular_ref)
        res["alertas"] = alertas
        res["terminos_alertas"] = consultados
        res["alertas_totales_por_termino"] = totales

    # ---- semaforo ----
    fuertes = [a for a in res["alertas"] if a["coincidencia"] in ("producto", "titular")]
    mejor_conf = _mejor(res["registros"], ("confirmada",))
    mejor_parc = _mejor(res["registros"], ("parcial",))
    requiere = cat["requiere_registro"]
    prohibido = bool(cat.get("prohibido_pautar"))
    autoridad = cat.get("autoridad") or "INVIMA"
    origen = cat.get("origen") or "palabras"
    via = ("numero" if es_codigo
           else ("titular" if res.get("titular_confirmado") else "nombre"))
    res["via_confirmacion"] = via
    res["base_legal"] = cat.get("base_legal")

    def _poner(estado, resumen, motivos=()):
        res["estado"] = estado
        res["semaforo"] = ESTADOS[estado][0]
        res["resumen"] = resumen
        for m in motivos:
            res["motivos"].append(m)

    def _vigente_limpio(r):
        return (r["vigente"] and not r["contradiccion"]
                and (r["dias_para_vencer"] is None
                     or r["dias_para_vencer"] > DIAS_AVISO_VENCIMIENTO))

    if nivel == "exacta" and not regs_cod:
        # Defensa ante una respuesta inconsistente: la busqueda afirmo coincidencia
        # exacta, pero no entrego filas. La ruta normal nunca debe producirlo.
        _poner("AVERIGUA",
               "El código figura como coincidencia exacta, pero no llegó ninguna fila")
        res["motivos"].append(
            "La búsqueda devolvió un nivel exacto sin datos del registro. No se puede "
            "confirmar su estado: vuelve a consultar el código en el buscador del "
            "INVIMA antes de usarlo.")
    elif fuertes:
        a = fuertes[0]
        if es_codigo:
            # El codigo identifica el producto: la alerta si es evidencia.
            _poner("ALERTA",
                   "Alerta sanitaria del INVIMA sobre este producto o su titular")
            res["motivos"].append(
                "Una alerta sanitaria pesa más que cualquier registro: no pautes ni "
                "vendas el producto mientras no esté aclarado.")
            if a["coincidencia"] == "titular":
                res["motivos"].append(
                    "La coincidencia es por el TITULAR del registro, no por el nombre "
                    "del producto: revisa el PDF de la alerta para saber qué producto "
                    "exacto señala.")
        else:
            # La coincidencia es solo por nombre o por titular de un candidato: no
            # prueba que la alerta sea de este producto.
            _poner("ALERTA_POR_CONFIRMAR",
                   "Hay una alerta que coincide: confirma que sea tu producto")
            if a["coincidencia"] == "titular":
                res["motivos"].append(
                    "La coincidencia es por el TITULAR de un registro candidato, no "
                    "por el nombre del producto: puede señalar otro producto de esa "
                    "misma empresa.")
            else:
                res["motivos"].append(
                    "La coincidencia es por el nombre del producto, y los nombres de "
                    "catálogo son genéricos: puede tratarse de otra marca con el "
                    "mismo nombre.")
            res["motivos"].append(
                "Pide el número de registro al proveedor y consúltalo: con el código "
                "verificado la alerta pasa a ser un veredicto. Mientras tanto, abre "
                "el PDF y compara marca, lote y titular antes de seguir con la "
                "campaña.")
    elif prohibido and cat.get("prohibicion_confirmada"):
        # Prohibicion confirmada: la categoria la declaro el usuario y la norma
        # esta verificada.
        tipo_txt = cat.get("tipo_declarado") or "odontológico"
        _poner("PROHIBIDO_PAUTAR",
               "No se puede pautar según el tipo que declaraste")
        res["motivos"].append(
            "Según el tipo que declaraste, %s, la Resolución 214 de 2022 (artículo "
            "31) prohíbe la publicidad de estos dispositivos y la Circular Externa "
            "008 de 2025 lo confirma: no debe existir ningún tipo de publicidad "
            "dirigida al público general. La premisa es tu declaración, no una "
            "verificación del producto." % tipo_txt)
        res["motivos"].append(
            "Pautarlo no es un problema de registro: es un problema de publicidad. "
            "Si en realidad es un kit para el consumidor y no un dispositivo sobre "
            "medida, entonces es dispositivo médico y exige registro.")
        if cat.get("discrepancia"):
            res["motivos"].append(cat["discrepancia"])
    elif prohibido:
        # Por palabras del nombre no se afirma una prohibicion: se advierte.
        _poner("PROHIBICION_POR_CONFIRMAR",
               "Puede ser un producto que no se puede pautar: confírmalo")
        res["motivos"].append(
            "El nombre del producto apunta a un dispositivo bucal sobre medida. "
            "La Resolución 214 de 2022 (artículo 31) prohíbe expresamente su "
            "publicidad y la Circular Externa 008 de 2025 lo confirma: no debe "
            "existir ningún tipo de publicidad dirigida al público general.")
        res["motivos"].append(
            "Pero esa clasificación sale del nombre, no de un dato del producto: "
            "por eso es una advertencia y no una prohibición confirmada. Si es un "
            "kit de carillas para el consumidor y no un dispositivo sobre medida, "
            "entonces es dispositivo médico y exige registro.")
        if cat.get("discrepancia"):
            res["motivos"].append(cat["discrepancia"])
        res["avisos"].append(
            "Confirma con el proveedor si es sobre medida (con prescripción) o un "
            "kit de venta libre (con registro). Mientras no lo sepas, no lo pautes.")
    elif autoridad != "INVIMA" and not mejor_conf:
        _poner("OTRA_AUTORIDAD", "Lo vigila el %s, no el INVIMA" % autoridad)
        res["motivos"].append(
            "El producto es de uso animal: los cosméticos de uso veterinario se "
            "registran ante el ICA (Resolución 54 de 2020 y Resolución 1578 de "
            "2022), no ante el INVIMA.")
        res["motivos"].append(
            "Que no aparezca en el dataset del INVIMA no dice nada sobre su "
            "legalidad: esa verificación hay que hacerla en el ICA.")
        if cat.get("discrepancia"):
            res["motivos"].append(cat["discrepancia"])
    elif es_codigo:
        r = res["registros"][0]
        if _vigente_limpio(r) and titular_discrepa:
            # El numero existe y esta vigente, pero a nombre de otra empresa: el
            # dato sostiene que ese registro existe, no que cubra este producto.
            _poner("AVERIGUA",
                   "El número existe pero está a nombre de otro importador: "
                   "confírmalo antes de usarlo")
            res["motivos"].append(
                "El registro %s está %s, vence el %s y su titular es %s; tú "
                "indicaste %s. Puede ser el número de otra referencia o de otro "
                "importador, y entonces no cubre tu producto." % (
                    r["registro"], r["estado"].lower(), r["fecha_vencimiento"],
                    r["titular"].rstrip("."), titular))
            res["motivos"].append(
                "Pide al proveedor el número de registro del producto que vas a "
                "vender y compáralo con el titular que aparece en el dataset. Si "
                "coincide, el veredicto pasa a verde.")
        elif _vigente_limpio(r):
            _poner("CUBIERTO", "Registro verificado y vigente")
            res["motivos"].append(
                "El registro %s está Vigente, vence el %s (%s días) y el titular "
                "es %s." % (r["registro"], r["fecha_vencimiento"],
                            r["dias_para_vencer"], r["titular"].rstrip(".")))
            res["motivos"].append(
                "Confirmado por número de registro: es la única vía que llega a "
                "verde. Queda un paso humano: que ese número sea el del producto "
                "que vas a vender y no el de una referencia parecida.")
        elif r["vigente"] and titular_discrepa:
            # El amarillo es el mismo, pero lo que el usuario tiene que leer
            # primero es que el registro no está a su nombre: si no, cree que el
            # registro es suyo y que lo unico que pasa es que esta venciendo.
            dias = r["dias_para_vencer"]
            if dias is not None and dias < 0:
                _poner("CONTRADICCION_FECHA",
                       "El número es de otro importador y su fecha ya pasó: "
                       "confírmalo antes de usarlo")
            else:
                _poner("POR_VENCER",
                       "El número está por vencer y a nombre de otro importador: "
                       "confírmalo antes de usarlo")
            res["motivos"].append(
                "El titular del registro es %s y tú indicaste %s. Eso pesa más "
                "que la fecha: puede ser el número de otra referencia o de otro "
                "importador, y entonces no cubre tu producto." % (
                    r["titular"].rstrip("."), titular))
            res["motivos"].append(
                "Pide al proveedor el número de registro del producto que vas a "
                "vender y compáralo con el titular del dataset. Si es otro número "
                "y está vigente, el veredicto cambia.")
            if dias is not None and dias < 0:
                res["motivos"].append(
                    "Detalle secundario: la fecha de vencimiento de ese registro "
                    "ya pasó (%s, hace %d días) y el dataset lo sigue marcando "
                    "'Vigente'. No es tu registro y la fecha ya pasó: primero "
                    "confirma de quién es el número." % (
                        r["fecha_vencimiento"], -dias))
            elif dias is not None and dias <= DIAS_AVISO_VENCIMIENTO:
                res["motivos"].append(
                    "Detalle secundario: ese registro vence el %s (quedan %s "
                    "días). No renueves ni tramites nada sobre un registro que no "
                    "está a tu nombre: primero confirma de quién es el número." % (
                        r["fecha_vencimiento"], dias))
            if r["contradiccion"]:
                res["motivos"].append(
                    "Además, el registro figura Vigente pero %s. El dataset puede "
                    "ir desfasado frente al estado real: confirma en el buscador "
                    "del INVIMA." % r["contradiccion"])
        elif r["vigente"] and (r["dias_para_vencer"] is not None
                               and r["dias_para_vencer"] < 0):
            # Fila que dice 'Vigente' con la fecha ya pasada: es la
            # contradiccion del dataset, no una vigencia. Ni dias negativos ni
            # "por vencer".
            _poner("CONTRADICCION_FECHA",
                   "El dataset dice 'Vigente' pero la fecha de vencimiento ya pasó")
            res["motivos"].append(
                "La fecha de vencimiento ya pasó (%s, hace %d días) y el dataset "
                "todavía lo marca 'Vigente'. Es una contradicción del dataset, no "
                "una prueba de que el registro siga vigente: confírmalo en el "
                "buscador del INVIMA antes de pautar." % (
                    r["fecha_vencimiento"], -r["dias_para_vencer"]))
        elif r["vigente"]:
            _poner("POR_VENCER", "Registro vigente pero con algo que revisar")
            if r["contradiccion"]:
                res["motivos"].append(
                    "El registro figura Vigente pero %s. El dataset puede ir "
                    "desfasado frente al estado real: confirma en el buscador del "
                    "INVIMA." % r["contradiccion"])
            if r["dias_para_vencer"] is not None and r["dias_para_vencer"] <= DIAS_AVISO_VENCIMIENTO:
                res["motivos"].append(
                    "Vence el %s: quedan %s días. Si vas a pautar, que el titular "
                    "tramite la renovación ya." % (r["fecha_vencimiento"],
                                                   r["dias_para_vencer"]))
        elif titular_discrepa:
            # Vencido y a nombre de otra empresa: no prueba nada sobre este
            # producto, igual que una alerta que solo coincide por el nombre.
            _poner("AVERIGUA",
                   "El número existe pero está a nombre de otro importador y no "
                   "está vigente: confírmalo antes de usarlo")
            res["motivos"].append(
                "El registro %s figura '%s' (vencimiento %s) y su titular es %s; "
                "tú indicaste %s. Un registro no vigente de otra empresa no dice "
                "nada sobre tu producto." % (
                    r["registro"], r["estado"], r["fecha_vencimiento"],
                    r["titular"].rstrip("."), titular))
            res["motivos"].append(
                "Pide al proveedor el número de registro del producto que vas a "
                "vender: si es otro número y está vigente, el veredicto cambia. "
                "Mientras no lo sepas, no lo pautes.")
        else:
            _poner("NO_VIGENTE", "Registro %s" % r["estado"].lower())
            res["motivos"].append(
                "El registro %s está en estado '%s' (vencimiento %s, titular %s). "
                "Un registro no vigente no cubre el producto: no se puede pautar." % (
                    r["registro"], r["estado"], r["fecha_vencimiento"], r["titular"]))
    else:
        # consulta por nombre: nada de esto llega a verde.
        solo_codigo = (res["tipo"] == "sin_resultado"
                       and not (res.get("busqueda", {})
                                .get("nombre", {}).get("tokens")))
        if solo_codigo:
            canon = ((res.get("busqueda", {}).get("codigo") or {}).get("canon")
                     or consulta)
            _poner("NO_ENCONTRADO",
                   "El código %s no aparece en el dataset del INVIMA" % canon)
            res["motivos"].append(_motivo_nada(res))
            res["motivos"].append(
                "Un código que no aparece puede estar mal copiado, ser de otro "
                "trámite o ser nuevo y no estar aún en el dataset. Pide el número "
                "completo al proveedor y confírmalo en el buscador del INVIMA "
                "antes de usarlo.")
        elif mejor_conf and via == "titular":
            r = mejor_conf
            _poner("AVERIGUA",
                   "El registro parece de tu importador: confirma el número")
            res["motivos"].append(
                "El registro %s (%s) está en estado %s y su titular coincide con el "
                "importador que declaraste: %s." % (
                    r["registro"], r["producto"][:90], r["estado"], r["titular"]))
            if not _vigente_limpio(r):
                res["motivos"].append(
                    "Ojo: ese registro vence el %s y está en estado %s. Aunque fuera "
                    "el tuyo, ya no cubriría el producto." % (
                        r["fecha_vencimiento"], r["estado"]))
            res["motivos"].append(
                "Pero el titular lo escribiste tú y nadie lo verificó: eso no prueba "
                "que ese registro cubra el producto que vas a vender. Pide el número "
                "de registro al proveedor y consúltalo. Solo el número llega a verde.")
        elif mejor_conf:
            r = mejor_conf
            _poner("AVERIGUA", "Solo coincide el nombre: averigua más")
            res["motivos"].append(
                "El nombre de la consulta aparece en el registro %s (%s), titular "
                "%s." % (r["registro"], r["producto"][:90], r["titular"]))
            res["motivos"].append(
                "Estado del registro candidato: %s, vence %s. Se muestra aparte a "
                "propósito: ese registro no está probado como el de tu producto, "
                "así que no convierte el resultado en rojo." % (
                    r["estado"], r["fecha_vencimiento"]))
            res["motivos"].append(
                "Una coincidencia de nombre no prueba que el registro cubra tu "
                "producto: el dataset no trae marca en casi ninguna categoría, así "
                "que los nombres genéricos coinciden con registros de terceros. "
                "Pide el número al proveedor y consúltalo.")
            res["avisos"].append(
                "Nunca se afirma que el producto tiene registro cuando solo "
                "coincide el nombre. Con el número en la mano la respuesta es "
                "definitiva.")
        elif mejor_parc:
            _poner("AVERIGUA", "Candidatos parecidos, ninguno confirmado")
            res["motivos"].append(
                "Hay %d registros parecidos en la categoría (ver candidatos), pero "
                "ninguno se puede confirmar como este producto: no coincide el "
                "nombre completo, ni la marca, ni la referencia." % len(res["registros"]))
            if requiere:
                res["motivos"].append(
                    "La categoría %s exige registro sanitario. Pide el número al "
                    "proveedor: sin él no se puede cerrar la verificación." % legible(cat["categoria"]))
        elif requiere is True:
            _poner("NO_ENCONTRADO", "No aparece registro para este nombre")
            res["motivos"].append(_motivo_nada(res))
            res["motivos"].append(
                "La categoría %s exige registro sanitario (señal detectada: '%s'). "
                "Que no aparezca no prueba que no lo tenga: puede estar registrado "
                "con otro nombre comercial o a nombre del importador. Pide el "
                "número al proveedor; si no lo consigues, no lo pautes." % (
                    legible(cat["categoria"]),
                    ", ".join(cat["senales"]) or "por el nombre"))
        elif requiere is False and (cat.get("ambito") or {}).get("vigilado") is False:
            # Unico verde que no viene de un codigo: la categoria esta en la
            # tabla de ambito y la norma dice que el INVIMA no la vigila.
            amb = cat["ambito"]
            # El verde tiene que decir sobre que se apoya: no es lo mismo una
            # categoria que sale de un campo del registro que una que se
            # identifica por el nombre del producto.
            de_donde = {
                "dato": "identificada por un dato del registro",
                "tipo": "indicada por el usuario con --tipo",
            }.get(cat.get("origen"), "identificada por el nombre del producto")
            _poner("NO_REQUIERE", "No requiere registro del INVIMA")
            res["motivos"].append(
                "No requiere registro: categoría %s, %s. %s" % (
                    legible(cat["categoria"]), de_donde, amb.get("razon", "")))
            res["motivos"].append(
                "Fuera del ámbito del INVIMA según %s." % (
                    amb.get("norma") or NORMA_AMBITO))
            if amb.get("autoridad") and amb["autoridad"] != "ninguna autoridad sanitaria":
                res["motivos"].append("Lo vigila el %s." % amb["autoridad"])
            res["motivos"].append(
                "Si tu producto tiene un componente sanitario, verifícalo.")
        elif requiere is False:
            _poner("AVERIGUA",
                   "Categoría no concluyente: averigua más")
            res["motivos"].append(
                "No aparece registro y la categoría estimada es %s, que no está en "
                "la tabla de ámbito del INVIMA (señal detectada: '%s')." % (
                    legible(cat["categoria"]),
                    ", ".join(cat["senales"]) or "por el nombre"))
            res["motivos"].append(
                "Sin una categoría identificada no se puede afirmar que el producto "
                "esté fuera del ámbito del INVIMA. Si es alimento, cosmético, "
                "suplemento o dispositivo, sí requiere registro: usa --tipo para "
                "decirlo y confírmalo antes de pautar.")
        else:
            _poner("AVERIGUA", "Sin registro y sin categoría clara")
            res["motivos"].append(_motivo_nada(res))
            res["motivos"].append(
                "El nombre no dice qué tipo de producto es, así que no puedo saber "
                "si necesita registro. Si es suplemento, alimento, cosmético, "
                "medicamento o dispositivo médico, sí lo necesita: usa --tipo para "
                "forzar la categoría (por ejemplo --tipo suplemento).")

    # ---- avisos ----
    for r in res["registros"][:3]:
        if r.get("contradiccion"):
            res["avisos"].append(
                "%s: %s." % (r["registro"], r["contradiccion"]))
    if res["via"] in ("nombre_confirmada", "nombre_candidatos") and res["registros"]:
        sin_conf = [r for r in res["registros"] if r["identidad"] != "confirmada"]
        if sin_conf:
            res["avisos"].append(
                "Ningún candidato tiene coincidencia confirmada: el dataset no trae "
                "marca ni referencia comercial, así que un nombre de catálogo de "
                "dropshipping casi nunca coincide palabra por palabra.")
    # ---- motivo principal ----
    # Cual de las señales manda, para quien lee la salida estructurada: el
    # estado dice el color, no cual de los motivos pesa.
    por_estado = {
        "ALERTA": "alerta",
        "ALERTA_POR_CONFIRMAR": "alerta",
        "PROHIBIDO_PAUTAR": "prohibicion",
        "PROHIBICION_POR_CONFIRMAR": "prohibicion",
        "CUBIERTO": "registro",
        "NO_VIGENTE": "vencimiento",
        "POR_VENCER": "vencimiento",
        "CONTRADICCION_FECHA": "contradiccion_fecha",
        "NO_ENCONTRADO": "sin_registro",
        "NO_REQUIERE": "categoria",
        "OTRA_AUTORIDAD": "categoria",
        "AVERIGUA": "sin_evidencia",
    }
    motivo = por_estado.get(res["estado"], "sin_evidencia")
    if titular_discrepa and res["estado"] in (
            "AVERIGUA", "POR_VENCER", "CONTRADICCION_FECHA"):
        motivo = "titular"
    res["motivo_principal"] = motivo
    return res


# --------------------------------------------------------------------------
# Salida
# --------------------------------------------------------------------------

COLORES = {
    "verde": "\033[92m",
    "amarillo": "\033[93m",
    "rojo": "\033[91m",
}
RESET = "\033[0m"
NEGRITA = "\033[1m"
TENUE = "\033[2m"
ANCHO = 78

def legible(nombre):
    """Nombre de categoria con tildes para mostrar en pantalla."""
    return CATEGORIA_LEGIBLE.get(nombre, nombre)


CATEGORIA_LEGIBLE = {
    "DISPOSITIVO MEDICO": "DISPOSITIVO MÉDICO",
    "MEDICO QUIRURGICOS": "MÉDICO QUIRÚRGICOS",
    "COSMETICO": "COSMÉTICO",
    "SUPLEMENTO DIETARIO": "SUPLEMENTO DIETARIO",
    "ALIMENTO Y BEBIDA": "ALIMENTO Y BEBIDA",
    "BEBIDA ALCOHOLICA": "BEBIDA ALCOHÓLICA",
    "ASEO Y LIMPIEZA": "ASEO Y LIMPIEZA",
    "PLAGUICIDA": "PLAGUICIDA",
    "MEDICAMENTO": "MEDICAMENTO",
    "ODONTOLOGICO SOBRE MEDIDA": "ODONTOLÓGICO SOBRE MEDIDA",
    "COSMETICO VETERINARIO": "COSMÉTICO VETERINARIO",
    "NO REGULADO POR INVIMA": "NO REGULADO POR INVIMA",
    "DESCONOCIDA": "SIN CATEGORÍA CLARA",
}


def _c(texto, color, usar_color):
    """
    Colorea un texto. `color` puede ser un nombre de COLORES o un codigo ANSI
    crudo como NEGRITA o TENUE: antes solo aceptaba nombres y reventaba con
    KeyError al imprimir en una terminal, porque ahi usar_color es True.
    """
    if not usar_color:
        return texto
    return "%s%s%s" % (COLORES.get(color, color), texto, RESET)


def _envolver(texto, sangria=2, ancho=ANCHO):
    """Ajuste de linea simple, sin dependencias."""
    palabras = str(texto).split()
    lineas, actual = [], ""
    for p in palabras:
        if len(actual) + len(p) + 1 > ancho - sangria:
            lineas.append(actual)
            actual = p
        else:
            actual = (actual + " " + p).strip()
    if actual:
        lineas.append(actual)
    return "\n".join(" " * sangria + l for l in lineas)


TIPOS_LEGIBLES = {
    "registro": "número de registro",
    "nombre": "nombre de producto",
    "sin_resultado": "sin coincidencias",
}


def _tipo_legible(tipo):
    return TIPOS_LEGIBLES.get(tipo, tipo or "")


def _linea_busqueda(res):
    """Que se busco por cada lado, en una sola linea."""
    b = res.get("busqueda") or {}
    c = b.get("codigo") or {}
    n = b.get("nombre") or {}
    if not c.get("se_busco"):
        lado_codigo = "no consultado (%s)" % (c.get("motivo_salto") or "sin codigo")
    else:
        lado_codigo = c.get("canon") or "(vacio)"
        if c.get("nivel") is None:
            lado_codigo += " (sin coincidencias)"
        elif c.get("nivel") == "otra_revision":
            lado_codigo += " (otra revisión)"
    toks = n.get("tokens") or []
    lado_nombre = " ".join(toks) if toks else "sin términos útiles"
    return "código %s · nombre: %s" % (lado_codigo, lado_nombre)


def _texto_sin_registros(res):
    """Texto del bloque SIN REGISTROS, nombrando las dos busquedas."""
    b = res.get("busqueda") or {}
    c = b.get("codigo") or {}
    n = b.get("nombre") or {}
    toks = ", ".join(n.get("tokens") or []) or "ninguno"
    estrategia = n.get("estrategia") or res.get("estrategia_busqueda") or "sin tokens"
    if c.get("se_busco"):
        texto = ("Ningún registro del dataset coincide: se buscó el código %s en la "
                 "columna rsynso y el nombre con los términos [%s] (búsqueda: %s)."
                 % (c.get("canon"), toks, estrategia))
    else:
        texto = ("Ningún registro del dataset coincide: no se consultó el código (%s) "
                 "y el nombre se buscó con los términos [%s] (búsqueda: %s)."
                 % (c.get("motivo_salto") or "sin código", toks, estrategia))
    desc = res.get("descartados")
    if desc:
        texto += (" Se descartaron %d registro(s) que solo compartían letras, "
                  "por ejemplo: %s." % (desc["total"], desc["ejemplo"]))
    return texto


def _bloque_alertas(res, usar_color=True, limite=5):
    """
    Alertas que coinciden con el producto o su titular, con encabezado propio.

    Va al principio de la salida, antes de los motivos: es el dato que el
    usuario tiene que ver primero, y adentro de los motivos se perdia.
    """
    fuertes = [a for a in (res.get("alertas") or [])
               if a["coincidencia"] != "relacionada"]
    if not fuertes:
        return False
    print(_c("ALERTAS SANITARIAS", NEGRITA, usar_color))
    for a in fuertes[:limite]:
        print("  · %s %s — %s · %s (%s)" % (
            a["numero"], a["titulo"][:80], a["fecha"], a["motivo"], a["direccion"]))
        quien = "producto" if a["coincidencia"] == "producto" else "titular"
        print(_envolver("coincide con el %s" % quien, sangria=6))
        print(" " * 6 + _c(a["url"], TENUE, usar_color))
        if res.get("estado") == "ALERTA":
            print(_envolver("Coincide con el código verificado: pesa más que "
                            "cualquier registro.", sangria=6))
        else:
            print(_envolver("Se muestra aparte, no como veredicto: confirma el "
                            "número de registro con el proveedor.", sangria=6))
        print()
    return True


def imprimir(res, usar_color=True, limite=5):
    ancho = ANCHO
    print("=" * ancho)
    print(_c(" CONSULTA  ", NEGRITA, usar_color).strip() + "  " + res["consulta"])
    print(" TIPO       " + _tipo_legible(res["tipo"]))
    print(" BÚSQUEDA   " + _linea_busqueda(res))
    etiqueta = {"verde": "VERDE", "amarillo": "AMARILLO", "rojo": "ROJO"}.get(res["semaforo"], "?")
    print(" RESULTADO  " + _c(etiqueta, res["semaforo"], usar_color) + "  ·  " + res["resumen"])
    if res.get("estado"):
        print(" ESTADO     " + res["estado"])
    via = res.get("via_confirmacion")
    if via == "numero":
        print(" CONFIRMA   número de registro")
    elif via == "titular":
        print(" CONFIRMA   titular declarado por el usuario (no alcanza para verde)")
    elif res.get("estado") == "AVERIGUA":
        print(" CONFIRMA   solo el nombre, que no alcanza para verde")
    print("=" * ancho)
    print()

    _bloque_alertas(res, usar_color, limite)

    if res["motivos"]:
        print(_c("POR QUÉ", NEGRITA, usar_color))
        for m in res["motivos"]:
            print("  · " + _envolver(m, sangria=4).lstrip())
        print()

    cat = res.get("categoria") or {}
    if cat.get("categoria"):
        req = cat.get("requiere_registro")
        req_txt = ("requiere registro sanitario" if req is True
                   else "no requiere registro del INVIMA" if req is False
                   else "no se pudo determinar si requiere registro")
        autoridad = cat.get("autoridad") or "INVIMA"
        if autoridad != "INVIMA":
            req_txt = "requiere registro ante el %s, no ante el INVIMA" % autoridad
        senales = ", ".join(cat.get("senales") or [])
        origen_txt = {
            "dato": "dato del registro",
            "tipo": "categoría forzada por el usuario",
            "candidato": ("categoría según el registro candidato %s, no verificada "
                          "para tu producto" % (cat.get("registro_candidato") or "")),
            "palabras": "estimada por palabras del nombre",
        }.get(cat.get("origen"), "")
        print("CATEGORÍA   %s · %s%s%s" % (
            legible(cat["categoria"]), req_txt,
            (" · señal: %s" % senales) if senales else "",
            (" · %s" % origen_txt) if origen_txt else ""))
        print()

    bl = res.get("base_legal") or {}
    if bl.get("norma") or bl.get("extra"):
        print(_c("BASE LEGAL", NEGRITA, usar_color))
        if bl.get("norma"):
            print(_envolver("Norma: %s" % bl["norma"]))
        if bl.get("tramite"):
            print(_envolver(bl["tramite"]))
        if bl.get("extra"):
            print(_envolver(bl["extra"]))
        if bl.get("fuente"):
            print("  " + _c(bl["fuente"], TENUE, usar_color))
        print()

    registros = res.get("registros") or []
    if registros:
        total = res.get("total_candidatos", len(registros))
        titulo = "REGISTROS" if res["tipo"] == "registro" else "CANDIDATOS (%d de %d)" % (
            min(limite, len(registros)), total)
        print(_c(titulo, NEGRITA, usar_color))
        for i, r in enumerate(registros[:limite], 1):
            estado_color = "verde" if r["vigente"] and not r["contradiccion"] else "rojo"
            linea = "  %d. %s   %s   vence %s   %s" % (
                i, r["registro"] or "(sin número)", _c(r["estado"], estado_color, usar_color),
                r["fecha_vencimiento"], r["titular"])
            print(linea)
            print(_envolver(r["producto"][:220], sangria=6))
            extra = []
            if r.get("grupo"):
                extra.append(r["grupo"])
            if r.get("clase"):
                extra.append("clase de riesgo %s" % r["clase"])
            if r.get("modalidad"):
                extra.append(r["modalidad"])
            if r.get("confirmado_por") == "titular":
                extra.append("coincide con el titular declarado")
            if r.get("marca"):
                extra.append("marca: %s" % r["marca"])
            if r.get("identidad") and res["tipo"] == "nombre":
                detalle = r["identidad"]
                if r["identidad"] == "parcial":
                    detalle += " (%d/%d términos)" % (
                        len(r.get("terminos_cubiertos") or []),
                        max(1, len(res.get("terminos_busqueda") or [])))
                extra.append(detalle)
            if r.get("contradiccion"):
                extra.append("ojo: " + r["contradiccion"])
            if extra:
                print(_envolver(" · ".join(extra), sangria=6))
            print()
    elif res["tipo"] in ("nombre", "sin_resultado"):
        print(_c("SIN REGISTROS", NEGRITA, usar_color))
        print(_envolver(_texto_sin_registros(res)))
        print()

    alertas = res.get("alertas") or []
    otras = [a for a in alertas if a["coincidencia"] == "relacionada"]
    fuertes = [a for a in alertas if a["coincidencia"] != "relacionada"]
    if otras:
        print(_c("ALERTAS RELACIONADAS (sin coincidencia de nombre)", NEGRITA,
                 usar_color))
        for a in otras[:2]:
            print("  · %s %s — %s · %s" % (
                a["numero"], a["titulo"][:70], a["fecha"], a["motivo"]))
        print(_envolver("El buscador las devuelve por parecido de texto; no son "
                        "este producto.", sangria=2))
        print()
    elif not fuertes and res.get("terminos_alertas"):
        print(_c("ALERTAS SANITARIAS", NEGRITA, usar_color))
        print(_envolver("Ninguna alerta menciona este producto ni su titular (se consultó: %s)."
                        % ", ".join(res["terminos_alertas"])))
        print()

    if res.get("avisos"):
        print(_c("AVISOS", NEGRITA, usar_color))
        for a in res["avisos"]:
            print("  · " + _envolver(a, sangria=4).lstrip())
        print()

    print(_c("FUENTES", NEGRITA, usar_color))
    print("  Registros: %s" % URL_FUENTE_RS)
    print("  Alertas:   %s" % URL_ALERTAS)
    if res.get("consultas_api"):
        print("  Consultas: %s" % "; ".join(res["consultas_api"]))
    print("  Datos consultados el %s. El dataset es público y puede ir con retraso "
          "frente al estado real del registro." % res["fecha_consulta"])


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def evaluar_lote(ruta, tipo_forzado=None, sin_alertas=False, titular=None,
                 pausa=0.5, usar_color=True, salida=None):
    """
    Evalua una lista de productos, uno por linea, y resume el resultado.

    Va de a uno a proposito: datos.gov.co limita las consultas seguidas y las
    busquedas por LIKE pueden tardar varios segundos. Por eso hay una pausa.
    """
    if salida is None:
        salida = sys.stdout
    with open(ruta, encoding="utf-8") as f:
        lineas = [l.strip() for l in f
                  if l.strip() and not l.strip().startswith("#")]
    resultados = []
    for i, consulta in enumerate(lineas, 1):
        print(_c("[%d/%d] %s" % (i, len(lineas), consulta), NEGRITA, usar_color),
              file=salida)
        try:
            res = evaluar(consulta, tipo_forzado=tipo_forzado,
                          sin_alertas=sin_alertas, titular=titular)
        except ErrorFuente as e:
            resultados.append({"consulta": consulta, "error": str(e)})
            print("   error: %s" % e, file=salida)
            continue
        resultados.append(res)
        print("   %s  ·  %s  ·  %s" % (
            _c(res["semaforo"].upper(), res["semaforo"], usar_color),
            res.get("estado") or "", res["resumen"]), file=salida)
        if pausa and i < len(lineas):
            time.sleep(pausa)
    verdes = [r for r in resultados if r.get("semaforo") == "verde"]
    rojos = [r for r in resultados if r.get("semaforo") == "rojo"]
    amarillos = [r for r in resultados if r.get("semaforo") == "amarillo"]
    fallidos = [r for r in resultados if r.get("error")]
    print(file=salida)
    if fallidos:
        # Un fallo de consulta no es un amarillo: es un producto que nunca se
        # verifico. Se cuenta aparte para que el resumen no mienta.
        print("%d producto(s): %d evaluado(s) · %d verde, %d amarillo, %d rojo "
              "· %d fallido(s) sin evaluar" % (
                  len(resultados), len(resultados) - len(fallidos),
                  len(verdes), len(amarillos), len(rojos), len(fallidos)),
              file=salida)
    else:
        print("%d producto(s): %d verde, %d amarillo, %d rojo" % (
            len(resultados), len(verdes), len(amarillos), len(rojos)),
            file=salida)
    return resultados


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="verificar.py",
        description="Verifica si un producto tiene registro sanitario INVIMA vigente, "
                    "vencido o inexistente, y si aparece en alertas sanitarias.")
    p.add_argument("consulta", nargs="?",
                   help="nombre del producto o número de registro")
    p.add_argument("--json", action="store_true", help="salida JSON para automatizar")
    p.add_argument("--tipo", default=None,
                   help="forzar categoría: suplemento, alimento, cosmetico, medicamento, "
                        "dispositivo, aseo, plaguicida, odontologico, veterinario, otro")
    p.add_argument("--titular", default=None,
                   help="importador o titular que declara el usuario; afina el "
                        "candidato pero no confirma: solo el número de registro "
                        "llega a verde")
    p.add_argument("--lote", default=None,
                   help="archivo con un producto por línea para evaluar en lote")
    p.add_argument("--pausa", type=float, default=0.5,
                   help="segundos de espera entre productos de un lote (0.5)")
    p.add_argument("--sin-alertas", action="store_true",
                   help="no consultar el buscador de alertas (más rápido)")
    p.add_argument("--limite", type=int, default=5, help="cuántos registros mostrar (5)")
    p.add_argument("--sin-color", action="store_true", help="sin colores ANSI")
    args = p.parse_args(argv)

    if not args.consulta and not args.lote:
        p.error("da una consulta o usa --lote ARCHIVO")
    usar_color = (not args.sin_color) and sys.stdout.isatty()

    if args.lote:
        try:
            resultados = evaluar_lote(args.lote, tipo_forzado=args.tipo,
                                      sin_alertas=args.sin_alertas,
                                      titular=args.titular, pausa=args.pausa,
                                      usar_color=usar_color,
                                      salida=sys.stderr if args.json else None)
        except (ErrorFuente, OSError) as e:
            print("Error leyendo o consultando: %s" % e, file=sys.stderr)
            return 2
        if args.json:
            # Un objeto por linea (JSON Lines): asi se puede procesar el lote
            # con jq o con un bucle sin cargar todo en memoria, y el progreso
            # no ensucia la salida.
            for r in resultados:
                print(json.dumps(r, ensure_ascii=False))
        # 0 solo si ningun producto fallo: un 0 con fallos hace creer que se
        # verifico algo que nunca se consulto.
        return 2 if any(r.get("error") for r in resultados) else 0

    try:
        res = evaluar(args.consulta, tipo_forzado=args.tipo,
                      sin_alertas=args.sin_alertas, limite=args.limite,
                      titular=args.titular)
    except ErrorFuente as e:
        print("Error consultando la fuente: %s" % e, file=sys.stderr)
        print("Revisa tu conexión a internet; el dataset vive en datos.gov.co "
              "y las alertas en invima.gov.co.", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        imprimir(res, usar_color=usar_color, limite=args.limite)
    return 0


if __name__ == "__main__":
    sys.exit(main())
