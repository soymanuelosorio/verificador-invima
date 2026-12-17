#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rasteriza extension/icons/icon.svg a PNG de 16, 32, 48 y 128 px.

Misma geometría que el SVG: baldosa verde, visto blanco y tres luces.
Sin dependencias: escribe PNG con zlib.
"""
import os
import struct
import zlib

VERDE = (14, 122, 69, 255)
BLANCO = (255, 255, 255, 255)
LUZ_VERDE = (61, 220, 151, 255)
LUZ_AMARILLA = (245, 196, 81, 255)
LUZ_ROJA = (232, 93, 76, 255)
TRANSPARENTE = (0, 0, 0, 0)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "icons")


def dentro_redondeado(x, y, x0, y0, x1, y1, radio):
    cx, cy = x + 0.5, y + 0.5
    ix = min(max(cx, x0 + radio), x1 - radio)
    iy = min(max(cy, y0 + radio), y1 - radio)
    dx, dy = cx - ix, cy - iy
    return dx * dx + dy * dy <= radio * radio


def dentro_circulo(x, y, cx, cy, radio):
    dx, dy = x + 0.5 - cx, y + 0.5 - cy
    return dx * dx + dy * dy <= radio * radio


def distancia_segmento(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    largo = abx * abx + aby * aby
    if largo == 0:
        dx, dy = px - ax, py - ay
        return (dx * dx + dy * dy) ** 0.5
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / largo))
    dx, dy = px - (ax + t * abx), py - (ay + t * aby)
    return (dx * dx + dy * dy) ** 0.5


def dibujar(tamano):
    s = tamano / 128.0
    img = [[TRANSPARENTE for _ in range(tamano)] for _ in range(tamano)]
    x0, y0 = 4 * s, 4 * s
    x1, y1 = 124 * s, 124 * s
    radio = 28 * s
    visto = (64 * s, 50 * s, 26 * s)
    trazo = max(1.35, 8 * s)
    puntos = ((50 * s, 50 * s), (60 * s, 62 * s), (80 * s, 38 * s))
    luces = (
        (40 * s, 100 * s, max(1.35, 8 * s), LUZ_VERDE),
        (64 * s, 100 * s, max(1.35, 8 * s), LUZ_AMARILLA),
        (88 * s, 100 * s, max(1.35, 8 * s), LUZ_ROJA),
    )
    for y in range(tamano):
        for x in range(tamano):
            if not dentro_redondeado(x, y, x0, y0, x1, y1, radio):
                continue
            color = VERDE
            if dentro_circulo(x, y, *visto):
                color = BLANCO
            px, py = x + 0.5, y + 0.5
            for a, b in zip(puntos, puntos[1:]):
                if distancia_segmento(px, py, a[0], a[1], b[0], b[1]) <= trazo / 2:
                    color = VERDE
                    break
            for cx, cy, r, luz in luces:
                if dentro_circulo(x, y, cx, cy, r):
                    color = luz
                    break
            img[y][x] = color
    return img


def png(img):
    alto = len(img)
    ancho = len(img[0])
    crudo = bytearray()
    for fila in img:
        crudo.append(0)
        for r, g, b, a in fila:
            crudo.extend((r, g, b, a))
    def trozo(tipo, datos):
        cuerpo = tipo + datos
        return struct.pack(">I", len(datos)) + cuerpo + struct.pack(">I", zlib.crc32(cuerpo) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", ancho, alto, 8, 6, 0, 0, 0)
    return b"".join([
        b"\x89PNG\r\n\x1a\n",
        trozo(b"IHDR", ihdr),
        trozo(b"IDAT", zlib.compress(bytes(crudo), 9)),
        trozo(b"IEND", b""),
    ])


def main():
    os.makedirs(SALIDA, exist_ok=True)
    for tamano in (16, 32, 48, 128):
        ruta = os.path.join(SALIDA, "icon-%d.png" % tamano)
        with open(ruta, "wb") as f:
            f.write(png(dibujar(tamano)))
        print(ruta)


if __name__ == "__main__":
    main()
