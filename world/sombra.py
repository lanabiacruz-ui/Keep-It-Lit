"""Sombra congelada: lo que queda de vos donde moriste.

Guarda los items que llevabas en el inventario (la luz no vuelve: esa se
perdio). Se rompe con 6 golpes y se va agrietando. Los dibujos son PNG en
assets/maps/player/ (sombra_1.png a sombra_4.png): apuntan al
personaje de frente y se pueden reemplazar por los tuyos.
"""

import math
from pathlib import Path

import pygame


PLAYER_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "player"
)

SPRITE_NAMES = (
    "sombra_1.png", "sombra_2.png", "sombra_3.png", "sombra_4.png"
)

# la celda del personaje es de 190x214 y el cuerpo se dibuja con la misma
# escala que el jugador (alto del rect / 226)
CELL_H = 214
PLAYER_CELL_H = 226

_originals = None


def _load_originals():

    global _originals

    if _originals is None:

        _originals = []

        for name in SPRITE_NAMES:

            path = PLAYER_DIR / name

            if path.exists():
                _originals.append(
                    pygame.image.load(str(path)).convert_alpha()
                )
            else:
                print(f"[sombra] Falta el sprite {path}")
                _originals.append(None)

    return _originals


class Sombra:

    HITS = 6

    WIDTH = 54
    HEIGHT = 74

    SHAKE_TIME = 0.25

    def __init__(self, x, y, map_name, slots, hits=0):

        self.map = map_name

        # una entrada por casillero del inventario: [item_id, cantidad] o None
        self.slots = [
            [s[0], int(s[1])] if s else None
            for s in slots
        ]

        self.hits = max(0, int(hits))

        self.rect = pygame.Rect(0, 0, self.WIDTH, self.HEIGHT)
        self.rect.center = (int(x), int(y))

        self.t = 0.0
        self.shake = 0.0

        self._cache = {}

    # ------------------------------------------------------------- estado

    @property
    def broken(self):
        return self.hits >= self.HITS

    @property
    def remaining(self):
        return max(0, self.HITS - self.hits)

    @property
    def stage(self):
        """4 dibujos para los 6 golpes: 0-1 entera, 2-3 agrietada,
        4 rota, 5 casi deshecha."""

        if self.hits < 2:
            return 0

        if self.hits < 4:
            return 1

        if self.hits < 5:
            return 2

        return 3

    def take_damage(self):
        """Un golpe, sin importar la luz. Devuelve True si se rompio."""

        self.hits += 1
        self.shake = self.SHAKE_TIME

        return self.broken

    def items(self):
        """Todos los items guardados como lista [(id, cantidad), ...]."""

        return [(s[0], s[1]) for s in self.slots if s]

    def update(self, dt):

        self.t += dt

        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt)

    # ------------------------------------------------------------- dibujo

    def _sprite(self, zoom):

        key = (self.stage, zoom)

        if key not in self._cache:

            original = _load_originals()[self.stage]

            if original is None:
                self._cache[key] = None
            else:

                scale = (self.HEIGHT / PLAYER_CELL_H) * zoom

                size = (
                    max(1, int(original.get_width() * scale)),
                    max(1, int(CELL_H * scale)),
                )

                self._cache[key] = pygame.transform.scale(original, size)

        return self._cache[key]

    def draw(self, screen, camera):

        sprite = self._sprite(camera.zoom)

        if sprite is None:
            return

        dest = camera.apply(self.rect)

        ox = 0

        if self.shake > 0:
            ox = int(
                math.sin(self.t * 70)
                * 3
                * (self.shake / self.SHAKE_TIME)
                * camera.zoom / 4
            )

        # late despacio para que se note entre el piso oscuro
        img = sprite.copy()
        img.set_alpha(int(225 + 30 * math.sin(self.t * 2.5)))

        screen.blit(
            img,
            img.get_rect(midbottom=(dest.centerx + ox, dest.bottom))
        )

    # ------------------------------------------------------------ guardado

    def save(self):

        return {
            "map": self.map,
            "x": int(self.rect.centerx),
            "y": int(self.rect.centery),
            "slots": [list(s) if s else None for s in self.slots],
            "hits": int(self.hits),
        }

    @classmethod
    def from_save(cls, data):

        if not isinstance(data, dict):
            return None

        try:

            shadow = cls(
                data["x"],
                data["y"],
                data.get("map", "mapa1"),
                data.get("slots", []),
                data.get("hits", 0),
            )

        except Exception as error:

            print(f"[sombra] No se pudo cargar: {error}")
            return None

        if shadow.broken or not shadow.items():
            return None

        return shadow