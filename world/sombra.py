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

# Luz fantasmal de la sombra: celeste azulado, suave y de poco alcance (pixeles
# del MUNDO). Para que se note menos: baja GLOW_INTENSITY o LIGHT_RADIUS.
LIGHT_RADIUS = 34
GLOW_COLOR = (120, 185, 255)
GLOW_INTENSITY = 0.22

# halo azul con la forma del cuerpo entero, detras del dibujo
AURA_PAD = 12            # cuanto sobresale (px de pantalla)
AURA_ALPHA = 125         # que tanto se nota (0 a 255)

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

    # caja de golpe (en pixeles del MUNDO): el cuerpo, del tamano del jugador
    # (el jugador se dibuja a 74 px de pantalla = ~18 del mundo con zoom 4)
    WIDTH = 14
    HEIGHT = 18

    # la sombra se dibuja con la misma altura de pantalla que el jugador
    DRAW_H = 74

    # los pies quedan un poquito abajo del punto donde moriste
    FOOT_OFFSET = 4

    # caja solida en los pies (mundo): frena al jugador como a los NPCs
    SOLID = (14, 8)

    SHAKE_TIME = 0.25

    # cuanto tarda en hundirse en el piso cuando se rompe
    SINK_TIME = 1.1

    def __init__(self, x, y, map_name, slots, hits=0):

        self.map = map_name

        # una entrada por casillero del inventario: [item_id, cantidad] o None
        self.slots = [
            [s[0], int(s[1])] if s else None
            for s in slots
        ]

        self.hits = max(0, int(hits))

        # donde moriste (es lo que se guarda); la caja se apoya sobre los pies
        self.anchor = (int(x), int(y))

        self.rect = pygame.Rect(0, 0, self.WIDTH, self.HEIGHT)
        self.rect.midbottom = (int(x), int(y) + self.FOOT_OFFSET)

        self.t = 0.0
        self.shake = 0.0

        # None: la sombra esta entera. Si se rompio, cuanto va hundiendose.
        self.sink_t = None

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

    def solid_rect(self):
        """Caja solida en los pies: el jugador no la puede atravesar."""

        r = pygame.Rect(0, 0, *self.SOLID)
        r.midbottom = (self.rect.centerx, self.rect.bottom)

        return r

    def items(self):
        """Todos los items guardados como lista [(id, cantidad), ...]."""

        return [(s[0], s[1]) for s in self.slots if s]

    def light_source(self):
        """(x, y, radio) de la luz tenue que da la sombra, o None si ya se
        rompio. Respira despacio, al ritmo del latido de su dibujo."""

        if self.broken or self.sink_t is not None:
            return None

        pulse = 1.0 + 0.08 * math.sin(self.t * 2.5)

        return (
            self.rect.centerx,
            # mitad del cuerpo (no la cabeza): pies - medio dibujo, zoom 4
            self.rect.bottom - self.DRAW_H / 8,
            LIGHT_RADIUS * pulse,
        )

    def update(self, dt):

        self.t += dt

        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt)

        if self.sink_t is not None:
            self.sink_t += dt

    # ------------------------------------------------------------- dibujo

    def _sprite(self, zoom):

        key = (self.stage, zoom)

        if key not in self._cache:

            original = _load_originals()[self.stage]

            if original is None:
                self._cache[key] = None
            else:

                # igual que el jugador: no se multiplica por el zoom de la
                # camara (antes salia ~4 veces mas grande)
                scale = self.DRAW_H / PLAYER_CELL_H

                size = (
                    max(1, int(original.get_width() * scale)),
                    max(1, int(CELL_H * scale)),
                )

                self._cache[key] = pygame.transform.scale(original, size)

        return self._cache[key]

    def _aura(self, sprite):

        key = ("aura", self.stage, sprite.get_size())

        if key not in self._cache:

            w = sprite.get_width() + AURA_PAD * 2
            h = sprite.get_height() + AURA_PAD * 2

            flat = pygame.Surface((w, h), pygame.SRCALPHA)
            flat.fill((*GLOW_COLOR, 0))

            shape = pygame.mask.from_surface(sprite).to_surface(
                setcolor=(*GLOW_COLOR, 255), unsetcolor=(*GLOW_COLOR, 0))
            flat.blit(shape, (AURA_PAD, AURA_PAD))

            # achicar y agrandar difumina los bordes
            small = pygame.transform.smoothscale(flat, (w // 7, h // 7))
            self._cache[key] = pygame.transform.smoothscale(small, (w, h))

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

        aura = self._aura(sprite)
        aura.set_alpha(int(AURA_ALPHA + 20 * math.sin(self.t * 2.5)))
        screen.blit(aura, aura.get_rect(
            midbottom=(dest.centerx + ox, dest.bottom + AURA_PAD)))

        # late despacio para que se note entre el piso oscuro
        img = sprite.copy()
        img.set_alpha(int(225 + 30 * math.sin(self.t * 2.5)))

        screen.blit(
            img,
            img.get_rect(midbottom=(dest.centerx + ox, dest.bottom))
        )

    # ------------------------------------------------- restos (al romperse)

    def start_sink(self):
        """Se rompio: los restos empiezan a hundirse en el piso."""

        self.sink_t = 0.0

    @property
    def sink_done(self):

        return self.sink_t is not None and self.sink_t >= self.SINK_TIME

    def draw_sink(self, screen, camera):
        """Se hunde desde los pies: lo que queda visible se achica de abajo
        hacia arriba, como si el piso se la tragara, y se va poniendo
        transparente. Arranca lento y termina rapido."""

        if self.sink_t is None:
            return

        sprite = self._sprite(camera.zoom)

        if sprite is None:
            return

        k = min(1.0, self.sink_t / self.SINK_TIME)

        # curva suave: lento al principio, acelera al final
        e = k * k * (3.0 - 2.0 * k)

        w, h = sprite.get_size()

        vis = int(round(h * (1.0 - e)))

        if vis <= 0:
            return

        part = sprite.subsurface((0, 0, w, vis)).copy()
        part.set_alpha(int(255 * (1.0 - 0.6 * e)))

        dest = camera.apply(self.rect)

        # un temblorcito mientras se hunde
        wobble = int(round(math.sin(self.sink_t * 50) * 2 * (1.0 - e)))

        # el borde de abajo es el que se va hundiendo: la parte de arriba
        # queda donde estaba la sombra entera
        screen.blit(part, (dest.centerx - w // 2 + wobble, dest.bottom - h))

    # ------------------------------------------------------------ guardado

    def save(self):

        return {
            "map": self.map,
            "x": int(self.anchor[0]),
            "y": int(self.anchor[1]),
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