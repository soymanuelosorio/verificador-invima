# -*- coding: utf-8 -*-
"""Genera extension/motor/constantes.js desde verificar.py.

Las tablas de conocimiento (categorias, ambito, base legal, palabras) son la
memoria de la herramienta: se copian literales para que el port no las reescriba
a mano. Si cambian en Python, se vuelve a correr esto.

    python3 extension/paridad/generar_constantes.py
"""
import io
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)

import verificar as v  # noqa: E402


def volcar(nombre, obj):
    return "export const %s = %s;\n" % (
        nombre, json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True))


def main():
    partes = [
        "// GENERADO desde verificar.py de la base 5ddf3f1. No editar a mano.",
        "// Regenerar con: python3 extension/paridad/generar_constantes.py",
        "",
    ]
    partes.append(volcar("STOPWORDS", sorted(v.STOPWORDS)))
    partes.append(volcar("CATEGORIAS", [[n, list(x)] for n, x in v.CATEGORIAS]))
    partes.append(volcar("PALABRAS_NO_VIGILADAS",
                         [[n, list(x)] for n, x in v.PALABRAS_NO_VIGILADAS]))
    partes.append(volcar("AMBITO_INVIMA", v.AMBITO_INVIMA))
    partes.append(volcar("BASE_LEGAL", v.BASE_LEGAL))
    partes.append(volcar("MAPA_TIPO", v.MAPA_TIPO))
    partes.append(volcar("CATEGORIA_LEGIBLE", v.CATEGORIA_LEGIBLE))
    partes.append(volcar("DIRECCION_A_CATEGORIA", v.DIRECCION_A_CATEGORIA))
    partes.append(volcar("GRUPO_A_CATEGORIA", v.GRUPO_A_CATEGORIA))
    partes.append(volcar("PALABRAS_BUCAL", list(v.PALABRAS_BUCAL)))
    partes.append(volcar("PALABRAS_SOBRE_MEDIDA", list(v.PALABRAS_SOBRE_MEDIDA)))
    partes.append(volcar("PALABRAS_ANIMAL", list(v.PALABRAS_ANIMAL)))
    partes.append(volcar("PALABRAS_PRODUCTO_ANIMAL", list(v.PALABRAS_PRODUCTO_ANIMAL)))
    partes.append(volcar("ESTADOS", {k: list(x) for k, x in v.ESTADOS.items()}))
    partes.append(volcar("CAMPOS", v.CAMPOS))
    partes.append(volcar("EXPR_CANON", v._EXPR_CANON))
    for nombre in ("DIAS_AVISO_VENCIMIENTO", "MAX_CANDIDATOS", "MAX_LARGO_CODIGO"):
        partes.append("export const %s = %d;\n" % (nombre, getattr(v, nombre)))
    for nombre in ("API_RS", "API_SUP", "URL_FUENTE_RS", "URL_ALERTAS"):
        partes.append("export const %s = %s;\n" % (nombre, json.dumps(getattr(v, nombre))))
    partes.append("export const URL_METADATA_RS = %s;\n"
                  % json.dumps("https://www.datos.gov.co/api/views/ui32-p9f2.json"))

    destino = os.path.join(RAIZ, "extension", "motor", "constantes.js")
    with io.open(destino, "w", encoding="utf-8") as f:
        f.write("\n".join(partes))
    print("escrito %s" % destino)


if __name__ == "__main__":
    main()
