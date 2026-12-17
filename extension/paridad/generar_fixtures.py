# -*- coding: utf-8 -*-
"""Captura las respuestas de las fuentes y el Resultado del Python, por caso.

Cada caso produce extension/test/fixtures/<caso>.json con:
  consulta, opciones, respuestas (url, params, cuerpo) y esperado (el Resultado
  del Python tal cual, en snake_case).

El arnes de JavaScript repite la consulta contra esas respuestas guardadas y
compara el Resultado campo por campo. Asi la paridad no depende de que el
dataset no cambie.

    python3 extension/paridad/generar_fixtures.py
"""
import io
import json
import os
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)

import verificar as v  # noqa: E402

FIXTURES = os.path.join(RAIZ, "extension", "test", "fixtures")
METADATA = "https://www.datos.gov.co/api/views/ui32-p9f2.json"

CASOS = [
    {"caso": "codigo_vigente", "consulta": "INVIMA 2022DM-0026318"},
    {"caso": "codigo_suplemento", "consulta": "SD2017-0003989"},
    {"caso": "codigo_vencido", "consulta": "L-003897 R1"},
    {"caso": "codigo_inexistente", "consulta": "C-1234"},
    {"caso": "codigo_inexistente_con_referencia", "consulta": "REF 3129"},
    {"caso": "codigo_titular_distinto",
     "consulta": "INVIMA 2022DM-0026318", "titular": "OTRO IMPORTADOR LTDA"},
    {"caso": "codigo_titular_igual",
     "consulta": "INVIMA 2022DM-0026318", "titular": "MEDI VARIC PRODUCTS S.A.S."},
    {"caso": "codigo_tipo_odontologico",
     "consulta": "C-1234", "tipo_forzado": "odontologico"},
    {"caso": "codigo_otra_revision", "consulta": "L 000532 R1"},
    {"caso": "nombre_organizador", "consulta": "organizador de cocina"},
    {"caso": "nombre_zapatero", "consulta": "zapatero de 10 niveles"},
    {"caso": "nombre_serum", "consulta": "serum vitamina c"},
    {"caso": "nombre_serum_titular",
     "consulta": "serum vitamina c", "titular": "LUISA CHIMA S.A.S."},
    {"caso": "nombre_carillas", "consulta": "carillas dentales"},
    {"caso": "nombre_carillas_odontologico",
     "consulta": "carillas dentales", "tipo_forzado": "odontologico"},
    {"caso": "nombre_champu", "consulta": "champu para mascotas"},
    {"caso": "nombre_lullabites", "consulta": "Lullabites"},
    {"caso": "nombre_gafas", "consulta": "gafas de aumento"},
]


def capturar(consulta, tipo_forzado=None, titular=None):
    """Corre evaluar() con http_get grabado. Devuelve (resultado, respuestas)."""
    respuestas = []
    original = v.http_get

    def grabado(url, params=None, timeout=30, reintentos=2, acepta="application/json"):
        cuerpo = original(url, params, timeout, reintentos, acepta)
        respuestas.append({
            "url": url,
            "params": dict(params or {}),
            "cuerpo": cuerpo,
        })
        return cuerpo

    v.http_get = grabado
    try:
        res = v.evaluar(consulta, tipo_frozado_si(tipo_forzado), sin_alertas=True,
                        titular=titular)
    finally:
        v.http_get = original
    return res, respuestas


def tipo_frozado_si(tipo):
    return tipo


def main():
    if not os.path.isdir(FIXTURES):
        os.makedirs(FIXTURES)
    solo = sys.argv[1:]

    peticion = urllib.request.Request(METADATA, headers={"User-Agent": v.UA})
    with urllib.request.urlopen(peticion, timeout=30) as r:
        meta = r.read().decode("utf-8", "replace")
    with io.open(os.path.join(FIXTURES, "metadata.json"), "w", encoding="utf-8") as f:
        f.write(meta)
    print("metadata guardado (%d bytes)" % len(meta))

    for caso in CASOS:
        if solo and caso["caso"] not in solo:
            continue
        res, respuestas = capturar(
            caso["consulta"],
            tipo_forzado=caso.get("tipo_forzado"),
            titular=caso.get("titular"),
        )
        datos = {
            "caso": caso["caso"],
            "consulta": caso["consulta"],
            "opciones": {"tipo": caso.get("tipo_forzado"), "titular": caso.get("titular")},
            "respuestas": respuestas,
            "esperado": res,
        }
        ruta = os.path.join(FIXTURES, caso["caso"] + ".json")
        with io.open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1, sort_keys=True)
        print("%-32s %s/%s  (%d respuestas, %d bytes)"
              % (caso["caso"], res.get("semaforo"), res.get("estado"),
                 len(respuestas), os.path.getsize(ruta)))


if __name__ == "__main__":
    main()
