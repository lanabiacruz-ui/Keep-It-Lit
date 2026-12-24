"""Mision 10 "La caja del mago" (Tumbaldo): la caja, las Razorwigs y el papel.

COMO FUNCIONA
- Al aceptar la mision el juego llama a start_caja_mago() y aparece la CAJA
  cerrada en el nicho de la derecha de la casita de Tumbaldo (mapa 1).
- Con la tecla de usar (F) cerca de la caja se abre y salen COUNT Razorwigs.
- La Razorwig es un escarabajo que SOLO se mueve por el cuadrado de la sala
  central (un rectangulo pegado a las paredes). Al llegar a una puerta la
  SALTA con un arco hacia el centro de la sala; nunca entra al pasillo ni al
  nicho.
  Se mueve con un patron fijo (no huye de ti): da vueltas a velocidad pareja
  y, cuando dos se chocan, las dos se dan vuelta. Nunca se atraviesan. Los
  golpes no les hacen nada: solo las bolas de fuego (HP impactos).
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
    tijereta_regenerar.png (6), cuerno.png (32x32),
    caja_mago_cerrada.png y caja_mago_abierta.png (128x56),
    papel_mago.png (32x32).
Los sprites de la criatura tienen las patas ABAJO; se rotan para que las
patas miren siempre a la pared, tambien en el salto.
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
HP = 2                       # bolas de fuego para matarla
HIT_SIZE = 22                # lado del rect de impacto (mundo)
DRAW_SIZE = 27               # lado dibujado de un cuadro de 64x64 (mundo)

WALK_SPEED = 55.0            # px/s dando vueltas (siempre igual)
WALK_FPS = 9.0               # cuadros por segundo caminando
EMERGE_FIRST = 0.6           # la caja tiembla antes de que salga la primera (s)
EMERGE_GAP = 0.7             # tiempo minimo entre una y la siguiente (s)
EMERGE_TIME = 0.75           # lo que dura el brinco desde la caja (s)
EMERGE_LIFT = 30             # altura de ese brinco (px del mundo)
BUMP_DIST = 40.0             # distancia a la que dos chocan (px)

DEATH_TIME = 0.45            # segundos del desvanecido al morir
HIT_FLASH = 0.15             # destello blanco al recibir un impacto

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
HORN_HIT_RADIUS = 13.0       # radio de impacto (mundo)
HORN_TIME = 2.2              # duracion del vuelo (s)
HORN_WIDTH = 70.0            # desvio lateral maximo W (px)
HORN_EXTRA = 40.0            # L = distancia al jugador + esto
HORN_TILT = 48               # hacia donde mira la punta en cuerno.png
HORN_DRAW = 23               # lado dibujado del sprite (mundo)

# ---- caja y papel -------------------------------------------------------
CAJA_RECT = pygame.Rect(1082, 458, 30, 13)    # donde se dibuja (y es solida)
CAJA_REACH = 14              # distancia desde la que funciona F
REQUIRE_TORCH = True         # sin antorcha no se abre (no se podria ganar)
PAPEL_POS = (1116, 486)      # centro del papel en el piso del nicho
PAPEL_DRAW = 14              # lado dibujado del papel (mundo)
PAPEL_PICKUP = 12            # distancia a la que se recoge solo
HINT_DELAY = 1.3             # espera antes de la pista de bola de fuego (s)

# ---- recorrido: el cuadrado de la sala central --------------------------
RING = pygame.Rect(836, 401, 218, 215)   # la linea por la que caminan (mundo)
# centro de cada puerta: x en las de arriba/abajo, y en las de los costados
DOOR_TOP = 942
DOOR_RIGHT = 520
DOOR_BOTTOM = 943
DOOR_LEFT = 518
JUMP_HALF = 24               # medio ancho del salto (cubre la puerta)
JUMP_DEPTH = 22              # cuanto se mete hacia el centro al saltar
CROUCH_TIME = 0.16           # se agacha antes de saltar (s)
AIR_TIME = 0.6               # tiempo en el aire (s)
LAND_TIME = 0.14             # aplastada al caer (s)
JUMP_LIFT = 24               # altura maxima sobre su sombra (px del mundo)
SAMPLE = 3.0                 # separacion entre puntos del recorrido (px)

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

            pygame.draw.lines(s, (220, 183, 161), False, pts, 3)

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
    """Cuerno con los mismos colores que los del bicho, punta a la derecha."""

    s = pygame.Surface((32, 32), pygame.SRCALPHA)

    pts = [
        (3, 12), (10, 9), (18, 10), (25, 14), (30, 21),
        (23, 19), (16, 18), (9, 19), (3, 17),
    ]

    pygame.draw.polygon(s, (220, 183, 161), pts)
    pygame.draw.lines(s, (141, 119, 105), False, pts[4:], 3)
    pygame.draw.polygon(s, (141, 119, 105), pts, 2)

    # la izquierda es el espejo vertical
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
    """El dibujo cuerno.png entero, tal cual (la punta mira arriba a la
    derecha). El cuerno izquierdo (side < 0) es su espejo."""

    img = _single(
        COMBAT_DIR / "cuerno.png",
        lambda: pygame.transform.rotate(_fb_horn(False), HORN_TILT),
    )

    return pygame.transform.flip(img, True, False) if side < 0 else img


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
    """Camino cerrado por la sala central (puntos del mundo).

    La posicion en el camino es `s`, un indice con decimales (1 unidad =
    SAMPLE px), asi que moverse es sumar velocidad / SAMPLE por segundo.
    """

    def __init__(self, points, air, out):

        self.pts = points
        self.n = len(points)
        self.air = air   # por punto: altura del salto (0 = en el piso)
        self.out = out   # por punto: angulo hacia su pared

    def height(self, s):
        """0 caminando; hasta 1 en lo mas alto de un salto."""

        return self.air[int(s % self.n)]

    def at(self, s):

        s %= self.n

        i = int(s)
        f = s - i

        a = self.pts[i]
        b = self.pts[(i + 1) % self.n]

        return a + (b - a) * f

    def wall(self, s):
        """Angulo (grados, y hacia abajo) hacia la pared de ese lado."""

        return self.out[int(s % self.n)]

    def nearest(self, pos):
        """Indice del punto mas cercano a pos."""

        best, best_d = 0, None

        for i, p in enumerate(self.pts):

            d = (p.x - pos[0]) ** 2 + (p.y - pos[1]) ** 2

            if best_d is None or d < best_d:
                best, best_d = i, d

        return best


def build_loop():
    """El cuadrado RING recorrido en sentido horario, con un arco hacia
    adentro en cada puerta."""

    left, top = RING.left, RING.top
    right, bottom = RING.right, RING.bottom

    # (esquina inicial, esquina final, hacia adentro, centro de la puerta)
    sides = (
        ((left, top), (right, top), (0, 1), (DOOR_TOP, top)),
        ((right, top), (right, bottom), (-1, 0), (right, DOOR_RIGHT)),
        ((right, bottom), (left, bottom), (0, -1), (DOOR_BOTTOM, bottom)),
        ((left, bottom), (left, top), (1, 0), (left, DOOR_LEFT)),
    )

    # primero el trazo fino: (punto, altura del salto)
    path = []

    for start, end, inward, door in sides:

        start = pygame.Vector2(start)
        end = pygame.Vector2(end)
        inward = pygame.Vector2(inward)
        door = pygame.Vector2(door)
        along = (end - start).normalize()

        wall = math.degrees(math.atan2(-inward.y, -inward.x))

        takeoff = door - along * JUMP_HALF
        landing = door + along * JUMP_HALF

        for k in range(100):
            path.append((start.lerp(takeoff, k / 100), 0.0, wall))

        for k in range(100):

            a = math.pi * k / 100

            point = (
                door
                - along * (JUMP_HALF * math.cos(a))
                + inward * (JUMP_DEPTH * math.sin(a))
            )

            path.append((point, math.sin(a), wall))

        for k in range(100):
            path.append((landing.lerp(end, k / 100), 0.0, wall))

    # despues, puntos a distancia pareja
    cum = [0.0]

    for i in range(len(path)):
        cum.append(cum[-1] + path[i][0].distance_to(path[(i + 1) % len(path)][0]))

    count = int(cum[-1] / SAMPLE)

    pts = []
    air = []
    out = []
    j = 0

    for k in range(count):

        d = cum[-1] * k / count

        while cum[j + 1] < d:
            j += 1

        span = cum[j + 1] - cum[j]
        f = 0.0 if span <= 0 else (d - cum[j]) / span

        pts.append(path[j][0].lerp(path[(j + 1) % len(path)][0], f))
        air.append(path[j][1])
        out.append(path[j][2])

    return Loop(pts, air, out)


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
        self.heading = loop.wall(self.s)   # hacia donde van las patas

        self.hp = HP
        self.state = self.WALK
        self.t = 0.0

        self.flash = 0.0
        self.anim = random.random()
        self.moving = False
        self.shoot_cd = random.uniform(*SHOOT_FIRST)
        self.thrown = False

        # salida de la caja: boxed = todavia adentro; out_t = segundos
        # brincando hacia la pared (None = ya salio)
        self.boxed = False
        self.out_t = None

        # salto: None en el piso; si no, segundos desde que se agacho
        self.jump_t = None
        self.jump_from = 0.0
        self.jump_len = 0.0
        self.lift = 0.0      # altura sobre el piso
        self.squash = 0.0    # >0 aplastada, <0 estirada

        self.rect = pygame.Rect(0, 0, HIT_SIZE, HIT_SIZE)
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    # ---- lo que usan las bolas de fuego
    @property
    def dead(self):

        return self.state == self.DYING

    def take_damage(self, amount):
        """Cuenta IMPACTOS, no daño: con HP impactos muere."""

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

    # ---- movimiento por el cuadrado
    @property
    def jumping(self):

        return self.jump_t is not None

    # ---- choques
    def _occupied(self):
        """Puntos del recorrido que ocupa (en un salto: donde sale y cae)."""

        if self.boxed:
            return ()

        if self.jump_t is None:
            return (self.s,)

        return (self.jump_from, self.jump_from + self.jump_len)

    def _blocked(self, way, others):
        """True si hay otra en el camino yendo en sentido `way`."""

        reach = BUMP_DIST / SAMPLE

        # antes de saltar, todo el arco y la caida tienen que estar libres
        s = self.s + way

        while self.loop.height(s) > 0:
            s += way
            reach += 1

        return any(
            0 <= ((point - self.s) * way) % self.loop.n <= reach
            for other in others
            if other is not self and not other.dead
            for point in other._occupied()
        )

    def _start_jump(self):
        """Llego a una puerta: mide el arco y se agacha."""

        step = self.dir
        s = self.s

        while self.loop.height(s) > 0:
            s += step

        self.jump_from = self.s
        self.jump_len = s - self.s
        self.jump_t = 0.0

    def _jump(self, dt):

        self.jump_t += dt

        air = self.jump_t - CROUCH_TIME

        if air < 0:

            self.squash = self.jump_t / CROUCH_TIME

        elif air < AIR_TIME:

            p = air / AIR_TIME

            self.s = (self.jump_from + self.jump_len * p) % self.loop.n
            self.lift = JUMP_LIFT * 4 * p * (1 - p)
            self.squash = -abs(1 - 2 * p)

        elif air < AIR_TIME + LAND_TIME:

            self.s = (self.jump_from + self.jump_len) % self.loop.n
            self.lift = 0.0
            self.squash = 1.0 - (air - AIR_TIME) / LAND_TIME

        else:

            self.jump_t = None
            self.squash = 0.0

        self.pos = pygame.Vector2(self.loop.at(self.s))

        # sigue el arco; la altura se ve en la sombra, el tamaño y el estirado
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def _move(self, dt, speed, others=()):

        if self.jump_t is not None:
            self._jump(dt)
            return

        # choque: se da vuelta; si tiene una de cada lado, espera
        if self._blocked(self.dir, others):

            if not self._blocked(-self.dir, others):
                self.dir = -self.dir

            return

        nxt = (self.s + self.dir * speed / SAMPLE * dt) % self.loop.n

        if self.loop.height(nxt) > 0:
            self.s = nxt
            self._start_jump()
            return

        self.s = nxt

        self.pos = pygame.Vector2(self.loop.at(self.s))

        goal = self.loop.wall(self.s)

        # las patas van a la pared (en las esquinas gira suave)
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

    def release(self):
        """Empieza a salir de la caja."""

        self.boxed = False
        self.out_t = 0.0
        self._emerge(0.0)

    @property
    def outside(self):
        """Ya esta en la pared (se le puede pegar y ataca)."""

        return not self.boxed and self.out_t is None

    def _emerge(self, dt):

        self.out_t += dt

        p = min(1.0, self.out_t / EMERGE_TIME)

        start = pygame.Vector2(CAJA_RECT.center)

        self.pos = start.lerp(self.loop.at(self.s), p)
        self.rect.center = (
            round(self.pos.x),
            round(self.pos.y - EMERGE_LIFT * 4 * p * (1 - p)),
        )

        if p >= 1.0:
            self.out_t = None

    def update(self, dt, game, mgr):

        if self.boxed:
            return

        if self.out_t is not None:
            self._emerge(dt)
            return

        self.flash = max(0.0, self.flash - dt)

        if self.state == self.DYING:
            self.t += dt
            return

        target = pygame.Vector2(game.player.rect.center)

        self.moving = False

        # ---- ataque: aviso, lanzar, recuperar (sin dejar de moverse)
        if self.state == self.AIM:

            self.t += dt

            if self.t >= AIM_TIME:

                mgr.throw_horns(self, game)

                self.state = self.THROW
                self.t = 0.0

        elif self.state == self.THROW:

            self.t += dt

            if self.t >= THROW_TIME + RECOVER_TIME:

                self.state = self.BARE
                self.t = 0.0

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

        # ---- dar vueltas
        speed = WALK_SPEED

        self._move(dt, speed, mgr.bugs)

        self.moving = True
        # las patas solo se mueven en el piso
        if not self.jumping:
            self.anim += dt * WALK_FPS * max(1.0, speed / WALK_SPEED) ** 0.5

        # ---- empezar el ataque
        if self.state == self.WALK:

            self.shoot_cd -= dt

            if (
                self.shoot_cd <= 0
                and not self.jumping
                and self._sees(game, target)
            ):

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

    def debug_reset(self, game):
        """PRUEBA (F11): caja cerrada, sin bichos ni papel."""

        self.fight = False
        self.bugs = []
        self.horns = []
        self.hint_t = None
        self.caja = CAJA_CERRADA
        self.papel = None
        self._synced = True

        game.caja_mago_pelea = False

    def _here(self, game):

        return game._m1_here()

    # ---- cosas que el juego consulta
    @property
    def in_combat(self):
        """True desde que asoma la primera hasta que muere la ultima."""

        return self.fight and any(not b.boxed for b in self.bugs)

    def targets(self):
        """Objetivos de las bolas de fuego (NO del melee)."""

        return [
            b for b in self.bugs
            if b.outside and b.state != Tijereta.DYING
        ]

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

        self.loop = build_loop()

        self.bugs = []
        self.horns = []

        # las COUNT empiezan dentro de la caja y salen de a una al mismo
        # punto de la pared; se van alternando para un lado y para el otro
        spot = self.loop.nearest(CAJA_RECT.center)

        for k in range(COUNT):

            bug = Tijereta(self.loop, spot, -1 if k % 2 else 1)
            bug.boxed = True

            self.bugs.append(bug)

        self.out_cd = EMERGE_FIRST

        audio.play("chest_open")

        game.discover_enemy("tijereta")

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
    def _release(self, dt, game):
        """Saca la siguiente de la caja cuando hay lugar en la pared."""

        self.out_cd -= dt

        nxt = next((b for b in self.bugs if b.boxed), None)

        if nxt is None or self.out_cd > 0:
            return

        spot = self.loop.at(nxt.s)

        for other in self.bugs:

            for point in other._occupied():

                if self.loop.at(point).distance_to(spot) < BUMP_DIST * 1.5:
                    return

        nxt.release()

        self.out_cd = EMERGE_GAP

        try:
            game.fx.chest_burst(*CAJA_RECT.center)
        except Exception:
            pass

    def update(self, dt, game):

        self._sync(game)

        if not self._here(game):
            return

        self._t += dt

        self._update_hint(dt, game)

        if self.fight:

            self._release(dt, game)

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

            # el papel es un item de verdad (click derecho: leerlo). Si no
            # hay lugar, queda en el piso hasta que liberes un casillero.
            if game._free_slot_for("papel_mago") is None:

                game.show_message("Inventario lleno", (255, 230, 170))
                return

            from world.items import WorldItem

            self.papel = PAPEL_RECOGIDO

            game.pick_up_item(WorldItem("papel_mago", *PAPEL_POS))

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

            # tiembla mientras queden bichos adentro
            if self.fight and any(b.boxed for b in self.bugs):
                dest.x += round(math.sin(self._t * 45.0) * zoom)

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

            if bug.boxed:
                continue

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

        # cuanto esta en el aire (0 a 1): mas alta, un poco mas grande
        high = bug.lift / JUMP_LIFT
        k *= 1.0 + 0.35 * high

        # saliendo de la caja: arranca chiquita y crece
        if bug.out_t is not None:
            k *= 0.4 + 0.6 * bug.out_t / EMERGE_TIME

        side = max(2, int(DRAW_SIZE * zoom * k))

        # las patas (abajo en el dibujo) apuntan a la pared
        step = int(round(bug.heading / 15.0)) % 24

        frame = bug.frame()

        # se estira y se aplasta en el eje de las patas
        w = max(1, int(side * (1 + 0.22 * bug.squash)))
        h = max(1, int(side * (1 - 0.22 * bug.squash)))

        key = (id(frame), w, h, step)

        img = self._rot.get(key)

        if img is None:

            if len(self._rot) > 1500:
                self._rot.clear()

            img = pygame.transform.rotate(
                pygame.transform.scale(frame, (w, h)), 90 - step * 15.0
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

        if bug.out_t is not None:
            screen.blit(img, img.get_rect(center=center))
            return

        # la sombra queda pegada a la pared (la linea por donde camina),
        # mas chica cuanto mas se aleja al saltar
        angle = math.radians(bug.loop.wall(bug.s))
        out = (round(math.cos(angle)), round(math.sin(angle)))

        x, y = bug.pos.x, bug.pos.y

        if out[0]:
            x = RING.right if out[0] > 0 else RING.left
        else:
            y = RING.bottom if out[1] > 0 else RING.top

        ground = camera.apply(pygame.Rect(round(x), round(y), 0, 0))
        sk = 1.0 - 0.45 * high

        long = max(2, int(side * 0.6 * sk))
        thin = max(2, int(side * 0.22 * sk))

        shadow = pygame.Surface(
            (thin, long) if out[0] else (long, thin), pygame.SRCALPHA
        )

        pygame.draw.ellipse(
            shadow, (0, 0, 0, int(70 * alpha / 255)), shadow.get_rect()
        )

        screen.blit(
            shadow,
            shadow.get_rect(center=(
                ground.x + out[0] * int(side * 0.32),
                ground.y + out[1] * int(side * 0.32),
            )),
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

            # la punta va hacia adelante
            tilt = HORN_TILT if horn.side > 0 else 180 - HORN_TILT

            img = pygame.transform.rotate(scaled, -step * 10.0 - tilt)

            self._rot[key] = img

        cx = horn.pos.x * zoom - camera.x
        cy = horn.pos.y * zoom - camera.y

        screen.blit(img, img.get_rect(center=(cx, cy)))

    def draw_prompt(self, screen, camera, game, icon):
        """El icono de la tecla de usar sobre la caja cerrada (solo cuando
        la mision ya te pidio abrirla)."""

        if (
            not self._mission_active(game)
            or self.caja != CAJA_CERRADA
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