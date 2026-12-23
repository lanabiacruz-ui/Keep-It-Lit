"""Mision 10 "La caja del mago" (Tumbaldo): la caja, las Razorwigs y el papel.

COMO FUNCIONA
- Al aceptar la mision el juego llama a start_caja_mago() y aparece la CAJA
  cerrada en el nicho de la derecha de la casita de Tumbaldo (mapa 1).
- Con la tecla de usar (F) cerca de la caja se abre y salen COUNT Razorwigs.
- La Razorwig es un escarabajo que SOLO camina por las paredes de la sala:
  el recorrido sale del borde de la mascara de colision del mapa 1
  (collision_map.map1_floor_mask) recortada a la sala central + el nicho.
  Si te acercas a menos de FLEE_RADIUS huye por ese contorno, mas rapido que
  tu. Los golpes cuerpo a cuerpo no le hacen nada (no esta en los objetivos
  del melee); solo la matan las bolas de fuego (HP impactos).
- Ataque "tijera": con linea de vision, cada SHOOT_COOLDOWN segundos avisa
  (AIM_TIME) y lanza 2 cuernos que siguen curvas que se cruzan en X. Despues
  queda SIN cuernos HORNLESS_TIME segundos y los regenera.
- Al matar a todas: se cumple el evento "caja_mago" de Tumbaldo y queda un
  papel en el piso del nicho (gancho de la mision 11: no hace nada mas).
- Si el jugador muere o se carga una partida con la pelea en curso, la pelea
  se reinicia: las Razorwigs desaparecen y la caja vuelve a quedar cerrada.

ASSETS (assets/maps/combate/ y assets/maps/mago/). Si falta alguno se usa un
dibujo provisorio hecho por codigo, asi que el juego nunca se rompe:
    tijereta_caminar.png (6 cuadros 64x64), tijereta_caminar_sin_cuernos.png
    (6), tijereta_disparar.png (4: cargar, abrir cuernos, lanzar, recuperar),
    tijereta_regenerar.png (6), cuerno_izq.png y cuerno_der.png (32x32),
    caja_mago_cerrada.png y caja_mago_abierta.png (128x56),
    papel_mago.png (32x32).
Los sprites de la criatura se suponen mirando hacia la DERECHA; se rotan
segun hacia donde camina.
"""

import math
import random
from pathlib import Path

import pygame

from core.audio_manager import audio
from core.controls import controls

# =========================================================================
# CONFIGURACION (todo lo que se puede tocar esta aca arriba)
# =========================================================================

# Nombre de la criatura (provisorio): se cambia solo aca.
RAZORWIG_NAME = "Razorwig"

# ---- criatura -----------------------------------------------------------
COUNT = 5                    # cuantas salen de la caja
HP = 2                       # impactos de bola de fuego para matarla
HIT_SIZE = 26                # lado del rect de impacto (mundo)
DRAW_SIZE = 34               # lado dibujado de un cuadro de 64x64 (mundo)
WALL_INSET = 7               # cuanto se separa de la pared (hacia el piso)

WALK_SPEED = 34.0            # px/s patrullando por la pared
WALK_FPS = 9.0               # cuadros por segundo caminando
FLEE_RADIUS = 220.0          # si te acercas a menos de esto, huye
FLEE_CALM_EXTRA = 40.0       # deja de huir cuando estas a FLEE_RADIUS + esto
FLEE_SPEED_MIN = 150.0       # velocidad minima de huida (px/s)
FLEE_SPEED_FACTOR = 1.25     # y siempre mas rapida que tu: tu velocidad x esto
FLEE_LOOK = 130.0            # a cuantos px por delante/atras mira para elegir lado
DIR_HOLD = 0.35              # segundos minimos entre un cambio de sentido y otro
PATROL_TURN = (3.0, 7.0)     # cada cuanto cambia de sentido al patrullar (s)

DEATH_TIME = 0.45            # segundos del desvanecido al morir
HIT_FLASH = 0.15             # destello blanco al recibir una bola de fuego

# ---- ataque "tijera" ----------------------------------------------------
SHOOT_COOLDOWN = 4.0         # segundos entre ataques
SHOOT_FIRST = (1.5, 3.5)     # espera antes del primero (distinta en cada una)
SIGHT_RANGE = 420.0          # a mas distancia que esto no dispara
AIM_TIME = 0.5               # aviso (cuadros 0 y 1 de tijereta_disparar)
THROW_TIME = 0.12            # cuadro 2 (lanzar)
RECOVER_TIME = 0.18          # cuadro 3 (recuperar)
HORNLESS_TIME = 5.0          # sin cuernos hasta que empieza a regenerar
REGEN_TIME = 0.7             # duracion de tijereta_regenerar

# ---- cuernos (proyectiles) ----------------------------------------------
HORN_DAMAGE = 0.75           # la vida va de 0 a 1 (0.75 = 75%)
HORN_KNOCKBACK = 70.0        # empujon al jugador (px/s)
HORN_HIT_RADIUS = 10.0       # radio de impacto (mundo)
HORN_TIME = 1.2              # duracion del vuelo (s)
HORN_WIDTH = 70.0            # desvio lateral maximo W (px)
HORN_EXTRA = 40.0            # L = distancia al jugador + esto
HORN_DRAW = 16               # lado dibujado del sprite (mundo)

# ---- caja y papel -------------------------------------------------------
CAJA_RECT = pygame.Rect(1082, 458, 30, 13)    # donde se dibuja (y es solida)
CAJA_REACH = 14              # distancia desde la que funciona F
REQUIRE_TORCH = True         # sin antorcha no se abre (no se podria ganar)
PAPEL_POS = (1116, 486)      # centro del papel en el piso del nicho
PAPEL_DRAW = 14              # lado dibujado del papel (mundo)
PAPEL_PICKUP = 12            # distancia a la que se recoge solo
HINT_DELAY = 1.3             # espera antes de la pista de bola de fuego (s)

# ---- recorrido por las paredes ------------------------------------------
# Se calcula el borde del piso dentro de CLIP (sala central + nicho). Las
# salidas de la sala quedan cerradas por el borde del recorte: caminan por el
# marco de la puerta, nunca salen de la sala.
CLIP = pygame.Rect(820, 392, 340, 232)
NICHO = pygame.Rect(1086, 460, 52, 45)
CONTOUR_START = (944, 510)   # un punto cualquiera del piso de la sala
SAMPLE = 3.0                 # separacion entre puntos del recorrido (px)
SMOOTH = 3                   # suavizado (puntos a cada lado)
CLEAN_RADIUS = 2             # borra manchas del dibujo mas finas que 2*esto+1 px

ROOT = Path(__file__).resolve().parent.parent
COMBAT_DIR = ROOT / "assets" / "maps" / "combate"
MAGO_DIR = ROOT / "assets" / "maps" / "mago"

# La caja y el papel estan en assets/maps/hud (la carpeta "mago" no existe en
# el proyecto: por eso se veia el dibujo provisorio). Se prueba cada carpeta.
MAGO_DIRS = (ROOT / "assets" / "maps" / "hud", MAGO_DIR)


def _mago_path(name):

    for folder in MAGO_DIRS:

        if (folder / name).exists():
            return folder / name

    return MAGO_DIR / name

FRAME = 64                   # lado de un cuadro de la criatura (png)
WALK_FRAMES = 6
SHOOT_FRAMES = 4
REGEN_FRAMES = 6

CAJA_CERRADA = "cerrada"
CAJA_ABIERTA = "abierta"
PAPEL_PENDIENTE = "pendiente"
PAPEL_RECOGIDO = "recogido"


# =========================================================================
# DIBUJOS PROVISORIOS (solo si falta el png definitivo)
# =========================================================================

def _fb_bug(horns=1.0, spread=0.3, phase=0.0, flash=False):
    """Escarabajo provisorio de 64x64 mirando a la derecha. Los cuernos
    (pinzas) estan atras. horns 0..1 = cuanto han crecido."""

    s = pygame.Surface((FRAME, FRAME), pygame.SRCALPHA)

    body = (150, 150, 150) if flash else (104, 56, 32)
    dark = (60, 30, 16)
    light = (150, 90, 50)

    # patas (3 a cada lado, alternadas segun la fase)
    for i, x in enumerate((24, 32, 40)):
        sw = math.sin((phase + i / 3.0) * math.tau) * 4

        pygame.draw.line(s, dark, (x, 30), (x + sw, 17), 2)
        pygame.draw.line(s, dark, (x, 34), (x - sw, 47), 2)

    # cuerpo, ala y cabeza
    pygame.draw.ellipse(s, body, (14, 22, 36, 20))
    pygame.draw.ellipse(s, dark, (14, 22, 36, 20), 2)
    pygame.draw.line(s, light, (20, 32), (44, 32), 2)
    pygame.draw.ellipse(s, light, (45, 25, 13, 14))
    pygame.draw.ellipse(s, dark, (45, 25, 13, 14), 2)
    pygame.draw.circle(s, (240, 220, 120), (54, 29), 2)
    pygame.draw.circle(s, (240, 220, 120), (54, 35), 2)

    # antenas
    pygame.draw.line(s, dark, (56, 27), (62, 21), 1)
    pygame.draw.line(s, dark, (56, 37), (62, 43), 1)

    # cuernos: dos pinzas curvas atras que se abren con `spread`
    if horns > 0:

        n = max(0.15, min(1.0, horns))
        open_y = 3 + 9 * spread

        for sign in (-1, 1):

            pts = [
                (15, 32 + sign * 4),
                (15 - 5 * n, 32 + sign * (4 + open_y * 0.5 * n)),
                (15 - 9 * n, 32 + sign * (4 + open_y * n)),
                (15 - 6 * n, 32 + sign * (2 + open_y * 1.15 * n)),
            ]

            pygame.draw.lines(s, (200, 110, 50), False, pts, 3)

    return s


def _fb_walk(horns, count):

    return [_fb_bug(horns=horns, phase=i / count) for i in range(count)]


def _fb_shoot():

    return [
        _fb_bug(horns=1.0, spread=0.3),
        _fb_bug(horns=1.0, spread=1.0),
        _fb_bug(horns=0.0, flash=True),
        _fb_bug(horns=0.0),
    ]


def _fb_regen():

    return [
        _fb_bug(horns=(i + 1) / REGEN_FRAMES, spread=0.3)
        for i in range(REGEN_FRAMES)
    ]


def _fb_horn(left):

    s = pygame.Surface((32, 32), pygame.SRCALPHA)

    pts = [(3, 17), (14, 8), (28, 14), (17, 15), (9, 22)]

    pygame.draw.polygon(s, (214, 118, 52), pts)
    pygame.draw.polygon(s, (110, 52, 22), pts, 2)

    # punta a la derecha; la izquierda es el espejo vertical
    return pygame.transform.flip(s, False, True) if left else s


def _fb_caja(opened):

    s = pygame.Surface((128, 56), pygame.SRCALPHA)

    wood = (122, 78, 44)
    dark = (64, 38, 20)

    if opened:

        # tapa levantada hacia atras y adentro oscuro
        pygame.draw.polygon(
            s, wood, [(14, 22), (114, 22), (122, 2), (6, 2)]
        )
        pygame.draw.polygon(
            s, dark, [(14, 22), (114, 22), (122, 2), (6, 2)], 3
        )
        pygame.draw.rect(s, (24, 14, 8), (8, 24, 112, 14))
        pygame.draw.rect(s, wood, (6, 34, 116, 20))
        pygame.draw.rect(s, dark, (6, 34, 116, 20), 3)

    else:

        pygame.draw.rect(s, wood, (4, 12, 120, 42))
        pygame.draw.rect(s, dark, (4, 12, 120, 42), 3)
        pygame.draw.rect(s, dark, (4, 26, 120, 4))
        pygame.draw.rect(s, (230, 196, 80), (56, 22, 16, 16))
        pygame.draw.rect(s, dark, (56, 22, 16, 16), 2)

    return s


def _fb_papel():

    s = pygame.Surface((32, 32), pygame.SRCALPHA)

    page = pygame.Surface((22, 26), pygame.SRCALPHA)

    page.fill((236, 224, 188))
    pygame.draw.rect(page, (150, 130, 90), page.get_rect(), 2)

    for y in (7, 12, 17):
        pygame.draw.line(page, (120, 100, 70), (4, y), (18, y), 1)

    page = pygame.transform.rotate(page, 12)

    s.blit(page, page.get_rect(center=(16, 16)))

    return s


# =========================================================================
# CARGA DE IMAGENES
# =========================================================================

_cache = {}


def _load(path):
    """Imagen del disco, o None si falta o no se puede leer."""

    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, FileNotFoundError, OSError):
        return None


def _strip(path, count, fallback):
    """Tira horizontal de `count` cuadros (o el dibujo provisorio)."""

    key = ("strip", str(path))

    frames = _cache.get(key)

    if frames is not None:
        return frames

    sheet = _load(path)

    frames = None

    if sheet is not None:

        w = sheet.get_width() // count
        h = sheet.get_height()

        if w > 0 and h > 0:

            frames = [
                sheet.subsurface((i * w, 0, w, h)).copy()
                for i in range(count)
            ]

    if frames is None:
        frames = fallback()

    _cache[key] = frames

    return frames


def _single(path, fallback):

    key = ("img", str(path))

    img = _cache.get(key)

    if img is None:

        img = _load(path) or fallback()
        _cache[key] = img

    return img


def _walk_frames(horns):

    if horns:
        return _strip(
            COMBAT_DIR / "tijereta_caminar.png", WALK_FRAMES,
            lambda: _fb_walk(1.0, WALK_FRAMES),
        )

    return _strip(
        COMBAT_DIR / "tijereta_caminar_sin_cuernos.png", WALK_FRAMES,
        lambda: _fb_walk(0.0, WALK_FRAMES),
    )


def _shoot_frames():

    return _strip(
        COMBAT_DIR / "tijereta_disparar.png", SHOOT_FRAMES, _fb_shoot
    )


def _regen_frames():

    return _strip(
        COMBAT_DIR / "tijereta_regenerar.png", REGEN_FRAMES, _fb_regen
    )


def _horn_img(side):
    """side = +1 (cuerno derecho) o -1 (izquierdo)."""

    left = side < 0

    return _single(
        COMBAT_DIR / ("cuerno_izq.png" if left else "cuerno_der.png"),
        lambda: _fb_horn(left),
    )


def _caja_img(opened):

    return _single(
        _mago_path(
            "caja_mago_abierta.png" if opened else "caja_mago_cerrada.png"
        ),
        lambda: _fb_caja(opened),
    )


def _papel_img():

    return _single(_mago_path("papel_mago.png"), _fb_papel)


# =========================================================================
# RECORRIDO POR LAS PAREDES
# =========================================================================

class Loop:
    """Camino cerrado por el borde del piso de la sala (puntos del mundo).

    La posicion en el camino es `s`, un indice con decimales (1 unidad =
    SAMPLE px), asi que moverse es sumar velocidad / SAMPLE por segundo.
    """

    def __init__(self, points):

        self.pts = points
        self.n = len(points)

    def at(self, s):

        s %= self.n

        i = int(s)
        f = s - i

        a = self.pts[i]
        b = self.pts[(i + 1) % self.n]

        return a + (b - a) * f

    def tangent(self, s):
        """Angulo (grados, y hacia abajo) en que avanza el camino."""

        i = int(s % self.n)

        a = self.pts[(i - 2) % self.n]
        b = self.pts[(i + 2) % self.n]

        d = b - a

        if d.length_squared() < 1e-6:
            return 0.0

        return math.degrees(math.atan2(d.y, d.x))

    def nearest(self, pos):
        """Indice del punto mas cercano a pos."""

        best, best_d = 0, None

        for i, p in enumerate(self.pts):

            d = (p.x - pos[0]) ** 2 + (p.y - pos[1]) ** 2

            if best_d is None or d < best_d:
                best, best_d = i, d

        return best


def _fallback_loop():
    """Si no hay mascara: un rectangulo por dentro de la sala central."""

    box = pygame.Rect(836, 400, 216, 220).inflate(-2 * WALL_INSET, -2 * WALL_INSET)

    pts = []

    x, y = box.topleft

    while x < box.right:
        pts.append(pygame.Vector2(x, y))
        x += SAMPLE

    x = box.right

    while y < box.bottom:
        pts.append(pygame.Vector2(x, y))
        y += SAMPLE

    y = box.bottom

    while x > box.left:
        pts.append(pygame.Vector2(x, y))
        x -= SAMPLE

    x = box.left

    while y > box.top:
        pts.append(pygame.Vector2(x, y))
        y -= SAMPLE

    return Loop(pts)


def build_loop(cmap):
    """Calcula el recorrido a partir de la mascara de colision del mapa 1."""

    try:
        return _build_loop(cmap)
    except Exception as error:   # nunca romper el juego por esto
        print(f"[tijeretas] recorrido provisorio ({error})")
        return _fallback_loop()


def _opened(mask, radius):
    """Apertura morfologica (erosion y dilatacion con un cuadrado): borra
    las manchas, pelos y puntitos sueltos del png de colision, que de otro
    modo hacian saltos en el recorrido."""

    offsets = [
        (dx, dy)
        for dx in range(-radius, radius + 1)
        for dy in range(-radius, radius + 1)
    ]

    eroded = mask.copy()

    for off in offsets:
        eroded = eroded.overlap_mask(mask, off)

    out = pygame.mask.Mask(mask.get_size())

    for off in offsets:
        out.draw(eroded, off)

    return out


def _build_loop(cmap):

    sub = pygame.mask.Mask(CLIP.size)

    floor = getattr(cmap, "map1_floor_mask", None)

    if (
        floor is not None
        and floor.get_size() == (cmap.world_width, cmap.world_height)
    ):
        sub.draw(floor, (-CLIP.x, -CLIP.y))

    else:

        for rect in cmap.walkable:

            c = rect.clip(CLIP)

            if c.width and c.height:
                sub.draw(
                    pygame.mask.Mask(c.size, fill=True),
                    (c.x - CLIP.x, c.y - CLIP.y),
                )

    # el nicho siempre cuenta como piso (con el png viejo estaba cerrado)
    sub.draw(
        pygame.mask.Mask(NICHO.size, fill=True),
        (NICHO.x - CLIP.x, NICHO.y - CLIP.y),
    )

    sub = _opened(sub, CLEAN_RADIUS)

    start = (CONTOUR_START[0] - CLIP.x, CONTOUR_START[1] - CLIP.y)

    if not sub.get_at(start):
        raise ValueError("el punto de partida no es piso")

    comp = sub.connected_component(start)

    raw = comp.outline()

    if len(raw) < 60:
        raise ValueError("contorno muy corto")

    # ---- puntos a distancia pareja a lo largo del borde
    cum = [0.0]

    for i in range(1, len(raw) + 1):

        a = raw[i - 1]
        b = raw[i % len(raw)]

        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))

    total = cum[-1]

    count = max(20, int(total / SAMPLE))

    pts = []
    j = 0

    for k in range(count):

        d = total * k / count

        while cum[j + 1] < d:
            j += 1

        a = raw[j % len(raw)]
        b = raw[(j + 1) % len(raw)]

        span = cum[j + 1] - cum[j]
        f = 0.0 if span <= 0 else (d - cum[j]) / span

        pts.append(
            pygame.Vector2(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        )

    # ---- suavizado (borra las espinas de 1 o 2 px del dibujo)
    smooth = []

    for i in range(count):

        acc = pygame.Vector2()

        for k in range(-SMOOTH, SMOOTH + 1):
            acc += pts[(i + k) % count]

        smooth.append(acc / (2 * SMOOTH + 1))

    # ---- separarlos de la pared, hacia adentro del piso
    cw, ch = comp.get_size()

    def solid(x, y):

        xi, yi = int(x), int(y)

        return 0 <= xi < cw and 0 <= yi < ch and bool(comp.get_at((xi, yi)))

    dirs = [
        (math.cos(i * math.tau / 16), math.sin(i * math.tau / 16))
        for i in range(16)
    ]

    final = []

    for p in smooth:

        n = pygame.Vector2()

        for dx, dy in dirs:

            if solid(p.x + dx * 5, p.y + dy * 5):
                n += (dx, dy)

        q = pygame.Vector2(p)

        if n.length_squared() > 0.01:

            n.normalize_ip()

            inset = float(WALL_INSET)

            while inset > 0:

                cand = p + n * inset

                if solid(cand.x, cand.y):
                    q = cand
                    break

                inset -= 1.0

        if not solid(q.x, q.y):
            q = pygame.Vector2(p)

        final.append(q + (CLIP.x, CLIP.y))

    return Loop(final)


# =========================================================================
# CUERNO (proyectil)
# =========================================================================

class Horn:
    """Un cuerno lanzado. Avance f(t) = L*t y desvio lateral
    lat(t) = side * W * sin(1.5*pi*t), t de 0 a 1."""

    def __init__(self, start, direction, length, side, owner=None):

        self.owner = owner
        self.start = pygame.Vector2(start)
        self.dir = pygame.Vector2(direction)
        self.perp = pygame.Vector2(-self.dir.y, self.dir.x)
        self.length = length
        self.side = side

        self.t = 0.0
        self.dead = False

        self.pos = pygame.Vector2(start)
        self.angle = math.degrees(math.atan2(self.dir.y, self.dir.x))

    def _at(self, t):

        lat = self.side * HORN_WIDTH * math.sin(1.5 * math.pi * t)

        return self.start + self.dir * (self.length * t) + self.perp * lat

    def update(self, dt, cmap):

        if self.dead:
            return

        self.t = min(1.0, self.t + dt / HORN_TIME)

        self.pos = self._at(self.t)

        # tangente de la curva: hacia donde apunta el sprite
        lat_speed = (
            self.side * HORN_WIDTH * 1.5 * math.pi
            * math.cos(1.5 * math.pi * self.t)
        )

        tan = self.dir * self.length + self.perp * lat_speed

        self.angle = math.degrees(math.atan2(tan.y, tan.x))

        if self.t >= 1.0:
            self.dead = True
            return

        # las paredes frenan los cuernos (como los demas proyectiles)
        if self.t > 0.08 and not cmap.point_is_walkable(self.pos.x, self.pos.y):
            self.dead = True

    def hits(self, rect):
        """True si el circulo del cuerno toca el rect (el jugador)."""

        cx = max(rect.left, min(self.pos.x, rect.right))
        cy = max(rect.top, min(self.pos.y, rect.bottom))

        return (
            (self.pos.x - cx) ** 2 + (self.pos.y - cy) ** 2
            <= HORN_HIT_RADIUS ** 2
        )


# =========================================================================
# LA CRIATURA
# =========================================================================

class Tijereta:
    """Razorwig. Nombre de clase: lo usa KILLER_NAMES (pantalla de derrota)."""

    WALK, AIM, THROW, BARE, REGEN, DYING = (
        "walk", "aim", "throw", "bare", "regen", "dying"
    )

    def __init__(self, loop, s, direction):

        self.loop = loop
        self.s = float(s)
        self.dir = direction

        self.pos = pygame.Vector2(loop.at(self.s))
        self.heading = loop.tangent(self.s) + (0 if direction > 0 else 180)

        self.hp = HP
        self.state = self.WALK
        self.t = 0.0

        self.flash = 0.0
        self.anim = random.random()
        self.moving = False
        self.fleeing = False

        self.shoot_cd = random.uniform(*SHOOT_FIRST)
        self.turn_cd = random.uniform(*PATROL_TURN)
        self.dir_hold = 0.0
        self.thrown = False

        self.rect = pygame.Rect(0, 0, HIT_SIZE, HIT_SIZE)
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    # ---- lo que usan las bolas de fuego
    @property
    def dead(self):

        return self.state == self.DYING

    def take_damage(self, amount):
        """Cuenta IMPACTOS, no daño: HP golpes de bola de fuego la matan."""

        if self.state == self.DYING:
            return

        self.hp -= 1
        self.flash = HIT_FLASH

        if self.hp <= 0:
            self.state = self.DYING
            self.t = 0.0

    @property
    def has_horns(self):

        return self.state in (self.WALK, self.AIM)

    # ---- movimiento por el contorno
    def _player_speed(self, game):

        move = game.player.movement

        return float(getattr(move, "speed", 95)) * float(
            getattr(move, "speed_mult", 1.0)
        )

    def _dist_at(self, s, target):

        return self.loop.at(s).distance_to(target)

    def _choose_dir(self, target):
        """Huye hacia el lado del recorrido que la deja mas lejos de vos."""

        if self.dir_hold > 0:
            return

        k = FLEE_LOOK / SAMPLE

        ahead = self._dist_at(self.s + k, target)
        behind = self._dist_at(self.s - k, target)

        want = 1 if ahead >= behind else -1

        if want != self.dir and abs(ahead - behind) > 6.0:

            self.dir = want
            self.dir_hold = DIR_HOLD

    def _move(self, dt, speed):

        self.s = (self.s + self.dir * speed / SAMPLE * dt) % self.loop.n

        self.pos = pygame.Vector2(self.loop.at(self.s))

        goal = self.loop.tangent(self.s) + (0 if self.dir > 0 else 180)

        # gira suave hacia donde camina
        diff = (goal - self.heading + 180) % 360 - 180

        self.heading += diff * min(1.0, 14.0 * dt)

        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def _sees(self, game, target):

        cmap = game.collision_map

        d = target - self.pos
        dist = d.length()

        if dist > SIGHT_RANGE:
            return False

        if dist < 1:
            return True

        step = d / dist * 6.0

        p = pygame.Vector2(self.pos)

        for _ in range(int(dist / 6.0)):

            p += step

            if not cmap.point_is_walkable(p.x, p.y):
                return False

        return True

    def update(self, dt, game, mgr):

        self.flash = max(0.0, self.flash - dt)
        self.dir_hold = max(0.0, self.dir_hold - dt)

        if self.state == self.DYING:
            self.t += dt
            return

        target = pygame.Vector2(game.player.rect.center)
        dist = self.pos.distance_to(target)

        self.moving = False

        # ---- ataque: aviso, lanzar, recuperar (quieta)
        if self.state == self.AIM:

            self.t += dt

            if self.t >= AIM_TIME:

                mgr.throw_horns(self, game)

                self.state = self.THROW
                self.t = 0.0

            return

        if self.state == self.THROW:

            self.t += dt

            if self.t >= THROW_TIME + RECOVER_TIME:

                self.state = self.BARE
                self.t = 0.0

            return

        # ---- sin cuernos: espera y los regenera
        if self.state == self.BARE:

            self.t += dt

            if self.t >= HORNLESS_TIME:

                self.state = self.REGEN
                self.t = 0.0

        elif self.state == self.REGEN:

            self.t += dt

            if self.t >= REGEN_TIME:

                self.state = self.WALK
                self.t = 0.0
                self.shoot_cd = SHOOT_COOLDOWN

        # ---- huir o patrullar
        if self.fleeing:
            self.fleeing = dist < FLEE_RADIUS + FLEE_CALM_EXTRA
        else:
            self.fleeing = dist < FLEE_RADIUS

        if self.fleeing:

            self._choose_dir(target)

            speed = max(
                FLEE_SPEED_MIN, self._player_speed(game) * FLEE_SPEED_FACTOR
            )

        else:

            self.turn_cd -= dt

            if self.turn_cd <= 0:

                self.dir = -self.dir
                self.turn_cd = random.uniform(*PATROL_TURN)

            speed = WALK_SPEED

        self._move(dt, speed)

        self.moving = True
        self.anim += dt * WALK_FPS * max(1.0, speed / WALK_SPEED) ** 0.5

        # ---- empezar el ataque
        if self.state == self.WALK:

            self.shoot_cd -= dt

            if self.shoot_cd <= 0 and self._sees(game, target):

                self.state = self.AIM
                self.t = 0.0
                self.shoot_cd = SHOOT_COOLDOWN

    # ---- dibujo
    def frame(self):
        """Cuadro (superficie de 64x64) que toca ahora."""

        if self.state == self.WALK:

            frames = _walk_frames(True)

            return frames[int(self.anim) % len(frames)]

        if self.state == self.BARE:

            frames = _walk_frames(False)

            return frames[int(self.anim) % len(frames)]

        if self.state == self.AIM:

            frames = _shoot_frames()

            # cuadro 0 (cargar) y luego 1 (abrir cuernos)
            return frames[0 if self.t < AIM_TIME * 0.5 else 1]

        if self.state == self.THROW:

            frames = _shoot_frames()

            return frames[2 if self.t < THROW_TIME else 3]

        if self.state == self.REGEN:

            frames = _regen_frames()

            k = min(len(frames) - 1, int(self.t / REGEN_TIME * len(frames)))

            return frames[k]

        # muriendo: el ultimo cuadro de caminar
        return _walk_frames(False)[0]


# =========================================================================
# EL MANAGER (lo unico que toca new_game.py)
# =========================================================================

class TijeretaManager:

    def __init__(self, saved=None):

        saved = saved if isinstance(saved, dict) else {}

        state = saved.get("caja")

        self.caja = state if state in (CAJA_CERRADA, CAJA_ABIERTA) else None

        papel = saved.get("papel")

        self.papel = (
            papel if papel in (PAPEL_PENDIENTE, PAPEL_RECOGIDO) else None
        )

        self.fight = False
        self.bugs = []
        self.horns = []
        self.loop = None

        self.hint_t = None
        self.hint_done = False

        self._t = 0.0

        self._synced = False
        self._scaled = {}
        self._rot = {}

    # ---- estado / guardado
    def save_data(self):
        """La pelea en curso se guarda como caja cerrada: al cargar se
        reinicia."""

        caja = self.caja

        if self.fight:
            caja = CAJA_CERRADA

        return {"caja": caja, "papel": self.papel}

    def _sync(self, game):
        """La caja esta en el nicho desde el principio del juego (cerrada;
        abierta si la mision ya se hizo y no habia datos guardados)."""

        if self._synced:
            return

        self._synced = True

        game.caja_mago_pelea = False

        if self.caja is not None:
            return

        book = _book(game)

        done = book is not None and any(
            q["id"] == "caja_mago" for q in book.quests[:book.index]
        )

        self.caja = CAJA_ABIERTA if done else CAJA_CERRADA

    def _mission_active(self, game):
        """True si la mision de la caja esta en curso y sin cumplir."""

        book = _book(game)
        quest = book.current() if book is not None else None

        return (
            quest is not None
            and quest.get("id") == "caja_mago"
            and book.active
            and not book.event_done
        )

    def start(self, game):
        """Al aceptar la mision (game.start_caja_mago)."""

        self._synced = True

        game.caja_mago_pelea = False

        if self.caja is None:
            self.caja = CAJA_CERRADA

    def _here(self, game):

        return game._m1_here()

    # ---- cosas que el juego consulta
    def targets(self):
        """Objetivos de las bolas de fuego (NO del melee)."""

        return [b for b in self.bugs if b.state != Tijereta.DYING]

    def solid_rects(self, game):

        if self.caja is None or not self._here(game):
            return []

        return [CAJA_RECT.copy()]

    def _near_caja(self, game):

        zone = CAJA_RECT.inflate(CAJA_REACH * 2, CAJA_REACH * 2)

        return zone.colliderect(game.player.rect)

    # ---- abrir la caja (tecla de usar)
    def try_open(self, game):
        """True si la tecla se uso con la caja (y no hay que seguir)."""

        self._sync(game)

        if (
            self.caja != CAJA_CERRADA
            or self.fight
            or not self._here(game)
            or not self._near_caja(game)
        ):
            return False

        # se ve desde el principio, pero solo se abre con la mision aceptada
        if not self._mission_active(game):

            game.show_message("La caja está cerrada")

            return True

        if REQUIRE_TORCH and not game._fire_available():

            game.show_message(
                "La caja no se abre: necesitas la antorcha para "
                "enfrentar lo que hay dentro"
            )

            return True

        self._open(game)

        return True

    def _open(self, game):

        self.caja = CAJA_ABIERTA
        self.fight = True

        game.caja_mago_pelea = True

        self.loop = build_loop(game.collision_map)

        self.bugs = []
        self.horns = []

        # salen de la caja: repartidas por el contorno cerca de ella
        base = self.loop.nearest(CAJA_RECT.center)
        gap = max(1, int(26.0 / SAMPLE))

        for k in range(COUNT):

            idx = base + (k - COUNT // 2) * gap

            self.bugs.append(
                Tijereta(self.loop, idx % self.loop.n, random.choice((1, -1)))
            )

        audio.play("chest_open")

        try:
            game.fx.chest_burst(*CAJA_RECT.center)
        except Exception:
            pass

        game.show_message("¡Algo salió de la caja!", (255, 214, 120))

        # la primera vez: pista para cambiar a bola de fuego
        if not self.hint_done and game.attack_mode == "golpe":
            self.hint_t = HINT_DELAY

    def reset_fight(self, game):
        """Si mueres (o se carga la partida) en plena pelea: no quedan
        Razorwigs y la caja vuelve a estar cerrada."""

        if not self.fight:
            return

        self.fight = False
        self.bugs = []
        self.horns = []
        self.hint_t = None

        game.caja_mago_pelea = False

        if self.caja == CAJA_ABIERTA:
            self.caja = CAJA_CERRADA

    # ---- ataque tijera
    def throw_horns(self, bug, game):

        target = pygame.Vector2(game.player.rect.center)

        d = target - bug.pos
        dist = d.length()

        direction = d / dist if dist > 1 else pygame.Vector2(1, 0)

        length = dist + HORN_EXTRA

        for side in (1, -1):
            self.horns.append(Horn(bug.pos, direction, length, side, bug))

    # ---- cada cuadro
    def update(self, dt, game):

        self._sync(game)

        if not self._here(game):
            return

        self._t += dt

        self._update_hint(dt, game)

        if self.fight:

            for bug in self.bugs:
                bug.update(dt, game, self)

            self._update_horns(dt, game)

            self._update_deaths(game)

        self._update_papel(game)

    def _update_hint(self, dt, game):

        if self.hint_t is None:
            return

        self.hint_t -= dt

        if self.hint_t > 0:
            return

        self.hint_t = None

        # solo si sigue en modo golpe y la pelea sigue
        if self.fight and game.attack_mode == "golpe" and game._fire_available():

            self.hint_done = True

            game.show_message(
                f"Antorcha: presiona {controls.label('attack_mode')} para "
                "cambiar entre golpe y bola de fuego"
            )

    def _update_horns(self, dt, game):

        body = game.player.rect

        for horn in self.horns:

            horn.update(dt, game.collision_map)

            if horn.dead or not horn.hits(body):
                continue

            player = game.player

            # los frames de invulnerabilidad son los del jugador
            # (Player.hurt): mientras dura, el golpe no cuenta
            if player.hurt(horn.pos):

                game.take_damage(
                    HORN_DAMAGE, common=True, source=horn.owner
                )

                away = pygame.Vector2(body.center) - horn.pos

                if away.length_squared() > 0.01:
                    player.kb_vel = away.normalize() * HORN_KNOCKBACK

            horn.dead = True

        self.horns = [h for h in self.horns if not h.dead]

    def _update_deaths(self, game):

        for bug in list(self.bugs):

            if bug.state == Tijereta.DYING and not getattr(bug, "counted", False):

                bug.counted = True

                game.count_stat("kills")

            if bug.state == Tijereta.DYING and bug.t >= DEATH_TIME:
                self.bugs.remove(bug)

        if self.fight and not self.bugs:
            self._finish(game)

    def _finish(self, game):
        """Murieron las COUNT: la mision queda cumplida y cae el papel."""

        self.fight = False
        self.horns = []

        game.caja_mago_pelea = False

        self.papel = PAPEL_PENDIENTE

        book = _book(game)

        if book is not None:
            book.complete_event(game, "caja_mago")

        game.show_message("Algo cayó de la caja: ¡un papel!", (255, 230, 170))

    def _update_papel(self, game):

        if self.papel != PAPEL_PENDIENTE or self.fight:
            return

        d = pygame.Vector2(game.player.rect.center).distance_to(PAPEL_POS)

        if d <= PAPEL_PICKUP:

            self.papel = PAPEL_RECOGIDO

            audio.play("pickup")

            game.show_message("Recogiste el papel del mago", (255, 230, 170))

    # ---- dibujo
    def _scaled_img(self, key, img, size):

        k = (key, size)

        out = self._scaled.get(k)

        if out is None:

            out = pygame.transform.scale(img, size)
            self._scaled[k] = out

        return out

    def draw(self, screen, camera, game):

        self._sync(game)

        if not self._here(game):
            return

        zoom = camera.zoom

        # caja
        if self.caja is not None:

            dest = camera.apply(CAJA_RECT)

            size = (max(2, dest.width), max(2, dest.height))

            img = _caja_img(self.caja == CAJA_ABIERTA)

            screen.blit(
                self._scaled_img(
                    "caja_a" if self.caja == CAJA_ABIERTA else "caja_c",
                    img, size,
                ),
                dest.topleft,
            )

        # papel
        if self.papel == PAPEL_PENDIENTE and not self.fight:

            bob = math.sin(self._t * 3.0) * 1.2

            px = int(PAPEL_DRAW * zoom)

            img = self._scaled_img("papel", _papel_img(), (px, px))

            cx = PAPEL_POS[0] * zoom - camera.x
            cy = (PAPEL_POS[1] + bob) * zoom - camera.y

            glow = pygame.Surface((px * 2, px * 2), pygame.SRCALPHA)

            pygame.draw.circle(
                glow, (255, 230, 150, 50), (px, px), px
            )

            screen.blit(glow, glow.get_rect(center=(cx, cy)))
            screen.blit(img, img.get_rect(center=(cx, cy)))

        # razorwigs
        for bug in sorted(self.bugs, key=lambda b: b.pos.y):
            self._draw_bug(screen, camera, bug)

        # cuernos
        for horn in self.horns:
            self._draw_horn(screen, camera, horn)

    def _draw_bug(self, screen, camera, bug):

        zoom = camera.zoom

        k = 1.0
        alpha = 255

        if bug.state == Tijereta.DYING:

            f = min(1.0, bug.t / DEATH_TIME)

            k = 1.0 - 0.4 * f
            alpha = int(255 * (1.0 - f))

        side = max(2, int(DRAW_SIZE * zoom * k))

        # rotada hacia donde camina (en pasos de 15 grados)
        step = int(round(bug.heading / 15.0)) % 24

        frame = bug.frame()

        key = (id(frame), side, step)

        img = self._rot.get(key)

        if img is None:

            if len(self._rot) > 1500:
                self._rot.clear()

            scaled = pygame.transform.scale(frame, (side, side))

            img = (
                scaled if step == 0
                else pygame.transform.rotate(scaled, -step * 15.0)
            )

            self._rot[key] = img

        if bug.flash > 0:

            img = img.copy()
            img.fill((130, 130, 130, 0), special_flags=pygame.BLEND_RGBA_ADD)

        if alpha < 255:

            img = img.copy()
            img.set_alpha(alpha)

        dest = camera.apply(bug.rect)

        center = dest.center

        shadow = pygame.Surface(
            (max(2, int(side * 0.6)), max(2, int(side * 0.28))),
            pygame.SRCALPHA,
        )

        pygame.draw.ellipse(
            shadow, (0, 0, 0, int(70 * alpha / 255)), shadow.get_rect()
        )

        screen.blit(
            shadow,
            shadow.get_rect(center=(center[0], center[1] + int(side * 0.18))),
        )

        screen.blit(img, img.get_rect(center=center))

    def _draw_horn(self, screen, camera, horn):

        zoom = camera.zoom

        side = max(2, int(HORN_DRAW * zoom))

        step = int(round(horn.angle / 10.0)) % 36

        src = _horn_img(horn.side)

        key = ("horn", horn.side, side, step)

        img = self._rot.get(key)

        if img is None:

            scaled = pygame.transform.scale(src, (side, side))

            img = (
                scaled if step == 0
                else pygame.transform.rotate(scaled, -step * 10.0)
            )

            self._rot[key] = img

        cx = horn.pos.x * zoom - camera.x
        cy = horn.pos.y * zoom - camera.y

        screen.blit(img, img.get_rect(center=(cx, cy)))

    def draw_prompt(self, screen, camera, game, icon):
        """El icono de la tecla de usar sobre la caja cerrada."""

        if (
            self.caja != CAJA_CERRADA
            or self.fight
            or not self._here(game)
            or icon is None
            or not self._near_caja(game)
        ):
            return

        dest = camera.apply(CAJA_RECT)

        screen.blit(
            icon, icon.get_rect(midbottom=(dest.centerx, dest.top - 6))
        )


# =========================================================================
# AUXILIARES
# =========================================================================

def _book(game):
    """El libro de misiones de Tumbaldo (el enano)."""

    books = getattr(game, "quest_books", None) or {}

    return books.get("enano") or getattr(game, "quests", None)