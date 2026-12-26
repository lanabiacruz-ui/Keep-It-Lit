import math
import random
from pathlib import Path

import pygame

from core.fonts import load_font
from core.audio_manager import audio
from world import items as _items
from world.items import HUD_DIR, load_icon
from world import yunque as _yunque
from world import maquina as _maquina
from world import ruleta as _ruleta


REACH = 64

# margen para que soltar un objeto "junto" al tacho cuente como tirarlo
TRASH_DROP_PAD = 10

DRAG_RANGE = 56

# si te alejas mas que esto del objeto arrastrado, se suelta
DRAG_RELEASE = 120

DRAG_SPEED = 22.0

# maximo de px por paso al mover (evita atravesar paredes finas)
DRAG_STEP = 2.0

# margen extra para agarrar el objeto con el mouse (mas comodo)
GRAB_PAD = 10

# el objeto "se levanta" un poco mientras lo arrastras
DRAG_LIFT = 4.0

BAG_SLOTS = 4
CHEST_SLOTS = 8

CONTAINER_STACK = 15

PLACE_RANGE = 72

# Candil: numeros puestos a ojo, hay que probarlos jugando.
# Dura mas para alcanzar en una sala de combate, y mientras esta encendido
# los mosquitos no entran en su luz ni se te pegan si estas adentro.
FARO_MAX = 240.0
FARO_START = 90.0
FARO_PER_CERA = 30.0
FARO_RADIUS = 140
FOGATA_HEAL = 0.06
FARO_HEAL = 0.02

FOGATA_MAX = 1800.0
FOGATA_START = 600.0
FOGATA_PER_MADERA = 120.0
FOGATA_RADIUS = 440

LOW_FUEL = 0.15

ANIM_ENABLED = True

FARO_WICK = (0.51, 0.70)

FARO_GLOW_SIZE = 0.55
FARO_GLOW_COLOR = (150, 100, 30)
FARO_CORE_COLOR = (170, 105, 18)
FARO_EMBERS = 2

FOGATA_GLOW_SIZE = 1.10
FOGATA_GLOW_COLOR = (200, 110, 30)
FOGATA_EMBERS = 7

FEED_HINT_ENABLED = True
FEED_HINT_LINE2 = "En la hotbar elige {item} y presiona F o click derecho"

FARO_LIGHT_FLICKER = 0.02
FOGATA_LIGHT_FLICKER = 0.035

HEAL_RATE = {
    "faro": FARO_HEAL,
    "fogata": FOGATA_HEAL,
}

FUEL_ITEM = {
    "faro": "cera",
    "fogata": "madera",
}

FUEL_PER_ITEM = {
    "faro": FARO_PER_CERA,
    "fogata": FOGATA_PER_MADERA,
}

PLACE_ITEMS = (
    "cofre", "faro", "fogata", "tacho", "yunque", "maquina", "ruleta"
)

WORLD_SIZE = {
    "bolsa": (16, 16),
    "cofre": (22, 18),
    "faro": (14, 16),
    "fogata": (20, 18),
    "tacho": (16, 18),
    "yunque": (24, 18),
    "maquina": (26, 18),
    "ruleta": (24, 20),
}

ICON_IDS = (
    "bolsa", "cofre", "faro", "fogata", "tacho", "yunque", "maquina",
    "ruleta",
)

HAMMER_ITEM = "martillo"

HAMMER_TARGETS = ("cofre", "fogata", "tacho", "yunque", "maquina", "ruleta")

# lo que el tacho NO se traga (para no perder algo caro por un click mal puesto)
# todo se puede tirar al tacho (la lista queda por si algun dia hace falta)
TRASH_PROTECTED = ()


def _trash_slot(self, game):

    slot = game.selected_slot

    if not isinstance(slot, int) or slot >= game.hud.SLOTS:
        return None

    return slot


def _use_trash(self, game, obj, whole):

    slot = self._trash_slot(game)

    if slot is None:
        game.show_message("La luz equipada no se tira al basurero")
        return True

    item_id = game.hud.items[slot]

    if item_id is None:
        game.show_message("Elige un objeto y haz click sobre el basurero")
        return True

    if item_id in TRASH_PROTECTED:
        game.show_message(f"{game._item_name(item_id)} no se puede tirar al basurero")
        return True

    n = max(1, int(game.hud.counts[slot])) if whole else 1

    for _ in range(n):
        game._take_one(slot)

    audio.play("trash")

    try:
        game.fx.poof(*obj.rect.center)
    except Exception:
        pass

    game.show_message(
        f"Tiraste {n} × {game._item_name(item_id)}"
        if n > 1
        else f"Tiraste {game._item_name(item_id)}"
    )

    return True

# distancia a la que una bolsa / cofre recibe lo que soltas o agarras
DEPOSIT_RANGE = REACH


UI_DIR = HUD_DIR.parent / "ui"

PANEL_FILES = {
    "bolsa": "panel_bolsa.png",
    "cofre": "panel_cofre.png",
}
SLOT_FILE = "slot_contenedor.png"
SLOT_HOVER_FILE = "slot_contenedor_hover.png"

SLOT_PX = 56

# mantener apretado (click derecho en el cofre, tecla de soltar): pasa de a
# 1 y cada 2 items va mas rapido
HOLD_FIRST_DELAY = 0.40
HOLD_BASE_DELAY = 0.30
HOLD_MIN_DELAY = 0.05
DRAG_MIN_PX = 6


def hold_delay(moved):
    """Segundos hasta el siguiente item cuando se mantiene apretado.
    `moved` = cuantos items ya paso en este mantenido: cada 2 items el
    intervalo baja un 20%."""

    if moved <= 1:
        return HOLD_FIRST_DELAY

    return max(HOLD_MIN_DELAY, HOLD_BASE_DELAY * (0.8 ** (moved // 2)))
SLOT_GAP = 8
PANEL_COLS = 4
PANEL_MARGIN_X = 24
PANEL_TOP = 56
PANEL_BOTTOM = 32


_CAP_FONT = []


def _cap_font():

    if not _CAP_FONT:
        _CAP_FONT.append(load_font(22))

    return _CAP_FONT[0]


def _sprite_path(kind, suffix=""):
    return HUD_DIR / f"icon_{kind}{suffix}.png"


_GLOW_CACHE = {}


def _glow_surface(radius, level, color):

    radius = max(4, int(radius) // 4 * 4)
    lv = max(1, min(8, int(round(level * 8))))

    key = (radius, lv, color)

    surf = _GLOW_CACHE.get(key)

    if surf is None:

        if len(_GLOW_CACHE) > 120:
            _GLOW_CACHE.clear()

        surf = pygame.Surface((radius * 2, radius * 2))
        surf.fill((0, 0, 0))

        steps = max(6, min(24, radius // 3))

        for i in range(steps, 0, -1):

            t = i / steps
            k = ((1.0 - t) ** 1.4) * lv / 8.0

            pygame.draw.circle(
                surf, tuple(int(c * k) for c in color),
                (radius, radius), max(1, int(radius * t))
            )

        _GLOW_CACHE[key] = surf

    return surf


def _add_glow(screen, cx, cy, radius, level, color):

    if level <= 0.05 or radius < 4:
        return

    surf = _glow_surface(radius, level, color)

    screen.blit(
        surf,
        (int(cx) - surf.get_width() // 2, int(cy) - surf.get_height() // 2),
        special_flags=pygame.BLEND_RGB_ADD
    )


def _draw_embers(screen, ox, oy, rise, spread, size, clock, phase,
                 count, level):

    if level <= 0.05:
        return

    for i in range(count):

        seed = i * 1.618 + phase

        life = (
            clock * (0.35 + 0.07 * (i % 4)) + i / count + phase * 0.1
        ) % 1.0

        x = ox + math.sin(seed * 5.3 + life * 5.0) * spread * (0.3 + life)
        y = oy - life * rise

        fade = ((1.0 - life) ** 0.8) * level

        if fade <= 0.05:
            continue

        color = (
            int(255 * fade),
            int((200 - 130 * life) * fade),
            int((90 - 80 * life) * fade),
        )

        sz = max(1, int(size * (1.0 - life * 0.5)))

        screen.fill(
            color, pygame.Rect(int(x), int(y), sz, sz),
            special_flags=pygame.BLEND_RGB_ADD
        )


def _draw_bolsa(W, H):

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    body = pygame.Rect(int(W * .12), int(H * .30), int(W * .76), int(H * .65))

    neck = [
        (W * .34, H * .34), (W * .66, H * .34),
        (W * .58, H * .10), (W * .42, H * .10),
    ]

    pygame.draw.polygon(s, (140, 95, 50), neck)
    pygame.draw.ellipse(s, (140, 95, 50), body)
    shine = body.inflate(-int(body.w * .5), -int(body.h * .55))
    shine.move_ip(-int(body.w * .08), -int(body.h * .12))

    pygame.draw.ellipse(s, (176, 126, 70), shine)
    pygame.draw.ellipse(s, (80, 50, 25), body, max(1, W // 24))
    pygame.draw.polygon(s, (80, 50, 25), neck, max(1, W // 32))
    pygame.draw.line(s, (232, 204, 120),
                     (W * .34, H * .34), (W * .66, H * .34),
                     max(2, W // 14))

    return s


def _draw_cofre(W, H):

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    lw = max(1, W // 24)

    body = pygame.Rect(int(W * .05), int(H * .38), int(W * .90), int(H * .57))
    lid = pygame.Rect(int(W * .05), int(H * .10), int(W * .90), int(H * .32))

    pygame.draw.rect(s, (118, 76, 38), body, border_radius=max(2, W // 14))
    pygame.draw.rect(s, (150, 100, 52), lid, border_radius=max(3, W // 8))
    pygame.draw.rect(s, (70, 44, 22), body, lw, border_radius=max(2, W // 14))
    pygame.draw.rect(s, (70, 44, 22), lid, lw, border_radius=max(3, W // 8))

    band = max(2, W // 9)

    pygame.draw.rect(s, (205, 172, 62),
                     (W // 2 - band // 2, int(H * .10), band, int(H * .85)))

    lock = pygame.Rect(0, 0, max(3, W // 6), max(3, W // 6))
    lock.center = (W // 2, int(H * .42))

    pygame.draw.rect(s, (238, 208, 90), lock, border_radius=2)
    pygame.draw.rect(s, (90, 64, 20), lock, 1, border_radius=2)

    return s


def _draw_faro(W, H, lit=True):

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    lw = max(1, W // 20)
    dark = (70, 52, 38)

    pygame.draw.ellipse(s, dark, (int(W * .36), 0, int(W * .28), int(H * .22)), lw)

    pygame.draw.polygon(s, (120, 96, 70), [
        (W * .20, H * .30), (W * .80, H * .30), (W * .66, H * .14),
        (W * .34, H * .14),
    ])
    pygame.draw.rect(s, (120, 96, 70),
                     (int(W * .18), int(H * .86), int(W * .64), int(H * .10)))

    glass = pygame.Rect(int(W * .24), int(H * .30), int(W * .52), int(H * .56))

    pygame.draw.rect(s, (255, 226, 120) if lit else (150, 146, 140), glass)
    pygame.draw.rect(s, dark, glass, lw)

    if lit:
        pygame.draw.polygon(s, (255, 150, 40), [
            (W * .40, H * .80), (W * .50, H * .46), (W * .60, H * .80),
        ])

    return s


def _draw_fogata(W, H, flame=False):

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    t = max(3, int(W * .11))

    for i in range(6):

        a = math.pi * (0.1 + 0.8 * i / 5)
        cx = W * .5 + math.cos(a) * W * .40
        cy = H * .78 + math.sin(a) * H * .16

        r = pygame.Rect(0, 0, max(3, W // 6), max(3, W // 7))
        r.center = (int(cx), int(cy))

        pygame.draw.ellipse(s, (130, 130, 138), r)
        pygame.draw.ellipse(s, (70, 70, 78), r, 1)

    pygame.draw.line(s, (112, 70, 34),
                     (W * .20, H * .90), (W * .80, H * .62), t)
    pygame.draw.line(s, (96, 58, 28),
                     (W * .20, H * .62), (W * .80, H * .90), t)

    if flame:

        pygame.draw.polygon(s, (255, 150, 40), [
            (W * .30, H * .70), (W * .50, H * .06), (W * .70, H * .70),
        ])
        pygame.draw.polygon(s, (255, 226, 110), [
            (W * .40, H * .70), (W * .50, H * .32), (W * .60, H * .70),
        ])

    return s


def _draw_tacho(W, H):

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    lw = max(1, W // 24)
    dark = (52, 56, 62)

    body = [
        (W * .16, H * .22), (W * .84, H * .22),
        (W * .74, H * .96), (W * .26, H * .96),
    ]

    pygame.draw.polygon(s, (112, 118, 126), body)

    for fx in (.36, .50, .64):
        pygame.draw.line(
            s, (82, 88, 96),
            (W * fx, H * .30), (W * (.5 + (fx - .5) * .8), H * .90), lw
        )

    pygame.draw.polygon(s, dark, body, lw)

    rim = pygame.Rect(int(W * .10), int(H * .12), int(W * .80), int(H * .16))

    pygame.draw.ellipse(s, (150, 156, 164), rim)
    pygame.draw.ellipse(s, dark, rim, lw)
    pygame.draw.ellipse(s, (36, 38, 42), rim.inflate(-int(W * .22), -int(H * .08)))

    return s


def _draw_yunque(W, H):

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    lw = max(1, W // 28)
    dark = (34, 36, 42)

    # base
    base = pygame.Rect(int(W * .30), int(H * .72), int(W * .40), int(H * .26))
    pygame.draw.rect(s, (74, 78, 88), base, border_radius=max(1, W // 40))
    pygame.draw.rect(s, dark, base, lw, border_radius=max(1, W // 40))

    # cintura
    waist = pygame.Rect(int(W * .38), int(H * .52), int(W * .24), int(H * .24))
    pygame.draw.rect(s, (92, 96, 108), waist)
    pygame.draw.rect(s, dark, waist, lw)

    # mesa + pico
    top = [
        (W * .10, H * .20), (W * .82, H * .20), (W * .96, H * .30),
        (W * .80, H * .40), (W * .74, H * .54), (W * .26, H * .54),
        (W * .22, H * .40), (W * .10, H * .36),
    ]
    pygame.draw.polygon(s, (120, 126, 138), top)
    pygame.draw.polygon(s, dark, top, lw)

    # brillo de la cara de arriba
    pygame.draw.line(
        s, (176, 182, 194), (W * .16, H * .24), (W * .78, H * .24), lw
    )

    return s


def _draw_maquina(W, H):
    """Dibujo de respaldo (si falta icon_maquina.png): maquinita gris."""

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    lw = max(1, W // 28)
    dark = (34, 36, 42)

    # chimenea
    chim = pygame.Rect(int(W * .68), int(H * .04), int(W * .14), int(H * .34))
    pygame.draw.rect(s, (88, 95, 106), chim)
    pygame.draw.rect(s, dark, chim, lw)

    # tolva
    hopper = [
        (W * .14, H * .10), (W * .54, H * .10),
        (W * .46, H * .38), (W * .22, H * .38),
    ]
    pygame.draw.polygon(s, (122, 130, 140), hopper)
    pygame.draw.polygon(s, dark, hopper, lw)

    # cuerpo
    body = pygame.Rect(int(W * .08), int(H * .36), int(W * .84), int(H * .46))
    pygame.draw.rect(s, (122, 130, 140), body, border_radius=max(1, W // 40))
    pygame.draw.rect(s, dark, body, lw, border_radius=max(1, W // 40))

    # panel y engranaje
    panel = pygame.Rect(int(W * .16), int(H * .44), int(W * .30), int(H * .28))
    pygame.draw.rect(s, (60, 66, 74), panel)
    pygame.draw.rect(s, dark, panel, lw)
    pygame.draw.circle(
        s, (196, 203, 212), (int(W * .68), int(H * .58)), int(H * .14)
    )
    pygame.draw.circle(s, dark, (int(W * .68), int(H * .58)), int(H * .14), lw)

    # bandeja
    tray = pygame.Rect(int(W * .32), int(H * .82), int(W * .36), int(H * .14))
    pygame.draw.rect(s, (88, 95, 106), tray)
    pygame.draw.rect(s, dark, tray, lw)

    return s


def _draw_ruleta(W, H):

    s = pygame.Surface((W, H), pygame.SRCALPHA)

    lw = max(1, W // 28)
    dark = (34, 36, 42)

    table = pygame.Rect(int(W * .04), int(H * .30), int(W * .92), int(H * .62))
    pygame.draw.rect(s, (74, 80, 90), table, border_radius=max(1, W // 14))
    pygame.draw.rect(s, dark, table, lw, border_radius=max(1, W // 14))

    cx, cy = int(W * .50), int(H * .46)
    radius = int(min(W, H) * .34)

    pygame.draw.circle(s, dark, (cx, cy), radius + lw)

    # mismos colores y orden que la rueda de world/ruleta.py
    n = len(_ruleta.WHEEL)
    step = 360.0 / n

    for i, letter in enumerate(_ruleta.WHEEL):

        a0 = math.radians(i * step - 90 - step / 2)
        a1 = math.radians(i * step - 90 + step / 2)

        pts = [(cx, cy)]

        for j in range(4):
            a = a0 + (a1 - a0) * j / 3
            pts.append((cx + math.cos(a) * radius, cy + math.sin(a) * radius))

        pygame.draw.polygon(s, _ruleta.FILL[letter], pts)

    pygame.draw.circle(s, (196, 203, 212), (cx, cy), max(2, radius // 3))
    pygame.draw.circle(s, dark, (cx, cy), max(2, radius // 3), lw)

    return s


_DRAWERS = {
    "ruleta": _draw_ruleta,
    "maquina": _draw_maquina,
    "yunque": _draw_yunque,
    "tacho": _draw_tacho,
    "bolsa": _draw_bolsa,
    "cofre": _draw_cofre,
    "faro": lambda W, H: _draw_faro(W, H, lit=True),
    "fogata": lambda W, H: _draw_fogata(W, H, flame=True),
}


def install_placeholder_icons():

    for item_id in ICON_IDS:

        if _sprite_path(item_id).exists():
            continue

        if _items._icon_cache.get(item_id) is None:
            _items._icon_cache[item_id] = _DRAWERS[item_id](64, 64)


class Container:

    def __init__(self, slots, capacity=None):

        self.slots = [None] * slots
        self.capacity = capacity

    def total(self):

        return sum(s[1] for s in self.slots if s)

    def capacity_total(self, stack_limit):

        return len(self.slots) * stack_limit

    def add(self, item_id, stack_limit):

        for s in self.slots:

            if s and s[0] == item_id and s[1] < stack_limit:

                s[1] += 1

                return True

        for i, s in enumerate(self.slots):

            if s is None:

                self.slots[i] = [item_id, 1]

                return True

        return False

    def take(self, index, amount=None):

        s = self.slots[index]

        if not s:
            return 0

        n = s[1] if amount is None else min(amount, s[1])

        s[1] -= n

        if s[1] <= 0:
            self.slots[index] = None

        return n

    def save(self):

        return [list(s) if s else None for s in self.slots]

    def load(self, data):

        for i in range(len(self.slots)):

            entry = data[i] if i < len(data) else None

            if (
                isinstance(entry, (list, tuple))
                and len(entry) == 2
                and entry[1] > 0
            ):
                self.slots[i] = [str(entry[0]), int(entry[1])]


class Placeable:

    kind = "?"
    draggable = False
    container_slots = 0
    container_capacity = None
    fuel_max = 0.0
    light_radius_px = 0
    light_flicker = 0.0

    def __init__(self, x, y, fuel=None):

        w, h = WORLD_SIZE[self.kind]

        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.center = (int(x), int(y))

        self.container = (
            Container(self.container_slots, self.container_capacity)
            if self.container_slots else None
        )

        self.fuel = float(fuel) if fuel is not None else 0.0

        self.near = False
        self._phase = (x * 0.37 + y * 0.11) % 6.28

        self._scaled = {}

        self._real = _sprite_path(self.kind).exists()

        self.fly = None
        self._lift = 0.0

        self._world_h = h

        self.grab_dx = 0.0
        self.grab_dy = 0.0

    def tick(self, dt):
        """Para objetos que trabajan solos (la maquina de gelea)."""

    def pickup_block(self):
        """Mensaje si no se puede recoger con el martillo (o None)."""

        if self.container is not None and self.container.total() > 0:
            if self.kind == "bolsa":
                return "Vacía la bolsa antes de recogerla"

            return "Vacía el cofre antes de recogerlo"

        return None

    def load_extra(self, entry):
        """Lee datos propios del objeto desde el save."""

    def start_fly(self, src, dst, delay=0.0, height=14.0, duration=0.45):

        self.fly = {
            "src": src, "dst": dst, "delay": delay,
            "t": 0.0, "dur": duration, "h": height,
        }

        self.rect.center = (round(src[0]), round(src[1]))

    update_fly = _items.WorldItem.update_fly

    @property
    def uses_fuel(self):
        return self.fuel_max > 0

    @property
    def lit(self):
        return self.uses_fuel and self.fuel > 0

    @property
    def fuel_fraction(self):

        if not self.uses_fuel:
            return 0.0

        return max(0.0, min(1.0, self.fuel / self.fuel_max))

    def add_fuel(self, amount):

        self.fuel = min(self.fuel_max, self.fuel + amount)

    def burn(self, dt):

        if self.lit:
            self.fuel = max(0.0, self.fuel - dt)

    def _flicker(self, clock):

        if self.fuel_fraction < LOW_FUEL:
            return 0.45 + 0.55 * abs(math.sin(clock * 14 + self._phase))

        return 1.0

    def _size_k(self):

        return 0.55 + 0.45 * min(1.0, self.fuel_fraction * 3)


    def light_radius(self, clock):

        if not self.lit:
            return 0

        frac = self.fuel_fraction

        radius = self.light_radius_px * (0.55 + 0.45 * min(1.0, frac * 3))

        if ANIM_ENABLED and self.light_flicker:

            ph = self._phase

            radius *= 1.0 + self.light_flicker * (
                0.6 * math.sin(clock * 9 + ph)
                + 0.4 * math.sin(clock * 23 + ph * 2.3)
            )

        if frac < LOW_FUEL:

            radius *= 0.6 + 0.4 * abs(math.sin(clock * 14 + self._phase))

        return radius

    def heal_range(self, zoom):

        if not self.lit:
            return 0.0

        return (
            self.light_radius_px
            * (0.55 + 0.45 * min(1.0, self.fuel_fraction * 3))
            / max(1, zoom)
        )


    def _base_sprite(self):

        path = _sprite_path(self.kind)

        if self.uses_fuel and not self.lit:

            off = _sprite_path(self.kind, "_apagado")

            if off.exists():
                path = off

        if path.exists():
            return pygame.image.load(str(path)).convert_alpha()

        w, h = WORLD_SIZE[self.kind]

        if self.kind == "fogata":
            return _draw_fogata(w * 8, h * 8, flame=False)

        return _DRAWERS[self.kind](w * 8, h * 8)

    def _sprite(self, zoom):

        key = (round(zoom, 3), self.uses_fuel and not self.lit)

        sprite = self._scaled.get(key)

        if sprite is None:

            base = self._base_sprite()

            w = max(2, int(self.rect.w * zoom))
            h = max(2, int(w * base.get_height() / base.get_width()))

            sprite = pygame.transform.smoothscale(base, (w, h))

            self._scaled[key] = sprite

            # alto real del dibujo en el mundo (para agarrarlo mejor)
            self._world_h = max(self.rect.h, h / max(zoom, 0.01))

        return sprite

    def hit(self, wx, wy):

        # el dibujo es mas alto que la caja: se puede agarrar por
        # cualquier parte visible, con un poco de margen
        area = self.rect.inflate(GRAB_PAD, GRAB_PAD)

        extra = int(self._world_h - self.rect.h)

        if extra > 0:
            area.y -= extra
            area.h += extra

        return area.collidepoint(wx, wy)

    def draw(self, screen, camera, clock):

        f = self.fly

        if f is not None and f["delay"] > 0:
            return

        sprite = self._sprite(camera.zoom)

        dest = camera.apply(self.rect)

        lift = int(self._lift * camera.zoom)

        r = sprite.get_rect(
            midbottom=(dest.centerx, dest.bottom - lift)
        )

        screen.blit(sprite, r)

        self.draw_extras(screen, r, clock)

        if self.near and self.uses_fuel:
            self._draw_fuel_bar(screen, r)

        if self.near and self.container is not None:
            self._draw_capacity(screen, r)

    def draw_extras(self, screen, r, clock):
        pass

    def _draw_capacity(self, screen, r):

        total = self.container.total()
        cap = self.container.capacity_total(CONTAINER_STACK)

        color = (255, 120, 90) if total >= cap else (255, 232, 170)

        font = _cap_font()

        text = f"{total}/{cap}"

        img = font.render(text, True, color)
        shade = font.render(text, True, (20, 12, 4))

        pos = img.get_rect(midbottom=(r.centerx, r.top - 3))

        screen.blit(shade, pos.move(1, 1))
        screen.blit(img, pos)

    def _draw_fuel_bar(self, screen, r):

        w = max(16, r.w)
        bar = pygame.Rect(0, 0, w, 5)
        bar.midbottom = (r.centerx, r.top - 3)

        pygame.draw.rect(screen, (20, 20, 24), bar.inflate(2, 2))

        frac = self.fuel_fraction

        color = (255, 190, 70) if frac > LOW_FUEL else (230, 70, 50)

        fill = bar.copy()
        fill.w = int(bar.w * frac)

        pygame.draw.rect(screen, color, fill)


    def save(self):

        x, y = self.rect.center

        if self.fly is not None:
            x, y = self.fly["dst"]

        data = {
            "t": self.kind,
            "x": int(x),
            "y": int(y),
        }

        if self.uses_fuel:
            data["fuel"] = round(self.fuel, 2)

        if self.container is not None:
            data["slots"] = self.container.save()

        return data


class Bag(Placeable):

    kind = "bolsa"
    draggable = True
    container_slots = BAG_SLOTS


class Chest(Placeable):

    # una vez puesto, el cofre queda fijo para siempre
    kind = "cofre"
    draggable = False
    container_slots = CHEST_SLOTS


class Trash(Placeable):

    # fijo, como el cofre: se recoge con el martillo
    kind = "tacho"
    draggable = False


class Anvil(Placeable):

    # fijo, como el cofre: se recoge con el martillo.
    # Las mejoras NO viven aca sino en el juego (game.anvil), asi que
    # moverlo con el martillo no pierde nada.
    kind = "yunque"
    draggable = False


class Machine(Placeable):

    # fija, como el yunque: se recoge con el martillo (vacia).
    # Trabaja sola mientras jugas; el estado vive aca y se guarda con ella.
    kind = "maquina"
    draggable = False

    def __init__(self, x, y, fuel=None):

        super().__init__(x, y, fuel)

        self.m = _maquina.MachineState()

    def tick(self, dt):

        self.m.tick(dt)

    def pickup_block(self):

        if not self.m.empty:
            return "Vacía la máquina antes de recogerla"

        return None

    def load_extra(self, entry):

        self.m.load(entry.get("maquina"))

    def save(self):

        data = super().save()

        data["maquina"] = self.m.save()

        return data

    def draw_extras(self, screen, r, clock):

        st = self.m

        if st.ready > 0:

            # moneda de gelea flotando: hay algo para cobrar
            size = max(10, int(r.w * 0.45))

            icon = _items.load_icon("moneda_gelea")

            bob = math.sin(clock * 4 + self._phase) * 2

            if icon is not None:

                key = ("ready", size)

                img = self._scaled.get(key)

                if img is None:
                    img = pygame.transform.smoothscale(icon, (size, size))
                    self._scaled[key] = img

                screen.blit(
                    img,
                    img.get_rect(midbottom=(r.centerx, r.top - 2 + bob)),
                )

            else:

                pygame.draw.circle(
                    screen, (196, 160, 118),
                    (r.centerx, int(r.top - size // 2 - 2 + bob)),
                    max(4, size // 2),
                )

        if self.near and st.working:

            w = max(16, r.w)
            bar = pygame.Rect(0, 0, w, 5)
            bar.midbottom = (r.centerx, r.top - 3 - (
                max(10, int(r.w * 0.45)) + 4 if st.ready > 0 else 0
            ))

            pygame.draw.rect(screen, (20, 20, 24), bar.inflate(2, 2))

            fill = bar.copy()
            fill.w = int(bar.w * st.prog / _maquina.SECONDS_PER_COIN)

            pygame.draw.rect(screen, (196, 160, 118), fill)

        if self.near and (st.gel > 0 or st.ready > 0):

            font = _cap_font()

            text = f"{st.gel}/{_maquina.MAX_GEL}"

            if st.ready > 0:
                text += f"  +{st.ready}"

            img = font.render(text, True, (255, 232, 170))
            shade = font.render(text, True, (20, 12, 4))

            pos = img.get_rect(midtop=(r.centerx, r.bottom + 2))

            screen.blit(shade, pos.move(1, 1))
            screen.blit(img, pos)


class Roulette(Placeable):

    kind = "ruleta"
    draggable = False

    def __init__(self, x, y, fuel=None):

        super().__init__(x, y, fuel)

        self.r = _ruleta.RouletteState()

    def tick(self, dt):

        self.r.tick(dt)

    def pickup_block(self):

        if self.r.busy:
            return "Espera a que termine de girar la ruleta"

        return None

    def load_extra(self, entry):

        self.r.load(entry.get("ruleta"))

    def save(self):

        data = super().save()

        data["ruleta"] = self.r.save()

        return data

    def draw_extras(self, screen, r, clock):

        if self.r.spinning:

            font = _cap_font()

            text = "¡Girando!"

            img = font.render(text, True, (255, 232, 170))
            shade = font.render(text, True, (20, 12, 4))

            pos = img.get_rect(midbottom=(r.centerx, r.top - 3))

            screen.blit(shade, pos.move(1, 1))
            screen.blit(img, pos)


class Lighthouse(Placeable):

    kind = "faro"
    draggable = True
    fuel_max = FARO_MAX
    light_radius_px = FARO_RADIUS
    light_flicker = FARO_LIGHT_FLICKER

    def draw_extras(self, screen, r, clock):

        if not self.lit:
            return

        if not self._real:

            pulse = 0.75 + 0.25 * math.sin(clock * 6 + self._phase)

            glow = pygame.Surface((r.w, r.w), pygame.SRCALPHA)

            pygame.draw.circle(
                glow, (255, 230, 120, int(110 * pulse)),
                (r.w // 2, r.w // 2), r.w // 2
            )

            screen.blit(
                glow,
                glow.get_rect(center=(r.centerx, r.top + int(r.h * .26)))
            )

            return

        if not ANIM_ENABLED:
            return

        ph = self._phase
        k = self._flicker(clock)

        breath = (
            0.80
            + 0.12 * math.sin(clock * 2.1 + ph)
            + 0.08 * math.sin(clock * 7.3 + ph * 1.7)
        )

        cx = r.left + int(r.w * FARO_WICK[0]) + int(
            math.sin(clock * 1.3 + ph) * r.w * 0.015
        )
        cy = r.top + int(r.h * FARO_WICK[1])

        _add_glow(
            screen, cx, cy, r.w * FARO_GLOW_SIZE,
            breath * k, FARO_GLOW_COLOR
        )

        _add_glow(
            screen, cx, cy, r.w * 0.20,
            (0.70 + 0.30 * breath) * k, FARO_CORE_COLOR
        )

        _draw_embers(
            screen, r.centerx, r.top + r.h * 0.06, r.h * 0.30, r.w * 0.10,
            max(1, r.w // 30), clock, ph, FARO_EMBERS, 0.6 * k
        )


class Campfire(Placeable):

    kind = "fogata"
    fuel_max = FOGATA_MAX
    light_radius_px = FOGATA_RADIUS
    light_flicker = FOGATA_LIGHT_FLICKER

    def draw_extras(self, screen, r, clock):

        if not self.lit:
            return

        if not self._real:

            s = 0.85 + 0.15 * math.sin(clock * 11 + self._phase)
            s2 = 0.85 + 0.15 * math.sin(clock * 17 + self._phase * 2)

            base_y = r.top + int(r.h * .72)
            fh = int(r.h * .85 * s)
            fw = int(r.w * .46)

            outer = [
                (r.centerx - fw // 2, base_y),
                (r.centerx + int(2 * math.sin(clock * 9)), base_y - fh),
                (r.centerx + fw // 2, base_y),
            ]

            pygame.draw.polygon(screen, (255, 150, 40), outer)

            ih = int(fh * .6 * s2)
            iw = int(fw * .5)

            pygame.draw.polygon(screen, (255, 226, 110), [
                (r.centerx - iw // 2, base_y),
                (r.centerx, base_y - ih),
                (r.centerx + iw // 2, base_y),
            ])

            return

        if not ANIM_ENABLED:
            return

        ph = self._phase
        k = self._flicker(clock)
        size_k = self._size_k()

        f1 = math.sin(clock * 11 + ph)
        f2 = math.sin(clock * 17 + ph * 2)
        f3 = math.sin(clock * 5.3 + ph * 0.7)

        flare = 0.85 + 0.09 * f1 + 0.06 * f2

        cx = r.centerx

        _add_glow(
            screen, cx, r.top + int(r.h * 0.62),
            r.w * FOGATA_GLOW_SIZE * size_k * (1.0 + 0.05 * f1),
            flare * k, FOGATA_GLOW_COLOR
        )

        layer = pygame.Surface((r.w, r.h))
        layer.fill((0, 0, 0))

        base = r.h * 0.70
        fw = r.w * 0.30 * size_k
        fh = r.h * 0.60 * size_k * (0.90 + 0.12 * f1 + 0.08 * f2)
        sway = r.w * 0.035 * f3

        def tongue(x0, width, height, tilt, color):

            pygame.draw.polygon(layer, tuple(int(c * k) for c in color), [
                (x0 - width / 2, base),
                (x0 - width * 0.20 + tilt * 0.5, base - height * 0.55),
                (x0 + tilt, base - height),
                (x0 + width * 0.20 + tilt * 0.5, base - height * 0.55),
                (x0 + width / 2, base),
            ])

        mid = r.w / 2

        for side, off in ((-1, 1.7), (1, 4.1)):

            wob = math.sin(clock * 13 + off + ph)

            tongue(
                mid + side * fw * 0.38,
                fw * 0.55,
                fh * (0.50 + 0.14 * wob),
                side * r.w * 0.02 + sway * 0.8,
                (70, 32, 5)
            )

        tongue(mid, fw, fh, sway, (95, 45, 8))
        tongue(mid, fw * 0.55, fh * 0.65, sway * 0.7, (80, 72, 24))

        screen.blit(layer, r.topleft, special_flags=pygame.BLEND_RGB_ADD)

        _draw_embers(
            screen, cx, r.top + r.h * 0.30, r.h * 0.60, r.w * 0.20,
            max(1, r.w // 26), clock, ph,
            max(2, int(FOGATA_EMBERS * size_k)), k
        )


KINDS = {
    "bolsa": Bag,
    "cofre": Chest,
    "faro": Lighthouse,
    "fogata": Campfire,
    "tacho": Trash,
    "yunque": Anvil,
    "maquina": Machine,
    "ruleta": Roulette,
}


class PlaceableManager:

    def __init__(self, saved=None):

        install_placeholder_icons()

        self.objects = []

        self.clock = 0.0

        self.dragging = None

        self.open_obj = None

        # arrastre dentro del cofre/bolsa y click derecho mantenido
        self._cdrag = None
        self._hold = None

        self.anvil_panel = _yunque.AnvilPanel()
        self.machine_panel = _maquina.MachinePanel()
        self.roulette_panel = _ruleta.RoulettePanel()

        self._fonts = {}
        self._icons = {}
        self._ui = {}
        self._ghosts = {}

        for entry in saved or []:

            cls = KINDS.get(entry.get("t")) if isinstance(entry, dict) else None

            if cls is None:
                continue

            obj = cls(entry.get("x", 0), entry.get("y", 0), entry.get("fuel"))

            if obj.container is not None:
                obj.container.load(entry.get("slots", []))

            obj.load_extra(entry)

            self.objects.append(obj)


    def _font(self, size):

        font = self._fonts.get(size)

        if font is None:
            font = load_font(size)
            self._fonts[size] = font

        return font

    def _icon(self, item_id, size):

        key = (item_id, size)

        if key not in self._icons:

            icon = load_icon(item_id)

            if icon is not None:
                icon = pygame.transform.smoothscale(icon, (size, size))

            self._icons[key] = icon

        return self._icons[key]

    @staticmethod
    def _mouse_world(game):

        mx, my = pygame.mouse.get_pos()

        return (
            (game.camera.x + mx) / game.camera.zoom,
            (game.camera.y + my) / game.camera.zoom,
        )

    @staticmethod
    def _dist(game, obj):

        return math.hypot(
            obj.rect.centerx - game.player.rect.centerx,
            obj.rect.centery - game.player.rect.centery,
        )

    def _under_mouse(self, game, prefer=None):

        # prefer: funcion(obj) -> bool. Si hay varios objetos bajo el
        # mouse (ej. un candil encima de un cofre), gana el que cumple
        # prefer; a igualdad, el de mas adelante (centery mayor).
        wx, wy = self._mouse_world(game)

        best = None
        best_key = None

        for obj in self.objects:

            if obj.fly is not None:
                continue

            if obj.hit(wx, wy) and self._dist(game, obj) <= REACH:

                key = (
                    1 if (prefer is not None and prefer(obj)) else 0,
                    obj.rect.centery,
                )

                if best is None or key > best_key:
                    best, best_key = obj, key

        return best

    def _nearest_feedable(self, game, item_id):

        best = None
        best_d = None

        for obj in self.objects:

            if (
                obj.uses_fuel
                and FUEL_ITEM.get(obj.kind) == item_id
                and obj.fuel < obj.fuel_max - 0.01
            ):
                d = self._dist(game, obj)

                if d <= REACH and (best is None or d < best_d):
                    best, best_d = obj, d

        return best


    def spawn(self, kind, x, y, src=None, delay=0.0):

        # objetos que salen de la tienda (bolsa, candil): no pasan por
        # el inventario, aparecen en el piso y se arrastran
        obj = KINDS[kind](x, y)

        if obj.uses_fuel:
            obj.fuel = FARO_START if kind == "faro" else FOGATA_START

        if src is not None:
            obj.start_fly(src, (x, y), delay=delay)

        self.objects.append(obj)

        return obj

    def spawn_bag(self, x, y, src=None, delay=0.0, collision_map=None):

        return self.spawn("bolsa", x, y, src=src, delay=delay)

    def deposit(self, game, item_id, exclude=()):
        """Guarda 1 unidad en la bolsa / cofre mas cercano con lugar.

        `exclude`: tipos de contenedor que NO se usan (ej. ("cofre",)).

        Devuelve el contenedor o None si no hay ninguno al lado.
        """

        cands = [
            (self._dist(game, o), o) for o in self.objects
            if o.container is not None and o.fly is None
            and o.kind not in exclude
            and self._dist(game, o) <= DEPOSIT_RANGE
        ]

        for _, obj in sorted(cands, key=lambda c: c[0]):

            if obj.container.add(item_id, self._stack_limit(game, item_id)):
                return obj

        return None

    @staticmethod
    def _stack_limit(game, item_id):
        """Cuantas unidades caben por casillero: las pociones no se apilan."""

        if game._is_potion(item_id):
            return 1

        return CONTAINER_STACK

    def can_deposit(self, game, item_id):

        limit = self._stack_limit(game, item_id)

        for obj in self.objects:

            if (
                obj.container is None or obj.fly is not None
                or self._dist(game, obj) > DEPOSIT_RANGE
            ):
                continue

            for s in obj.container.slots:

                if s is None or (
                    s[0] == item_id and s[1] < limit
                ):
                    return True

        return False

    def mosquito_zones(self, game):
        """(x, y, radio) de cada candil encendido, en coordenadas del mundo."""

        zones = []

        for obj in self.objects:

            if obj.kind != "faro" or obj.fly is not None or not obj.lit:
                continue

            zones.append((
                obj.rect.centerx, obj.rect.centery,
                obj.heal_range(game.camera.zoom)
            ))

        return zones

    @staticmethod
    def _arena_closed(game, rect):
        """True si `rect` cae en una sala de oleadas que todavia no empezo:
        desde afuera no se puede meter nada."""

        return any(
            arena.state == arena.IDLE
            and not arena.completed
            and arena.cfg.entry.colliderect(rect)
            for arena in game.arenas
        )

    def _spot_free(self, game, rect):

        if self._arena_closed(game, rect):
            return False

        pts = [
            rect.center, rect.topleft, rect.topright,
            (rect.left, rect.bottom - 1), (rect.right - 1, rect.bottom - 1),
        ]

        for p in pts:

            if not game.collision_map.point_is_walkable(*p):
                return False

        for obj in self.objects:

            if obj.rect.colliderect(rect):
                return False

        return True


    def _held(self, game):

        slot = game.selected_slot

        if not isinstance(slot, int) or slot >= game.hud.SLOTS:
            return None

        item_id = game.hud.items[slot]

        if item_id in PLACE_ITEMS:
            return slot, item_id

        return None

    @staticmethod
    def _over_hud(game, pos):

        if game.hud.slot_at(pos) is not None:
            return True

        for name in (
            "equipped_rect", "menu_button_rect", "attack_panel_rect",
            "potion_panel_rect"
        ):

            r = getattr(game.hud, name, None)

            if r is not None and r.collidepoint(pos):
                return True

        return False

    def _can_place(self, game, kind, wx, wy):

        w, h = WORLD_SIZE[kind]

        r = pygame.Rect(0, 0, w, h)
        r.center = (int(wx), int(wy))

        px, py = game.player.rect.center

        if math.hypot(wx - px, wy - py) > PLACE_RANGE:
            return False, r

        return self._spot_free(game, r), r

    def _place(self, game, slot, item_id, wx, wy):

        ok, r = self._can_place(game, item_id, wx, wy)

        if not ok:

            game.show_message("No se puede poner ahí")

            return False

        obj = KINDS[item_id](r.centerx, r.centery)

        if obj.uses_fuel:
            obj.fuel = FARO_START if item_id == "faro" else FOGATA_START

        self.objects.append(obj)

        game._take_one(slot)

        audio.play("place")

        game.show_message(
            f"Pusiste {game._item_name(item_id)}"
            + (" (queda fijo)" if not obj.draggable else "")
        )

        return True


    def _hammer_selected(self, game):

        slot = game.selected_slot

        if not isinstance(slot, int) or slot >= game.hud.SLOTS:
            return False

        return game.hud.items[slot] == HAMMER_ITEM

    def _use_hammer(self, game):

        obj = self._under_mouse(game)

        if obj is None or obj.kind not in HAMMER_TARGETS:
            return False

        # lo que tenga adentro (cofre / maquina) cae al piso
        spilled, coins = self._spill_contents(game, obj)

        # No pasa al inventario: queda suelta en el piso y se arrastra con
        # click izquierdo mantenido. Al soltarla vuelve a quedar fija.
        obj.draggable = True
        obj.relocating = True

        if self.open_obj is obj:
            self.open_obj = None

        audio.play("lift")

        try:
            game.fx.poof(*obj.rect.center)
        except Exception:
            pass

        msg = (
            f"{game._item_name(obj.kind).capitalize()} suelto: arrástralo "
            "con click izquierdo mantenido y suéltalo donde lo quieras"
        )

        if spilled:
            msg = f"Cayeron {spilled} items al piso. " + msg

        if coins:
            msg += f"  (+{coins} gelita{"s" if coins != 1 else ""})"

        game.show_message(msg)

        return True

    def _spill_contents(self, game, obj):
        """Tira al piso todo lo que guarda `obj`.

        Devuelve (items caidos, monedas de gelea cobradas). Las monedas
        listas de la maquina no son items del piso: pasan directo a tu cuenta.
        """

        cx, cy = obj.rect.center

        ids = []

        if obj.container is not None:

            for i, slot in enumerate(obj.container.slots):

                if slot:
                    ids.extend([slot[0]] * int(slot[1]))

                obj.container.slots[i] = None

        coins = 0

        m = getattr(obj, "m", None)

        if m is not None:

            ids.extend([_maquina.GEL_ITEM] * int(m.gel))

            coins = int(m.ready)

            if coins:
                game.gel_coins = int(getattr(game, "gel_coins", 0)) + coins

            m.gel = 0
            m.ready = 0
            m.prog = 0.0

        for item_id in ids:

            it = _items.WorldItem(item_id, cx, cy)

            _items.set_expiry(it)

            it.start_fly(
                (cx, cy),
                game._death_landing(cx, cy),
                delay=random.uniform(0.0, 0.3),
                height=random.uniform(20, 38),
                duration=random.uniform(0.45, 0.75),
            )

            game.world_items.append(it)

        if coins:

            # monedas de gelea cobradas: se guardan en el momento
            saver = getattr(game, "save_progress", None)

            if callable(saver):
                saver()

        return len(ids), coins

    def _trash_slot(self, game):
        """Casillero que se tira: items, pociones o la luz equipada."""

        slot = game.selected_slot

        if slot == "equipped":
            return slot

        if not isinstance(slot, int) or not 0 <= slot < game.hud.TOTAL_SLOTS:
            return None

        return slot

    def _trash_item(self, game, slot):
        """id de lo que hay en ese casillero (la luz equipada incluida)."""

        if slot == "equipped":
            return game.light_type if game.has_match else None

        return game.hud.items[slot]

    def _use_trash(self, game, obj, whole):

        slot = self._trash_slot(game)

        if slot is None:

            game.show_message("Elige un objeto y haz click sobre el basurero")

            return True

        item_id = self._trash_item(game, slot)

        if item_id is None:

            game.show_message("Elige un objeto y haz click sobre el basurero")

            return True

        if item_id in TRASH_PROTECTED:

            game.show_message(
                f"{game._item_name(item_id)} no se puede tirar al basurero"
            )

            return True

        if slot == "equipped":

            n = 1

            game._trash_light()

        else:

            n = max(1, int(game.hud.counts[slot])) if whole else 1

            for _ in range(n):
                game._take_one(slot)

        audio.play("trash")

        try:
            game.fx.poof(*obj.rect.center)
        except Exception:
            pass

        game.show_message(
            f"Tiraste {n} × {game._item_name(item_id)}"
            if n > 1 else f"Tiraste {game._item_name(item_id)}"
        )

        return True

    def _draw_trash_target(self, game, screen):

        drag = self.dragging

        if drag is not None and drag in self.objects:

            tacho = self._trash_near(drag)

            if tacho is not None:

                sprite = tacho._sprite(game.camera.zoom)
                dest = game.camera.apply(tacho.rect)
                r = sprite.get_rect(midbottom=(dest.centerx, dest.bottom))

                blocked = drag.pickup_block() is not None
                color = (240, 80, 70) if blocked else (255, 190, 70)

                pygame.draw.rect(
                    screen, color, r.inflate(6, 6), 2, border_radius=4
                )

                font = self._font(20)
                text = "Suelta para tirar" if not blocked else "Está lleno"
                img = font.render(text, True, color)
                shade = font.render(text, True, (20, 12, 4))
                pos = img.get_rect(midbottom=(r.centerx, r.top - 6))

                screen.blit(shade, pos.move(1, 1))
                screen.blit(img, pos)

            return

        if self._over_hud(game, pygame.mouse.get_pos()):
            return

        obj = self._under_mouse(game)

        if obj is None or obj.kind != "tacho":
            return

        slot = self._trash_slot(game)

        if slot is None:
            return

        item_id = self._trash_item(game, slot)

        if item_id is None:
            return

        sprite = obj._sprite(game.camera.zoom)
        dest = game.camera.apply(obj.rect)

        r = sprite.get_rect(midbottom=(dest.centerx, dest.bottom))

        blocked = item_id in TRASH_PROTECTED

        color = (240, 80, 70) if blocked else (255, 190, 70)

        pygame.draw.rect(screen, color, r.inflate(6, 6), 2, border_radius=4)

        text = (
            "No se puede tirar" if blocked
            else "Click: tirar la luz" if slot == "equipped"
            else "Click: tirar 1  ·  Ctrl+click: tirar todo"
        )

        font = self._font(20)

        img = font.render(text, True, color)
        shade = font.render(text, True, (20, 12, 4))

        pos = img.get_rect(midbottom=(r.centerx, r.top - 6))
        pos.clamp_ip(screen.get_rect())

        screen.blit(shade, pos.move(1, 1))
        screen.blit(img, pos)

    def _draw_hammer_target(self, game, screen):

        if self._over_hud(game, pygame.mouse.get_pos()):
            return

        obj = self._under_mouse(game)

        if (
            obj is None
            or obj.kind not in HAMMER_TARGETS
            or obj.draggable
        ):
            return

        sprite = obj._sprite(game.camera.zoom)
        dest = game.camera.apply(obj.rect)
        lift = int(obj._lift * game.camera.zoom)

        r = sprite.get_rect(midbottom=(dest.centerx, dest.bottom - lift))

        color = (255, 190, 70)

        pygame.draw.rect(screen, color, r.inflate(6, 6), 2, border_radius=4)

        full = (
            (obj.container is not None and obj.container.total() > 0)
            or (getattr(obj, "m", None) is not None and not obj.m.empty)
        )

        text = (
            "Click: soltar (lo de adentro cae al piso)"
            if full else "Click: soltar en el piso"
        )

        font = self._font(20)

        img = font.render(text, True, color)
        shade = font.render(text, True, (20, 12, 4))

        pos = img.get_rect(midbottom=(r.centerx, r.top - 6))

        screen.blit(shade, pos.move(1, 1))
        screen.blit(img, pos)

    def try_use(self, game, slot):

        item_id = game.hud.items[slot]

        if item_id is None:
            return False

        if item_id in PLACE_ITEMS:

            mouse = pygame.mouse.get_pos()

            if self._over_hud(game, mouse):

                game.show_message(
                    "Elígelo y haz click en el mapa donde quieras colocarlo"
                )

                return True

            wx, wy = self._mouse_world(game)

            self._place(game, slot, item_id, wx, wy)

            return True

        if item_id == HAMMER_ITEM:

            if self._over_hud(game, pygame.mouse.get_pos()):

                game.show_message(
                    "Elige el martillo y haz click sobre un cofre, una fogata, un basurero, un yunque o una máquina"
                )

                return True

            if not self._use_hammer(game):

                game.show_message(
                    "Acércate a un cofre, una fogata, un basurero, un yunque o una máquina y haz click sobre ellos"
                )

            return True

        return False

    def feed_target(self, game, item_id):

        return self._nearest_feedable(game, item_id)

    def feed(self, game, obj, item_id):

        obj.add_fuel(FUEL_PER_ITEM[obj.kind])

        audio.play("feed_fire")

        return obj


    def handle_event(self, game, event):

        if game.state != "playing":
            return False

        if (
            self.open_obj is not None
            and event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
        ):
            self.open_obj = None
            self._cdrag = None
            self._hold = None

            return True

        if event.type == pygame.MOUSEBUTTONUP:

            if event.button == 3:
                self._hold = None

            elif event.button == 1 and self._cdrag is not None:
                return self._panel_release(game, event)

            return False

        if event.type != pygame.MOUSEBUTTONDOWN:
            return False

        if self.open_obj is not None:

            consumed = self._panel_click(game, event)

            if consumed:
                return True

        if event.button == 1:

            if self._over_hud(game, event.pos):
                return False

            # click izquierdo: si hay algo que se pueda arrastrar (candil,
            # bolsa) debajo del mouse, gana sobre lo fijo (ej. un cofre)
            obj = self._under_mouse(game, prefer=lambda o: o.draggable)

            if obj is not None and obj.draggable:

                wx, wy = self._mouse_world(game)

                # se agarra desde donde hiciste click: no pega un salto
                obj.grab_dx = obj.rect.centerx - wx
                obj.grab_dy = obj.rect.centery - wy

                self._unstick(game, obj)

                self.dragging = obj

                return True

            if (
                obj is not None
                and obj.kind in HAMMER_TARGETS
                and self.open_obj is None
                and self._hammer_selected(game)
            ):

                self._use_hammer(game)

                return True

            if (
                obj is not None
                and obj.kind == "tacho"
                and self.open_obj is None
            ):

                whole = bool(pygame.key.get_mods() & pygame.KMOD_CTRL)

                return self._use_trash(game, obj, whole)

            held = self._held(game)

            if held is not None and self.open_obj is None:

                wx, wy = self._mouse_world(game)

                self._place(game, held[0], held[1], wx, wy)

                return True

            return False

        if event.button == 3:

            # click derecho: gana lo que se abre/usa (cofre, yunque...)
            # sobre un candil que este encima
            obj = self._under_mouse(
                game,
                prefer=lambda o: (
                    o.container is not None
                    or o.kind in ("yunque", "maquina", "ruleta")
                ),
            )

            if obj is None:
                return False

            if obj.kind == "yunque":

                if _yunque.enemies_near(game, obj.rect.center):

                    game.show_message(
                        "No puedes usar el yunque con enemigos cerca"
                    )

                    return True

                self.open_obj = obj

                return True

            if obj.kind == "maquina":

                self.open_obj = obj

                return True

            if obj.kind == "ruleta":

                if _yunque.enemies_near(game, obj.rect.center):

                    game.show_message(
                        "No puedes usar la ruleta con enemigos cerca"
                    )

                    return True

                self.open_obj = obj

                return True

            if obj.container is not None:

                self.open_obj = obj

                return True

            if obj.uses_fuel:

                game.show_message(
                    f"{game._item_name(obj.kind)}: "
                    f"{int(obj.fuel)} s de luz"
                )

                return True

        return False

    def _draw_feed_hints(self, game, screen):

        if not FEED_HINT_ENABLED:
            return

        if (
            game.state != "playing"
            or self.open_obj is not None
            or getattr(game, "shop", None) is not None
            or getattr(game, "pause_view", None) is not None
            or getattr(game, "tutorial", None) is not None
        ):
            return

        sw = screen.get_width()

        held = None

        if pygame.mouse.get_pressed()[0]:

            held = self.dragging or self._under_mouse(
                game, prefer=lambda o: o.uses_fuel
            )

            if held is not None and not held.uses_fuel:
                held = None

        for obj in self.objects:

            if not obj.uses_fuel or obj.fly is not None:
                continue

            if obj is not held:
                continue

            is_held = True
            fade = 1.0

            item = game._item_name(FUEL_ITEM[obj.kind])
            name = game._item_name(obj.kind)

            if obj.fuel >= obj.fuel_max - 0.01:
                lines = [f"{name}: está llena"]
            else:
                lines = [
                    f"Aliméntala con {item.upper()}",
                    FEED_HINT_LINE2.format(item=item.upper()),
                ]

            if is_held:
                lines.insert(
                    0, f"{name}: {int(obj.fuel)} / {int(obj.fuel_max)} s de luz"
                )

            sprite = obj._sprite(game.camera.zoom)
            dest = game.camera.apply(obj.rect)
            lift = int(obj._lift * game.camera.zoom)

            r = sprite.get_rect(
                midbottom=(dest.centerx, dest.bottom - lift)
            )

            for size in (22, 20, 18, 16, 14):

                font = self._font(size)

                if max(font.size(ln)[0] for ln in lines) <= sw - 40:
                    break

            line_h = font.get_linesize()

            w = max(font.size(ln)[0] for ln in lines) + 16
            h = line_h * len(lines) + 8

            box = pygame.Rect(0, 0, w, h)
            box.midbottom = (r.centerx, r.top - 12)
            box.clamp_ip(screen.get_rect())

            card = pygame.Surface(box.size, pygame.SRCALPHA)

            pygame.draw.rect(
                card, (16, 14, 12, 190), card.get_rect(), border_radius=8
            )

            y = 4

            for n, ln in enumerate(lines):

                color = (255, 224, 150) if n == 0 else (225, 225, 230)

                img = font.render(ln, True, color)

                card.blit(img, img.get_rect(midtop=(box.w // 2, y)))

                y += line_h

            card.set_alpha(int(255 * fade))

            screen.blit(card, box)

    def draw_ghost(self, game, screen):

        self._draw_feed_hints(game, screen)

        if game.state != "playing" or self.open_obj is not None:
            return

        if (
            getattr(game, "shop", None) is not None
            or getattr(game, "pause_view", None) is not None
            or getattr(game, "tutorial", None) is not None
        ):
            return

        if self.dragging is not None:

            self._draw_trash_target(game, screen)

            return

        if self._hammer_selected(game):

            self._draw_hammer_target(game, screen)

            return

        self._draw_trash_target(game, screen)

        held = self._held(game)

        if held is None:
            return

        mouse = pygame.mouse.get_pos()

        if self._over_hud(game, mouse):
            return

        kind = held[1]

        wx, wy = self._mouse_world(game)

        ok, r = self._can_place(game, kind, wx, wy)

        ghost = self._ghosts.get(kind)

        if ghost is None:

            ghost = KINDS[kind](0, 0)

            if ghost.uses_fuel:
                ghost.fuel = ghost.fuel_max

            self._ghosts[kind] = ghost

        ghost.rect.center = r.center

        sprite = ghost._sprite(game.camera.zoom).copy()

        sprite.set_alpha(150)

        dest = game.camera.apply(ghost.rect)

        screen.blit(sprite, sprite.get_rect(midbottom=dest.midbottom))

        color = (90, 230, 120) if ok else (240, 80, 70)

        pygame.draw.rect(screen, color, dest, 2)


    def _panel_size(self, obj):

        n = len(obj.container.slots)

        rows = math.ceil(n / PANEL_COLS)

        w = (
            PANEL_MARGIN_X * 2
            + PANEL_COLS * SLOT_PX
            + (PANEL_COLS - 1) * SLOT_GAP
        )

        h = (
            PANEL_TOP
            + rows * SLOT_PX
            + (rows - 1) * SLOT_GAP
            + PANEL_BOTTOM
        )

        return w, h

    def _panel_layout(self, game):

        obj = self.open_obj

        w, h = self._panel_size(obj)

        sw, sh = game.screen.get_size()

        panel = pygame.Rect(0, 0, w, h)
        panel.center = (sw // 2, int(sh * 0.40))

        slots = []

        for i in range(len(obj.container.slots)):

            c, r = i % PANEL_COLS, i // PANEL_COLS

            slots.append(
                pygame.Rect(
                    panel.x + PANEL_MARGIN_X + c * (SLOT_PX + SLOT_GAP),
                    panel.y + PANEL_TOP + r * (SLOT_PX + SLOT_GAP),
                    SLOT_PX, SLOT_PX
                )
            )

        return panel, slots

    def _ui_image(self, name, size=None):

        key = (name, size)

        if key not in self._ui:

            path = UI_DIR / name

            img = None

            if path.exists():

                img = pygame.image.load(str(path)).convert_alpha()

                if size is not None and img.get_size() != tuple(size):
                    img = pygame.transform.smoothscale(img, size)

            self._ui[key] = img

        return self._ui[key]

    def _panel_click(self, game, event):

        obj = self.open_obj

        if obj is not None and obj.kind == "yunque":

            if self.anvil_panel.click(game, event):
                return True

            # click fuera del panel: deja pasar (hotbar, mapa)
            return False

        if obj is not None and obj.kind == "maquina":

            if self.machine_panel.click(game, event, obj):
                return True

            return False

        if obj is not None and obj.kind == "ruleta":

            if self.roulette_panel.click(game, event, obj):
                return True

            return False

        panel, slots = self._panel_layout(game)

        one = event.button == 3

        for i, r in enumerate(slots):

            if r.collidepoint(event.pos):

                if one:

                    # click derecho: de a 1 (mantenido sigue, cada vez mas rapido)
                    if self._to_inventory(game, obj, i, True):
                        self._hold = {
                            "mode": "inv", "index": i, "n": 1, "t": 0.0
                        }

                elif obj.container.slots[i]:

                    # click: pasa todo al soltar; arrastrar: mueve de lugar
                    self._cdrag = {"from": i, "start": event.pos}

                return True

        hotbar = game.hud.slot_at(event.pos)

        if hotbar is not None:

            if (
                self._to_container(game, obj, hotbar, one)
                and one
            ):
                self._hold = {
                    "mode": "cont", "index": hotbar, "n": 1, "t": 0.0
                }

            return True

        if panel.collidepoint(event.pos):
            return True

        return False

    def _cdrag_active(self):
        """True si se esta arrastrando un item del cofre (ya se movio el
        mouse). Si se solto el click por fuera, cancela."""

        drag = self._cdrag

        if drag is None:
            return False

        if not pygame.mouse.get_pressed()[0]:
            self._cdrag = None
            return False

        mx, my = pygame.mouse.get_pos()

        return math.hypot(
            mx - drag["start"][0], my - drag["start"][1]
        ) >= DRAG_MIN_PX

    def _panel_release(self, game, event):

        drag = self._cdrag
        self._cdrag = None

        obj = self.open_obj

        if obj is None or obj.container is None:
            return True

        panel, slots = self._panel_layout(game)

        src = drag["from"]

        target = None

        for i, r in enumerate(slots):

            if r.collidepoint(event.pos):
                target = i

        moved_px = math.hypot(
            event.pos[0] - drag["start"][0],
            event.pos[1] - drag["start"][1],
        )

        if moved_px < DRAG_MIN_PX:

            # fue un click: pasa todo al inventario
            if target == src:
                self._to_inventory(game, obj, src, False)

            return True

        if target is not None and target != src:

            self._move_within(game, obj, src, target)

        elif game.hud.slot_at(event.pos) is not None:

            # soltado sobre la hotbar: lo pasa al inventario
            self._to_inventory(game, obj, src, False)

        return True

    def _move_within(self, game, obj, src, dst):
        """Mueve un item de un lugar a otro del mismo cofre: lugar vacio =
        lo mueve, mismo item = los junta, otro item = los intercambia."""

        slots = obj.container.slots

        a, b = slots[src], slots[dst]

        if not a:
            return

        if b is None:

            slots[dst], slots[src] = a, None

        elif b[0] == a[0]:

            room = self._stack_limit(game, a[0]) - b[1]

            n = min(room, a[1])

            if n <= 0:
                return

            b[1] += n
            a[1] -= n

            if a[1] <= 0:
                slots[src] = None

        else:

            slots[src], slots[dst] = b, a

        audio.play("pickup")

    def _tick_hold(self, game, dt):
        """Click derecho mantenido sobre un lugar del cofre o de la hotbar:
        sigue pasando de a 1, cada 2 items mas rapido."""

        h = self._hold

        obj = self.open_obj

        if (
            h is None
            or obj is None
            or obj.container is None
            or not pygame.mouse.get_pressed()[2]
        ):
            self._hold = None
            return

        pos = pygame.mouse.get_pos()

        if h["mode"] == "inv":

            panel, slots = self._panel_layout(game)

            if (
                h["index"] >= len(slots)
                or not slots[h["index"]].collidepoint(pos)
                or not obj.container.slots[h["index"]]
            ):
                self._hold = None
                return

        elif (
            game.hud.slot_at(pos) != h["index"]
            or game.hud.items[h["index"]] is None
        ):
            self._hold = None
            return

        h["t"] += dt

        if h["t"] < hold_delay(h["n"]):
            return

        h["t"] = 0.0

        if h["mode"] == "inv":
            moved = self._to_inventory(game, obj, h["index"], True)
        else:
            moved = self._to_container(game, obj, h["index"], True)

        if moved:
            h["n"] += 1
        else:
            self._hold = None

    def _to_inventory(self, game, obj, index, one):

        s = obj.container.slots[index]

        if not s:
            return 0

        item_id = s[0]

        moved = 0

        want = 1 if one else s[1]

        for _ in range(want):

            slot = game._free_slot_for(item_id)

            if slot is None:

                game.show_message("Inventario lleno")

                break

            if game.hud.items[slot] is None:

                game.hud.items[slot] = item_id
                game.hud.counts[slot] = 1

            else:

                game.hud.counts[slot] += 1

            obj.container.take(index, 1)

            moved += 1

        if moved:
            audio.play("pickup")

        return moved

    def _to_container(self, game, obj, slot, one):

        item_id = game.hud.items[slot]

        if item_id is None:
            return 0

        want = 1 if one else game.hud.counts[slot]

        limit = self._stack_limit(game, item_id)

        moved = 0

        for _ in range(want):

            if not obj.container.add(item_id, limit):

                game.show_message(
                    "La bolsa está llena"
                    if obj.kind == "bolsa" else "El cofre está lleno"
                )

                break

            game._take_one(slot)

            moved += 1

        if moved:
            audio.play("bag_put")

        return moved

    def _draw_hint(self, screen, panel, text, color=(170, 176, 192)):

        parts = [p.strip() for p in text.split("\u00b7")]

        max_w = panel.w - 16
        avail = PANEL_BOTTOM - 4

        for size in (20, 18, 16, 14, 12):

            font = self._font(size)

            lines = []
            cur = ""

            for part in parts:

                test = f"{cur}  \u00b7  {part}" if cur else part

                if cur and font.size(test)[0] > max_w:
                    lines.append(cur)
                    cur = part
                else:
                    cur = test

            if cur:
                lines.append(cur)

            line_h = font.get_linesize()

            if (
                all(font.size(ln)[0] <= max_w for ln in lines)
                and line_h * len(lines) <= avail
            ):
                break

        y = panel.bottom - 6

        for ln in reversed(lines):

            img = font.render(ln, True, color)

            screen.blit(img, img.get_rect(midbottom=(panel.centerx, y)))

            y -= line_h

    def draw_panel(self, game, screen):

        obj = self.open_obj

        if obj is None:
            return

        if obj.kind == "yunque":

            self.anvil_panel.draw(game, screen)

            return

        if obj.kind == "maquina":

            self.machine_panel.draw(game, screen, obj)

            return

        if obj.kind == "ruleta":

            self.roulette_panel.draw(game, screen, obj)

            return

        panel, slots = self._panel_layout(game)

        mouse = pygame.mouse.get_pos()

        bg = self._ui_image(PANEL_FILES[obj.kind], panel.size)

        if bg is not None:

            screen.blit(bg, panel)

        else:

            shade = pygame.Surface(panel.size, pygame.SRCALPHA)

            pygame.draw.rect(
                shade, (22, 24, 30, 240), shade.get_rect(), border_radius=12
            )

            screen.blit(shade, panel)

            pygame.draw.rect(
                screen, (214, 168, 84), panel, 2, border_radius=12
            )

        title = "Bolsa" if obj.kind == "bolsa" else "Cofre"

        text = self._font(30).render(title, True, (244, 236, 214))

        screen.blit(text, (panel.x + PANEL_MARGIN_X, panel.y + 16))

        slot_img = self._ui_image(SLOT_FILE, (SLOT_PX, SLOT_PX))
        slot_hover = self._ui_image(SLOT_HOVER_FILE, (SLOT_PX, SLOT_PX))

        hover_name = None

        dragging = self._cdrag_active()

        for i, r in enumerate(slots):

            hover = r.collidepoint(mouse)

            if slot_img is not None:

                screen.blit(
                    slot_hover if (hover and slot_hover is not None)
                    else slot_img,
                    r
                )

            else:

                pygame.draw.rect(
                    screen, (62, 66, 80) if hover else (44, 47, 58), r,
                    border_radius=6
                )
                pygame.draw.rect(
                    screen, (120, 126, 146), r, 1, border_radius=6
                )

            s = obj.container.slots[i]

            if not s:
                continue

            icon = self._icon(s[0], 40)

            lifted = dragging and i == self._cdrag["from"]

            if icon is not None:

                if lifted:
                    icon = icon.copy()
                    icon.set_alpha(70)

                screen.blit(icon, icon.get_rect(center=r.center))

            if s[1] > 1 and not lifted:

                n = self._font(22).render(str(s[1]), True, (255, 255, 255))

                screen.blit(
                    n, n.get_rect(bottomright=(r.right - 4, r.bottom - 2))
                )

            if hover:
                hover_name = game._item_name(s[0])

        self._draw_hint(
            screen, panel,
            "Click: pasar todo  \u00b7  Arrastrar: mover de lugar  \u00b7  "
            "Click derecho: de a 1 (mantén para seguir)  \u00b7  Esc: cerrar"
        )

        if dragging:

            src = obj.container.slots[self._cdrag["from"]]

            ghost = self._icon(src[0], 40) if src else None

            if ghost is not None:

                ghost = ghost.copy()
                ghost.set_alpha(210)

                screen.blit(ghost, ghost.get_rect(center=mouse))

                if src[1] > 1:

                    n = self._font(22).render(
                        str(src[1]), True, (255, 255, 255)
                    )

                    screen.blit(
                        n,
                        n.get_rect(
                            bottomright=(
                                mouse[0] + 22, mouse[1] + 22
                            )
                        )
                    )

        if hover_name:

            tip = self._font(24).render(hover_name, True, (255, 232, 170))

            screen.blit(
                tip, tip.get_rect(midbottom=(panel.centerx, panel.y - 6))
            )


    def update(self, game, dt):

        self.clock += dt

        if self.open_obj is None:
            self._cdrag = None
            self._hold = None

        elif self._hold is not None:
            self._tick_hold(game, dt)

        game.collision_map.static_blockers = [
            obj.rect.copy() for obj in self.objects
            if obj.kind != "bolsa"
            and obj.fly is None
            and obj is not self.dragging
        ]

        for obj in self.objects:

            if obj.fly is not None:

                obj.update_fly(dt)

                continue

            obj.burn(dt)
            obj.tick(dt)

            if obj.kind == "ruleta":
                obj.r.settle(game)

            obj.near = self._dist(game, obj) <= REACH + 24

        if game.has_match and game.vida < 1.0:

            heal = 0.0

            for obj in self.objects:

                rate = HEAL_RATE.get(obj.kind, 0.0)

                if (
                    rate > heal
                    and obj.fly is None
                    and self._dist(game, obj) <= obj.heal_range(game.camera.zoom)
                ):
                    heal = rate

            if heal > 0.0:
                game.vida = min(1.0, game.vida + heal * dt)

        if self.open_obj is not None:

            if (
                self.open_obj not in self.objects
                or self._dist(game, self.open_obj) > REACH + 30
            ):
                self.open_obj = None

            elif (
                self.open_obj.kind == "yunque"
                and _yunque.enemies_near(game, self.open_obj.rect.center)
            ):
                self.open_obj = None

                game.show_message("Se acercan enemigos: el yunque se cerró")

            elif (
                self.open_obj.kind == "ruleta"
                and _yunque.enemies_near(game, self.open_obj.rect.center)
            ):
                self.open_obj = None

                game.show_message("Se acercan enemigos: la ruleta se cerró")

        for obj in self.objects:

            if obj.fly is not None:
                continue

            # se levanta suave al agarrarlo y baja suave al soltarlo
            want = DRAG_LIFT if obj is self.dragging else 0.0

            obj._lift += (want - obj._lift) * min(1.0, 14.0 * dt)

            if abs(obj._lift - want) < 0.05:
                obj._lift = want

        if self.dragging is not None:

            obj = self.dragging

            if (
                not pygame.mouse.get_pressed()[0]
                or obj not in self.objects
                or self._dist(game, obj) > DRAG_RELEASE
            ):

                self._drop(game, obj)

                self.dragging = None

                return

            self._drag(game, obj, dt)

    # ---------- movimiento y colisiones de lo arrastrable ----------

    def _footprint_ok(self, game, rect):

        # 8 puntos del borde: no se cuela por paredes finas ni esquinas
        cmap = game.collision_map

        l, t = rect.left, rect.top
        r, b = rect.right - 1, rect.bottom - 1
        cx, cy = rect.centerx, rect.centery

        for p in (
            (cx, cy), (l, t), (cx, t), (r, t),
            (l, cy), (r, cy), (l, b), (cx, b), (r, b),
        ):
            if not cmap.point_is_walkable(*p):
                return False

        return True

    def _blocked_by_objects(self, obj, rect):

        # caja un poco mas chica: roza a los vecinos sin trabarse
        hit = rect.inflate(-2, -2)

        for other in self.objects:

            if other is obj or other.fly is not None:
                continue

            if other.rect.colliderect(hit):
                return other

        return None

    def _spot_ok(self, game, obj, x, y):

        r = pygame.Rect(0, 0, *obj.rect.size)
        r.center = (int(round(x)), int(round(y)))

        # lo que ya estaba adentro si se puede mover (o sacar)
        if (self._arena_closed(game, r)
                and not self._arena_closed(game, obj.rect)):
            return False

        return (
            self._footprint_ok(game, r)
            and self._blocked_by_objects(obj, r) is None
        )

    def _unstick(self, game, obj):

        # si quedo trabado (pared u otro objeto) lo saca al lugar libre
        # mas cercano, asi nunca queda "pegado"
        cx, cy = obj.rect.center

        if self._spot_ok(game, obj, cx, cy):
            return

        for radius in range(2, 26, 2):

            for i in range(16):

                a = math.tau * i / 16

                x = cx + math.cos(a) * radius
                y = cy + math.sin(a) * radius

                if self._spot_ok(game, obj, x, y):

                    obj.rect.center = (int(round(x)), int(round(y)))

                    return

    def _trash_near(self, obj):
        """Tacho pegado al objeto (que no sea el mismo), o None."""

        zone = obj.rect.inflate(2 * TRASH_DROP_PAD, 2 * TRASH_DROP_PAD)

        for t in self.objects:

            if (
                t is not obj and t.kind == "tacho"
                and t.fly is None and zone.colliderect(t.rect)
            ):
                return t

        return None

    def _try_trash_dragged(self, game, obj):
        """Si soltaste el objeto arrastrado junto a un tacho, lo tira."""

        tacho = self._trash_near(obj)

        if tacho is None:
            return False

        block = obj.pickup_block()

        if block is not None:

            game.show_message(block.replace("recogerl", "tirarl"))

            return False

        self.objects.remove(obj)

        if self.open_obj is obj:
            self.open_obj = None

        audio.play("lift")

        try:
            game.fx.poof(*tacho.rect.center)
        except Exception:
            pass

        game.show_message(f"Tiraste {game._item_name(obj.kind)}")

        return True

    def _drop(self, game, obj):

        # soltado junto a un tacho (candil, bolsa, tacho...): se tira
        if self._try_trash_dragged(game, obj):
            return

        self._unstick(game, obj)

        # lo que se recogio con el martillo se mueve UNA vez: queda fijo
        if getattr(obj, "relocating", False):

            obj.draggable = False
            obj.relocating = False

            audio.play("place")

    def _drag(self, game, obj, dt):

        mx, my = self._mouse_world(game)

        mx += obj.grab_dx
        my += obj.grab_dy

        px, py = game.player.rect.center

        dx, dy = mx - px, my - py

        d = math.hypot(dx, dy)

        # el objeto solo se puede llevar hasta DRAG_RANGE del jugador
        if d > DRAG_RANGE:

            mx = px + dx / d * DRAG_RANGE
            my = py + dy / d * DRAG_RANGE

        cx, cy = obj.rect.center

        k = min(1.0, DRAG_SPEED * dt)

        mvx = (mx - cx) * k
        mvy = (my - cy) * k

        dist = math.hypot(mvx, mvy)

        if dist < 0.01:
            return

        # avanza de a pocos pixeles y desliza por los costados:
        # en paredes y esquinas sigue por el eje que si esta libre
        steps = max(1, int(math.ceil(dist / DRAG_STEP)))

        sx, sy = mvx / steps, mvy / steps

        fx, fy = float(cx), float(cy)

        for _ in range(steps):

            if self._spot_ok(game, obj, fx + sx, fy + sy):

                fx += sx
                fy += sy

            elif sx and self._spot_ok(game, obj, fx + sx, fy):

                fx += sx

            elif sy and self._spot_ok(game, obj, fx, fy + sy):

                fy += sy

            else:
                break

        obj.rect.center = (int(round(fx)), int(round(fy)))


    def draw(self, screen, camera):

        for obj in sorted(self.objects, key=lambda o: o.rect.bottom):
            obj.draw(screen, camera, self.clock)

    def light_sources(self):

        out = []

        for obj in self.objects:

            if obj.fly is not None and obj.fly["delay"] > 0:
                continue

            radius = obj.light_radius(self.clock)

            if radius >= 2:

                out.append((
                    obj.rect.centerx,
                    obj.rect.centery - (3 if obj.kind == "faro" else 0),
                    radius
                ))

        return out


    def save_data(self):

        return [obj.save() for obj in self.objects]