#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arnés de paridad contra verificar.py.

Lee un objeto JSON por stdin y escribe otro por stdout.
Siempre fuerza sin_alertas=True en la referencia que se compara con el
motor JS. Las pruebas de unittest del grupo A se ejecutan con el flag
que cada una pide, para no romper las que sí miran alertas; la referencia
de paridad se recalcula después, con las mismas filas y con las alertas
apagadas.

Grupos:
  A  casos puros (dobles o funciones puras). Hoy son 94.
  B  CLI y lote. Quedan fuera: no producen el Resultado del popup.
  D  contra la API real. Solo con INVIMA_VIVO=1.
"""
import copy
import io
import json
import os
import sys
import traceback
import unittest
from contextlib import redirect_stderr, redirect_stdout

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

import verificar  # noqa: E402


MODULOS_B = {"test_cli", "test_lote"}
CLASES_D = {("test_vivo", "TestVivo"), ("test_semaforo_nombre", "TestVivoNombre")}


def _modulo(test):
    return test.__class__.__module__.split(".")[-1]


def clasificar(test):
    modulo = _modulo(test)
    clase = test.__class__.__name__
    if modulo in MODULOS_B:
        return "B"
    if (modulo, clase) in CLASES_D:
        return "D"
    if modulo.startswith("test_"):
        return "A"
    return "?"


def descubrir():
    suite = unittest.defaultTestLoader.discover(
        os.path.join(RAIZ, "tests"),
        pattern="test_*.py",
        top_level_dir=RAIZ,
    )
    encontradas = []

    def caminar(item):
        if isinstance(item, unittest.TestSuite):
            for hijo in item:
                caminar(hijo)
        else:
            encontradas.append(item)

    caminar(suite)
    return encontradas


def _jsonable(valor):
    return json.loads(json.dumps(valor, ensure_ascii=False))


def _aplicar_dobles(dobles):
    """Cada entrada de codigo es {"filas", "nivel", "consulta"} o [filas, nivel, consulta]."""
    cola_codigo = []
    for item in dobles.get("codigo") or []:
        if isinstance(item, dict):
            cola_codigo.append((item.get("filas") or [], item.get("nivel"), item.get("consulta")))
        else:
            cola_codigo.append(tuple(item))
    cola_nombre = []
    for item in dobles.get("nombre") or []:
        if isinstance(item, dict):
            cola_nombre.append((item.get("filas") or [], item.get("estrategia")))
        else:
            cola_nombre.append(tuple(item))
    cola_marca = list(dobles.get("marca") or [])

    def falso_codigo(cod):
        if not cola_codigo:
            raise AssertionError("buscar_por_codigo sin doble")
        return cola_codigo.pop(0)

    def falso_nombre(consulta, tokens):
        if not cola_nombre:
            raise AssertionError("buscar_por_nombre sin doble")
        return cola_nombre.pop(0)

    def falso_marca(registro):
        if not cola_marca:
            return None
        return cola_marca.pop(0)

    def alertas_prohibidas(*args, **kwargs):
        raise AssertionError("las alertas están apagadas en el arnés de paridad")

    verificar.buscar_por_codigo = falso_codigo
    verificar.buscar_por_nombre = falso_nombre
    verificar.buscar_marca_suplemento = falso_marca
    verificar.buscar_alertas = alertas_prohibidas


def _serializar_muestras(muestras):
    def codigo(item):
        filas, nivel, consulta = item
        return {"filas": filas, "nivel": nivel, "consulta": consulta}

    def nombre(item):
        filas, estrategia = item
        return {"filas": filas, "estrategia": estrategia}

    return {
        "codigo": [codigo(item) for item in muestras["codigo"]],
        "nombre": [nombre(item) for item in muestras["nombre"]],
        "marca": list(muestras["marca"]),
    }


def _replay_sin_alertas(llamada, evaluar_original):
    """Misma consulta y las mismas filas, con sin_alertas=True."""
    guardados = (
        verificar.buscar_por_codigo,
        verificar.buscar_por_nombre,
        verificar.buscar_marca_suplemento,
        verificar.buscar_alertas,
    )
    dobles = _serializar_muestras(llamada["muestras"])
    try:
        _aplicar_dobles(copy.deepcopy(dobles))
        resultado = evaluar_original(
            llamada["consulta"],
            tipo_forzado=llamada["tipo"],
            sin_alertas=True,
            limite=llamada["limite"],
            titular=llamada["titular"],
        )
    finally:
        (
            verificar.buscar_por_codigo,
            verificar.buscar_por_nombre,
            verificar.buscar_marca_suplemento,
            verificar.buscar_alertas,
        ) = guardados
    return dobles, resultado


def correr_grupo_a():
    pruebas = [t for t in descubrir() if clasificar(t) == "A"]
    evaluar_original = verificar.evaluar
    normalizar_original = verificar.normalizar_consulta
    fallaron = []
    casos = []
    normalizaciones = []

    for test in pruebas:
        llamadas = []
        normas = []

        def wrapping_evaluar(consulta, tipo_forzado=None, sin_alertas=False,
                             limite=5, titular=None, _llamadas=llamadas):
            muestras = {"codigo": [], "nombre": [], "marca": []}
            codigo_fn = verificar.buscar_por_codigo
            nombre_fn = verificar.buscar_por_nombre
            marca_fn = verificar.buscar_marca_suplemento

            def tap_codigo(cod, _fn=codigo_fn, _m=muestras):
                out = _fn(cod)
                _m["codigo"].append(copy.deepcopy(out))
                return out

            def tap_nombre(consulta_n, tokens, _fn=nombre_fn, _m=muestras):
                out = _fn(consulta_n, tokens)
                _m["nombre"].append(copy.deepcopy(out))
                return out

            def tap_marca(registro, _fn=marca_fn, _m=muestras):
                out = _fn(registro)
                _m["marca"].append(copy.deepcopy(out))
                return out

            verificar.buscar_por_codigo = tap_codigo
            verificar.buscar_por_nombre = tap_nombre
            verificar.buscar_marca_suplemento = tap_marca
            try:
                resultado = evaluar_original(
                    consulta,
                    tipo_forzado=tipo_forzado,
                    sin_alertas=sin_alertas,
                    limite=limite,
                    titular=titular,
                )
            finally:
                verificar.buscar_por_codigo = codigo_fn
                verificar.buscar_por_nombre = nombre_fn
                verificar.buscar_marca_suplemento = marca_fn
            _llamadas.append({
                "consulta": consulta,
                "tipo": tipo_forzado,
                "titular": titular,
                "limite": limite,
                "sin_alertas_de_la_prueba": bool(sin_alertas),
                "muestras": muestras,
            })
            return resultado

        def wrapping_normalizar(texto, _normas=normas):
            resultado = normalizar_original(texto)
            _normas.append({"consulta": texto, "resultado": copy.deepcopy(resultado)})
            return resultado

        verificar.evaluar = wrapping_evaluar
        verificar.normalizar_consulta = wrapping_normalizar
        resultado_test = unittest.TestResult()
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                test.run(resultado_test)
        finally:
            verificar.evaluar = evaluar_original
            verificar.normalizar_consulta = normalizar_original

        if resultado_test.failures or resultado_test.errors or resultado_test.skipped:
            detalle = []
            for _, tb in list(resultado_test.failures) + list(resultado_test.errors):
                detalle.append(tb)
            for _, reason in resultado_test.skipped:
                detalle.append("omitida: %s" % reason)
            fallaron.append({"id": test.id(), "detalle": "\n".join(detalle)})
            continue

        identificador = test.id()
        for i, llamada in enumerate(llamadas):
            try:
                dobles, referencia = _replay_sin_alertas(llamada, evaluar_original)
            except Exception:
                fallaron.append({
                    "id": "%s#%d" % (identificador, i),
                    "detalle": traceback.format_exc(),
                })
                continue
            casos.append({
                "id": identificador,
                "n": i,
                "consulta": llamada["consulta"],
                "tipo": llamada["tipo"],
                "titular": llamada["titular"],
                "sin_alertas": True,
                "dobles": dobles,
                "resultado": referencia,
            })
        for i, norma in enumerate(normas):
            normalizaciones.append({
                "id": identificador,
                "n": i,
                "consulta": norma["consulta"],
                "resultado": norma["resultado"],
            })

    return {
        "pruebas": len(pruebas),
        "pasaron": len(pruebas) - len({f["id"].split("#")[0] for f in fallaron}),
        "fallaron": fallaron,
        "casos": casos,
        "normalizaciones": normalizaciones,
    }


def listar():
    grupos = {"A": [], "B": [], "D": [], "?": []}
    for test in descubrir():
        grupos[clasificar(test)].append(test.id())
    return {clave: sorted(valor) for clave, valor in grupos.items()}


def evaluar_pedido(pedido):
    if pedido.get("en_vivo"):
        if os.environ.get("INVIMA_VIVO") != "1":
            raise RuntimeError("en_vivo requiere INVIMA_VIVO=1")
        resultado = verificar.evaluar(
            pedido.get("consulta") or "",
            tipo_forzado=pedido.get("tipo"),
            sin_alertas=True,
            titular=pedido.get("titular"),
        )
    else:
        if "dobles" not in pedido:
            raise RuntimeError("hace falta dobles, o en_vivo con INVIMA_VIVO=1")
        guardados = (
            verificar.buscar_por_codigo,
            verificar.buscar_por_nombre,
            verificar.buscar_marca_suplemento,
            verificar.buscar_alertas,
        )
        try:
            _aplicar_dobles(pedido.get("dobles") or {})
            resultado = verificar.evaluar(
                pedido.get("consulta") or "",
                tipo_forzado=pedido.get("tipo"),
                sin_alertas=True,
                titular=pedido.get("titular"),
            )
        finally:
            (
                verificar.buscar_por_codigo,
                verificar.buscar_por_nombre,
                verificar.buscar_marca_suplemento,
                verificar.buscar_alertas,
            ) = guardados
    return resultado


def tipos():
    return {
        "documentados": [
            "suplemento", "alimento", "cosmetico", "medicamento", "dispositivo",
            "aseo", "plaguicida", "odontologico", "veterinario", "otro",
        ],
        "alias": [
            "bebida", "suplementos", "alimentos", "cosmetica", "dental",
            "no aplica", "ninguna", "na",
        ],
        "mapa": dict(verificar.MAPA_TIPO),
        "estados": {estado: color for estado, (color, _) in verificar.ESTADOS.items()},
    }


def despachar(pedido):
    op = pedido.get("op")
    if op == "listar":
        return {"ok": True, "grupos": listar()}
    if op == "tipos":
        return {"ok": True, **tipos()}
    if op == "normalizar":
        return {"ok": True, "resultado": verificar.normalizar_consulta(pedido.get("consulta") or "")}
    if op == "evaluar":
        return {
            "ok": True,
            "sin_alertas": True,
            "alertas_forzadas_apagadas": True,
            "resultado": evaluar_pedido(pedido),
        }
    if op == "grupo-a":
        informe = correr_grupo_a()
        grupos = listar()
        informe["grupos"] = {clave: len(valor) for clave, valor in grupos.items()}
        informe["ids"] = grupos
        return {"ok": True, "sin_alertas": True, "alertas_forzadas_apagadas": True, **informe}
    raise RuntimeError("operación desconocida: %s" % op)


def main():
    crudo = sys.stdin.read()
    if not crudo.strip():
        print("falta el JSON de entrada", file=sys.stderr)
        return 2
    try:
        pedido = json.loads(crudo)
        salida = despachar(pedido)
    except Exception as exc:
        print(traceback.format_exc(), file=sys.stderr)
        json.dump({"ok": False, "error": str(exc)}, sys.stdout, ensure_ascii=False)
        return 1
    json.dump(_jsonable(salida), sys.stdout, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
