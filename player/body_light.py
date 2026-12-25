"""Luz sobre el cuerpo del personaje: el calor de la vela o la antorcha y el
brillo verde del golpe cargado. Se pinta solo sobre el dibujo, no alrededor.
"""
import math

import pygame

from player.dash import GREEN, GREEN_CORE


# color de la luz y radio (en altos del personaje)
FLAMES = {
    "vela": ((72, 38, 4), 0.70),
    "antorcha": ((98, 40, 0), 0.82),
}

# donde esta la llama segun hacia donde mira (en partes del dibujo)
HAND = {
    "right": (0.95, 0.52),
    "left": (0.05, 0.52),
    "down": (0.08, 0.55),
    "up": (0.92, 0.50),
}

_cache = {}


def _gradient(radius, color):

    key = (radius, color)

    if key not in _cache:

        surf = pygame.Surface((radius * 2, radius * 2))

        for i in range(24):
            k = (i + 1) / 24
            pygame.draw.circle(
                surf, [int(c * k ** 1.3) for c in color],
                (radius, radius), max(1, int(radius * (1 - i / 24))),
            )

        _cache[key] = surf

    return _cache[key]


def flame_light(sprite, kind, direction):
    """Una copia del dibujo, mas clara y calida del lado de la llama."""

    color, size = FLAMES[kind]
    t = pygame.time.get_ticks() / 1000.0
    flicker = 0.9 + 0.07 * math.sin(t * 11) + 0.03 * math.sin(t * 27)
    color = tuple(int(c * flicker) // 4 * 4 for c in color)

    w, h = sprite.get_size()
    hx, hy = HAND.get(direction, HAND["down"])
    radius = max(2, int(h * size))

    light = pygame.Surface((w, h))
    light.blit(
        _gradient(radius, color), (int(w * hx) - radius, int(h * hy) - radius)
    )

    # la luz toma el color de cada pixel: las lineas negras siguen negras
    lit = sprite.copy()
    lit.blit(light, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    out = sprite.copy()
    out.blit(lit, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    return out


def charge_light(screen, sprite, pos, k, ready, flash):
    """Borde verde detras del cuerpo y el cuerpo que se va tiñendo. Devuelve
    el dibujo teñido."""

    t = pygame.time.get_ticks() / 1000.0
    pulse = 0.5 + 0.5 * math.sin(t * 12) if ready else 0.0

    mask = pygame.mask.from_surface(sprite, 60)

    # dos bordes: uno ancho y tenue y otro fino y brillante
    for dist, color, alpha in (
        (4, GREEN, 60 + 40 * pulse),
        (2, GREEN_CORE if ready else GREEN, 190),
    ):
        edge = mask.to_surface(
            setcolor=(*color, int(alpha * k)), unsetcolor=(0, 0, 0, 0)
        )

        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                       (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)):
            screen.blit(
                edge, (pos[0] + round(dx * dist), pos[1] + round(dy * dist))
            )

    tint = k * (0.45 + 0.2 * pulse) + flash
    out = sprite.copy()
    out.fill(
        (int(30 * tint), int(110 * min(1.4, tint)), int(55 * tint)),
        special_flags=pygame.BLEND_RGB_ADD,
    )

    return out