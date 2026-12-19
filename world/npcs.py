"""NPCs de la sala central del mapa 1: el guerrero (izquierda, con el dibujo
del encapuchado) y el viejo enano (derecha). Son parecidos al jugador, no se
mueven, son solidos y se les habla con la tecla de uso (igual que al vendedor).

Para agregar otro NPC: dibujos {sprite}_up/down/left/right.png en
assets/maps/npcs, una linea en NPC_SPOTS (aca) y sus textos en NPC_DIALOGS
(ui/npc_dialog.py). Si falta la linea de NPC_SPOTS el NPC no aparece.
`sprite` es el nombre de los dibujos (si no se pone, es la misma clave).

Para moverlos: cambia `feet` (x, y del mundo, donde pisan) en NPC_SPOTS.
Para cambiarles el tamaño: `scale` (1.0 = el alto del jugador).
Para que alumbren: `light` = radio de su luz (el fosforo del jugador tiene 100,
la vela 200 y la antorcha 250); 0 = no alumbra.
Los dibujos salen de tools/make_npc_sprites.py -> assets/maps/npcs/*.png
(se pueden retocar a mano). Los textos estan en ui/npc_dialog.py.
"""

import math
from pathlib import Path

import pygame

from core.fonts import load_font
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
    # Ostragar usa los dibujos del encapuchado (encapuchado_*.png)
    "guerrero": {
        "feet": (841, 489), "scale": 1.15, "facing": "right",
        "sprite": "encapuchado", "light": 80,
    },
    # cada uno sobrevive con su propia luz: alumbran como el jugador, pero
    # menos (el fosforo del jugador tiene 100, la vela 200, la antorcha 250)
    "enano": {
        "feet": (1041, 464), "scale": 0.78, "facing": "left",
        "sprite": "enano", "light": 80,
    },
}

# a que distancia (mundo) se da vuelta para mirarte
LOOK_RADIUS = 80

_prompt_icon = [None]
_marker_font = [None]


class TalkNPC:

    HITBOX = (12, 6)             # caja solida en los pies (mundo)
    TALK = pygame.Rect(-26, -32, 52, 44)   # zona para hablarle (mundo)

    def __init__(self, key, feet, scale=1.0, facing="down", light=0,
                 sprite=None):

        self.key = key
        self.sprite = sprite or key      # nombre de los dibujos
        self.light = float(light)       # radio de su luz (0 = no alumbra)
        self.x, self.y = feet
        self.scale = scale
        self.default_facing = facing
        self.facing = facing

        self.met = False         # ya hablaste con el (primera charla larga)
        self.repeat_i = 0

        # "!" (tiene una mision nueva) o "?" (ya la cumpliste) sobre la
        # cabeza; None = nada. Lo actualiza el juego (states/new_game.py).
        self.marker = None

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

    def solid_rect(self):
        """El cuerpo contra el que rebotan los items (mundo): mas ancho y
        alto que la caja de los pies, que es solo para frenar al jugador."""

        w = max(12, int(self.screen_height * 0.19))

        r = pygame.Rect(0, 0, w, int(w * 0.95))
        r.midbottom = (int(self.x), int(self.y) + 1)

        return r

    def talk_rect(self):

        return self.TALK.move(int(self.x), int(self.y))

    def can_talk(self, player):

        return player.rect.colliderect(self.talk_rect())

    def light_source(self, zoom=1.0):
        """(x, y, radio) de su luz para la pasada de oscuridad, o None.
        Parpadea muy poco, como una llama quieta.

        El dibujo mide `screen_height` px de pantalla (no crece con el zoom),
        pero la posicion de la luz si se multiplica por el zoom: por eso el
        desplazamiento hacia arriba (el pecho) se divide por el zoom, y la luz
        queda justo sobre el cuerpo con cualquier zoom de la camara."""

        if self.light < 2:
            return None

        flicker = 1.0 + 0.03 * math.sin(self._t * 5.0 + self._phase)

        up = self.screen_height * 0.45 / max(0.05, float(zoom))

        return (self.x, self.y - up, self.light * flicker)

    # ---- logica

    def update(self, dt, player=None):

        self._t += dt

        face = self.default_facing

        if player is not None:

            dx = player.rect.centerx - self.x
            dy = player.rect.centery - self.y

            if math.hypot(dx, dy) < LOOK_RADIUS:

                # se da vuelta hacia donde estas, en las 4 direcciones:
                # si estas arriba de el, queda de espaldas (sprite "up")
                if abs(dx) > abs(dy):
                    face = "left" if dx < 0 else "right"
                else:
                    face = "up" if dy < 0 else "down"

        self.facing = face

    # ---- dibujo

    def _source(self, facing):

        img = self._src.get(facing)

        if img is not None:
            return img

        img = None

        # primero el nombre exacto; si no esta, cualquiera que empiece igual
        # (por ejemplo "encapuchado_down__1_.png" de una descarga repetida)
        paths = [NPC_DIR / f"{self.sprite}_{facing}.png"]

        try:
            paths += sorted(NPC_DIR.glob(f"{self.sprite}_{facing}*.png"))
        except OSError:
            pass

        for path in paths:

            try:
                img = pygame.image.load(str(path)).convert_alpha()
                break
            except (pygame.error, FileNotFoundError, OSError):
                img = None

        if img is None:

            print(f"[npc] no se encontro el dibujo de {self.sprite} "
                  f"({facing}) en {NPC_DIR}")

            # falta esa direccion: se usa otra del mismo NPC antes que un bulto
            for other in ("down",) + DIRECTIONS:

                if other == facing:
                    continue

                got = self._src.get(other)

                if got is None:

                    try:
                        got = pygame.image.load(
                            str(NPC_DIR / f"{self.sprite}_{other}.png")
                        ).convert_alpha()
                    except (pygame.error, FileNotFoundError, OSError):
                        got = None

                if got is not None:
                    img = got
                    break

        if img is None:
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

        if self.marker:
            self._draw_marker(screen, ax, ay - img.get_height() - 4)

    def _draw_marker(self, screen, x, y):
        """El signo de mision, que sube y baja un poquito."""

        key = self.marker

        font = _marker_font[0]

        if font is None:
            font = _marker_font[0] = load_font(46)

        bob = int(round(math.sin(self._t * 4.0) * 3))

        color = (255, 214, 96) if key == "!" else (150, 255, 170)

        text = font.render(key, True, color)
        edge = font.render(key, True, (30, 22, 8))

        rect = text.get_rect(midbottom=(x, y + bob))

        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            screen.blit(edge, rect.move(dx, dy))

        screen.blit(text, rect)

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
        TalkNPC(
            key, spot["feet"], spot["scale"], spot["facing"],
            spot.get("light", 0), spot.get("sprite")
        )
        for key, spot in NPC_SPOTS.items()
    ]