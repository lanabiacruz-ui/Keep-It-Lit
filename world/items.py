import json
import math
import random

import pygame
from pathlib import Path

from world.lights import light_stats
from core.audio_manager import audio

HUD_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "hud"
)

COMBAT_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "combate"
)


# ---- vencimiento de lo que queda en el piso ----------------------------
# TODO item suelto en el piso vence: lo que soltas con Q / Ctrl+Q, las luces,
# lo que escupe la tienda, lo que se suelta al morir, los drops de enemigos,
# cofres y jefes. tick_expiry le pone el reloj a cualquiera que no lo tenga.
# Unicas excepciones (ver _never_expires): el fosforo inicial, los items que
# nacen fijos en el mapa (spawn_id: si se esfumaran no volverian) y las
# recompensas de jefe (gemas y llave dorada: sin ellas no se puede avanzar).
GROUND_LIFETIME = 300.0   # 5 minutos
# Las LUCES tiradas (con Q) o escupidas por la tienda duran menos: 1,5 min.
# Las luces que se sueltan al morir (death_drop) NO entran aca: siguen con
# GROUND_LIFETIME para poder recuperar la antorcha despues de perder.
LIGHT_LIFETIME = 90.0     # 1,5 minutos
GROUND_BLINK = 30.0       # parpadea los ultimos 30 s
GROUND_FADE = 0.7         # duracion del efecto al esfumarse


def set_expiry(item, seconds=GROUND_LIFETIME):
    """Marca un item del piso para que se esfume pasado `seconds`."""

    if isinstance(item, LightItem) and not getattr(item, "death_drop", False):
        seconds = min(seconds, LIGHT_LIFETIME)

    item.expire_left = max(0.0, float(seconds))

    return item


def _never_expires(item):

    if getattr(item, "initial", False):
        return True

    # recompensas de jefe (gemas y llave): sin ellas no se avanza
    if getattr(item, "item_id", None) in (
        "llave_oro", "gema", "gema_verde", "sombra", "carta",
        "farol_cenizo", "papel_mago",
    ):
        return True

    # item puesto por el mapa (no soltado): no se pierde para siempre
    if (
        getattr(item, "spawn_id", None) is not None
        and not getattr(item, "death_drop", False)
    ):
        return True

    return False


def is_vanishing(item):

    return getattr(item, "vanish_t", None) is not None


def tick_expiry(items, dt, fx=None):
    """Descuenta el tiempo de los items de `items` (una lista del mapa actual).

    Solo corre para la lista que le pasan: los items de otro mapa no
    avanzan. Cuando se acaba el tiempo arranca el efecto y despues se
    saca de la lista.

    Devuelve cuantos items se sacaron de la lista en esta pasada, para que
    quien llama pueda guardar la partida y que no vuelvan al cargar.
    """

    removed = 0

    for it in list(items):

        vt = getattr(it, "vanish_t", None)

        if vt is not None:

            it.vanish_t = vt - dt

            if it.vanish_t <= 0:
                items.remove(it)
                removed += 1

            continue

        left = getattr(it, "expire_left", None)

        if left is None and not _never_expires(it):

            # item suelto que nadie marco (drop de enemigo, cofre, jefe...):
            # empieza a vencer como los demas
            set_expiry(it)
            left = it.expire_left

        if left is None or getattr(it, "fly", None) is not None:
            continue

        left -= dt

        if left > 0:
            it.expire_left = left
            continue

        it.expire_left = 0.0
        it.vanish_t = GROUND_FADE

        if fx is not None:
            fx.poof(*it.rect.center)

    return removed


# ---- cosas solidas contra las que los items rebotan -----------------------
# El juego (states/new_game.py) les pasa cada cuadro los cuerpos de los NPCs
# (rects del mundo) y una funcion que dice si un lugar es caminable (paredes,
# puertas...). Un item que vuela (soltado, drop de enemigo, cofre, tienda...)
# que choca con uno de esos cuerpos no lo atraviesa: rebota hacia afuera.
_SOLIDS = []
_WALKABLE = [None]
MAX_BOUNCES = 2


def set_item_solids(rects):
    """Cuerpos (pygame.Rect del mundo) que frenan y hacen rebotar a los items."""

    _SOLIDS[:] = list(rects)


def set_item_walkable(fn):
    """fn(rect) -> True si el item puede estar ahi (no es pared)."""

    _WALKABLE[0] = fn


def item_blocked(x, y, size):
    """El rect solido que toca un item de `size` centrado en (x, y), o None."""

    pad = size * 0.8

    for box in _SOLIDS:

        if box.inflate(pad, pad).collidepoint(x, y):
            return box

    return None


def _free_spot(x, y, size):
    """True si un item de `size` puede quedar en (x, y)."""

    if item_blocked(x, y, size) is not None:
        return False

    walk = _WALKABLE[0]

    if walk is not None:

        probe = pygame.Rect(0, 0, int(size), int(size))
        probe.center = (int(x), int(y))

        try:
            return bool(walk(probe))
        except Exception:
            return True

    return True


def nearest_free_spot(x, y, is_free, max_radius=48, step=4):
    """El punto libre mas cercano a (x, y), buscando en anillos que crecen.

    `is_free(x, y)` dice si un item puede quedar ahi. Si (x, y) ya esta libre
    se devuelve tal cual. Si no hay ningun lugar libre en `max_radius`, se
    devuelve (x, y) sin tocar (mejor que perder el item)."""

    if is_free(x, y):
        return (x, y)

    radius = step

    while radius <= max_radius:

        count = max(8, int(2 * math.pi * radius / step))

        for k in range(count):

            ang = 2 * math.pi * k / count
            cx = round(x + radius * math.cos(ang))
            cy = round(y + radius * math.sin(ang))

            if is_free(cx, cy):
                return (cx, cy)

        radius += step

    return (x, y)


def _blink_hidden(item):
    """True si en este instante el item parpadeante esta "apagado"."""

    left = getattr(item, "expire_left", None)

    if left is None or left > GROUND_BLINK:
        return False

    # parpadea cada vez mas rapido a medida que se acaba
    if left > 15:
        period = 0.8
    elif left > 5:
        period = 0.5
    else:
        period = 0.25

    return int(left / (period / 2)) % 2 == 1


class MatchItem:

    WORLD_SIZE = 14           
    INTERACT_DISTANCE = 45    

    def __init__(self, x, y):

        self.original = pygame.image.load(
            str(HUD_DIR / "item_fosforo.png")
        ).convert_alpha()

        self.e_icon = pygame.image.load(
            str(HUD_DIR / "E.png")
        ).convert_alpha()

        self.rect = pygame.Rect(0, 0, self.WORLD_SIZE, self.WORLD_SIZE)
        self.rect.center = (x, y)

        self._scaled = None
        self._scaled_zoom = None

    def is_near(self, player):

        return (
            pygame.Vector2(player.rect.center).distance_to(
                self.rect.center
            ) <= self.INTERACT_DISTANCE
        )

    def _get_sprite(self, zoom):

        if self._scaled_zoom != zoom:

            size = int(self.WORLD_SIZE * zoom)

            self._scaled = pygame.transform.smoothscale(
                self.original,
                (size, size)
            )

            self._scaled_zoom = zoom

        return self._scaled

    def draw(self, screen, camera):

        sprite = self._get_sprite(camera.zoom)

        dest = camera.apply(self.rect)

        screen.blit(sprite, sprite.get_rect(center=dest.center))

    def draw_prompt(self, screen, camera):

        dest = camera.apply(self.rect)

        screen.blit(
            self.e_icon,
            self.e_icon.get_rect(midbottom=(dest.centerx, dest.top - 6))
        )


DATA_DIR = Path(__file__).resolve().parent.parent / "data"

_icon_cache = {}


def load_icon(item_id):

    if item_id not in _icon_cache:

        # primero en hud; si no esta ahi, en combate (ahi estan la gelea
        # elastica y el cristal rojo que sueltan los slimes rojos)
        path = None

        for folder in (HUD_DIR, COMBAT_DIR):

            candidate = folder / f"icon_{item_id}.png"

            if candidate.exists():
                path = candidate
                break

        _icon_cache[item_id] = (
            pygame.image.load(str(path)).convert_alpha()
            if path is not None
            else None
        )

    return _icon_cache[item_id]


def _gem_placeholder():

    surf = pygame.Surface((64, 64), pygame.SRCALPHA)

    top = [(32, 6), (56, 24), (32, 58), (8, 24)]

    pygame.draw.polygon(surf, (90, 200, 255), top)
    pygame.draw.polygon(surf, (190, 240, 255), [(32, 6), (56, 24), (32, 24)])
    pygame.draw.polygon(surf, (50, 140, 220), [(8, 24), (32, 24), (32, 58)])
    pygame.draw.polygon(surf, (235, 250, 255), top, 3)

    return surf


def _green_gem_placeholder():

    surf = pygame.Surface((64, 64), pygame.SRCALPHA)

    top = [(32, 6), (56, 24), (32, 58), (8, 24)]

    pygame.draw.polygon(surf, (22, 96, 62), top)
    pygame.draw.polygon(surf, (70, 160, 110), [(32, 6), (56, 24), (32, 24)])
    pygame.draw.polygon(surf, (12, 60, 40), [(8, 24), (32, 24), (32, 58)])
    pygame.draw.polygon(surf, (150, 215, 180), top, 3)

    return surf


def _key_placeholder():

    surf = pygame.Surface((64, 64), pygame.SRCALPHA)

    pygame.draw.circle(surf, (235, 176, 40), (20, 20), 14)
    pygame.draw.circle(surf, (52, 34, 8), (20, 20), 6)
    pygame.draw.circle(surf, (52, 34, 8), (20, 20), 14, 3)
    pygame.draw.line(surf, (235, 176, 40), (28, 28), (56, 56), 6)
    pygame.draw.rect(surf, (235, 176, 40), (44, 46, 10, 6))

    return surf


_gem_cache = None
_green_gem_cache = None
_key_cache = None


def get_key_icon():
    """Icono de la llave dorada (abre la puerta de oro de la Zona 2)."""

    global _key_cache

    if _key_cache is None:

        icon = load_icon("llave_oro")

        _key_cache = icon if icon is not None else _key_placeholder()

    return _key_cache


def get_green_gem_icon():

    global _green_gem_cache

    if _green_gem_cache is None:

        icon = load_icon("gema_verde")

        _green_gem_cache = (
            icon if icon is not None else _green_gem_placeholder()
        )

    return _green_gem_cache


def get_gem_icon():

    global _gem_cache

    if _gem_cache is None:

        icon = load_icon("gema")

        _gem_cache = icon if icon is not None else _gem_placeholder()

    return _gem_cache


def _load_json(name):

    try:
        with open(DATA_DIR / name, "r", encoding="utf-8") as f:
            return json.load(f)

    except (OSError, ValueError) as error:

        print(f"[items] No se pudo leer data/{name}: {error}")

        return {}


def load_item_defs():

    data = _load_json("items.json")

    return data if isinstance(data, dict) else {}


def load_spawn_zones():

    data = _load_json("item_spawns.json")

    zones = data.get("zonas", []) if isinstance(data, dict) else []

    return zones if isinstance(zones, list) else []


# Tamano (en el mundo) de los items que no usan el de 16: los hongos tienen el
# dibujo lleno hasta el borde y se veian enormes al lado de una moneda.
ITEM_WORLD_SIZE = {
    "hongo_azul": 12,
    "hongo_amarillo": 12,
}


# ---- Skuggas en el piso: tiemblan y sueltan particulas negras de sombra ----
SKUGGA_ID = "sombra"
SKUGGA_SHAKE = 1.1           # temblor (px del mundo)
SKUGGA_SHAKE_HZ = 9.0        # temblores por segundo
SKUGGA_PARTICLES = 9         # particulas por Skugga
SKUGGA_CYCLE = 1.6           # segundos que tarda una particula en subir
SKUGGA_RISE = 20.0           # cuanto suben (px del mundo)
SKUGGA_COLOR = (6, 4, 12)    # negro de sombra (apenas violeta)

_skugga_dots = {}


def _skugga_dot(radius, alpha):
    """Circulito negro con transparencia (se guarda: no se redibuja)."""

    key = (radius, alpha // 24)

    dot = _skugga_dots.get(key)

    if dot is None:

        size = radius * 2 + 2
        dot = pygame.Surface((size, size), pygame.SRCALPHA)

        pygame.draw.circle(
            dot, (*SKUGGA_COLOR, min(255, key[1] * 24 + 12)),
            (size // 2, size // 2), radius,
        )

        _skugga_dots[key] = dot

    return dot


class WorldItem(MatchItem):

    WORLD_SIZE = 16

    def __init__(self, item_id, x, y, spawn_id=None):

        super().__init__(x, y)

        self.item_id = item_id

        self.spawn_id = spawn_id

        size = ITEM_WORLD_SIZE.get(item_id)

        if size:
            self.WORLD_SIZE = size
            self.rect = pygame.Rect(0, 0, size, size)
            self.rect.center = (x, y)

        icon = load_icon(item_id)

        if icon is not None:
            self.original = icon

        elif item_id == "gema":
            self.original = get_gem_icon()

        elif item_id == "gema_verde":
            self.original = get_green_gem_icon()

        elif item_id == "llave_oro":
            self.original = get_key_icon()

        self.auto = item_id in (
            "moneda", "moneda_5", "moneda_10", "gema", "gema_verde",
            "llave_oro", "sombra",
        )

        self.fly = None
        self._lift = 0.0

    def start_fly(self, src, dst, delay=0.0, height=14.0, duration=0.45,
                  fancy=False, toss=False):
        """Hace volar el objeto de src a dst.

        fancy=True (lo usa el vendedor): sale disparado y frena al caer,
        gira, "pega un salto" de tamano, deja estela, tiene sombra en el
        piso y rebota aplastandose al caer.

        toss=True (lo que soltas con Q): sale en arco girando, con sombra en
        el piso, y al caer da saltitos y se aplasta.
        """

        self.fly = {
            "src": src,
            "dst": dst,
            "delay": delay,
            "t": 0.0,
            "dur": duration,
            "h": height,
            "fancy": fancy,
            "toss": toss,
            "spin": random.choice((-1, 1)) * random.uniform(420, 900),
            "trail": [],
            "bounces": 0,
            # si nace adentro de un solido no choca con el (para no trabarse)
            "inside": item_blocked(
                src[0], src[1], self.rect.w
            ) is not None,
            "pos": (float(src[0]), float(src[1])),
        }

        self.rect.center = (round(src[0]), round(src[1]))

    def update_fly(self, dt):

        f = self.fly

        if f is None:
            return

        if f["delay"] > 0:
            f["delay"] -= dt
            return

        f["t"] += dt / f["dur"]

        if f["t"] >= 1.0:

            self.rect.center = (round(f["dst"][0]), round(f["dst"][1]))
            self.fly = None
            self._lift = 0.0

            hop = bool(
                f.get("fancy") or f.get("toss") or f.get("bounces", 0)
            )

            if hop or getattr(self, "sparkle", False):
                self._land_ms = pygame.time.get_ticks()
                self._land_fancy = hop
                self._land_amp = 7.0 if f.get("fancy") else 4.5

            return

        t = f["t"]

        if f.get("fancy"):
            # sale rapido y va frenando: se siente como un disparo
            te = 1.0 - (1.0 - t) ** 2.2
        else:
            te = t

        x = f["src"][0] + (f["dst"][0] - f["src"][0]) * te
        y = f["src"][1] + (f["dst"][1] - f["src"][1]) * te

        # ---- choque con un NPC: no lo atraviesa, rebota hacia afuera
        if (
            not f.get("inside")
            and "src" in f and "dur" in f and "h" in f
        ):

            hit = item_blocked(x, y, self.rect.w)

            if hit is not None:

                if f.get("bounces", 0) < MAX_BOUNCES:
                    self._bounce(f, hit)
                else:
                    # ya rebote lo que podia: se queda donde esta, no entra
                    f["dst"] = f.get("pos", f["src"])
                    f["t"] = 1.0

                return

        f["pos"] = (x, y)

        self.rect.center = (round(x), round(y))

        self._lift = f["h"] * 4 * t * (1 - t)

        if f.get("fancy"):

            trail = f["trail"]

            trail.append((x, y, self._lift))

            if len(trail) > 4:
                del trail[0]

    def _bounce(self, f, hit):
        """Rebota contra `hit`: vuelve a salir desde donde estaba, hacia
        afuera del solido, con un saltito mas corto."""

        px, py = f.get("pos", (self.rect.centerx, self.rect.centery))

        away = pygame.Vector2(px - hit.centerx, py - hit.centery)

        if away.length() < 0.01:
            away = pygame.Vector2(
                random.uniform(-1, 1), random.uniform(-1, 1)
            )

            if away.length() < 0.01:
                away = pygame.Vector2(0, 1)

        away = away.normalize()

        dist = random.uniform(9.0, 14.0)

        size = self.rect.w
        dest = (px, py)

        # primero derecho hacia afuera; si ahi hay pared, un poco de costado
        for turn in (0, 40, -40, 80, -80, 130, -130):

            d = away.rotate(turn)
            cand = (px + d.x * dist, py + d.y * dist)

            if _free_spot(cand[0], cand[1], size):
                dest = cand
                break

        f["src"] = (px, py)
        f["dst"] = dest
        f["t"] = 0.0
        f["dur"] = 0.26
        f["h"] = 7.0
        f["bounces"] = f.get("bounces", 0) + 1
        f["fancy"] = False
        f["toss"] = True
        f["trail"] = []
        f["pos"] = (px, py)

        self.rect.center = (round(px), round(py))

        try:
            audio.play("hit_wood", 0.55)
        except Exception:
            pass

    def is_near(self, player):

        # lo que sale de la sombra lo levanta el iman solo: no se puede
        # agarrar a mano mientras viene volando
        if (
            self.fly is not None
            or is_vanishing(self)
            or getattr(self, "_sh_t", None) is not None
        ):
            return False

        return super().is_near(player)

    def _draw_toss(self, screen, camera, f):
        """Item soltado en el aire: arco, vueltas suaves y sombra en el piso."""

        sprite = self._get_sprite(camera.zoom)

        t = f["t"]
        zoom = camera.zoom

        k = min(1.0, self._lift / 14.0)

        sw = max(4, int(sprite.get_width() * (0.62 - 0.22 * k)))
        shadow = pygame.Surface((sw, max(2, sw // 3)), pygame.SRCALPHA)

        pygame.draw.ellipse(
            shadow, (0, 0, 0, int(95 - 45 * k)), shadow.get_rect()
        )

        ground = camera.apply(self.rect)

        screen.blit(
            shadow,
            shadow.get_rect(center=(
                ground.centerx,
                ground.centery + int(sprite.get_height() * 0.30)
            ))
        )

        pop = 1.0 + 0.14 * math.sin(math.pi * t)

        w = max(2, int(sprite.get_width() * pop))
        h = max(2, int(sprite.get_height() * pop))

        spr = pygame.transform.smoothscale(sprite, (w, h))

        angle = f["spin"] * 0.55 * (1.0 - (1.0 - t) ** 2.0)

        spr = pygame.transform.rotozoom(spr, angle, 1.0)

        screen.blit(
            spr,
            spr.get_rect(center=(
                ground.centerx,
                ground.centery - int(self._lift * zoom)
            ))
        )

    def _draw_fancy_flight(self, screen, camera, f):

        sprite = self._get_sprite(camera.zoom)

        t = f["t"]
        zoom = camera.zoom

        # sombra en el piso: mas chica y clara cuanto mas alto vuela
        lift_w = self._lift
        sw = max(4, int(sprite.get_width() * (0.55 - 0.18 * min(1.0, lift_w / 22.0))))
        sh = max(2, sw // 3)

        shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)

        pygame.draw.ellipse(
            shadow,
            (0, 0, 0, int(95 - 40 * min(1.0, lift_w / 22.0))),
            shadow.get_rect()
        )

        ground = camera.apply(self.rect)

        screen.blit(
            shadow,
            shadow.get_rect(center=(ground.centerx, ground.centery + int(sprite.get_height() * 0.28)))
        )

        # tamano: nace chiquito en la boca, "explota" al salir y se asienta
        pop = 0.45 + 0.55 * min(1.0, t * 6.0)
        pop += 0.22 * math.sin(math.pi * min(1.0, t * 1.4))

        angle = f["spin"] * (1.0 - (1.0 - t) ** 2.0)

        w = max(2, int(sprite.get_width() * pop))
        h = max(2, int(sprite.get_height() * pop))

        spr = pygame.transform.smoothscale(sprite, (w, h))

        spr = pygame.transform.rotozoom(spr, angle, 1.0)

        # estela: copias que se van borrando
        trail = f["trail"]

        for i, (tx, ty, tl) in enumerate(trail[:-1]):

            k = (i + 1) / max(1, len(trail))

            ghost = spr.copy()
            ghost.set_alpha(int(150 * k * k))

            gpos = camera.apply(
                pygame.Rect(int(tx) - 1, int(ty) - 1, 2, 2)
            ).center

            screen.blit(
                ghost,
                ghost.get_rect(center=(gpos[0], gpos[1] - int(tl * zoom)))
            )

        dest = camera.apply(self.rect)

        screen.blit(
            spr,
            spr.get_rect(
                center=(dest.centerx, dest.centery - int(self._lift * zoom))
            )
        )

    def _draw_homing(self, screen, camera):

        """Item que vuela hacia el jugador tirado por el iman: gira y tiene
        su sombra en el piso, que se achica cuanto mas alto va."""

        sprite = self._get_sprite(camera.zoom)

        lift = self._lift
        k = min(1.0, lift / 14.0)

        sw = max(4, int(sprite.get_width() * (0.6 - 0.25 * k)))

        shadow = pygame.Surface((sw, max(2, sw // 3)), pygame.SRCALPHA)

        pygame.draw.ellipse(
            shadow, (0, 0, 0, int(90 - 40 * k)), shadow.get_rect()
        )

        ground = camera.apply(self.rect)

        screen.blit(
            shadow,
            shadow.get_rect(center=(
                ground.centerx,
                ground.centery + int(sprite.get_height() * 0.3)
            ))
        )

        spr = pygame.transform.rotozoom(
            sprite, getattr(self, "_sh_ang", 0.0), 1.0
        )

        screen.blit(
            spr,
            spr.get_rect(center=(
                ground.centerx,
                ground.centery - int(lift * camera.zoom)
            ))
        )

    def _draw_vanish(self, screen, camera):

        k = 1.0 - max(0.0, self.vanish_t) / GROUND_FADE

        sprite = self._get_sprite(camera.zoom)

        grow = 1.0 + 0.45 * k

        w = max(2, int(sprite.get_width() * grow))
        h = max(2, int(sprite.get_height() * grow))

        spr = pygame.transform.smoothscale(sprite, (w, h))
        spr.set_alpha(int(255 * (1.0 - k) ** 1.5))

        dest = camera.apply(self.rect)

        rise = int(10 * k * camera.zoom)

        screen.blit(
            spr, spr.get_rect(center=(dest.centerx, dest.centery - rise))
        )

    def _skugga_fx(self, screen, camera, dest):
        """Skugga quieta en el piso: tiembla y suelta particulas negras que
        suben y se desvanecen. Devuelve el rect ya movido por el temblor."""

        t = pygame.time.get_ticks() / 1000.0

        seed = getattr(self, "_sk_seed", None)

        if seed is None:
            seed = self._sk_seed = random.uniform(0.0, 6.28)

        z = camera.zoom

        # temblor: saltitos rapidos (no suave) para que se sienta nerviosa
        step = int(t * SKUGGA_SHAKE_HZ * 2)
        rng = random.Random(step * 7919 + int(seed * 1000))
        dx = rng.uniform(-1.0, 1.0) * SKUGGA_SHAKE * z
        dy = rng.uniform(-1.0, 1.0) * SKUGGA_SHAKE * z * 0.7

        moved = dest.move(round(dx), round(dy))

        # particulas (detras del dibujo)
        n = SKUGGA_PARTICLES

        for k in range(n):

            ph = (t / SKUGGA_CYCLE + k / n + seed) % 1.0

            ang = k * 2.399 + seed

            x = moved.centerx + math.cos(ang) * 6.0 * z \
                + math.sin(ph * 6.0 + k) * 2.5 * z
            y = moved.centery + 3.0 * z - ph * SKUGGA_RISE * z

            radius = max(1, int((2.8 * (1.0 - ph) + 0.8) * z))
            alpha = int(215 * (1.0 - ph) ** 0.8)

            dot = _skugga_dot(radius, alpha)

            screen.blit(dot, dot.get_rect(center=(int(x), int(y))))

        return moved

    def draw(self, screen, camera):

        f = self.fly

        if f is not None and f["delay"] > 0:
            return

        if f is None and getattr(self, "_sh_t", None) is not None:
            self._draw_homing(screen, camera)
            return

        if is_vanishing(self):
            self._draw_vanish(screen, camera)
            return

        if f is None and _blink_hidden(self):
            return

        if f is not None and f.get("fancy"):
            self._draw_fancy_flight(screen, camera, f)
            return

        if f is not None and f.get("toss") and "spin" in f:
            self._draw_toss(screen, camera, f)
            return

        sprite = self._get_sprite(camera.zoom)

        dest = camera.apply(self.rect)

        lift_w = self._lift

        land = getattr(self, "_land_ms", None)

        squash = 0.0

        if land is not None and f is None:

            b = (pygame.time.get_ticks() - land) / 1000.0

            if b < 0.55:

                fade = 1 - b / 0.55

                amp = getattr(self, "_land_amp", 7.0)
                lift_w = amp * abs(math.sin(b * math.pi * 3.0)) * fade

                if getattr(self, "_land_fancy", False):
                    # se aplasta cada vez que toca el piso
                    squash = (1.0 - abs(math.sin(b * math.pi * 3.0))) * fade * 0.28

            else:
                self._land_ms = None

        if (
            getattr(self, "item_id", None) == SKUGGA_ID
            and f is None
            and getattr(self, "_land_ms", None) is None
        ):
            dest = self._skugga_fx(screen, camera, dest)

        lift = int(lift_w * camera.zoom)

        if squash > 0.01:

            w = int(sprite.get_width() * (1.0 + squash))
            h = int(sprite.get_height() * (1.0 - squash))

            sprite = pygame.transform.smoothscale(sprite, (max(2, w), max(2, h)))

            # el borde de abajo no se mueve
            bottom = dest.centery + self._get_sprite(camera.zoom).get_height() // 2

            screen.blit(
                sprite,
                sprite.get_rect(midbottom=(dest.centerx, bottom - lift))
            )

            return

        screen.blit(
            sprite,
            sprite.get_rect(center=(dest.centerx, dest.centery - lift))
        )


class LightItem(MatchItem):

    def __init__(self, kind, x, y, life=1.0):

        if kind == "vela":
            self.WORLD_SIZE = 16
        elif kind == "antorcha":
            self.WORLD_SIZE = 20

        super().__init__(x, y)

        self.kind = kind
        self.life = float(life)

        self.fly = None
        self._lift = 0.0

        if kind != "fosforo":

            icon = load_icon(kind)

            if icon is not None:
                self.original = icon

    INTERACT_DISTANCE = 24

    start_fly = WorldItem.start_fly
    update_fly = WorldItem.update_fly
    _draw_fancy_flight = WorldItem._draw_fancy_flight
    _draw_toss = WorldItem._draw_toss
    _bounce = WorldItem._bounce
    draw = WorldItem.draw
    _draw_vanish = WorldItem._draw_vanish

    def is_near(self, player):

        if self.fly is not None or is_vanishing(self):
            return False

        return super().is_near(player)

    @property
    def light_radius(self):

        return light_stats(self.kind)["radio_suelo"]


COIN_SPAWN_IDS = ("moneda", "moneda_5", "moneda_10")


def coin_id_for(value):
    """Que moneda se dibuja segun cuanto vale: dorada 1, azul 5, roja 10."""

    if value >= 10:
        return "moneda_10"

    if value >= 5:
        return "moneda_5"

    return "moneda"


def split_coins(total, max_items=None):
    """Reparte un total de monedas en pocas monedas grandes.

    En vez de soltar 30 monedas doradas suelta 3 rojas (10 cada una). Asi no
    se llena el piso. Devuelve la lista de valores, uno por moneda.
    """

    total = max(0, int(total))

    reds, rest = divmod(total, 10)
    blues, golds = divmod(rest, 5)

    values = [10] * reds + [5] * blues + [1] * golds

    if max_items and len(values) > max_items:

        base, extra = divmod(total, max_items)

        values = [base + (1 if n < extra else 0) for n in range(max_items)]

    return values


def make_spawn_items(zones, defs, collision_map, seed, collected):

    rng = random.Random(seed)

    items = []

    for zone in zones:

        item_id = zone.get("item")

        if item_id not in defs and item_id not in COIN_SPAWN_IDS:

            print(
                f"[items] La zona '{zone.get('id')}' usa '{item_id}', "
                "que no esta en data/items.json"
            )

            continue

        if "pos" in zone:

            spawn_id = f"{zone.get('id', item_id)}#0"

            if spawn_id not in collected:

                px, py = zone["pos"]

                items.append(WorldItem(item_id, px, py, spawn_id))

            continue

        try:
            x, y, w, h = zone["zona"]
        except (KeyError, TypeError, ValueError):
            continue

        for n in range(int(zone.get("cantidad", 1))):

            spawn_id = f"{zone.get('id', item_id)}#{n}"

            pos = None

            for _ in range(40):

                px = rng.randint(int(x), int(x + w))
                py = rng.randint(int(y), int(y + h))

                if collision_map.point_is_walkable(px, py):
                    pos = (px, py)
                    break

            if pos is None or spawn_id in collected:
                continue

            items.append(WorldItem(item_id, pos[0], pos[1], spawn_id))

    return items