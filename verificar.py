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
    ("COSMETICO", [
        "crema", "cremas", "serum", "jabon", "champu", "shampoo", "labial",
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

# Categorias que NO requieren registro sanitario del INVIMA (la vigilancia es
# de otra autoridad o no aplica).
NO_REGULADO = [
    "organizador", "organizadores", "utensilio", "utensilios", "cocina",
    "gadget", "soporte para celular", "cargador", "cable", "audifonos bluetooth",
    "reloj inteligente", "smartwatch", "juguete", "juguetes", "ropa",
    "camiseta", "pantalon", "zapatos", "tenis", "bolso", "cartera", "billetera",
    "decoracion", "lampara", "cojin", "cobija", "sabana", "cortina",
    "herramienta", "herramientas", "destornillador", "taladro", "mascota",
    "juguete para perro", "comedero", "aretes", "collar", "pulsera", "anillo",
    "gorra", "maleta", "termo", "botella", "vaso", "plato", "cubo", "escoba",
]

PREFIJOS_REGISTRO = (
    "INVIMA", "SD", "NSO", "NSOH", "NSOC", "NSA", "PS", "RSA", "RSAA", "RSI",
    "RSM", "ASUE", "EBC", "DM", "M", "C", "A", "IT", "RS", "PSA",
)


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
# Deteccion del tipo de consulta
# --------------------------------------------------------------------------

def canonizar_registro(texto):
    """Normaliza un numero de registro: mayusculas, sin espacios, sin 'INVIMA'."""
    t = sin_acentos(texto).upper().strip()
    t = re.sub(r"^INVIMA\s*", "", t)
    t = re.sub(r"[\s.]", "", t)
    return t


def parece_registro(texto):
    """
    Decide si la consulta es un numero de registro y no un nombre de producto.

    Criterio: cadena corta, solo codigo (letras/numeros/guiones), con al menos
    4 digitos, y ademas con guion o con un prefijo conocido del INVIMA.
    El unico espacio permitido es el del prefijo opcional INVIMA
    ("INVIMA 2022DM-0026318"). Un nombre con varias palabras, como
    "Creatina 5000mg" o "Cargador 3000 mAh", no es un registro: al quitar
    los espacios empieza por M, C o A y se confundiria con un numero.
    Asi 'REF 3129' no se confunde con un registro, pero 'SD2017-0003989',
    'INVIMA 2022DM-0026318' y 'C-1234' si se reconocen.
    """
    bruto = re.sub(r"\s+", " ", sin_acentos(texto).upper()).strip()
    if " " in bruto and not bruto.startswith("INVIMA "):
        return False
    if bruto.startswith("INVIMA ") and " " in bruto[len("INVIMA "):]:
        return False
    t = canonizar_registro(texto)
    if not t or len(t) > 32:
        return False
    if not re.match(r"^[A-Z0-9][A-Z0-9\-/]*$", t):
        return False
    if len(re.findall(r"\d", t)) < 4:
        return False
    if "-" in t:
        return True
    for prefijo in PREFIJOS_REGISTRO:
        if t.startswith(prefijo) and len(t) > len(prefijo) + 3:
            return True
    return False


# --------------------------------------------------------------------------
# Busqueda en el dataset de registros
# --------------------------------------------------------------------------

CAMPOS = ("rsynso,producto,titular,estadoregistro,fechavencimiento,"
          "fechaexpedicion,grupo,modalidad,usos,expediente,nivelriesgo")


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


def buscar_por_registro(canon):
    """Busca un registro exacto (con tolerancia de formato). Devuelve filas."""
    variantes = [canon]
    m = re.match(r"^(\d{4})([A-Z].*)$", canon)       # 2022DM-0026318 -> DM-0026318
    if m:
        variantes.append(m.group(2))
    m = re.match(r"^(.*?)-R\d+$", canon)             # quita revision -R1, -R2
    if m:
        variantes.append(m.group(1))
    m = re.match(r"^([A-Z]+)(\d{4})(\d+)$", canon)   # SD20170003989 -> SD2017-0003989
    if m:
        variantes.append("%s%s-%s" % (m.group(1), m.group(2), m.group(3)))

    filas = []
    usadas = []
    for v in variantes:
        v = escapar_soql(v)
        if not v or v in usadas:
            continue
        usadas.append(v)
        try:
            filas = socrata(API_RS, {
                "$where": "upper(rsynso) like '%%%s%%'" % v,
                "$select": CAMPOS,
                "$limit": 50,
            })
        except ErrorFuente:
            raise
        if filas:
            break
    return _dedupe(filas), usadas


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

def clasificar_categoria(texto, forzada=None):
    """
    Estima la categoria INVIMA a partir de palabras del nombre del producto.

    Devuelve {categoria, requiere_registro, senales}. requiere_registro puede
    ser True, False o None (no se pudo determinar).
    """
    if forzada:
        f = normalizar(forzada)
        mapa = {
            "suplemento": "SUPLEMENTO DIETARIO", "suplementos": "SUPLEMENTO DIETARIO",
            "alimento": "ALIMENTO Y BEBIDA", "alimentos": "ALIMENTO Y BEBIDA",
            "bebida": "ALIMENTO Y BEBIDA", "cosmetico": "COSMETICO",
            "cosmetica": "COSMETICO", "medicamento": "MEDICAMENTO",
            "dispositivo": "DISPOSITIVO MEDICO", "aseo": "ASEO Y LIMPIEZA",
            "plaguicida": "PLAGUICIDA", "no aplica": None, "otro": None,
            "ninguna": None, "na": None,
        }
        if f in mapa:
            cat = mapa[f]
            if cat is None:
                return {"categoria": "NO REGULADO POR INVIMA", "requiere_registro": False,
                        "senales": ["indicado por el usuario"]}
            return {"categoria": cat, "requiere_registro": True,
                    "senales": ["indicado por el usuario"]}
        return {"categoria": "DESCONOCIDA", "requiere_registro": None,
                "senales": ["valor de --tipo no reconocido: %s" % forzada]}

    t = " %s " % normalizar(texto)
    for nombre, palabras in CATEGORIAS:
        for p in palabras:
            if " %s " % normalizar(p) in t:
                return {"categoria": nombre, "requiere_registro": True,
                        "senales": [p]}
    for p in NO_REGULADO:
        if " %s " % normalizar(p) in t:
            return {"categoria": "NO REGULADO POR INVIMA", "requiere_registro": False,
                    "senales": [p]}
    return {"categoria": "DESCONOCIDA", "requiere_registro": None, "senales": []}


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


def evaluar(consulta, tipo_forzado=None, sin_alertas=False, limite=5):
    hoy = dt.date.today()
    res = {
        "consulta": consulta,
        "fecha_consulta": hoy.isoformat(),
        "tipo": None,
        "semaforo": None,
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
    es_registro = parece_registro(consulta)
    tokens_q, refs = [], set()

    if es_registro:
        canon = canonizar_registro(consulta)
        res["tipo"] = "registro"
        res["registro_consultado"] = canon
        filas, variantes = buscar_por_registro(canon)
        res["consultas_api"].append("rsynso like %s" % " / ".join(variantes))
        if not filas:
            res["semaforo"] = "rojo"
            res["resumen"] = "El número %s no aparece en el dataset del INVIMA" % canon
            res["motivos"].append(
                "Se buscó '%s' en los 1.406.496 registros (RS y NSO) y no hay "
                "ninguna coincidencia, ni con variantes de formato." % canon)
            res["motivos"].append(
                "Un número que no existe no sirve para pautar: o está mal copiado "
                "o corresponde a otro tipo de trámite. Verifícalo en el buscador "
                "de registros del INVIMA antes de usarlo.")
            res["categoria"] = clasificar_categoria(consulta, tipo_forzado)
            return res
        registros = []
        for f in filas:
            r = _fila_a_registro(f, hoy)
            r["identidad"] = "confirmada"
            registros.append(r)
        res["registros"] = registros
    else:
        res["tipo"] = "nombre"
        tokens_q = tokens_significativos(consulta)
        refs = extraer_referencias(consulta)
        consulta_norm = " ".join(tokens_q)
        res["terminos_busqueda"] = tokens_q
        if refs:
            res["referencias_detectadas"] = sorted(refs)
        filas, estrategia = buscar_por_nombre(consulta, tokens_q)
        res["consultas_api"].append("busqueda por nombre (%s)" % estrategia)
        res["estrategia_busqueda"] = estrategia
        registros = []
        for f in filas:
            r = _fila_a_registro(f, hoy)
            p = puntuar(consulta_norm, tokens_q, refs, f)
            r.update(p)
            registros.append(r)
        descartados = [r for r in registros if r["identidad"] == "descartable"]
        if descartados:
            res["descartados"] = {
                "total": len(descartados),
                "ejemplo": descartados[0]["producto"][:110],
            }
        registros = [r for r in registros if r["identidad"] != "descartable"]
        registros.sort(key=lambda r: (
            {"confirmada": 0, "parcial": 1}.get(r["identidad"], 2),
            -r["cobertura"],
            0 if r["vigente"] else 1,
        ))
        res["registros"] = registros
        res["total_candidatos"] = len(registros)

    # ---- marca (solo suplementos: el dataset principal no la trae) ----
    for r in res["registros"][:2]:
        if "SUPLEMENTO" in (r.get("grupo") or "").upper() and r.get("registro"):
            extra = buscar_marca_suplemento(r["registro"])
            if extra and extra.get("marca"):
                r["marca"] = extra["marca"]
                res["consultas_api"].append("marca en dataset de suplementos")

    # ---- categoria ----
    texto_categoria = consulta
    if res["tipo"] == "registro" and res["registros"]:
        r0 = res["registros"][0]
        texto_categoria = "%s %s" % (consulta, r0["grupo"] or r0["producto"])
        cat = clasificar_categoria(texto_categoria, tipo_forzado)
        if cat["requiere_registro"] is None and r0["grupo"]:
            cat = {"categoria": r0["grupo"], "requiere_registro": True,
                   "senales": ["grupo del registro encontrado"]}
    else:
        cat = clasificar_categoria(consulta, tipo_forzado)
    res["categoria"] = cat

    # ---- alertas ----
    if not sin_alertas:
        terminos = []
        if res["tipo"] == "registro" and res["registros"]:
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
        if res["tipo"] == "nombre":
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

    if fuertes:
        res["semaforo"] = "rojo"
        if cat.get("requiere_registro") is None and fuertes[0].get("direccion"):
            cat["requiere_registro"] = True
            cat["categoria"] = "VIGILADO POR INVIMA"
            cat["senales"] = ["la alerta la emite %s" % fuertes[0]["direccion"]]
        a = fuertes[0]
        res["resumen"] = "Alerta sanitaria del INVIMA sobre este producto o su titular"
        res["motivos"].append(
            "El INVIMA publicó la alerta %s (%s) del %s: %s. Una alerta sanitaria "
            "pesa más que cualquier registro: no pautes ni vendas el producto "
            "mientras no esté aclarado." % (
                a["numero"], a["tipo"] or "alerta", a["fecha"],
                a["motivo"] or "producto señalado"))
        if a["coincidencia"] == "titular":
            res["motivos"].append(
                "La coincidencia es por el TITULAR, no por el nombre del producto: "
                "revisa el PDF de la alerta para saber qué producto exacto señala.")
    elif res["tipo"] == "registro":
        r = res["registros"][0]
        if r["vigente"] and not r["contradiccion"] and (r["dias_para_vencer"] is None
                                                        or r["dias_para_vencer"] > DIAS_AVISO_VENCIMIENTO):
            res["semaforo"] = "verde"
            res["resumen"] = "Registro vigente"
            res["motivos"].append(
                "El registro %s está Vigente, vence el %s (%s días) y el titular es %s." % (
                    r["registro"], r["fecha_vencimiento"], r["dias_para_vencer"],
                    r["titular"].rstrip(".")))
        elif r["vigente"] and (r["contradiccion"] or (r["dias_para_vencer"] is not None
                                                      and r["dias_para_vencer"] <= DIAS_AVISO_VENCIMIENTO)):
            res["semaforo"] = "amarillo"
            res["resumen"] = "Registro vigente pero con algo que revisar"
            if r["contradiccion"]:
                res["motivos"].append(
                    "El registro figura Vigente pero %s. El dataset puede ir "
                    "desfasado frente al estado real: confirma en el buscador del INVIMA." % r["contradiccion"])
            if r["dias_para_vencer"] is not None and r["dias_para_vencer"] <= DIAS_AVISO_VENCIMIENTO:
                res["motivos"].append(
                    "Vence el %s: quedan %s días. Si vas a pautar, que el titular "
                    "tramite la renovación ya." % (r["fecha_vencimiento"], r["dias_para_vencer"]))
        else:
            res["semaforo"] = "rojo"
            res["resumen"] = "Registro %s" % r["estado"].lower()
            res["motivos"].append(
                "El registro %s está en estado '%s' (vencimiento %s, titular %s). "
                "Un registro no vigente no cubre el producto: no se puede pautar." % (
                    r["registro"], r["estado"], r["fecha_vencimiento"], r["titular"]))
    else:
        # consulta por nombre
        if mejor_conf:
            r = mejor_conf
            if r["vigente"] and not r["contradiccion"] and (r["dias_para_vencer"] is None
                                                            or r["dias_para_vencer"] > DIAS_AVISO_VENCIMIENTO):
                res["semaforo"] = "verde"
                res["resumen"] = "Coincidencia con registro vigente"
                res["motivos"].append(
                    "El producto coincide con el registro %s (%s), Vigente hasta el %s, "
                    "titular %s." % (r["registro"], r["producto"][:90],
                                     r["fecha_vencimiento"], r["titular"]))
            elif r["vigente"]:
                res["semaforo"] = "amarillo"
                res["resumen"] = "Coincidencia vigente con algo que revisar"
                if r["contradiccion"]:
                    res["motivos"].append("El registro %s figura Vigente pero %s." % (
                        r["registro"], r["contradiccion"]))
                if r["dias_para_vencer"] is not None and r["dias_para_vencer"] <= DIAS_AVISO_VENCIMIENTO:
                    res["motivos"].append("Vence el %s: quedan %s días." % (
                        r["fecha_vencimiento"], r["dias_para_vencer"]))
            else:
                res["semaforo"] = "rojo"
                res["resumen"] = "Coincidencia con registro no vigente"
                res["motivos"].append(
                    "El producto coincide con el registro %s, que está en estado '%s' "
                    "(vencimiento %s). Ese registro ya no cubre el producto." % (
                        r["registro"], r["estado"], r["fecha_vencimiento"]))
        elif mejor_parc and requiere:
            res["semaforo"] = "rojo"
            res["resumen"] = "Sin registro INVIMA identificable"
            res["motivos"].append(
                "Hay %d registros parecidos en la categoría (ver candidatos), pero "
                "ninguno se puede confirmar como este producto: no coincide el nombre "
                "completo, ni la marca, ni la referencia." % len(res["registros"]))
            res["motivos"].append(
                "La categoría %s exige registro sanitario. Sin un registro que cubra "
                "este producto no se puede vender ni pautar legalmente." % legible(cat["categoria"]))
        elif mejor_parc:
            res["semaforo"] = "amarillo"
            res["resumen"] = "Candidatos parecidos, ninguno confirmado"
            res["motivos"].append(
                "Hay registros parecidos pero no se puede confirmar que sean este "
                "producto. Revisa los candidatos y confirma con el proveedor.")
        elif requiere is True:
            res["semaforo"] = "rojo"
            res["resumen"] = "Sin registro INVIMA identificable"
            res["motivos"].append(
                "No aparece ningún registro para este producto en el dataset del INVIMA.")
            res["motivos"].append(
                "La categoría %s exige registro sanitario (señal detectada: '%s'). "
                "Sin registro no se puede vender ni pautar legalmente en Colombia." % (
                    legible(cat["categoria"]), ", ".join(cat["senales"]) or "por el nombre"))
        elif requiere is False:
            res["semaforo"] = "verde"
            res["resumen"] = "No requiere registro INVIMA"
            res["motivos"].append(
                "No hay registro y no hace falta: '%s' apunta a una categoría que el "
                "INVIMA no vigila." % (", ".join(cat["senales"]) or "el producto"))
            res["avisos"].append(
                "La clasificación de categoría es por palabras del nombre. Si el "
                "producto es alimento, cosmético o suplemento, sí requiere registro: "
                "confírmalo antes de pautar.")
        else:
            res["semaforo"] = "amarillo"
            res["resumen"] = "Sin registro y sin categoría clara"
            res["motivos"].append(
                "No aparece ningún registro para este producto en el dataset del INVIMA.")
            res["motivos"].append(
                "El nombre no dice qué tipo de producto es, así que no puedo saber si "
                "necesita registro. Si es suplemento, alimento, cosmético, medicamento "
                "o dispositivo médico, sí lo necesita: usa --tipo para forzar la "
                "categoría (por ejemplo --tipo suplemento).")

    # ---- avisos ----
    for r in res["registros"][:3]:
        if r.get("contradiccion"):
            res["avisos"].append(
                "%s: %s." % (r["registro"], r["contradiccion"]))
    if res["tipo"] == "nombre" and res["registros"]:
        sin_conf = [r for r in res["registros"] if r["identidad"] != "confirmada"]
        if sin_conf:
            res["avisos"].append(
                "Ningún candidato tiene coincidencia confirmada: el dataset no trae "
                "marca ni referencia comercial, así que un nombre de catálogo de "
                "dropshipping casi nunca coincide palabra por palabra.")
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
}


def _c(texto, color, usar_color):
    return "%s%s%s" % (COLORES[color], texto, RESET) if usar_color else texto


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


def imprimir(res, usar_color=True, limite=5):
    ancho = ANCHO
    print("=" * ancho)
    print(_c(" CONSULTA  ", NEGRITA, usar_color).strip() + "  " + res["consulta"])
    print(" TIPO       " + ("número de registro" if res["tipo"] == "registro" else "nombre de producto"))
    etiqueta = {"verde": "VERDE", "amarillo": "AMARILLO", "rojo": "ROJO"}.get(res["semaforo"], "?")
    print(" RESULTADO  " + _c(etiqueta, res["semaforo"], usar_color) + "  ·  " + res["resumen"])
    print("=" * ancho)
    print()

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
        senales = ", ".join(cat.get("senales") or [])
        print("CATEGORÍA   %s · %s%s" % (
            legible(cat["categoria"]), req_txt, (" · señal: %s" % senales) if senales else ""))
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
            if r.get("modalidad"):
                extra.append(r["modalidad"])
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
    elif res["tipo"] == "nombre":
        print(_c("SIN REGISTROS", NEGRITA, usar_color))
        texto = ("Ningún registro del dataset coincide con este nombre "
                 "(búsqueda: %s)." % res.get("estrategia_busqueda", ""))
        desc = res.get("descartados")
        if desc:
            texto += (" Se descartaron %d registro(s) que solo compartían letras, "
                      "por ejemplo: %s." % (desc["total"], desc["ejemplo"]))
        print(_envolver(texto))
        print()

    alertas = res.get("alertas") or []
    if alertas:
        fuertes = [a for a in alertas if a["coincidencia"] != "relacionada"]
        otras = [a for a in alertas if a["coincidencia"] == "relacionada"]
        if fuertes:
            print(_c("ALERTAS SANITARIAS", NEGRITA, usar_color))
            for a in fuertes[:limite]:
                print("  · %s %s — %s · %s (%s)" % (
                    a["numero"], a["titulo"][:80], a["fecha"],
                    a["motivo"], a["direccion"]))
                quien = "producto" if a["coincidencia"] == "producto" else "titular"
                print(_envolver("coincide con el %s" % quien, sangria=6))
                print(" " * 6 + _c(a["url"], TENUE, usar_color))
                print()
        if otras:
            print(_c("ALERTAS RELACIONADAS (sin coincidencia de nombre)", NEGRITA, usar_color))
            for a in otras[:2]:
                print("  · %s %s — %s · %s" % (a["numero"], a["titulo"][:70], a["fecha"], a["motivo"]))
            print(_envolver("El buscador las devuelve por parecido de texto; no son este producto.",
                            sangria=2))
            print()
    elif res.get("terminos_alertas"):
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

def main(argv=None):
    p = argparse.ArgumentParser(
        prog="verificar.py",
        description="Verifica si un producto tiene registro sanitario INVIMA vigente, "
                    "vencido o inexistente, y si aparece en alertas sanitarias.")
    p.add_argument("consulta", help="nombre del producto o número de registro")
    p.add_argument("--json", action="store_true", help="salida JSON para automatizar")
    p.add_argument("--tipo", default=None,
                   help="forzar categoría: suplemento, alimento, cosmetico, medicamento, "
                        "dispositivo, aseo, plaguicida, otro")
    p.add_argument("--sin-alertas", action="store_true",
                   help="no consultar el buscador de alertas (más rápido)")
    p.add_argument("--limite", type=int, default=5, help="cuántos registros mostrar (5)")
    p.add_argument("--sin-color", action="store_true", help="sin colores ANSI")
    args = p.parse_args(argv)

    try:
        res = evaluar(args.consulta, tipo_forzado=args.tipo,
                      sin_alertas=args.sin_alertas, limite=args.limite)
    except ErrorFuente as e:
        print("Error consultando la fuente: %s" % e, file=sys.stderr)
        print("Revisa tu conexión a internet; el dataset vive en datos.gov.co "
              "y las alertas en invima.gov.co.", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        usar_color = (not args.sin_color) and sys.stdout.isatty()
        imprimir(res, usar_color=usar_color, limite=args.limite)
    return 0


if __name__ == "__main__":
    sys.exit(main())
