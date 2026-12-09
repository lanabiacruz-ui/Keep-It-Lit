"""Bloques y pinchos del mapa 2.

BLOQUES (azul en el dibujo): tienen colision. Ni el jugador ni ninguna
criatura puede cruzarlos.

PINCHOS (rojo en el dibujo): el jugador los puede pisar; apenas los toca
empieza a dar saltitos y recibe daño en cada salto, hasta que sale. Las
criaturas no se acercan (para ellas son pared).

Donde esta cada cosa sale de assets/maps/region_01/mapa2_bloques.png y
mapa2_pinchos.png (mascaras) y mapa2_props.json (caja numerada de cada
pieza). Los generas con tools/make_map2_props.py a partir del dibujo
tools/mapa2_marcas.png.

IMAGENES: cada pieza se dibuja con assets/maps/region_01/props/bloque_NN.png
o pinchos_NN.png (NN = numero de la pieza). Si queres otra imagen, pisa ese
PNG con la tuya: se estira al tamaño de la caja de la pieza.
"""

import json
from pathlib import Path

import pygame

REGION_DIR = (
    Path(__file__).resolve().parent.parent / "assets" / "maps" / "region_01"
)
PROPS_DIR = REGION_DIR / "props"
JSON_NAMES = ("mapa2_props.json", "map2_props.json")

MASK_SIZE = (2000, 1600)

# ------------------------------------------------------------------
# Pinchos: ajustes
# ------------------------------------------------------------------

# vida que saca cada salto (la vida del jugador va de 0 a 1)
SPIKE_DAMAGE = 0.06

# segundos quieto en el piso entre un salto y el siguiente (el salto en si
# dura Player.JUMP_TIME)
SPIKE_HOP_GAP = 0.10

# el jugador "pisa" los pinchos cuando su caja de pies (6x4) toca la marca.
# La marca (mapa2_pinchos.png) sigue exactamente lo que se ve dibujado, asi
# que no hace falta margen: si no los pisas, no te lastiman.
SPIKE_FEET_PAD = 0


class Map2Props:

    def __init__(self):

        self.blocks_mask = self._load_mask("mapa2_bloques.png")
        self.spikes_mask = self._load_mask("mapa2_pinchos.png")

        self.pieces = {"bloques": [], "pinchos": []}

        self._load_pieces()

        self._filled = {}
        self._images = {}
        self._scaled = {}

        # estado de los saltitos
        self._hop_wait = 0.0
        self._was_on = False

    def _load_pieces(self):
        """Caja numerada de cada pieza. Sale de mapa2_props.json (tambien
        se acepta el nombre map2_props.json); si no esta, se calcula de las
        mascaras con la misma numeracion (arriba->abajo, izquierda->derecha)."""

        data = None

        for name in JSON_NAMES:

            path = REGION_DIR / name

            if not path.exists():
                continue

            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                break
            except (OSError, ValueError) as error:
                print(f"[mapa2] No se pudo leer {name}: {error}")

        for key, mask in (
            ("bloques", self.blocks_mask),
            ("pinchos", self.spikes_mask),
        ):

            rects = []

            if data is not None and data.get(key):

                try:

                    rects = [
                        (int(p["id"]), pygame.Rect(p["x"], p["y"], p["w"], p["h"]))
                        for p in data[key]
                    ]

                except (KeyError, TypeError, ValueError):
                    rects = []

            if not rects and mask is not None:

                boxes = sorted(
                    mask.get_bounding_rects(),
                    key=lambda r: (r.y // 60, r.x),
                )

                rects = [(i, r) for i, r in enumerate(boxes, 1)]

            for pid, rect in rects:
                self.pieces[key].append({"id": pid, "rect": rect})

    # --------------------------------------------------------------
    # mascaras
    # --------------------------------------------------------------

    @staticmethod
    def _load_mask(name):

        try:

            image = pygame.image.load(str(REGION_DIR / name))

            return pygame.mask.from_surface(image, 127)

        except (pygame.error, FileNotFoundError) as error:

            print(f"[mapa2] No se pudo cargar {name}: {error}")

            return None

    def _fill(self, size):

        mask = self._filled.get(size)

        if mask is None:
            mask = pygame.mask.Mask(size, fill=True)
            self._filled[size] = mask

        return mask

    def _hit(self, mask, rect):

        if mask is None or rect.width <= 0 or rect.height <= 0:
            return False

        return (
            mask.overlap(self._fill((rect.width, rect.height)), rect.topleft)
            is not None
        )

    def block_hit(self, rect):
        """True si `rect` toca un bloque."""

        return self._hit(self.blocks_mask, rect)

    def spike_hit(self, rect):
        """True si `rect` toca unos pinchos."""

        return self._hit(self.spikes_mask, rect)

    def block_at(self, x, y):

        if self.blocks_mask is None:
            return False

        x = int(x)
        y = int(y)

        w, h = self.blocks_mask.get_size()

        if x < 0 or y < 0 or x >= w or y >= h:
            return False

        return bool(self.blocks_mask.get_at((x, y)))

    # --------------------------------------------------------------
    # pinchos: saltitos con daño
    # --------------------------------------------------------------

    def update(self, dt, game):

        player = game.player

        if (
            getattr(game, "current_map", "mapa1") != "mapa2"
            or getattr(game, "state", "playing") != "playing"
            or player.grabbed
        ):
            self._hop_wait = 0.0
            self._was_on = False
            return

        feet = player.rect.inflate(SPIKE_FEET_PAD * 2, SPIKE_FEET_PAD * 2)

        on = self.spike_hit(feet)

        if not on:
            self._hop_wait = 0.0
            self._was_on = False
            return

        if player.jump_t > 0:
            # en el aire: cuando aterriza espera un ratito y vuelve a saltar
            self._hop_wait = SPIKE_HOP_GAP
            return

        if self._hop_wait > 0:
            self._hop_wait -= dt
            return

        self._was_on = True

        if not player.jump():
            return

        # el daño entra al despegar (no deja inmune: los pinchos no son un
        # enemigo, es el piso)
        player.hurt_timer = player.HURT_TIME
        player.hurt_anim = 1.0

        game.take_damage(SPIKE_DAMAGE, common=False, source="pinchos")

    # --------------------------------------------------------------
    # dibujo
    # --------------------------------------------------------------

    def _image(self, kind, piece):

        key = (kind, piece["id"])

        if key in self._images:
            return self._images[key]

        name = "bloque" if kind == "bloques" else "pinchos"
        path = PROPS_DIR / f"{name}_{piece['id']:02d}.png"

        image = None

        try:
            image = pygame.image.load(str(path)).convert_alpha()
        except (pygame.error, FileNotFoundError):
            # falta el PNG de esta pieza: se dibuja una provisoria con la
            # forma de la marca, asi nunca queda invisible
            image = self._placeholder(kind, piece)

        self._images[key] = image

        return image

    def _placeholder(self, kind, piece):

        mask = self.blocks_mask if kind == "bloques" else self.spikes_mask

        if mask is None:
            return None

        rect = piece["rect"]

        if kind == "bloques":
            fill, edge = (112, 108, 104, 255), (46, 44, 44, 255)
        else:
            fill, edge = (54, 46, 50, 255), (40, 34, 36, 255)

        surf = pygame.Surface(rect.size, pygame.SRCALPHA)

        for y in range(rect.height):

            for x in range(rect.width):

                px = rect.x + x
                py = rect.y + y

                if (
                    px < 0 or py < 0
                    or px >= mask.get_size()[0] or py >= mask.get_size()[1]
                    or not mask.get_at((px, py))
                ):
                    continue

                border = any(
                    not (
                        0 <= px + dx < mask.get_size()[0]
                        and 0 <= py + dy < mask.get_size()[1]
                        and mask.get_at((px + dx, py + dy))
                    )
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                )

                surf.set_at((x, y), edge if border else fill)

        if kind == "pinchos":

            for y in range(6, rect.height, 7):

                for x in range(5, rect.width, 9):

                    if surf.get_at((min(x, rect.width - 1), min(y, rect.height - 1)))[3] == 0:
                        continue

                    pygame.draw.polygon(
                        surf,
                        (198, 190, 176),
                        [(x - 4, y + 2), (x + 4, y + 2), (x, y - 10)],
                    )

        return surf

    def _scaled_image(self, kind, piece, size):

        key = (kind, piece["id"], size)

        surf = self._scaled.get(key)

        if surf is None:

            image = self._image(kind, piece)

            if image is None:
                return None

            if image.get_size() != size:
                image = pygame.transform.scale(image, size)

            surf = image
            self._scaled[key] = surf

        return surf

    def _draw_piece(self, screen, camera, kind, piece):

        dest = camera.apply(piece["rect"])

        if not dest.colliderect(screen.get_rect()):
            return

        surf = self._scaled_image(kind, piece, dest.size)

        if surf is not None:
            screen.blit(surf, dest.topleft)

    def draw_spikes(self, screen, camera):
        """Los pinchos van pegados al piso (debajo de todo lo demas)."""

        for piece in self.pieces["pinchos"]:
            self._draw_piece(screen, camera, "pinchos", piece)

    def draw_blocks(self, screen, camera, feet_y, front):
        """Bloques. `front=False`: los que quedan detras del jugador (su base
        esta mas arriba que los pies). `front=True`: los que lo tapan."""

        for piece in self.pieces["bloques"]:

            in_front = piece["rect"].bottom > feet_y

            if in_front == front:
                self._draw_piece(screen, camera, "bloques", piece)


_props = None


def get():
    """Instancia unica (carga las mascaras la primera vez)."""

    global _props

    if _props is None:
        _props = Map2Props()

    return _props