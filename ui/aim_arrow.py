"""Flecha de punteria: aparece cerca del jugador y muestra a donde apunta.

Cambia segun lo que vas a hacer con el click:
    "golpe"  -> vas a pegar con la luz        (assets/maps/hud/flecha_golpe.png)
    "fuego"  -> vas a tirar una bola de fuego (assets/maps/hud/flecha_fuego.png)

IMAGENES (las dibujas vos), PNG con fondo transparente:
    flecha_golpe.png   48 x 48 px
    flecha_fuego.png   48 x 48 px
  - La flecha tiene que mirar hacia la DERECHA (la punta en el borde derecho).
  - El centro de la imagen es el centro de la flecha: gira alrededor de ahi.
  - Se dibuja en su tamaño real (1 pixel del PNG = 1 pixel de la pantalla, la
    pantalla es de 1280 x 720), sin agrandar ni achicar.
  - Si queres otro tamaño, usa el que quieras (cuadrado de preferencia): se
    respeta tal cual. Si falta un PNG se dibuja una flecha provisoria.

Mientras el golpe (o el disparo) se esta recargando, la flecha se ve mas
apagada; cuando esta lista, brilla. Al cambiar de golpe a fuego (o al reves)
la flecha "salta" un instante para que se note el cambio.
"""

import math
import time
from pathlib import Path

import pygame


HUD_DIR = (
    Path(__file__).resolve().parent.parent / "assets" / "maps" / "hud"
)

FILES = {
    "golpe": "flecha_golpe.png",
    "fuego": "flecha_fuego.png",
}

# tamaño de la flecha provisoria (si falta el PNG)
FALLBACK_SIZE = 48

# pixeles de pantalla entre el torso del jugador y el centro de la flecha
ARROW_DISTANCE = 58

# vaiven suave (pixeles y velocidad)
BOB = 2.5
BOB_SPEED = 5.0

# la flecha gira de a saltitos de estos grados (usa cache, es mas liviano)
ANGLE_STEP = 5

# opacidad: lista para pegar / recargando
READY_ALPHA = 255
WAIT_ALPHA = 105

# cuanto tarda en aparecer / desaparecer y en cambiar de lista a recargando
FADE_TIME = 0.14
READY_TIME = 0.10

# salto al cambiar de modo
POP_TIME = 0.20
POP_SCALE = 0.35


def _fallback(mode, size=FALLBACK_SIZE):
    """Flecha provisoria con codigo, mirando a la derecha."""

    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    if mode == "fuego":
        fill, core, edge = (255, 120, 50), (255, 225, 140), (95, 22, 10)
    else:
        fill, core, edge = (255, 214, 120), (255, 245, 205), (62, 36, 18)

    s = size / 48.0

    def pt(x, y):
        return (x * s, y * s)

    body = [
        pt(6, 19), pt(28, 19), pt(28, 9), pt(44, 24),
        pt(28, 39), pt(28, 29), pt(6, 29),
    ]

    pygame.draw.polygon(surf, edge, body)

    inner = [
        pt(9, 21), pt(31, 21), pt(31, 14), pt(40, 24),
        pt(31, 34), pt(31, 27), pt(9, 27),
    ]

    pygame.draw.polygon(surf, fill, inner)

    pygame.draw.line(
        surf, core, pt(11, 24), pt(33, 24), max(1, int(2 * s))
    )

    return surf


class AimArrow:

    def __init__(self):

        self._base = {}
        self._cache = {}

        self._fade = 0.0
        self._ready = 1.0

        self._mode = None
        self._pop = 0.0

        self._last = None

    # ------------------------------------------------------------------

    def _base_image(self, mode):

        img = self._base.get(mode)

        if img is not None:
            return img

        try:
            img = pygame.image.load(
                str(HUD_DIR / FILES[mode])
            ).convert_alpha()
        except (pygame.error, FileNotFoundError):
            img = _fallback(mode)

        self._base[mode] = img

        return img

    def _rotated(self, mode, degrees):

        key = (mode, degrees)

        img = self._cache.get(key)

        if img is None:

            img = pygame.transform.rotate(
                self._base_image(mode), -degrees
            )

            self._cache[key] = img

        return img

    def _dt(self):

        now = time.perf_counter()

        dt = 0.0 if self._last is None else min(0.1, now - self._last)

        self._last = now

        return dt

    # ------------------------------------------------------------------

    def draw(self, screen, pivot, mouse, mode, ready, show):
        """pivot y mouse en pixeles de pantalla. mode: "golpe" o "fuego".
        ready: el golpe / disparo ya se puede usar. show: dibujarla."""

        dt = self._dt()

        if show:
            self._fade = min(1.0, self._fade + dt / FADE_TIME)
        else:
            self._fade = max(0.0, self._fade - dt / FADE_TIME)

        step = dt / READY_TIME

        if ready:
            self._ready = min(1.0, self._ready + step)
        else:
            self._ready = max(0.0, self._ready - step)

        if mode != self._mode:

            if self._mode is not None:
                self._pop = POP_TIME

            self._mode = mode

        if self._pop > 0:
            self._pop = max(0.0, self._pop - dt)

        if self._fade <= 0.0:
            return

        dx = mouse[0] - pivot[0]
        dy = mouse[1] - pivot[1]

        if dx == 0 and dy == 0:
            dx = 1

        angle = math.degrees(math.atan2(dy, dx))

        degrees = int(round(angle / ANGLE_STEP) * ANGLE_STEP) % 360

        # el vaiven va a lo largo de la flecha (la acerca y la aleja un poco)
        t = time.perf_counter()

        dist = ARROW_DISTANCE + math.sin(t * BOB_SPEED) * BOB

        rad = math.radians(angle)

        cx = pivot[0] + math.cos(rad) * dist
        cy = pivot[1] + math.sin(rad) * dist

        img = self._rotated(mode, degrees)

        if self._pop > 0:

            k = 1.0 + POP_SCALE * math.sin(
                (1.0 - self._pop / POP_TIME) * math.pi
            )

            size = (
                max(1, int(img.get_width() * k)),
                max(1, int(img.get_height() * k)),
            )

            img = pygame.transform.scale(img, size)

        alpha = WAIT_ALPHA + (READY_ALPHA - WAIT_ALPHA) * self._ready

        alpha = int(alpha * self._fade)

        # copia con transparencia (la cache queda intacta)
        img = img.copy()
        img.set_alpha(alpha)

        screen.blit(img, img.get_rect(center=(int(cx), int(cy))))