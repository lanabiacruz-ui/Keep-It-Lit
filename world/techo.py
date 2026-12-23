"""Techo de tu casa (la Cabaña donde empiezas la partida).

DENTRO de la casa no se ve el techo. Apenas sales por la puerta, el techo
aparece (con un fundido corto) y tapa la casa; al volver a entrar se
desvanece. El techo es una IMAGEN (PNG), no un dibujo hecho por codigo:

    assets/maps/region_01/techo_cabana.png

Para cambiarlo, reemplaza ese archivo por el tuyo (se estira al rectangulo
ROOF_RECT, asi que puede tener cualquier tamaño; conviene que mantenga la
proporcion 292 x 214 y que sea mas grande, por ejemplo 584 x 428). Debe tener
fondo transparente si quieres que se vea algo del suelo alrededor.

El archivo de ejemplo se genero con tools/make_techo_cabana.py (es solo un
marcador de posicion: reemplazalo cuando tengas el definitivo).

Si algo hay que ajustar, todo esta aca abajo: la imagen, donde esta la casa
(ROOF_RECT), desde donde se considera que "saliste" (INSIDE_RECT) y lo que
dura el fundido.
"""

from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent

# la imagen del techo
ROOF_IMAGE = ROOT / "assets" / "maps" / "region_01" / "techo_cabana.png"

# donde esta la casa en el mapa 1 (mundo): de contorno a contorno, la puerta
# queda en la pared de arriba (x 923-959)
ROOF_RECT = pygame.Rect(792, 862, 292, 214)

# mientras tus pies estan aca adentro el techo no se ve. Pasado el borde de
# arriba (la puerta) aparece
INSIDE_RECT = ROOF_RECT.copy()

FADE_TIME = 0.25          # segundos en aparecer / desaparecer


class HomeRoof:

    def __init__(self):

        self.alpha = 0.0           # 0 = invisible, 1 = techo entero
        self._first = True

        self._img = None
        self._scaled = None
        self._scaled_size = None

        try:
            self._img = pygame.image.load(str(ROOF_IMAGE)).convert_alpha()
        except (pygame.error, FileNotFoundError):
            print(f"[techo] falta la imagen {ROOF_IMAGE}")

    def update(self, dt, feet, here=True):
        """`feet`: (x, y) del jugador en el mundo. `here`: True si esta en
        el mapa 1 (el techo solo existe ahi)."""

        outside = bool(here) and not INSIDE_RECT.collidepoint(feet)

        target = 1.0 if outside else 0.0

        # al cargar la partida queda ya como corresponde (sin fundido)
        if self._first:

            self.alpha = target
            self._first = False

            return

        step = dt / FADE_TIME

        if self.alpha < target:
            self.alpha = min(target, self.alpha + step)
        else:
            self.alpha = max(target, self.alpha - step)

    def draw(self, screen, camera):

        if self._img is None or self.alpha <= 0.01:
            return

        dest = camera.apply(ROOF_RECT)

        if not dest.colliderect(screen.get_rect()):
            return

        size = (max(1, dest.width), max(1, dest.height))

        if self._scaled is None or self._scaled_size != size:

            self._scaled = pygame.transform.smoothscale(self._img, size)
            self._scaled_size = size

        self._scaled.set_alpha(int(round(255 * self.alpha)))

        screen.blit(self._scaled, dest.topleft)