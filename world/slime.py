import math
import random
from pathlib import Path

import pygame

from world.reloj_cera import CLOCK_CENTER

from core.achievements import achievements
from core.audio_manager import audio
from world.items import WorldItem, coin_id_for, split_coins
from world.zones import ZONES
from world import slime_mask
from world import map2_intro

COMBAT_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "combate"
)

DRAW_SIZE = 18
HITBOX = (14, 14)
HP = 4

WALK_SPEED = 24
# Rojos (rebote / enojado) con poca vida: no quieren morir. Se alejan del
# jugador y no vuelven a pelear; solo si los acorralas se defienden.
SCARED_RADIUS = 150     # si el jugador esta mas cerca que esto, siguen huyendo
SCARED_FLEE_TIME = 1.4  # cuanto corren cada vez que el jugador se les acerca
CORNER_DIST = 48        # acorralado y con el jugador a esta distancia: embiste
FLEE_SPEED = 86
FLEE_TIME = 3.0
FLEE_PROBE = 12
FLEE_OFFSETS = (0, 40, 80, 120, 160)

WALK_CYCLE = 0.75
FLEE_CYCLE = 0.45
IDLE_CYCLE = 1.8

WALK_AIR = (0.37, 0.75)
FLEE_AIR = (0.33, 0.83)

HOPS = (1, 3)
HOP_TURN = 70
REST_TIME = (0.9, 2.4)

LIFE_TIME = (120.0, 200.0)
KEEP_DISTANCE = 160

# mas slimes: revisa para spawnear mas seguido y caben mas por zona
CHECK_INTERVAL = 5.0
FIRST_CHECK = (2.0, 4.0)
MIN_SPAWN_DIST = 90
SPAWN_TRIES = 40

ZONE_CHANCE = {
    "central": 0.8,
    "cofres": 0.9,
}

# tope por zona (cuenta cada slime, no cada manada: una manada tiene hasta 4)
MAX_PER_ZONE = 6

# Zonas donde NUNCA hay slimes (mapa 1): la tienda y su entrada. No nacen
# ahi, no entran caminando y las manadas no la eligen de destino.
NO_SLIME_ZONES = ("tienda",)
NO_SLIME_MARGIN = 30   # cuanto se agranda la zona para cubrir la entrada

# Mapa 2: no hay zonas, los slimes aparecen solo en el piso gris oscuro
# del mapa (ver world/slime_mask.py).
MAP2_NAME = "mapa2"
# en el mapa 2 la camara tiene menos zoom (3 contra 4 del mapa 1): los 3
# slimes principales se agrandan en esa proporcion para verse IGUAL de
# grandes en pantalla que en el mapa 1.
# Los rojos tienen su propio "size" en VARIANTS: el rojo claro (enojado) es
# mas grande que el rojo oscuro (rebote), y ninguno es mas chico que los 3
# principales (que en el mapa 2 miden 1 * 4/3 = 1.33).
MAP2_MAIN_VARIANTS = ("normal", "dorado", "brillante")
MAP2_SIZE_MULT = 4 / 3
# mapa 2: el mapa ya viene poblado y los slimes nacen SIEMPRE fuera de la
# camara, un poco mas alla del borde, para que cuando llegues ya esten ahi.
# Alrededor de la camara hay una "zona poblada" (la camara + MAP2_ACTIVE_MARGIN
# por cada lado) y se rellena rapido mientras avanzas; los que quedan muy atras
# desaparecen para que no ocupen el tope.
MAP2_CHECK_INTERVAL = 0.25    # cada cuanto revisa si falta gente
MAP2_GROUPS_PER_CHECK = 2     # manadas nuevas por revision
MAP2_FIRST_FILL = 14          # manadas que se crean de golpe al entrar al mapa
MAP2_MAX = 48                 # tope de seguridad: todos los slimes vivos del mapa
MAP2_HIDE_MARGIN = 70         # nunca nace a menos de esto del borde de la camara
MAP2_ACTIVE_MARGIN = 0.62     # zona poblada: la camara + esto por cada lado (anchos de pantalla)
MAP2_KEEP_MARGIN = 0.85       # mas lejos que esto (y sin verse) desaparecen (anchos de pantalla)
MAP2_SPACING = 0.65           # separacion minima entre manadas, en anchos de pantalla
                              # (menos = mas slimes por pantalla; mas = mas espaciados).
                              # Va con la pantalla: en cualquier resolucion se ven parecidos.
MAP2_SPAWN_TRIES = 80         # puntos que prueba por manada antes de rendirse
NO_SPAWN_MASK = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "region_01"
    / "mapa2_sin_slimes.png"
)

NO_SLIME_RECTS = [
    z.rect.inflate(NO_SLIME_MARGIN * 2, NO_SLIME_MARGIN * 2)
    for z in ZONES
    if z.id in NO_SLIME_ZONES
]


# Mapa 2: el cuarto de la tienda del Farolero (con su puerta) tampoco
# tiene slimes.
NO_SLIME_RECTS_MAP2 = [
    pygame.Rect(*map2_intro.RESCUE_ROOM).inflate(
        NO_SLIME_MARGIN * 2, NO_SLIME_MARGIN * 2
    )
]


# El tunel por donde se pasa al mapa 2 tampoco tiene slimes (a los dos lados).
# Mapa 1: el pasillo de la puerta final hasta la salida de arriba.
# Mapa 2: el pasillo de abajo a la izquierda donde apareces.
NO_SLIME_RECTS.append(
    pygame.Rect(1524, 0, 180, 170).inflate(NO_SLIME_MARGIN * 2, NO_SLIME_MARGIN * 2)
)
NO_SLIME_RECTS_MAP2.append(
    pygame.Rect(80, 1380, 92, 220).inflate(NO_SLIME_MARGIN * 2, NO_SLIME_MARGIN * 2)
)


def hits_no_slime_zone(rect, map2=False):
    """True si `rect` toca una zona sin slimes (la tienda de cada mapa)."""

    rects = NO_SLIME_RECTS_MAP2 if map2 else NO_SLIME_RECTS

    return any(r.colliderect(rect) for r in rects)


def _map2_allowed(x, y):
    """Piso donde pueden aparecer slimes en el mapa 2 (sin el cuarto de la
    tienda)."""

    if not slime_mask.is_allowed(x, y):
        return False

    return not hits_no_slime_zone(
        pygame.Rect(int(x) - 8, int(y) - 8, 16, 16), map2=True
    )


HUD_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "hud"
)

# Variantes. "art" = prefijo de los strips opcionales en assets/maps/combate
# (<art>_idle.png, <art>_anim.png, <art>_correr.png, <art>_golpe.png).
# Si no existen, se usa la imagen "sprite" de assets/maps/hud animada
# con squash/stretch a partir de las animaciones del slime base.
# flee_mult: multiplicador de velocidad al correr; chops/coins: drops.
VARIANTS = {
    "normal": dict(
        art=None, sprite=None, weight=55,
        hp=4, flee_mult=1.35, walk_mult=1.15, flee_time=4.0,
        chops=2, coins=10, herd=True,
    ),
    "dorado": dict(
        art="slime2", sprite="slime2.png", weight=30,
        hp=4, flee_mult=1.7, walk_mult=1.3, flee_time=4.5,
        chops=3, coins=18, herd=True,
    ),
    "brillante": dict(
        art="slime3", sprite="slime3.png", weight=5,
        hp=5, flee_mult=2.1, walk_mult=1.5, flee_time=5.0,
        chops=9, coins=30, glow=True, herd=True, solo=True,
    ),
    # Contraatacan: son tranquilos hasta que los golpeas. Ahi se enojan, te
    # persiguen (chase_mult) y te embisten una y otra vez (cada "aggro_cd"
    # segundos) hasta que te quedas sin luz o te alejas mucho (aggro * 2).
    # Con poca vida (low_hp) sí huyen.
    # attack = cuanta vida le sacan al jugador de golpe (1.0 = toda).
    "rebote": dict(
        art="resorte", sprite=None, weight=28, maps=(MAP2_NAME,),
        herd=True,
        hp=8, low_hp=3, flee_mult=1.4, walk_mult=1.1, flee_time=4.0,
        chops=2, coins=14, size=1.6,
        elastic=(1, 4), crystals=(1, 2),
        counter=True, windup=0.3, lunge_speed=230.0,
        lunge_time=0.5, recover=0.4, attack=0.35,
        aggro=150, aggro_cd=1.6, chase_mult=2.2,
    ),
    "enojado": dict(
        art="pimenton", sprite=None, weight=12, maps=(MAP2_NAME,),
        herd=True,
        hp=14, low_hp=5, flee_mult=1.6, walk_mult=1.2, flee_time=5.0,
        chops=6, coins=36, size=2.0,
        elastic=(1, 4), crystals=(1, 2),
        counter=True, windup=0.22, lunge_speed=320.0,
        lunge_time=0.55, recover=0.25, attack=0.6,
        aggro=210, aggro_cd=1.0, chase_mult=2.8,
    ),
}

# Clave de cada variante en la enciclopedia.
CODEX_KEYS = {
    "normal": "slime",
    "dorado": "slime2",
    "brillante": "slime3",
    "rebote": "slime4",
    "enojado": "slime5",
}

# ---- manada (solo los 3 slimes principales) ----------------------------
# Viven en grupos: pastan juntos, viajan juntos a un lugar y se quedan ahi
# un rato. Te miran cuando pasas cerca y, si les pegas a uno, todos huyen.
HERD_SIZES = (2, 3, 3, 4)       # integrantes por manada (el brillante va solo)
HERD_SPREAD = (14, 34)          # distancia al lider al nacer
HERD_RADIUS = 55                # cuanto se alejan del centro mientras pastan
HERD_GRAZE_TIME = (6.0, 12.0)   # tiempo de pastar antes de viajar
HERD_TRAVEL_MAX = 18.0          # tope de un viaje
HERD_ARRIVE = 45                # llega cuando el centro esta a esta distancia
HERD_TRAVEL_DIST = (110, 300)   # que tan lejos queda el proximo lugar (mapa 2)
HERD_HURRY = 1.5                # velocidad extra para no quedarse atras
HERD_PANIC_TIME = 2.5

LOOK_RANGE = 150                # a esta distancia te mira (se da vuelta)
WATCH_TIME = (1.5, 3.5)         # cuanto te queda mirando
WATCH_COOLDOWN = (5.0, 11.0)
SHY_DISTANCE = 42               # si te acercas tanto, da un paso atras

# Distancia (en pixeles del mundo) a la que el jugador "ve" al slime.
DISCOVER_DISTANCE = 120

COIN_DROPS = 10
COIN_DELAY = 0.025
SCATTER_MIN = 12
SCATTER_MAX = 44


def _load_image(path):

    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, FileNotFoundError, OSError):
        return None


def _load_strip(path):

    sheet = _load_image(path)

    if sheet is None or sheet.get_height() <= 0:
        return []

    fw = sheet.get_height()

    return [
        sheet.subsurface((i * fw, 0, fw, fw)).copy()
        for i in range(max(1, sheet.get_width() // fw))
    ]


def _placeholder(step=0, scared=False):

    surf = pygame.Surface((64, 64), pygame.SRCALPHA)

    squash = (0, 5, 0, -5)[step % 4]

    width = 44 + squash
    height = 34 - squash

    body = pygame.Rect(0, 0, width, height)
    body.midbottom = (32, 56)

    dark = (40, 120, 60)
    mid = (90, 205, 110)
    light = (170, 240, 175)

    pygame.draw.ellipse(surf, mid, body)
    pygame.draw.ellipse(surf, dark, body, 3)

    shine = pygame.Rect(0, 0, 10, 6)
    shine.topleft = (body.x + 9, body.y + 6)

    pygame.draw.ellipse(surf, light, shine)

    eye = 5 if scared else 4

    for ex in (body.centerx - 8, body.centerx + 8):
        pygame.draw.circle(surf, (255, 255, 255), (ex, body.centery - 2), eye + 2)
        pygame.draw.circle(surf, (20, 40, 25), (ex, body.centery - 2), eye)

    if scared:
        pygame.draw.ellipse(
            surf,
            (20, 40, 25),
            (body.centerx - 4, body.centery + 7, 8, 7)
        )
    else:
        pygame.draw.arc(
            surf,
            (20, 40, 25),
            (body.centerx - 6, body.centery + 2, 12, 8),
            math.pi,
            math.tau,
            2
        )

    return surf


_glow_cache = {}


def _glow(size):
    """Halo verdoso radial (cacheado por tamaño). Se pinta con alpha que pulsa."""

    if size not in _glow_cache:

        w, h = size
        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        cx, cy = w / 2, h / 2

        for r in range(int(min(w, h) / 2), 0, -1):

            t = r / (min(w, h) / 2)

            alpha = int(170 * (1 - t) ** 1.6)

            pygame.draw.circle(
                surf, (120, 255, 170, alpha), (int(cx), int(cy)), r
            )

        _glow_cache[size] = surf

    return _glow_cache[size]


_shadow_cache = {}


def _shadow(size):

    if size not in _shadow_cache:

        surf = pygame.Surface(size, pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (0, 0, 0, 90), surf.get_rect())

        _shadow_cache[size] = surf

    return _shadow_cache[size]


def _restyle(frames, base_ref, sprite):
    """Anima `sprite` (una sola imagen) copiando el squash/stretch de los
    frames del slime base. Cada frame se alinea por la base del cuerpo."""

    ref = base_ref.get_bounding_rect()
    crop_rect = sprite.get_bounding_rect()

    if ref.width <= 0 or ref.height <= 0 or crop_rect.width <= 0:
        return [sprite.copy() for _ in frames]

    crop = sprite.subsurface(crop_rect).copy()

    out = []

    for f in frames:

        box = f.get_bounding_rect()

        w = max(1, round(crop_rect.width * box.width / ref.width))
        h = max(1, round(crop_rect.height * box.height / ref.height))

        surf = pygame.Surface(f.get_size(), pygame.SRCALPHA)

        scaled = pygame.transform.scale(crop, (w, h))

        surf.blit(scaled, scaled.get_rect(midbottom=box.midbottom))

        out.append(surf)

    return out


def _in_fear(collision_map, x, y):
    """True si (x, y) esta dentro de una luz que los slimes evitan."""

    return any(
        math.hypot(x - fx, y - fy) < r
        for fx, fy, r in getattr(collision_map, "fear_zones", ())
    )


class SlimeArt:

    def __init__(self, variant=None):

        cfg = VARIANTS.get(variant or "normal", VARIANTS["normal"])

        self.size = cfg.get("size", 1.0)

        single = (
            _load_strip(COMBAT_DIR / "slime_idle.png")
            or _load_strip(COMBAT_DIR / "slime.png")
        )
        walk = _load_strip(COMBAT_DIR / "slime_anim.png")
        run = _load_strip(COMBAT_DIR / "slime_correr.png")
        hit = _load_image(COMBAT_DIR / "slime_golpe.png")

        self.idle = single or [_placeholder(0)]

        self.walk = walk or [_placeholder(n) for n in range(4)]

        self.run = run or [_placeholder(n, True) for n in range(4)]

        if hit is None:

            hit = self.idle[0].copy()
            hit.fill((170, 170, 170, 0), special_flags=pygame.BLEND_RGB_ADD)

        self.hit = hit

        if cfg["art"] or cfg["sprite"]:
            self._apply_variant(cfg)

        self._zoom = None
        self._scaled = None

    def _apply_variant(self, cfg):

        name = cfg["art"]

        # sin "art" (variantes nuevas) solo se usa el sprite de HUD, animado
        # con el squash del slime base
        if name:

            own_idle = _load_strip(COMBAT_DIR / f"{name}_idle.png")
            own_walk = _load_strip(COMBAT_DIR / f"{name}_anim.png")
            own_run = _load_strip(COMBAT_DIR / f"{name}_correr.png")
            own_hit = _load_image(COMBAT_DIR / f"{name}_golpe.png")

        else:

            own_idle = own_walk = own_run = own_hit = None

        sprite = _load_image(HUD_DIR / cfg["sprite"]) if cfg["sprite"] else None

        if sprite is not None:

            ref = self.idle[0]

            self.idle = own_idle or _restyle(self.idle, ref, sprite)
            self.walk = own_walk or _restyle(self.walk, ref, sprite)
            self.run = own_run or _restyle(self.run, ref, sprite)

            if not name:
                self.hit = _restyle([self.hit], ref, sprite)[0]

        else:

            self.idle = own_idle or self.idle
            self.walk = own_walk or self.walk
            self.run = own_run or self.run

        if own_hit is not None:
            self.hit = own_hit

    def get(self, zoom, size=None):

        if size is None:
            size = self.size

        key = (zoom, size)

        if self._zoom != key:

            px = max(1, int(DRAW_SIZE * zoom * size))

            def scale(frames):
                return [pygame.transform.scale(f, (px, px)) for f in frames]

            self._scaled = {
                "idle": scale(self.idle),
                "walk": scale(self.walk),
                "run": scale(self.run),
                "hit": scale([self.hit])[0],
            }

            self._zoom = key
            self._flips = {}

        return self._scaled

    def flip(self, sprite):

        cache = getattr(self, "_flips", None)

        if cache is None:
            cache = self._flips = {}

        hit = cache.get(id(sprite))

        if hit is None or hit[0] is not sprite:
            hit = (sprite, pygame.transform.flip(sprite, True, False))
            cache[id(sprite)] = hit

        return hit[1]


def _frame(frames, t, cycle):

    n = len(frames)

    index = int((t % cycle) / cycle * n)

    return frames[min(index, n - 1)]


class Slime:

    def __init__(self, x, y, zone_id=None, variant="normal", scale=1.0):

        cfg = VARIANTS.get(variant, VARIANTS["normal"])

        self.variant = variant if variant in VARIANTS else "normal"
        self.cfg = cfg

        self.walk_speed = WALK_SPEED * cfg["walk_mult"]
        self.flee_speed = FLEE_SPEED * cfg["flee_mult"]
        self.flee_time = cfg["flee_time"]

        self.size = cfg.get("size", 1.0) * scale

        self.rect = pygame.Rect(
            0, 0, round(HITBOX[0] * self.size), round(HITBOX[1] * self.size)
        )
        self.rect.center = (round(x), round(y))

        self.pos = pygame.Vector2(x, y)

        self.zone = zone_id

        self.hp = cfg["hp"]
        self.flash = 0.0

        self.counter = cfg.get("counter", False)
        self.low_hp = cfg.get("low_hp", 0)

        self.chasing = False
        self.provoked = False
        self.lose_t = 0.0
        self.aggro_cd = random.uniform(0.0, 0.6)
        self.player_pos = None
        self.player_lit = True

        self.herd = None
        self.hit_alert = False
        self.facing = random.choice((1, -1))
        self.offset = pygame.Vector2(1, 0).rotate(random.uniform(0, 360)) * (
            random.uniform(8, 28)
        )
        self.hurry = False
        self.keep_heading = False
        self.watch_t = 0.0
        self.watch_cd = random.uniform(2.0, 6.0)

        self.windup_t = 0.0
        self.lunge_t = 0.0
        self.lunge_vec = pygame.Vector2()
        self.attack_done = False
        self.recover_t = 0.0

        self.mode = "rest"
        self.anim_t = random.uniform(0.0, IDLE_CYCLE)
        self.phase_t = random.uniform(*REST_TIME)

        self.heading = pygame.Vector2(1, 0).rotate(random.uniform(0, 360))
        self.hops_left = 0
        self.hop_new = False

        self.flee_t = 0.0
        self.flee_dir = pygame.Vector2(1, 0)
        self.side = random.choice((1, -1))

        self.age = 0.0
        self.life = random.uniform(*LIFE_TIME)

        self.gone = False
        self.dropped = False

        # lo marca el manager en el mapa 2: mientras se ve en pantalla no se va
        self.on_screen = False

    @property
    def dead(self):

        return self.hp <= 0

    @property
    def _flee_cycle(self):

        return FLEE_CYCLE / (1.0 + (self.cfg["flee_mult"] - 1.0) * 0.5)

    @property
    def scared(self):
        """Un rojo con poca vida: quiere sobrevivir, no pelear."""

        return self.counter and 0 < self.hp <= self.low_hp

    @property
    def fleeing(self):

        return self.mode == "flee"

    def take_damage(self, amount):

        self.hp -= amount
        self.flash = 0.15

        # al pegarle a cualquiera de la manada, los demas se asustan (los
        # rojos no: ellos contraatacan, ver Herd.update)
        self.hit_alert = True

        if self.counter and not self.scared:
            self.provoked = True
            self.lose_t = 0.0

        # los que contraatacan no huyen mientras tengan vida: se preparan
        # para embestir. Solo huyen cuando les queda poca vida.
        if self.counter and self.hp > self.low_hp:

            # si ya esta avisando o embistiendo, no reinicia el aviso
            if self.mode not in ("windup", "lunge"):
                self._to_windup()

            return

        if self.counter:
            # con poca vida deja de pelear: se le pasa el enojo y huye
            self.provoked = False
            self.chasing = False

        self.flee_t = self.flee_time

    def bounce_back(self):
        """Lo llama el juego cuando la embestida pega (o choca): rebota."""

        if self.mode == "lunge":
            self._to_recover()

    def _zone_blocked(self, probe):
        """No deja entrar a las zonas sin slimes (la tienda). Si ya esta
        adentro (no deberia), si lo deja moverse para poder salir."""

        map2 = self.zone == MAP2_NAME

        return (
            hits_no_slime_zone(probe, map2)
            and not hits_no_slime_zone(self.rect, map2)
        )

    def _fear_blocked(self, probe, collision_map):
        """True si `probe` se mete (o se hunde mas) en la luz de Ostragar.
        Alejarse siempre se puede."""

        for x, y, r in getattr(collision_map, "fear_zones", ()):

            new = math.hypot(probe.centerx - x, probe.centery - y)

            if new < r and new < math.hypot(self.pos.x - x, self.pos.y - y):
                return True

        return False

    def _leave_fear(self, collision_map):
        """Si la luz lo alcanzo, se va de ahi a saltitos."""

        for x, y, r in getattr(collision_map, "fear_zones", ()):

            away = self.pos - pygame.Vector2(x, y)

            if away.length() >= r or self.mode not in ("rest", "walk", "watch"):
                continue

            if away.length_squared() < 0.01:
                away = pygame.Vector2(1, 0)

            if self.mode != "walk":
                self._to_walk()

            self.heading = away.normalize()
            self.keep_heading = True
            self.hops_left = max(self.hops_left, 2)

    def _npc_blocked(self, probe, collision_map):
        """True si `probe` se mete en un NPC (el viejo): no lo atraviesan.
        Si ya lo estaba tocando, puede salir."""

        for r in getattr(collision_map, "npc_blockers", ()):

            if probe.colliderect(r) and not self.rect.colliderect(r):
                return True

        return False

    def _try_move(self, dx, dy, collision_map):

        moved = False

        if dx:

            probe = self.rect.copy()
            probe.centerx = round(self.pos.x + dx)

            if (
                collision_map.can_move(probe)
                and not self._zone_blocked(probe)
                and not self._npc_blocked(probe, collision_map)
                and not self._fear_blocked(probe, collision_map)
            ):
                self.pos.x += dx
                self.rect = probe
                moved = True

                if abs(dx) > 0.01:
                    self.facing = 1 if dx > 0 else -1

        if dy:

            probe = self.rect.copy()
            probe.centery = round(self.pos.y + dy)

            if (
                collision_map.can_move(probe)
                and not self._zone_blocked(probe)
                and not self._npc_blocked(probe, collision_map)
                and not self._fear_blocked(probe, collision_map)
            ):
                self.pos.y += dy
                self.rect = probe
                moved = True

        return moved

    def _pick_flee(self, away, collision_map):

        for offset in FLEE_OFFSETS:

            for sign in (self.side, -self.side):

                direction = away.rotate(offset * sign)

                probe = self.rect.copy()
                probe.center = (
                    round(self.pos.x + direction.x * FLEE_PROBE),
                    round(self.pos.y + direction.y * FLEE_PROBE),
                )

                if collision_map.can_move(probe):
                    return direction

                if offset == 0:
                    break

        return away

    def _to_rest(self):

        self.mode = "rest"
        self.anim_t = 0.0
        self.phase_t = random.uniform(*REST_TIME)

    def _to_walk(self):

        self.mode = "walk"
        self.anim_t = 0.0
        self.hops_left = random.randint(*HOPS)
        self.hop_new = True
        self.heading = pygame.Vector2(1, 0).rotate(random.uniform(0, 360))

    def _to_flee(self):

        self.mode = "flee"
        self.anim_t = 0.0
        self.hop_new = True

    def _to_windup(self):

        self.mode = "windup"
        self.anim_t = 0.0
        self.windup_t = self.cfg["windup"]

    def _to_lunge(self, player_center):

        self.mode = "lunge"
        self.anim_t = 0.0
        self.lunge_t = self.cfg["lunge_time"]
        self.attack_done = False

        to = pygame.Vector2(player_center) - self.pos

        if to.length_squared() < 0.01:
            to = pygame.Vector2(1, 0)

        self.lunge_vec = to.normalize() * self.cfg["lunge_speed"]

    def _to_recover(self):

        self.mode = "recover"
        self.anim_t = 0.0
        self.recover_t = self.cfg["recover"]

    def _update_windup(self, dt, player_center):

        self.anim_t += dt
        self.windup_t -= dt

        if self.windup_t <= 0:
            self._to_lunge(player_center)

    def _update_lunge(self, dt, collision_map):

        self.anim_t += dt
        self.lunge_t -= dt

        step = self.lunge_vec * dt

        # si choca contra una pared, rebota igual
        if not self._try_move(step.x, step.y, collision_map):
            self._to_recover()

            return

        if self.lunge_t <= 0:
            self._to_recover()

    def _update_recover(self, dt):

        self.anim_t += dt
        self.recover_t -= dt

        if self.recover_t <= 0:
            self._to_rest()

    def _aggro(self, dt, player_center):
        """Los rojos son tranquilos hasta que los golpeas. Enojados te
        persiguen y te embisten; si te quedas sin luz, o te alejas mucho,
        te dejan en paz."""

        rng = self.cfg.get("aggro")

        if not rng:
            return

        self.aggro_cd = max(0.0, self.aggro_cd - dt)

        # con poca vida no pelea: se aleja (ver update) y no vuelve a
        # perseguir, aunque siga "provocado"
        if self.scared:

            self.provoked = False
            self.chasing = False

            return

        if not self.player_lit:

            self.provoked = False
            self.chasing = False

            if self.mode in ("windup", "lunge", "recover"):
                self._to_rest()

            return

        if not self.provoked:
            self.chasing = False
            return

        if self.flee_t > 0:
            self.chasing = False
            return

        if self.mode not in ("rest", "walk"):
            return

        to = pygame.Vector2(player_center) - self.pos
        dist = to.length()

        # si te alejas demasiado un buen rato, se le pasa el enojo
        if dist > rng * 2:

            self.lose_t += dt
            self.chasing = False

            if self.lose_t >= 5.0:
                self.provoked = False

            return

        self.lose_t = 0.0
        self.chasing = True

        reach = self.cfg["lunge_speed"] * self.cfg["lunge_time"] * 0.85

        if dist <= reach and self.aggro_cd <= 0:
            self.aggro_cd = self.cfg["aggro_cd"]
            self._to_windup()
            return

        # sin descanso largo: sigue acercandose
        if self.mode == "rest":
            self.phase_t = min(self.phase_t, 0.15)

    def _herd_goal(self):
        """Hacia donde tiene que ir este integrante de la manada (o None si
        esta bien donde esta)."""

        herd = self.herd

        if herd is None:
            return None

        if herd.state == "travel" and herd.dest is not None:

            goal = herd.dest + self.offset

            if (goal - self.pos).length() > 10:
                return goal

            return None

        if (herd.center - self.pos).length() > HERD_RADIUS:
            return herd.center + self.offset * 0.5

        return None

    def _think(self, dt, player_center):
        """Cosas de manada: mirar al jugador, curiosear y no alejarse del
        grupo."""

        self.watch_cd = max(0.0, self.watch_cd - dt)

        if self.flee_t > 0 or self.mode not in ("rest", "walk"):
            return

        # un rojo provocado esta en lo suyo (perseguir y embestir)
        if self.provoked or self.chasing:
            return

        herd = self.herd

        grazing = herd is None or herd.state == "graze"

        to = pygame.Vector2(player_center) - self.pos

        dist = to.length()

        if self.mode == "rest":

            # te mira mientras esta quieto
            if dist <= LOOK_RANGE and abs(to.x) > 1:
                self.facing = 1 if to.x > 0 else -1

            if (
                grazing
                and dist <= LOOK_RANGE
                and self.watch_cd <= 0
            ):
                self._to_watch()
                return

            # que no se quede atras de la manada
            if self._herd_goal() is not None:
                self.phase_t = min(self.phase_t, 0.2)

    def _to_watch(self):

        self.mode = "watch"
        self.anim_t = 0.0
        self.watch_t = random.uniform(*WATCH_TIME)

    def _update_watch(self, dt, player_center):

        self.anim_t += dt
        self.watch_t -= dt

        to = pygame.Vector2(player_center) - self.pos

        if abs(to.x) > 1:
            self.facing = 1 if to.x > 0 else -1

        # si te acercas demasiado, retrocede un par de saltitos
        if to.length() < SHY_DISTANCE:

            away = -to if to.length_squared() > 0.01 else pygame.Vector2(1, 0)

            self.watch_cd = random.uniform(*WATCH_COOLDOWN)
            self._to_walk()
            self.heading = away.normalize().rotate(random.uniform(-25, 25))
            self.hops_left = 2
            self.keep_heading = True

            return

        if self.watch_t <= 0 or to.length() > LOOK_RANGE * 1.4:

            self.watch_cd = random.uniform(*WATCH_COOLDOWN)
            self._to_rest()

    def _update_rest(self, dt):

        self.anim_t += dt
        self.phase_t -= dt

        if self.phase_t <= 0:
            self._to_walk()

    def _update_walk(self, dt, collision_map):

        self.anim_t += dt

        if self.hop_new:

            self.hop_new = False

            to_player = (
                pygame.Vector2(self.player_pos) - self.pos
                if self.chasing and self.player_pos is not None
                else None
            )

            self.hurry = False

            if self.keep_heading:

                self.keep_heading = False

            elif to_player is not None and to_player.length_squared() > 0.01:

                # persigue al jugador con un poco de desvio
                self.heading = to_player.normalize().rotate(
                    random.uniform(-20, 20)
                )

            else:

                goal = self._herd_goal()

                if goal is not None and (goal - self.pos).length_squared() > 1:

                    self.heading = (goal - self.pos).normalize().rotate(
                        random.uniform(-25, 25)
                    )

                    self.hurry = (goal - self.pos).length() > 40

                else:

                    self.heading = self.heading.rotate(
                        random.uniform(-HOP_TURN, HOP_TURN)
                    )

        phase = self.anim_t / WALK_CYCLE

        if WALK_AIR[0] <= phase < WALK_AIR[1]:

            speed = self.walk_speed / (WALK_AIR[1] - WALK_AIR[0])

            if self.chasing:
                speed *= self.cfg.get("chase_mult", 1.0)
            elif self.hurry:
                speed *= HERD_HURRY

            step = self.heading * speed * dt

            if not self._try_move(step.x, step.y, collision_map):

                self.heading = self.heading.rotate(
                    random.uniform(120, 240)
                )

        if self.anim_t >= WALK_CYCLE:

            self.anim_t -= WALK_CYCLE
            self.hops_left -= 1

            if self.hops_left <= 0:
                self._to_rest()
            else:
                self.hop_new = True

    def _update_flee(self, dt, player_center, collision_map):

        self.anim_t += dt

        if self.hop_new:

            self.hop_new = False

            away = self.pos - pygame.Vector2(player_center)

            if away.length_squared() < 0.01:
                away = pygame.Vector2(1, 0).rotate(random.uniform(0, 360))
            else:
                away = away.normalize()

            self.flee_dir = self._pick_flee(away, collision_map)

        cycle = self._flee_cycle

        phase = self.anim_t / cycle

        if FLEE_AIR[0] <= phase < FLEE_AIR[1]:

            speed = self.flee_speed / (FLEE_AIR[1] - FLEE_AIR[0])

            step = self.flee_dir * speed * dt

            if not self._try_move(step.x, step.y, collision_map):

                self.side = -self.side
                self.hop_new = True

                # acorralado (no puede seguir huyendo) y el jugador encima:
                # se defiende embistiendo
                if (
                    self.scared
                    and self.aggro_cd <= 0
                    and self.player_pos is not None
                    and pygame.Vector2(self.player_pos).distance_to(self.pos)
                    <= CORNER_DIST
                ):
                    self.aggro_cd = self.cfg["aggro_cd"] * 1.5
                    self.flee_t = 0.0
                    self._to_windup()

                    return

        if self.anim_t >= cycle:

            self.anim_t -= cycle

            if self.flee_t <= 0:
                self._to_rest()
            else:
                self.hop_new = True

    def update(self, dt, player_center, collision_map):

        self.age += dt

        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)

        if self.age >= self.life and self.mode == "rest":

            far = (
                pygame.Vector2(player_center).distance_to(self.pos)
                > KEEP_DISTANCE
            )

            if far and not self.on_screen:
                self.gone = True
                return

        self.player_pos = player_center

        # un rojo con poca vida se mantiene lejos del jugador
        if (
            self.scared
            and self.flee_t <= 0
            and self.mode in ("rest", "walk", "watch", "flee")
            and pygame.Vector2(player_center).distance_to(self.pos)
            <= SCARED_RADIUS
        ):
            self.flee_t = SCARED_FLEE_TIME

        if self.flee_t > 0:

            self.flee_t = max(0.0, self.flee_t - dt)

            if self.mode != "flee":
                self._to_flee()

        self._aggro(dt, player_center)

        if self.cfg.get("herd"):
            self._think(dt, player_center)

        self._leave_fear(collision_map)

        if self.mode == "flee":
            self._update_flee(dt, player_center, collision_map)

        elif self.mode == "watch":
            self._update_watch(dt, player_center)

        elif self.mode == "windup":
            self._update_windup(dt, player_center)

        elif self.mode == "lunge":
            self._update_lunge(dt, collision_map)

        elif self.mode == "recover":
            self._update_recover(dt)

        elif self.mode == "walk":
            self._update_walk(dt, collision_map)

        else:
            self._update_rest(dt)

    def draw(self, screen, camera, art):

        frames = art.get(camera.zoom, self.size)

        if self.flash > 0:
            sprite = frames["hit"]

        elif self.mode == "windup":
            # aviso: parpadea entre el golpe y el normal
            if int(self.anim_t * 10) % 2 == 0:
                sprite = frames["hit"]
            else:
                sprite = frames["idle"][0]

        elif self.mode == "lunge":
            sprite = _frame(frames["run"], self.anim_t, FLEE_CYCLE)

        elif self.mode == "flee":
            sprite = _frame(frames["run"], self.anim_t, self._flee_cycle)

        elif self.mode == "walk":
            sprite = _frame(frames["walk"], self.anim_t, WALK_CYCLE)

        else:
            sprite = _frame(frames["idle"], self.anim_t, IDLE_CYCLE)

        # los 3 principales miran hacia donde van o hacia ti (sus ojos estan
        # corridos a la derecha en el dibujo, asi que mirar a la izquierda
        # es darlos vuelta)
        if self.cfg.get("herd") and self.facing < 0:
            sprite = art.flip(sprite)

        dest = camera.apply(self.rect)

        if self.cfg.get("glow"):

            pulse = 0.5 + 0.5 * math.sin(self.anim_t * 4.0)

            gw = max(8, int(dest.width * 2.2))
            gh = max(8, int(dest.height * 2.2))

            halo = _glow((gw, gh)).copy()
            halo.set_alpha(int(80 + 70 * pulse))

            screen.blit(
                halo,
                halo.get_rect(center=(dest.centerx, dest.centery))
            )

        shadow = _shadow(
            (max(2, int(dest.width * 1.3)), max(2, int(dest.height * 0.5)))
        )

        screen.blit(
            shadow,
            shadow.get_rect(center=(dest.centerx, dest.bottom))
        )

        screen.blit(
            sprite,
            sprite.get_rect(
                midbottom=(
                    dest.centerx,
                    dest.bottom + int(3 * camera.zoom)
                )
            )
        )


class Herd:
    """Una manada de slimes: pastan juntos, eligen un lugar, viajan juntos y
    se quedan ahi un rato. Si le pegas a uno, todos huyen."""

    def __init__(self, zone_id, members):

        self.zone = zone_id
        self.members = list(members)

        self.state = "graze"
        self.timer = random.uniform(2.0, 6.0)
        self.travel_t = 0.0
        self.dest = None

        self.center = pygame.Vector2(self.members[0].pos)

        for m in self.members:
            m.herd = self

    def update(self, dt, manager, game):

        # si le pegan a uno (aunque muera de ese golpe), los demas se asustan
        alert = any(m.hit_alert for m in self.members)

        self.members = [m for m in self.members if not m.dead and not m.gone]

        if not self.members:
            return False

        cx = sum(m.pos.x for m in self.members) / len(self.members)
        cy = sum(m.pos.y for m in self.members) / len(self.members)

        self.center = pygame.Vector2(cx, cy)

        if alert:

            for m in self.members:

                if not m.hit_alert:

                    if m.counter:
                        # los rojos no se asustan: defienden a la manada
                        # (salvo los que ya estan heridos de gravedad)
                        if not m.scared:
                            m.provoked = True
                            m.lose_t = 0.0

                    elif m.flee_t <= 0:
                        m.flee_t = HERD_PANIC_TIME

                m.hit_alert = False

            self.state = "graze"
            self.dest = None
            self.timer = random.uniform(*HERD_GRAZE_TIME)

        self._separate(dt, game.collision_map)

        if self.state == "graze":

            self.timer -= dt

            if self.timer <= 0:

                dest = manager.pick_destination(game, self)

                if dest is None:
                    self.timer = random.uniform(3.0, 6.0)
                else:
                    self.dest = dest
                    self.state = "travel"
                    self.travel_t = HERD_TRAVEL_MAX

        else:

            self.travel_t -= dt

            if (
                self.dest is None
                or self.center.distance_to(self.dest) <= HERD_ARRIVE
                or self.travel_t <= 0
            ):
                self.state = "graze"
                self.dest = None
                self.timer = random.uniform(*HERD_GRAZE_TIME)

        return True

    def _separate(self, dt, collision_map):
        """Que no se amontonen unos arriba de otros."""

        for i, a in enumerate(self.members):

            for b in self.members[i + 1:]:

                d = a.pos - b.pos

                gap = (a.rect.width + b.rect.width) * 0.5

                if d.length_squared() >= gap * gap:
                    continue

                if d.length_squared() < 0.01:
                    d = pygame.Vector2(1, 0).rotate(random.uniform(0, 360))

                push = d.normalize() * 30 * dt

                a._try_move(push.x, push.y, collision_map)
                b._try_move(-push.x, -push.y, collision_map)


class SlimeManager:

    def __init__(self):

        self.slimes = []

        self.herds = []

        self.arts = {name: SlimeArt(name) for name in VARIANTS}

        self.zones = [z for z in ZONES if z.id in ZONE_CHANCE]

        self.check_t = random.uniform(*FIRST_CHECK)

        self._map_name = None

        # el mapa 2 se puebla apenas se entra: leer la mascara del piso ahora
        # (una sola vez) evita un tiron al cruzar
        slime_mask._load()

    def targets(self):

        return [
            s for s in self.slimes
            if not s.dead and not getattr(s, "scene_t", 0)
        ]

    def flee_scene(self, dt):

        self.herds = []
        middle = pygame.Vector2(CLOCK_CENTER)

        for slime in self.slimes:

            away = slime.pos - middle
            far = away.length()

            slime.scene_t = getattr(slime, "scene_t", 0) + dt

            # los que no estan en la sala se van sin escena
            if far > 260 or slime.scene_t > 2.5 or slime.dead:
                slime.gone = True
                continue

            if not far:
                away = pygame.Vector2(1, 0)

            slime.age += dt
            slime.pos += away.normalize() * 150 * dt
            slime.rect.center = (round(slime.pos.x), round(slime.pos.y))

        self.slimes = [s for s in self.slimes if not s.gone]

    def clear(self):

        self.slimes = []
        self.herds = []

    def _spawn_point(self, game, zone_rect, px, py):

        area = zone_rect.inflate(-24, -24)

        if area.width <= 0 or area.height <= 0:
            return None

        for _ in range(SPAWN_TRIES):

            x = random.randint(area.left, area.right)
            y = random.randint(area.top, area.bottom)

            if math.hypot(x - px, y - py) < MIN_SPAWN_DIST:
                continue

            probe = pygame.Rect(0, 0, *HITBOX)
            probe.center = (x, y)

            if hits_no_slime_zone(probe):
                continue

            if _in_fear(game.collision_map, x, y):
                continue

            if game.collision_map.can_move(probe):
                return (x, y)

        return None

    def _group_variants(self, leader, map_name="mapa1"):
        """Variantes de una manada nueva. El brillante es raro y va solo.
        Solo entran variantes que existen en ese mapa (los rojos, solo en
        el mapa 2)."""

        if VARIANTS[leader].get("solo") or not VARIANTS[leader].get("herd"):
            return [leader]

        names = [
            n for n in VARIANTS
            if VARIANTS[n].get("herd")
            and not VARIANTS[n].get("solo")
            and (
                VARIANTS[n].get("maps") is None
                or map_name in VARIANTS[n]["maps"]
            )
        ]

        weights = [VARIANTS[n]["weight"] for n in names]

        size = random.choice(HERD_SIZES)

        return [leader] + random.choices(names, weights=weights, k=size - 1)

    @staticmethod
    def _probe_size(variant, scale):

        size = VARIANTS[variant].get("size", 1.0) * scale

        return round(HITBOX[0] * size), round(HITBOX[1] * size)

    def _place_near(
        self, game, x, y, variant, scale, taken, allowed=None, map1=False
    ):
        """Un lugar libre cerca de (x, y) para otro integrante de la manada."""

        pw, ph = self._probe_size(variant, scale)

        for _ in range(16):

            ang = random.uniform(0, math.tau)
            dist = random.uniform(*HERD_SPREAD)

            nx = x + math.cos(ang) * dist
            ny = y + math.sin(ang) * dist

            if allowed is not None and not allowed(nx, ny):
                continue

            probe = pygame.Rect(0, 0, pw, ph)

            # el slime se crea con round(): el probe tiene que usar el mismo,
            # si no puede quedar 1 px adentro de una pared
            probe.center = (round(nx), round(ny))

            if any(probe.colliderect(r) for r in taken):
                continue

            if map1 and (
                hits_no_slime_zone(probe)
                or _in_fear(game.collision_map, nx, ny)
            ):
                continue

            if game.collision_map.can_move(probe):
                return (nx, ny)

        return None

    def _spawn_group(self, game, zone_id, x, y, leader, scale, room, allowed=None):
        """Crea la manada (o el slime solo) en (x, y); `room` = cuantos mas
        caben en la zona."""

        variants = self._group_variants(
            leader, MAP2_NAME if zone_id == MAP2_NAME else "mapa1"
        )[:max(1, room)]

        members = []
        taken = []

        for n, variant in enumerate(variants):

            v_scale = scale if variant in MAP2_MAIN_VARIANTS else 1.0

            if n == 0:
                pos = (x, y)
            else:
                pos = self._place_near(
                    game, x, y, variant, v_scale, taken, allowed,
                    map1=zone_id != MAP2_NAME,
                )

            if pos is None:
                continue

            slime = Slime(
                pos[0], pos[1], zone_id, variant,
                v_scale if zone_id == MAP2_NAME else 1.0,
            )

            taken.append(slime.rect)
            members.append(slime)

        self.slimes.extend(members)

        if len(members) > 1 or (members and members[0].cfg.get("herd")):
            self.herds.append(Herd(zone_id, members))

    def _line_clear(self, collision_map, x0, y0, x1, y1):

        dist = math.hypot(x1 - x0, y1 - y0)

        steps = max(1, int(dist / 5))

        for i in range(1, steps + 1):

            t = i / steps

            if not collision_map.point_is_walkable(
                x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            ):
                return False

        return True

    def pick_destination(self, game, herd):
        """Elige a donde viaja la manada: un lugar de su zona al que se pueda
        llegar caminando derecho."""

        cm = game.collision_map

        c = herd.center

        zone = None

        if herd.zone != MAP2_NAME:

            zone = next((z for z in self.zones if z.id == herd.zone), None)

            if zone is None:
                return None

        for _ in range(14):

            if zone is None:

                ang = random.uniform(0, math.tau)
                dist = random.uniform(*HERD_TRAVEL_DIST)

                x = c.x + math.cos(ang) * dist
                y = c.y + math.sin(ang) * dist

                if not _map2_allowed(x, y):
                    continue

            else:

                area = zone.rect.inflate(-40, -40)

                if area.width <= 0 or area.height <= 0:
                    return None

                x = random.randint(area.left, area.right)
                y = random.randint(area.top, area.bottom)

                if math.hypot(x - c.x, y - c.y) < 70:
                    continue

            if not cm.point_is_walkable(x, y):
                continue

            if zone is not None and hits_no_slime_zone(
                pygame.Rect(int(x) - 8, int(y) - 8, 16, 16)
            ):
                continue

            if not self._line_clear(cm, c.x, c.y, x, y):
                continue

            return pygame.Vector2(x, y)

        return None

    def _pick_variant(self, map_name):

        # cada variante puede limitarse a ciertos mapas ("maps"); las que no
        # lo tienen aparecen en todos
        names = [
            n for n in VARIANTS
            if VARIANTS[n].get("maps") is None or map_name in VARIANTS[n]["maps"]
        ]

        weights = [VARIANTS[n]["weight"] for n in names]

        return random.choices(names, weights=weights, k=1)[0]

    # ---- mapa 2: poblacion fuera de la camara -------------------------------
    def _map2_regions(self, game):
        """(vistas, zona_poblada).

        `vistas` son los rectangulos del mundo que la camara muestra o va a
        mostrar: uno centrado en el jugador con el zoom mas abierto del mapa 2
        (cubre la intro, el fundido de zoom y la camara que va atrasada) y
        otro con lo que la camara muestra de verdad ahora.
        `zona_poblada` es la camara mas un margen: ahi tiene que haber slimes.
        """

        cam = game.camera
        px, py = game.player.rect.center

        zoom = min(float(cam.zoom), float(map2_intro.MAP2_ZOOM))

        around = pygame.Rect(
            0, 0,
            int(cam.screen_width / zoom) + 1,
            int(cam.screen_height / zoom) + 1,
        )
        around.center = (int(px), int(py))

        real = pygame.Rect(
            int(cam.x / cam.zoom),
            int(cam.y / cam.zoom),
            int(cam.screen_width / cam.zoom) + 1,
            int(cam.screen_height / cam.zoom) + 1,
        )

        m = int(MAP2_ACTIVE_MARGIN * around.width)

        active = around.inflate(m * 2, m * 2)

        return [around, real], active

    def _manage_map2(self, game):
        """Marca que slimes se ven en pantalla y saca a los que quedaron lejos
        atras (asi no ocupan el tope y el mapa se vuelve a poblar adelante)."""

        views, _ = self._map2_regions(game)

        seen = [v.inflate(48, 48) for v in views]

        k = int(MAP2_KEEP_MARGIN * views[0].width)

        keep = views[0].inflate(k * 2, k * 2)

        for s in self.slimes:

            if s.zone != MAP2_NAME or s.dead:
                continue

            s.on_screen = any(r.colliderect(s.rect) for r in seen)

            if not s.on_screen and not keep.collidepoint(
                int(s.pos.x), int(s.pos.y)
            ):
                s.gone = True

    def _spawn_map2_groups(self, game, max_groups):
        """Crea hasta `max_groups` manadas nuevas FUERA de la camara, donde la
        zona poblada tenga un hueco vacio. Devuelve cuantas creo."""

        w = game.collision_map.world_width
        h = game.collision_map.world_height

        if (w, h) != (slime_mask.MASK_W, slime_mask.MASK_H):
            return 0

        views, active = self._map2_regions(game)

        hide = [
            v.inflate(MAP2_HIDE_MARGIN * 2, MAP2_HIDE_MARGIN * 2)
            for v in views
        ]

        area = active.clip(pygame.Rect(0, 0, w, h))

        if area.width < 8 or area.height < 8:
            return 0

        # la separacion se mide en anchos de pantalla (ver MAP2_SPACING)
        spacing = MAP2_SPACING * views[0].width

        made = 0

        for _ in range(max_groups):

            alive = sum(
                1 for s in self.slimes
                if s.zone == MAP2_NAME and not s.dead
            )

            if alive >= MAP2_MAX:
                break

            if not self._spawn_one_map2(game, area, hide, alive, spacing):
                break    # no hay hueco libre: no insistir en esta revision

            made += 1

        return made

    def _spawn_one_map2(self, game, area, hide, alive, spacing):
        """Una manada en un punto del piso que no se vea, lejos de otros slimes."""

        variant = self._pick_variant(MAP2_NAME)

        scale = MAP2_SIZE_MULT if variant in MAP2_MAIN_VARIANTS else 1.0

        probe_w, probe_h = self._probe_size(variant, scale)

        others = [
            s.pos for s in self.slimes
            if s.zone == MAP2_NAME and not s.dead
        ]

        for _ in range(MAP2_SPAWN_TRIES):

            x = random.randint(area.left, area.right - 1)
            y = random.randint(area.top, area.bottom - 1)

            # nunca adentro (ni pegado) a lo que muestra la camara
            if any(r.collidepoint(x, y) for r in hide):
                continue

            if not _map2_allowed(x, y):
                continue

            # busca huecos vacios: asi se reparten por todo el mapa
            if any(math.hypot(x - o.x, y - o.y) < spacing for o in others):
                continue

            probe = pygame.Rect(0, 0, probe_w, probe_h)
            probe.center = (x, y)

            if not game.collision_map.can_move(probe):
                continue

            self._spawn_group(
                game, MAP2_NAME, x, y, variant, MAP2_SIZE_MULT,
                MAP2_MAX - alive, _map2_allowed,
            )

            return True

        return False

    def _try_spawn(self, game):

        if getattr(game, "current_map", "mapa1") == MAP2_NAME:

            self._spawn_map2_groups(game, MAP2_GROUPS_PER_CHECK)

            return

        px, py = game.player.rect.center

        for zone in self.zones:

            alive = sum(1 for s in self.slimes if s.zone == zone.id)

            if alive >= MAX_PER_ZONE:
                continue

            if random.random() > ZONE_CHANCE[zone.id]:
                continue

            pos = self._spawn_point(game, zone.rect, px, py)

            if pos is not None:

                self._spawn_group(
                    game, zone.id, pos[0], pos[1],
                    self._pick_variant("mapa1"), 1.0,
                    MAX_PER_ZONE - alive,
                )

    def _scatter_target(self, game, cx, cy):

        for _ in range(30):

            angle = random.uniform(0, math.tau)
            dist = random.uniform(SCATTER_MIN, SCATTER_MAX)

            x = cx + math.cos(angle) * dist
            y = cy + math.sin(angle) * dist

            if game.collision_map.point_is_walkable(x, y):
                return (x, y)

        return (cx, cy + SCATTER_MIN)

    def _drop(self, game, slime):

        cx, cy = slime.rect.center

        drops = []

        for n in range(slime.cfg["chops"]):

            chop = WorldItem("gelea", cx, cy)

            chop.start_fly(
                (cx, cy),
                self._scatter_target(game, cx, cy),
                delay=n * 0.05,
                height=20
            )

            drops.append(chop)

        # pocas monedas grandes (azules/rojas) en vez de muchas doradas
        for n, value in enumerate(split_coins(slime.cfg["coins"])):

            coin = WorldItem(coin_id_for(value), cx, cy)

            coin.value = value
            coin.sparkle = True

            coin.start_fly(
                (cx, cy),
                self._scatter_target(game, cx, cy),
                delay=0.12 + n * COIN_DELAY,
                height=18
            )

            drops.append(coin)

        # drops propios de los slimes que contraatacan
        for item_id, key in (
            ("gelea_elastica", "elastic"),
            ("cristal_rojo", "crystals"),
        ):

            rng = slime.cfg.get(key)

            if not rng:
                continue

            for n in range(random.randint(*rng)):

                item = WorldItem(item_id, cx, cy)

                item.start_fly(
                    (cx, cy),
                    self._scatter_target(game, cx, cy),
                    delay=0.05 + n * 0.05,
                    height=18
                )

                drops.append(item)

        game.world_items.extend(drops)

        audio.play("enemy_die")

    def update(self, dt, game):

        map_name = getattr(game, "current_map", "mapa1")

        if map_name not in ("mapa1", MAP2_NAME):

            self.slimes = []
            self.herds = []
            self._map_name = map_name

            return

        # al cambiar de mapa se borran los slimes del anterior
        if map_name != self._map_name:

            self.slimes = []
            self.herds = []
            self._map_name = map_name

            if map_name == MAP2_NAME:
                # el mapa 2 ya viene poblado: todo nace fuera de la camara
                self.check_t = MAP2_CHECK_INTERVAL
                self._spawn_map2_groups(game, MAP2_FIRST_FILL)
            else:
                self.check_t = random.uniform(*FIRST_CHECK)

        center = game.player.rect.center

        # escena de Ysmar: huyen y no aparece ninguno hasta que termine
        if getattr(game, "ysmar_clear", False):
            return

        if map_name == MAP2_NAME:
            self._manage_map2(game)

        self.check_t -= dt

        if self.check_t <= 0:

            if map_name == MAP2_NAME:
                self.check_t = MAP2_CHECK_INTERVAL
            else:
                self.check_t = CHECK_INTERVAL

            self._try_spawn(game)

        lit = bool(getattr(game, "has_match", True))

        self.herds = [
            h for h in self.herds
            if h.update(dt, self, game)
        ]

        for slime in self.slimes:

            slime.player_lit = lit

            if slime.dead:

                if not slime.dropped:

                    slime.dropped = True

                    achievements.add_counter("slimes")

                    # misiones (Emberbeard: "Slimes de compañía")
                    game.count_stat("slimes")

                    if slime.variant == "brillante":
                        achievements.unlock("slime_brillante")

                    game.discover_enemy(
                        CODEX_KEYS.get(slime.variant, "slime")
                    )

                    self._drop(game, slime)

                continue

            slime.update(dt, center, game.collision_map)

            # embestida: si pega, hace daño y rebota
            if (
                slime.mode == "lunge"
                and not slime.attack_done
                and slime.rect.colliderect(game.player.rect)
            ):
                slime.attack_done = True

                if game.player.hurt(slime.pos):
                    # los slimes rojos no son comunes: no les aplica la
                    # reduccion de Resistencia del yunque
                    game.take_damage(
                        slime.cfg["attack"], common=False, source=slime
                    )

                slime.bounce_back()

            if (
                pygame.Vector2(center).distance_to(slime.pos)
                <= DISCOVER_DISTANCE
            ):
                game.discover_enemy(
                    CODEX_KEYS.get(slime.variant, "slime")
                )

        self.slimes = [
            s for s in self.slimes
            if not s.dead and not s.gone
        ]

    def draw(self, screen, camera):

        for slime in self.slimes:
            slime.draw(screen, camera, self.arts[slime.variant])