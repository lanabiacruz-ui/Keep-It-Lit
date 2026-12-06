"""Zona del mapa 2 donde SI aparecen slimes: el piso gris oscuro.

Sale de assets/maps/region_01/mapa2_colision.png (el mapa sin decorar): los cuartos tienen el piso
gris oscuro, y el gris claro de afuera y las lineas de las paredes quedan
fuera. Si cambias el dibujo del mapa, la zona se actualiza sola.
"""

from pathlib import Path

import pygame

MASK_W = 2000
MASK_H = 1600

_REGION = (
    Path(__file__).resolve().parent.parent / "assets" / "maps" / "region_01"
)

# el piso sale del mapa "pelado" (mapa2_colision.png), no del decorado
MAP2_IMAGE = (
    _REGION / "mapa2_colision.png"
    if (_REGION / "mapa2_colision.png").exists()
    else _REGION / "mapa2.png"
)

FLOOR_COLOR = (93, 92, 91)
FLOOR_TOLERANCE = (6, 6, 6)

# los 4 costados del punto tienen que ser piso tambien: asi no nacen pegados
# a una pared ni en el borde de un cuarto
EDGE_MARGIN = 7

_mask = None
_failed = False


def _load():

    global _mask, _failed

    if _mask is not None or _failed:
        return _mask

    try:

        image = pygame.image.load(str(MAP2_IMAGE))

        _mask = pygame.mask.from_threshold(
            image, FLOOR_COLOR, FLOOR_TOLERANCE
        )

    except (pygame.error, FileNotFoundError) as error:

        print(f"[slimes] No se pudo cargar la zona del mapa 2: {error}")

        _failed = True

    return _mask


def is_allowed(x, y):

    mask = _load()

    if mask is None:
        return True

    x = int(x)
    y = int(y)

    w, h = mask.get_size()

    for dx, dy in (
        (0, 0),
        (-EDGE_MARGIN, 0),
        (EDGE_MARGIN, 0),
        (0, -EDGE_MARGIN),
        (0, EDGE_MARGIN),
    ):

        px = x + dx
        py = y + dy

        if px < 0 or py < 0 or px >= w or py >= h:
            return False

        if not mask.get_at((px, py)):
            return False

    return True