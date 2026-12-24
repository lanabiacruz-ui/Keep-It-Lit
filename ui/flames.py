"""Fueguitos: los golpes que aguantas contra los jefes (como las mascaras de
Hollow Knight). Se dibujan arriba de la barra de vida.

  * Cada luz da los suyos: fosforo 3, vela 6, antorcha 10. Sin luz, ninguno.
  * Cada jefe vencido suma 1 fueguito AZUL, permanente.
  * Cada golpe de un jefe quita 1 (ademas del dano normal a la luz). Se
    pierden primero los azules y despues los de la luz. Sin fueguitos, mueres.
  * Despues de cada golpe hay FLAME_INVULN segundos sin recibir otro.
  * No se recuperan durante la pelea. Al terminar la pelea (o al reaparecer)
    vuelven todos: los azules nunca se pierden para siempre.
  * Cambiar de luz no cura: los golpes recibidos se mantienen.

Para sumar un minijefe: agrega el nombre de su clase a FLAME_SOURCES (y a
`fight_active` si no es un jefe de arena).
"""

import math

import pygame

from world.arena import BOSS_TYPES


FLAMES_BY_LIGHT = {"fosforo": 3, "vela": 6, "antorcha": 10}

FLAME_INVULN = 1.0              # segundos de invulnerabilidad tras un golpe

# clases cuyos golpes quitan fueguitos (hoy: los dos jefes)
FLAME_SOURCES = tuple(c.__name__ for c in BOSS_TYPES)

SIZE = (14, 19)                 # tamano de cada fueguito en pantalla
STEP = 16                       # separacion entre fueguitos

# (borde, fuego, centro)
ORANGE = ((70, 34, 18), (246, 138, 36), (255, 224, 110))
BLUE = ((20, 34, 70), (70, 146, 255), (190, 232, 255))


def boss_flames(game):
    """Fueguitos azules ganados: uno por cada jefe vencido."""

    return sum(1 for a in game.arenas if a.cfg.boss and a.completed)


def light_flames(game):

    if not game.has_match:
        return 0

    return FLAMES_BY_LIGHT.get(game.light_type, 0)


def counts(game):
    """(de luz que quedan, de luz totales, azules que quedan, azules totales)
    segun los golpes recibidos (game.flames_lost)."""

    light = light_flames(game)
    blue = boss_flames(game)
    lost = game.flames_lost

    blue_left = max(0, blue - lost)                  # los azules van primero
    light_left = max(0, light - max(0, lost - blue))

    return light_left, light, blue_left, blue


def lose(game):
    """Quita un fueguito. Devuelve cuantos quedan."""

    light = light_flames(game)
    blue = boss_flames(game)

    game.flames_lost = min(game.flames_lost, light + blue) + 1

    light_left, _, blue_left, _ = counts(game)

    return light_left + blue_left


def fight_active(game):
    """Hay un jefe vivo en alguna arena."""

    for arena in game.arenas:

        if arena.state != arena.WAVE:
            continue

        for enemy in arena.enemies:

            if isinstance(enemy, BOSS_TYPES) and not enemy.dead:
                return True

    return False


# ----------------------------------------------------------------------
# dibujo
# ----------------------------------------------------------------------

_cache = {}


def _flame_surface(colors, full):

    key = (colors, full)

    if key in _cache:
        return _cache[key]

    k = 4                                   # se dibuja grande y se achica
    w, h = SIZE[0] * k, SIZE[1] * k

    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    edge, fire, core = colors

    outer = [
        (w * 0.50, h * 0.02), (w * 0.72, h * 0.26), (w * 0.94, h * 0.56),
        (w * 0.90, h * 0.80), (w * 0.70, h * 0.96), (w * 0.30, h * 0.96),
        (w * 0.10, h * 0.80), (w * 0.06, h * 0.56), (w * 0.30, h * 0.34),
        (w * 0.38, h * 0.48),
    ]

    inner = [
        (w * 0.52, h * 0.44), (w * 0.72, h * 0.68), (w * 0.66, h * 0.86),
        (w * 0.50, h * 0.92), (w * 0.34, h * 0.86), (w * 0.28, h * 0.70),
    ]

    if full:

        pygame.draw.polygon(surf, fire, outer)
        pygame.draw.polygon(surf, core, inner)
        pygame.draw.polygon(surf, edge, outer, 2 * k)

    else:

        # apagado: hueco oscuro con un borde tenue de su color
        dim = tuple((c + 60) // 3 for c in fire)

        pygame.draw.polygon(surf, (22, 20, 24, 190), outer)
        pygame.draw.polygon(surf, dim, outer, 2 * k)

    out = pygame.transform.smoothscale(surf, SIZE)
    _cache[key] = out

    return out


def draw(screen, bar_pos, game):
    """Fila de fueguitos arriba de la barra de vida: primero los de la luz y
    a la derecha los azules (se pierden de derecha a izquierda)."""

    light_left, light, blue_left, blue = counts(game)

    x = bar_pos[0] + 6
    y = bar_pos[1] - SIZE[1] - 2

    t = pygame.time.get_ticks() / 1000.0

    slots = [(ORANGE, i < light_left) for i in range(light)]
    slots += [(BLUE, i < blue_left) for i in range(blue)]

    for i, (colors, full) in enumerate(slots):

        bob = round(math.sin(t * 5.0 + i * 0.8)) if full else 0

        screen.blit(_flame_surface(colors, full), (x + i * STEP, y + bob))