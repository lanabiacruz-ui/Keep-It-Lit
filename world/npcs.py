"""NPCs de la sala central del mapa 1: el guerrero (izquierda) y el viejo
enano (derecha). Son parecidos al jugador, no se mueven, son solidos y se les
habla con la tecla de uso (igual que al vendedor).

Para moverlos: cambia `feet` (x, y del mundo, donde pisan) en NPC_SPOTS.
Para cambiarles el tamaño: `scale` (1.0 = el alto del jugador).
Los dibujos salen de tools/make_npc_sprites.py -> assets/maps/npcs/*.png
(se pueden retocar a mano). Los textos estan en ui/npc_dialog.py.
"""

import math
from pathlib import Path

import pygame

from world.shop import Shopkeeper


NPC_DIR = (
    Path(__file__).resolve().parent.parent / "assets" / "maps" / "npcs"
)

# El jugador se dibuja con 74 px de alto para una celda de 226 de la hoja
# (player/player.py): mismo factor para que midan igual, sin zoom.
PLAYER_PX_PER_SHEET_PX = 74 / 226.0

SHEET_SIZE = (260, 300)    # medida de los png de los NPCs

DIRECTIONS = ("up", "down", "left", "right")

# clave -> donde pisan (mundo), escala y hacia donde miran de base
NPC_SPOTS = {
    "guerrero": {"feet": (841, 489), "scale": 1.15, "facing": "right"},
    "enano": {"feet": (1041, 464), "scale": 0.78, "facing": "left"},
}

# a que distancia (mundo) se da vuelta para mirarte
LOOK_RADIUS = 80

_prompt_icon = [None]


class TalkNPC:

    HITBOX = (12, 6)             # caja solida en los pies (mundo)
    TALK = pygame.Rect(-26, -32, 52, 44)   # zona para hablarle (mundo)

    def __init__(self, key, feet, scale=1.0, facing="down"):

        self.key = key
        self.x, self.y = feet
        self.scale = scale
        self.default_facing = facing
        self.facing = facing

        self.met = False         # ya hablaste con el (primera charla larga)
        self.repeat_i = 0

        self._t = 0.0
        self._phase = (self.x * 0.013) % 6.28
        self._src = {}
        self._scaled = {}

    # ---- datos

    @property
    def screen_height(self):
        """Alto en pantalla (sin zoom, como el sprite del jugador)."""

        return int(round(
            SHEET_SIZE[1] * PLAYER_PX_PER_SHEET_PX * self.scale
        ))

    def hitbox(self):

        r = pygame.Rect(0, 0, *self.HITBOX)
        r.midbottom = (int(self.x), int(self.y))

        return r

    def talk_rect(self):

        return self.TALK.move(int(self.x), int(self.y))

    def can_talk(self, player):

        return player.rect.colliderect(self.talk_rect())

    # ---- logica

    def update(self, dt, player=None):

        self._t += dt

        face = self.default_facing

        if player is not None:

            dx = player.rect.centerx - self.x
            dy = player.rect.centery - self.y

            if math.hypot(dx, dy) < LOOK_RADIUS:

                if abs(dx) > 8:
                    face = "left" if dx < 0 else "right"
                else:
                    face = "down"

        self.facing = face

    # ---- dibujo

    def _source(self, facing):

        img = self._src.get(facing)

        if img is not None:
            return img

        path = NPC_DIR / f"{self.key}_{facing}.png"

        try:
            img = pygame.image.load(str(path)).convert_alpha()
        except (pygame.error, FileNotFoundError):
            # sin dibujo: un bulto simple para que no se rompa el juego
            img = pygame.Surface(SHEET_SIZE, pygame.SRCALPHA)
            pygame.draw.ellipse(img, (150, 150, 160), (60, 60, 140, 230))
            pygame.draw.ellipse(img, (20, 20, 24), (60, 60, 140, 230), 5)

        self._src[facing] = img

        return img

    def _sprite(self, facing, height, level):

        key = (facing, height, level)

        img = self._scaled.get(key)

        if img is None:

            src = self._source(facing)

            k = 1.0 + 0.012 * level

            h = max(2, int(height * k))
            w = max(2, int(height * src.get_width() / src.get_height()
                           * (2.0 - k)))

            img = pygame.transform.smoothscale(src, (w, h))

            self._scaled[key] = img

        return img

    def draw(self, screen, camera):

        ax, ay = camera.apply(
            pygame.Rect(int(self.x), int(self.y), 1, 1)
        ).topleft

        height = self.screen_height

        # fuera de pantalla: no se dibuja
        if not screen.get_rect().inflate(height * 2, height * 2).collidepoint(
            ax, ay
        ):
            return

        level = int(round(math.sin(self._t * 2.0 + self._phase) * 2))

        img = self._sprite(self.facing, height, level)

        shadow_w = max(6, int(img.get_width() * 0.55))
        shadow = pygame.Surface((shadow_w, max(3, shadow_w // 3)), pygame.SRCALPHA)

        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())

        screen.blit(shadow, shadow.get_rect(center=(ax, ay - 2)))

        screen.blit(img, img.get_rect(midbottom=(ax, ay)))

    def draw_prompt(self, screen, camera):
        """El icono de la tecla de uso arriba de la cabeza."""

        if _prompt_icon[0] is None:
            _prompt_icon[0] = Shopkeeper._load_f_icon()

        icon = _prompt_icon[0]

        ax, ay = camera.apply(
            pygame.Rect(int(self.x), int(self.y), 1, 1)
        ).topleft

        screen.blit(
            icon,
            icon.get_rect(midbottom=(ax, ay - self.screen_height - 6)),
        )


def make_npcs():

    return [
        TalkNPC(key, spot["feet"], spot["scale"], spot["facing"])
        for key, spot in NPC_SPOTS.items()
    ]