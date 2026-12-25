"""Fueguitos: los golpes que aguantas contra los jefes (como las mascaras de
Hollow Knight). Se dibujan arriba de la barra de vida.

  * Cada luz da los suyos: fosforo 3, vela 6, antorcha 10. Sin luz, ninguno.
  * Cada jefe vencido suma 1 fueguito AMARILLO, permanente.
  * Cada golpe de un jefe quita 1 (ademas del dano normal a la luz). Se
    pierden primero los amarillos y despues los de la luz. Sin fueguitos, mueres.
  * Despues de cada golpe hay FLAME_INVULN segundos sin recibir otro.
  * No se recuperan durante la pelea. Al terminar la pelea (o al reaparecer)
    vuelven todos: los amarillos nunca se pierden para siempre.
  * Cambiar de luz no cura: los golpes recibidos se mantienen.

El minijefe (Stump King) cuenta igual que un jefe: todo su dano quita
fueguito. Para sumar otro minijefe: agrega el nombre de su clase a FLAME_SOURCES (y a
`fight_active` si no es un jefe de arena).
"""

import math
from pathlib import Path

import pygame

from world.arena import BOSS_TYPES
from world.miniboss import TreeMiniBoss
from world.slime_duo import SlimeDuo


FLAMES_BY_LIGHT = {"fosforo": 3, "vela": 6, "antorcha": 10}

FLAME_INVULN = 1.0              # segundos de invulnerabilidad tras un golpe

# clases cuyos golpes quitan fueguitos (los dos jefes y el minijefe)
FLAME_TYPES = BOSS_TYPES + (TreeMiniBoss, SlimeDuo)
FLAME_SOURCES = tuple(c.__name__ for c in FLAME_TYPES) + ("Ysmar",)

SIZE = (14, 19)                 # tamano de cada fueguito en pantalla
STEP = 16                       # separacion entre fueguitos

# dibujos: se pueden reemplazar los png sin tocar el codigo
HUD_DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "hud"
ORANGE = "fueguito.png"                  # los de tu luz
YELLOW = "fueguito_amarillo.png"         # los ganados a los jefes


def boss_flames(game):
    """Fueguitos amarillos ganados: uno por cada jefe vencido."""

    return sum(1 for a in game.arenas if a.cfg.boss and a.completed)


def light_flames(game):

    if not game.has_match:
        return 0

    return FLAMES_BY_LIGHT.get(game.light_type, 0)


def counts(game):
    """(de luz que quedan, de luz totales, amarillos que quedan, amarillos totales)
    segun los golpes recibidos (game.flames_lost)."""

    light = light_flames(game)
    blue = boss_flames(game)
    lost = game.flames_lost

    blue_left = max(0, blue - lost)                  # los amarillos van primero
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
    """Hay un jefe vivo en alguna arena (o Ysmar peleando)."""

    ysmar = getattr(game, "ysmar", None)

    if ysmar is not None and ysmar.fighting:
        return True

    for arena in game.arenas:

        if arena.state != arena.WAVE:
            continue

        for enemy in arena.enemies:

            if isinstance(enemy, FLAME_TYPES) and not enemy.dead:
                return True

    return False


# ----------------------------------------------------------------------
# dibujo
# ----------------------------------------------------------------------

_cache = {}


def _flame_surface(name, full):

    key = (name, full)

    if key not in _cache:

        img = pygame.image.load(str(HUD_DIR / name)).convert_alpha()
        img = pygame.transform.smoothscale(img, SIZE)

        if not full:

            # apagado: el mismo dibujo, oscurecido
            img.fill((70, 70, 75, 210), special_flags=pygame.BLEND_RGBA_MULT)

        _cache[key] = img

    return _cache[key]


def draw(screen, bar_pos, game):
    """Fila de fueguitos arriba de la barra de vida: primero los de la luz y
    a la derecha los amarillos (se pierden de derecha a izquierda)."""

    light_left, light, blue_left, blue = counts(game)

    x = bar_pos[0] + 6
    y = bar_pos[1] - SIZE[1] - 2

    t = pygame.time.get_ticks() / 1000.0

    slots = [(ORANGE, i < light_left) for i in range(light)]
    slots += [(YELLOW, i < blue_left) for i in range(blue)]

    for i, (name, full) in enumerate(slots):

        bob = round(math.sin(t * 5.0 + i * 0.8)) if full else 0

        screen.blit(_flame_surface(name, full), (x + i * STEP, y + bob))