"""Crisoles: donde reaparece un Céreo. Uno en la tienda y otro en la cabaña
(ahi apareces). Por ahora son solo el dibujo y un brillo violeta."""

import math
from pathlib import Path

import pygame

from world import ysmar_fx as fx

PNG = (Path(__file__).resolve().parent.parent
       / "assets" / "maps" / "region_01" / "props" / "crisol.png")

SPOTS = ((872, 163), (995, 1028))
SIZE = (28, 23)          # tamaño en el mundo

_cache = {}


def draw(screen, camera, t):

    z = camera.zoom
    size = (int(SIZE[0] * z), int(SIZE[1] * z))

    if size not in _cache:
        _cache[size] = pygame.transform.smoothscale(
            pygame.image.load(str(PNG)).convert_alpha(), size)

    for x, y in SPOTS:
        p = (int(x * z - camera.x), int(y * z - camera.y))
        screen.blit(_cache[size], _cache[size].get_rect(center=p))
        pulse = 0.55 + 0.25 * math.sin(t * 2.2 + x)
        fx.dot(screen, p, 13 * z, (60, 20, 90), pulse)

        for i in range(5):               # motas que suben
            ph = (t * 0.45 + i * 0.2) % 1.0
            q = (p[0] + math.sin(i * 2.4 + ph * 5) * 8 * z, p[1] - ph * 22 * z)
            fx.dot(screen, q, 2.2 * z, (170, 90, 220), 1 - ph)