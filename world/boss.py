"""Jefe de la Zona 1: Ananthra (la Piña Colosal).

Este archivo no importa nada de arena.py (para no hacer imports circulares).

Sprites propios (carpeta assets/maps/combate/), todos PNG con fondo transparente:
    jefe_pina.png               cuerpo (cuadrado). Opcional: jefe_pina_anim.png
                                (tira horizontal de cuadros cuadrados)
    jefe_pina_fase2.png         opcional, cuerpo de la fase 2 (o _fase2_anim.png)
    jefe_pina_golpe.png         opcional, cuando recibe un golpe
    jefe_pina_fragmentos.png    tira de 12 cuadros (uno por fragmento)
                                o jefe_pina_fragmento.png (uno solo para todos)
    jefe_pina_barra_fondo.png       barra de vida: hueco oscuro
    jefe_pina_barra_golpe.png       barra de vida: rastro del daño
    jefe_pina_barra_vida.png        barra de vida: relleno fase 1
    jefe_pina_barra_vida_fase2.png  barra de vida: relleno fase 2
    jefe_pina_barra_marco.png       barra de vida: marco y cara (va arriba)
                                (las 5 de 1120x192, mismo lienzo)

El tamaño en el juego NO depende de la resolucion de tu imagen: el cuerpo mide
BASE_SIZE y cada fragmento FRAG_SIZE (unidades de mundo, ver mas abajo). Podes
dibujar los pngs a 160px, 640px o lo que quieras: se escalan a ese tamaño (con
suavizado si la imagen es mas grande). El tamaño tambien cambia mientras el
jefe se agranda o se achica, que es parte de su ataque. Si falta algun archivo
se dibuja un reemplazo provisorio.

Patron (se repite en bucle):
    rodar -> agrandarse -> mantener -> achicarse -> sigue rodando hasta que
    ve un buen momento -> se divide en 12 sin frenar
    -> (la primera vez de cada vuelta) rueda, frena a recargar, marcan el
    piso las lineas de su recorrido y las embiste a toda velocidad
    -> las partes rebotan por toda la sala (hay que esquivarlas, no se les
    puede pegar) -> vuelven y se juntan
    -> rodar -> agrandarse -> mantener -> achicarse
    -> invoca 5 de cada enemigo -> sigue activo mientras peleas -> cuando
    mataste a todos vuelve a empezar.

Se le puede pegar siempre que este entero. A la mitad de la vida pasa a la
Fase 2: todo va mas rapido (PHASE2_SPEED).
"""

import copy
import math
import random
from pathlib import Path

import pygame

from world import boss_fx


from core.fonts import load_font
BOSS_NAME = "ANANTHRA"

# Vida total. El golpe del jugador hace 1 (fosforo/vela) o 2 (antorcha).
BOSS_HP = 360.0

# El juego dibuja con zoom x4: 1 unidad de mundo = 4 pixeles de sprite.
REF_ZOOM = 4

# Tamano del jefe en el juego (unidades de mundo; 1 unidad = 4 px en pantalla
# con el zoom normal). Es fijo: no sale del tamano del png. Para hacerlo mas
# grande o chico cambia estos dos numeros, no la imagen.
BASE_SIZE = 40.0     # cuerpo (equivale a un png de 160px a escala 1:1)
FRAG_SIZE = 14.0     # cada fragmento (equivale a 56px a escala 1:1)

# Si no hay sprite propio: tamano (en unidades de mundo) de los fragmentos
# del reemplazo provisorio.
DEFAULT_FRAG = 18.0

# Cuanto se agranda (multiplo de su tamano normal) y tope respecto a la sala.
MAX_MULT = 2.4
MAX_ROOM_FRACTION = 0.8

# En fase 2 todo (movimiento, tiempos, ataques) corre a esta velocidad.
PHASE2_SPEED = 1.1

# Girar el sprite mientras rueda (como la piña normal). Ponelo en False si
# tu dibujo tiene cara y no queres que gire.
ROTATE_SPRITE = True

ANIM_FRAME = 0.14

INTRO_TIME = 1.8

ROLL_SPEED = 155.0  # Mas rapido, conservando los rebotes originales
ROLL_TIME = 5.0
GROW_TIME = 2.0
HOLD_TIME = 1.6
SHRINK_TIME = 1.5

# cuando fragmentarse (mientras rueda, sin ir a ningun punto fijo)
SEEK_MIN = 0.5          # rueda al menos esto antes de decidir
SEEK_MAX = 4.0          # si no aparece un buen momento, se divide igual
SPLIT_WALL = 0.22       # lejos de las paredes: fraccion del lado menor
SPLIT_NEAR = 45.0       # no si estas pegado a el...
SPLIT_FAR = 150.0       # ...ni si estas muy lejos
SPLIT_SPEED = 0.55      # cuanto de su velocidad mantiene mientras avisa
CORE_SPEED = 0.40       # idem mientras las partes vuelven
SPLIT_WIND = 1.1

FRAG_COUNT = 12

# los fragmentos se dibujan DESPUES de la oscuridad (ver draw_fx), asi se ven
# siempre aunque esten lejos de tu luz: antes quedaban casi negros y parecian
# invisibles. Poner en False para volver a que los tape la oscuridad.
FRAGS_ALWAYS_VISIBLE = True
FRAG_SPEED = 175.0
FRAG_TIME = 4.5
REGROUP_START = 120.0
REGROUP_ACCEL = 200.0
REGROUP_MAX = 300.0
REGROUP_TIMEOUT = 7.0

# embestida: recarga, marca las lineas en el piso y las recorre
CHARGE_TIME = 0.8       # cuanto tarda en salir (tiempo para correrse)
LINES_IN = 0.2          # en cuanto aparecen todas las lineas
DASH_LINES = (6, 8)     # cantidad de tramos en fase 1 y fase 2
DASH_SPEED = 1100.0
# en fase 2 (valores reales, en segundos y px/s): mas aviso y menos velocidad
CHARGE_TIME_P2 = 1.4
DASH_SPEED_P2 = 850.0
DASH_TOTAL = 10         # con clones: lineas entre todas (asi hay por donde pasar)

# descanso (despues de las piñitas): quieta, y tira un charco verde
REST_TIME = 5.0         # cuanto se queda quieta para que le pegues
REST_THROW = 1.0        # en que momento tira el charco
PANT_PERIOD = 0.9       # cada cuanto jadea mientras esta cansada
REST_WARN = 1.2         # ultimos segundos: avisa que se recupera
GOO_MAX = 6             # charcos como maximo a la vez
GOO_RADIUS = 48.0       # tamano (mundo)
GOO_SPEED = 32.0        # se mueven despacio, rebotando
GOO_SLOW = 0.35         # tu velocidad adentro (0.35 = muy lento)

# clones verdes (fase 2): uno al empezar la fase y otro en cada vuelta
CLONE_MAX = 1           # un solo clon: uno solo en toda la pelea (no se puede matar)
CLONE_GRACE = 1.2       # al salir no lastima durante este tiempo

SUMMON_WIND = 1.3
SUMMON_REST = 1.3
SUMMON_COUNT = 6
WAIT_MIN = 1.0

PHASE_TIME = 2.2
DYING_TIME = 4.6

# cada tanto, mientras se rompe, suelta un crujido (evento "crack")
CRACK_EVERY = 0.75

BODY_DAMAGE = 0.25
FRAG_DAMAGE = 0.25

# Con cuanta fuerza empuja al jugador al tocarlo
CONTACT_PUSH = 300.0

BOUNCE_AIM = 0.6

# anti "me quedo en la esquina": a menos de CORNER_ZONE px de dos paredes,
# la piña va a buscarte y pega con todo su cuadrado (llega a la esquina)
CORNER_ZONE = 40
CORNER_HOMING = 3.0     # que tan rapido dobla hacia vos

CYCLE = (
    "roll", "grow", "hold", "shrink", "seek", "split", "frags", "regroup",
    "roll", "charge", "dash",
    "roll", "grow", "hold", "shrink", "summon",
)

FLASH_TIME = 0.10

BAR_NAME_TOP = 104
BAR_TOP = 128
BAR_HEIGHT = 20


def _ease(k):

    k = max(0.0, min(1.0, k))

    return k * k * (3.0 - 2.0 * k)


def _lerp(a, b, k):

    return a + (b - a) * k


def _quant(radius):

    return max(8, int(round(radius / 8.0)) * 8)


# ------------------------------------------------------------------- sprites


def _placeholder_body():
    """Reemplazo provisorio (160x160) hasta que estén tus dibujos."""

    s = 160
    surf = pygame.Surface((s, s), pygame.SRCALPHA)

    pygame.draw.ellipse(surf, (230, 160, 40), (20, 36, 120, 116))
    pygame.draw.ellipse(surf, (120, 70, 20), (20, 36, 120, 116), 4)

    for i in range(-3, 4):

        pygame.draw.line(
            surf, (160, 100, 30), (80 + i * 18, 40), (80 + i * 18 + 40, 150), 2
        )
        pygame.draw.line(
            surf, (160, 100, 30), (80 + i * 18 + 40, 40), (80 + i * 18, 150), 2
        )

    for dx, h in ((-28, 30), (-12, 40), (4, 46), (20, 40), (36, 30)):

        pygame.draw.polygon(
            surf, (50, 140, 60),
            [(80 + dx - 8, 44), (80 + dx, 38 - h // 2), (80 + dx + 8, 44)]
        )

    pygame.draw.circle(surf, (30, 20, 10), (62, 88), 8)
    pygame.draw.circle(surf, (30, 20, 10), (98, 88), 8)
    pygame.draw.line(surf, (30, 20, 10), (56, 76), (72, 82), 4)
    pygame.draw.line(surf, (30, 20, 10), (104, 76), (88, 82), 4)

    return surf


def _placeholder_frag(i):

    s = 72
    surf = pygame.Surface((s, s), pygame.SRCALPHA)

    pygame.draw.circle(surf, (230, 160, 40), (s // 2, s // 2), 30)
    pygame.draw.circle(surf, (120, 70, 20), (s // 2, s // 2), 30, 3)
    pygame.draw.line(surf, (160, 100, 30), (20, 22), (52, 52), 2)
    pygame.draw.line(surf, (160, 100, 30), (52, 22), (20, 52), 2)

    return surf


def _tint(frame):

    img = frame.copy()
    img.fill((255, 175, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)

    return img


def _flash(frame):

    img = frame.copy()
    img.fill((170, 170, 170, 0), special_flags=pygame.BLEND_RGB_ADD)

    return img


class BossArt:
    """Carga los sprites del jefe (ver docstring del archivo)."""

    def __init__(self, folder, load_image, load_strip):

        body = (
            load_strip(folder / "jefe_pina_anim.png")
            or load_strip(folder / "jefe_pina.png")
        )

        self.custom = bool(body)

        if not body:
            body = [_placeholder_body()]

        body2 = (
            load_strip(folder / "jefe_pina_fase2_anim.png")
            or load_strip(folder / "jefe_pina_fase2.png")
        )

        if not body2:
            body2 = [_tint(f) for f in body]

        hit = load_image(folder / "jefe_pina_golpe.png")

        frags = (
            load_strip(folder / "jefe_pina_fragmentos.png")
            or load_strip(folder / "jefe_pina_fragmento.png")
        )

        custom_frags = bool(frags)

        if not frags:
            frags = [_placeholder_frag(i) for i in range(FRAG_COUNT)]

        self.body = (body, body2)
        self.hit = (
            (hit, hit) if hit is not None
            else (_flash(body[0]), _flash(body2[0]))
        )
        self.frags = frags
        self.frags_hit = [_flash(f) for f in frags]

        # tamano fijo en el juego, sin importar la resolucion de los pngs
        self.base_size = BASE_SIZE
        self.frag_size = FRAG_SIZE if custom_frags else DEFAULT_FRAG


# ------------------------------------------------------------------ fragmentos


class Fragment:
    """Una de las 12 partes. No se le puede pegar: hay que esquivarla."""

    def __init__(self, index, size, pos, vel):

        self.index = index
        self.size = size

        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)

        side = max(4, int(round(size)))

        self.rect = pygame.Rect(0, 0, side, side)
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        self.spin = random.uniform(0, 360)
        self.speed = self.vel.length()

    def sync(self):

        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def bounce_move(self, dt, room):

        self.pos += self.vel * dt

        half = self.size / 2

        if self.pos.x - half < room.left:
            self.pos.x = room.left + half
            self.vel.x = abs(self.vel.x)
        elif self.pos.x + half > room.right:
            self.pos.x = room.right - half
            self.vel.x = -abs(self.vel.x)

        if self.pos.y - half < room.top:
            self.pos.y = room.top + half
            self.vel.y = abs(self.vel.y)
        elif self.pos.y + half > room.bottom:
            self.pos.y = room.bottom - half
            self.vel.y = -abs(self.vel.y)

        self.spin = (
            self.spin + math.degrees(self.vel.x * dt / max(1.0, half))
        ) % 360.0

        self.sync()


# ------------------------------------------------------------------------ jefe


class PinaBoss:

    is_boss = True
    aura = True             # los clones verdes no llevan el aura naranja
    HIT_SFX = "hit_pina"
    DIE_SFX = None
    fixed = False
    contact_damage = False
    precise_hit = True
    attached = False
    codex_key = "jefe_pina"
    touch_cd = 0.0
    stun = 0.0

    def __init__(self, x, y, room, art, hp=BOSS_HP, intro_time=INTRO_TIME,
                 hold_time=0.0):

        self.room = room
        self.art = art

        self.base = float(art.base_size)
        self.frag_size = float(art.frag_size)

        self.max_size = min(
            self.base * MAX_MULT,
            min(room.width, room.height) * MAX_ROOM_FRACTION
        )
        self.max_size = max(self.max_size, self.base)

        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2()

        self.size = self.base * 0.35

        self.rect = pygame.Rect(0, 0, 8, 8)

        self.max_hp = float(hp)
        self._hp = float(hp)
        self.shown_hp = float(hp)

        self.phase = 1
        self.pending_phase = False

        self.flash = 0.0
        self.shake = 0.0
        self.spin = 0.0
        self.anim_t = 0.0

        self.intro_time = float(intro_time)
        self.spawn_t = self.intro_time

        # despues de aparecer se queda quieto este tiempo (la presentacion)
        self.hold_after = float(hold_time)
        self.hold_t = 0.0

        self._crack_t = 0.0

        self.state = "intro"
        self.step = -1
        self.t = 0.0

        self.fragments = []
        self.absorbed = 0
        self.summoned = False

        # clones verdes de la fase 2
        self.clones = []
        self._prev_state = ""

        # charcos verdes: [posicion, velocidad]; quedan toda la pelea
        self.goos = []
        self._goo_thrown = False

        # embestida: puntos que le faltan recorrer
        self.path = []
        self.dash_from = pygame.Vector2(self.pos)
        self._lines = None
        self._goo_img = None

        # la arena lo actualiza: cuantos enemigos invocados siguen vivos
        self.minions = 0

        self.summon_request = False
        self.events = []

        # donde ocurrio el ultimo evento (la arena lo usa para las chispas y
        # el temblor: world/arena.py _boss_event). Sin esto, el "wallhit" de
        # la piña rodando rompia el juego (AttributeError: event_pos)
        self.event_pos = pygame.Vector2(self.pos)

        self.dying = False
        self.dying_t = 0.0
        self.cleanup_done = False
        self.fx_cd = 0.0

        self.ring_t = 99.0

        self._cache = {}
        self._aura = {}
        self._shadow = {}

        self._sync_rect()

    # ------------------------------------------------------------------ vida

    @property
    def hp(self):

        return self._hp

    @hp.setter
    def hp(self, value):

        if value < self._hp:

            if self.invulnerable:
                return

            half = self.max_hp * 0.5

            # no se puede saltear la fase 2 de un solo golpe
            if self.phase == 1 and value <= half:
                value = half
                self.pending_phase = True

        self._hp = min(value, self.max_hp)

    @property
    def spawning(self):

        return self.spawn_t > 0

    @property
    def invulnerable(self):

        # Solo mientras aparece o se esta muriendo. El resto del tiempo
        # recibe dano.
        return self.spawning or self.dying or self.hold_t > 0

    @property
    def dying_k(self):

        return 1.0 - max(0.0, self.dying_t) / DYING_TIME

    @property
    def dead(self):

        return self.dying and self.dying_t <= 0

    def take_damage(self, amount):

        if self.invulnerable or self.dead:
            return 0

        self.hp -= amount
        self.flash = FLASH_TIME

        return amount

    def hit_targets(self):
        """A quien se le puede pegar. Los fragmentos NO se pueden golpear."""

        if self.spawning or self.dying or self.hold_t > 0:
            return []

        if self.state in ("frags", "regroup"):
            return []

        return [self]

    # ----------------------------------------------------------------- dano

    def contact_hit(self, body):
        """(dano, punto de origen) si el jefe o un clon toca al jugador."""

        for who in [self] + self.clones:

            hit = PinaBoss._own_hit(who, body)

            if hit is not None:
                return hit

        return None

    def _cornered(self, point):

        x, y = point

        return (
            min(x - self.room.left, self.room.right - x) < CORNER_ZONE
            and min(y - self.room.top, self.room.bottom - y) < CORNER_ZONE
        )

    def _own_hit(self, body):

        if self.spawning or self.dying or self.hold_t > 0:
            return None

        # descansando no lastima: es el momento de pegarle
        if self.state == "rest":
            return None

        if self.state in ("frags", "regroup"):

            for frag in self.fragments:

                if frag.rect.colliderect(body):
                    return FRAG_DAMAGE, frag.pos

            return None

        if self._cornered(body.center):

            square = pygame.Rect(0, 0, round(self.size), round(self.size))
            square.center = (round(self.pos.x), round(self.pos.y))

            if square.colliderect(body):
                return BODY_DAMAGE, self.pos

        radius = self.size * 0.5 * 0.9

        at = self.pos

        if self.state == "dash":

            # el punto de todo lo que avanzo este cuadro mas cercano a vos
            move = self.pos - self.dash_from

            if move.length_squared() > 0:

                k = (
                    pygame.Vector2(body.center) - self.dash_from
                ).dot(move) / move.length_squared()

                at = self.dash_from + move * max(0.0, min(1.0, k))

        nx = max(body.left, min(at.x, body.right))
        ny = max(body.top, min(at.y, body.bottom))

        if math.hypot(nx - at.x, ny - at.y) < radius:
            return BODY_DAMAGE, at

        return None

    # ----------------------------------------------------------------- luces

    def lights(self):

        out = []

        if self.dead:
            return out

        for clone in self.clones:
            out.extend(clone.lights())

        if self.state in ("frags", "regroup"):

            for frag in self.fragments:
                out.append((frag.pos.x, frag.pos.y, 24))

            if self.state == "regroup":
                out.append(
                    (self.pos.x, self.pos.y, _quant(self.size * 0.9 + 24))
                )

            return out

        out.append((self.pos.x, self.pos.y, _quant(self.size * 0.9 + 36)))

        return out

    # ---------------------------------------------------------------- estados

    def _emit(self, name, pos=None):

        self.events.append(name)

        self.event_pos = pygame.Vector2(self.pos if pos is None else pos)

    def _go(self, step):

        self.step = step % len(CYCLE)
        self.state = CYCLE[self.step]
        self.t = 0.0

        # cada vuelta de la fase 2 sale otro clon
        if self.step == 0 and self.phase == 2:
            self._spawn_clone()

        if self.state == "split":

            self.shake = 0.0

        elif self.state == "summon":

            self.vel.update(0, 0)
            self.summoned = False

        elif self.state == "charge":

            self.vel.update(0, 0)
            self.path = []

        elif self.state == "regroup":

            self.absorbed = 0

    def _next(self):

        self._go(self.step + 1)

    def _resume(self):
        """Despues de la fase: sigue el bucle, o espera si hay invocados."""

        if self.minions > 0:

            self.state = "wait"
            self.t = 0.0
            self._spawn_clone()

        else:

            self._go(0)

    def _sync_rect(self):

        side = max(2, int(round(self.size)))

        self.rect.size = (side, side)
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def _half(self):

        return min(
            self.size / 2, self.room.width / 2 - 1, self.room.height / 2 - 1
        )

    def _clamp(self):

        half = self._half()

        self.pos.x = max(self.room.left + half, min(self.pos.x, self.room.right - half))
        self.pos.y = max(self.room.top + half, min(self.pos.y, self.room.bottom - half))

    def update(self, dt, target):

        self.anim_t += dt

        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)

        if self.ring_t < 5.0:
            self.ring_t += dt

        if self.shown_hp > self._hp:
            self.shown_hp = max(
                self._hp, self.shown_hp - self.max_hp * 0.35 * dt
            )
        else:
            self.shown_hp = self._hp

        if self.dying:
            self._update_dying(dt)
            return

        if self._hp <= 0:
            self._begin_dying()
            return

        if self.spawning:

            self.spawn_t -= dt

            k = _ease(1.0 - max(0.0, self.spawn_t) / self.intro_time)

            raw = 1.0 - max(0.0, self.spawn_t) / self.intro_time

            self.size = _lerp(self.base * 0.35, self.base, k)

            # gira rapido y va frenando; tiembla cada vez mas fuerte
            self.spin += (60.0 + 420.0 * (1.0 - raw ** 2)) * dt
            self.shake = 0.4 + 2.2 * raw ** 1.5

            self._sync_rect()

            if self.spawn_t <= 0:

                self.ring_t = 0.0
                self.shake = 0.0
                self.flash = 0.12
                self._emit("slam")

                if self.hold_after > 0:

                    self.state = "idle"
                    self.hold_t = self.hold_after

                else:
                    self._go(0)

            return

        if self.hold_t > 0:

            # presentacion: respira quieto mientras sale el titulo
            self.hold_t -= dt

            s = ((self.spin + 180.0) % 360.0) - 180.0

            self.spin = s * max(0.0, 1.0 - 5.0 * dt)

            self.size = self.base * (1.0 + 0.02 * math.sin(self.anim_t * 2.6))
            self.shake = 0.0

            self._sync_rect()

            if self.hold_t <= 0:

                self.hold_t = 0.0
                self.spin = 0.0
                self.size = self.base
                self._go(0)

            return

        self._move_goos(dt)

        if self.pending_phase and self.state != "phase":
            self._begin_phase()

        # Fase 2: todo corre mas rapido (movimiento, tiempos y ataques)
        sdt = dt * (PHASE2_SPEED if self.phase == 2 else 1.0)

        handler = getattr(self, "_s_" + self.state)
        handler(sdt, pygame.Vector2(target))

        self._sync_rect()

        self._run_clones(dt, pygame.Vector2(target))

    # --- movimiento base

    def _roll_move(self, dt, target):

        speed = ROLL_SPEED

        cur = self.vel.length()

        if cur < 1.0:

            want = target - self.pos

            if want.length_squared() < 1.0:
                want = pygame.Vector2(1, 0).rotate(random.uniform(0, 360))

            self.vel = want.normalize() * speed

        else:

            cur += (speed - cur) * min(1.0, 4.0 * dt)
            self.vel.scale_to_length(cur)

        # estas arrinconado: dobla hacia vos
        if self._cornered(target) and self.pos.distance_squared_to(target) > 1:

            want = (target - self.pos).normalize() * speed
            turned = self.vel.lerp(want, min(1.0, CORNER_HOMING * dt))

            if turned.length_squared() > 1:
                self.vel = turned.normalize() * self.vel.length()

        self.pos += self.vel * dt

        half = self._half()

        hit_l = hit_r = hit_t = hit_b = False

        if self.pos.x - half < self.room.left:
            self.pos.x = self.room.left + half
            hit_l = True
        elif self.pos.x + half > self.room.right:
            self.pos.x = self.room.right - half
            hit_r = True

        if self.pos.y - half < self.room.top:
            self.pos.y = self.room.top + half
            hit_t = True
        elif self.pos.y + half > self.room.bottom:
            self.pos.y = self.room.bottom - half
            hit_b = True

        if hit_l or hit_r or hit_t or hit_b:
            self._bounce(target, hit_l, hit_r, hit_t, hit_b)

        self.spin = (
            self.spin + math.degrees(self.vel.x * dt / max(4.0, self.size / 2))
        ) % 360.0

    def _bounce(self, target, hit_l, hit_r, hit_t, hit_b):

        speed = max(1.0, self.vel.length())

        cur = self.vel / speed

        if hit_l:
            cur.x = abs(cur.x)
        if hit_r:
            cur.x = -abs(cur.x)
        if hit_t:
            cur.y = abs(cur.y)
        if hit_b:
            cur.y = -abs(cur.y)

        want = target - self.pos

        if want.length_squared() > 1.0:

            mix = cur * (1.0 - BOUNCE_AIM) + want.normalize() * BOUNCE_AIM

            if mix.length_squared() > 0.0001:

                mix = mix.normalize()

                # nunca volver contra la pared que acaba de tocar
                if hit_l:
                    mix.x = abs(mix.x) + 0.2
                if hit_r:
                    mix.x = -abs(mix.x) - 0.2
                if hit_t:
                    mix.y = abs(mix.y) + 0.2
                if hit_b:
                    mix.y = -abs(mix.y) - 0.2

                cur = mix.normalize()

        self.vel = cur * speed
        self._emit("bounce")

    # --- estados del patron

    def _s_roll(self, dt, target):

        self.t += dt
        self.shake = 0.0

        self._roll_move(dt, target)

        if self.t >= ROLL_TIME:
            self._next()

    def _s_grow(self, dt, target):

        self.t += dt

        k = _ease(self.t / GROW_TIME)

        self.size = _lerp(self.base, self.max_size, k)

        self._roll_move(dt, target)
        self._clamp()

        if self.t >= GROW_TIME:
            self._next()

    def _s_hold(self, dt, target):

        self.t += dt

        self.size = self.max_size

        self._roll_move(dt, target)
        self._clamp()

        if self.t >= HOLD_TIME:
            self._next()

    def _s_shrink(self, dt, target):

        self.t += dt

        k = _ease(self.t / SHRINK_TIME)

        self.size = _lerp(self.max_size, self.base, k)

        self._roll_move(dt, target)
        self._clamp()

        if self.t >= SHRINK_TIME:

            self.size = self.base
            self._next()

    def _good_moment(self, target):
        """Lejos de las paredes (las partes se abren para todos lados) y con
        el jugador a media distancia."""

        margin = min(self.room.width, self.room.height) * SPLIT_WALL

        open_space = (
            self.room.left + margin <= self.pos.x <= self.room.right - margin
            and self.room.top + margin <= self.pos.y <= self.room.bottom - margin
        )

        dist = self.pos.distance_to(target)

        return open_space and SPLIT_NEAR <= dist <= SPLIT_FAR

    def _s_seek(self, dt, target):

        self.t += dt
        self.size = self.base
        self.shake = 0.0

        self._roll_move(dt, target)

        if self.t >= SEEK_MAX or (
            self.t >= SEEK_MIN and self._good_moment(target)
        ):
            self._next()

    def _s_split(self, dt, target):

        self.t += dt

        k = min(1.0, self.t / SPLIT_WIND)

        self.shake = 0.5 + 2.5 * k
        self.size = self.base * (1.0 + 0.10 * math.sin(self.t * 28.0) * k)

        self.spin = (self.spin + 400.0 * k * dt) % 360.0

        # avisa sin frenar
        self._roll_move(dt * SPLIT_SPEED, target)
        self._clamp()

        if self.t >= SPLIT_WIND:
            self._burst()

    def _burst(self):

        offset = random.uniform(0, math.tau)

        self.fragments = []

        for i in range(FRAG_COUNT):

            angle = offset + i * math.tau / FRAG_COUNT

            direction = pygame.Vector2(math.cos(angle), math.sin(angle))

            vel = direction * FRAG_SPEED * random.uniform(0.9, 1.1)

            self.fragments.append(
                Fragment(i, self.frag_size, self.pos + direction * 8, vel)
            )

        self.size = self.base
        self.shake = 0.0
        self.ring_t = 0.0

        self._emit("split")

        self._go(self.step + 1)

    def _s_frags(self, dt, target):

        self.t += dt
        self.shake = 0.0

        for frag in self.fragments:
            frag.bounce_move(dt, self.room)

        if self.t >= FRAG_TIME:

            for frag in self.fragments:
                frag.speed = REGROUP_START

            self._go(self.step + 1)

    def _s_regroup(self, dt, target):

        self.t += dt
        self.shake = 0.0

        # el nucleo sigue rodando y las partes lo persiguen
        self._roll_move(dt * CORE_SPEED, target)
        self._clamp()

        keep = []

        for frag in self.fragments:

            to_core = self.pos - frag.pos
            dist = to_core.length()

            frag.speed = min(REGROUP_MAX, frag.speed + REGROUP_ACCEL * dt)

            step = frag.speed * dt

            if dist <= max(step, 6.0) or self.t > REGROUP_TIMEOUT:

                self.absorbed += 1
                self.ring_t = min(self.ring_t, 0.45)

                continue

            direction = to_core / dist

            frag.vel = direction * frag.speed
            frag.pos += direction * step
            frag.spin = (frag.spin + 540.0 * dt) % 360.0
            frag.sync()

            keep.append(frag)

        self.fragments = keep

        k = min(1.0, self.absorbed / float(FRAG_COUNT))

        self.size = self.base * (0.30 + 0.70 * k)
        self.spin = (self.spin + 200.0 * dt) % 360.0

        if not self.fragments:

            self.size = self.base
            self.flash = 0.18
            self.ring_t = 0.0
            self._emit("merge")
            self._next()

    # --- clones verdes

    def _spawn_clone(self):

        if len(self.clones) >= CLONE_MAX:
            return

        # con un clon encima pareceria que lo tiro el: espera a que se aleje
        self._clone_due = any(
            c.pos.distance_to(self.pos) < self.base * 1.5 for c in self.clones
        )

        if self._clone_due:
            return

        self.clones.append(GreenClone(self))
        self.ring_t = 0.0
        self._emit("split")

    def _run_clones(self, dt, target):

        if getattr(self, "_clone_due", False):
            self._spawn_clone()

        changed = self.state != self._prev_state
        self._prev_state = self.state

        for clone in self.clones:

            free = clone.state == "roll" and not clone.spawning

            if changed and free and self.state == "charge":
                # embisten juntos, cada uno con sus lineas
                clone.begin("charge")

            elif changed and free and self.state == "rest":
                # mientras descansas vos pegando, el verde se rompe
                clone.begin("split")

            clone.update(dt, target)

            passed = [
                e for e in clone.events
                if e in ("wallhit", "bounce", "split", "merge")
            ]

            if passed:
                # el evento ocurrio donde esta el clon, no donde esta el jefe
                self.event_pos = pygame.Vector2(clone.pos)

            self.events.extend(passed)
            clone.events = []

        self._bump()

    def _bump(self):
        """Los cuerpos no se traspasan: chocan y salen para otro lado. El
        que descansa, recarga o embiste no se corre de su lugar."""

        bodies = [
            b for b in [self] + self.clones
            if b.state not in ("frags", "regroup") and not b.spawning
        ]

        fixed = ("charge", "dash", "split", "summon", "rest", "phase")

        for i, a in enumerate(bodies):

            for b in bodies[i + 1:]:

                gap = b.pos - a.pos
                need = (a.size + b.size) * 0.45
                dist = gap.length()

                if dist >= need:
                    continue

                n = gap / dist if dist > 0.01 else pygame.Vector2(1, 0)

                move_a = a.state not in fixed
                move_b = b.state not in fixed

                if not (move_a or move_b):
                    continue

                share = (need - dist) / (move_a + move_b)

                for body, moves, away in ((a, move_a, -n), (b, move_b, n)):

                    if not moves:
                        continue

                    body.pos += away * share

                    into = body.vel.dot(away)

                    if into < 0:
                        body.vel -= away * (2.0 * into)

                    body._clamp()
                    body._sync_rect()

    # --- embestida

    def _make_path(self, target):

        half = self.base / 2
        box = self.room.inflate(-self.base, -self.base)

        def anywhere():
            side = random.randrange(4)
            x = random.uniform(box.left, box.right)
            y = random.uniform(box.top, box.bottom)

            if side < 2:
                y = box.top if side == 0 else box.bottom
            else:
                x = box.left if side == 2 else box.right

            return pygame.Vector2(x, y)

        def through(start, point):
            # desde start, pasando por point, hasta la pared
            d = point - start

            if d.length_squared() < half * half:
                return anywhere()

            ks = []

            for p, v, lo, hi in (
                (start.x, d.x, box.left, box.right),
                (start.y, d.y, box.top, box.bottom),
            ):
                if v:
                    ks.append(((hi if v > 0 else lo) - p) / v)

            return start + d * max(0.0, min(ks))

        done = []           # tramos ya elegidos
        cur = pygame.Vector2(self.pos)

        def spread(end):
            # que el tramo nuevo pase lejos de los que ya estan, para que
            # las lineas cubran la sala y no queden una encima de otra
            total = 0.0

            for k in (0.25, 0.5, 0.75, 1.0):

                p = cur.lerp(end, k)
                near = 200.0

                for a, b in done:

                    ab = b - a
                    u = (p - a).dot(ab) / max(1.0, ab.length_squared())
                    near = min(
                        near, p.distance_to(a + ab * max(0.0, min(1.0, u)))
                    )

                total += min(near, 90.0)

            return total + min(cur.distance_to(end), 220.0) * 0.6

        # con clones las lineas se reparten entre todas las piñas
        bodies = 1 + len(getattr(self, "owner", self).clones)
        count = DASH_LINES[self.phase - 1]

        if bodies > 1:
            count = max(2, min(count, DASH_TOTAL // bodies))

        for i in range(count):

            if i == 1:
                # un tramo pasa por donde estas: hay que moverse
                nxt = through(cur, target)
            else:
                nxt = max((anywhere() for _ in range(24)), key=spread)

            done.append((cur, nxt))
            cur = nxt

        return [b for _, b in done]

    def _s_charge(self, dt, target):

        self.t += dt
        self.size = self.base

        if not self.path:
            self.path = self._make_path(target)
            self._emit("roar")

        # el reloj de la fase 2 corre a PHASE2_SPEED: se compensa
        wait = CHARGE_TIME
        if self.phase == 2:
            wait = CHARGE_TIME_P2 * PHASE2_SPEED

        k = min(1.0, self.t / wait)

        self.shake = 0.5 + 3.0 * k
        self.spin = (self.spin + 900.0 * k * dt) % 360.0

        if self.t >= wait:
            self.shake = 0.0
            self.dash_from = pygame.Vector2(self.pos)
            self._next()

    def _s_dash(self, dt, target):

        self.t += dt
        self.shake = 0.0
        self.dash_from = pygame.Vector2(self.pos)

        speed = DASH_SPEED
        if self.phase == 2:
            speed = DASH_SPEED_P2 / PHASE2_SPEED

        left = speed * dt

        # un tramo por cuadro: asi el golpe sigue la linea, no la diagonal
        if self.path:

            to = self.path[0] - self.pos
            dist = to.length()

            if dist > 0:
                self.vel = to / dist * ROLL_SPEED

            if dist <= left:
                self.pos = self.path.pop(0)
                self._emit("wallhit")
            else:
                self.pos += to / dist * left

            self.spin = (self.spin + 1400.0 * dt) % 360.0

        if not self.path:
            self._next()

    def draw_fx(self, screen, camera):
        """Charcos y lineas de la embestida. Se dibujan despues de la
        oscuridad, para que se vean siempre."""

        if not self.dying:
            self._draw_goos(screen, camera)

        # la jefa y sus clones se ven siempre, por lejos que esten de tu luz
        self._draw_body(screen, camera)

        if FRAGS_ALWAYS_VISIBLE and not self.dead:

            for frag in self.fragments:
                self._draw_fragment(screen, camera, frag)

        for clone in self.clones:
            clone.draw_fx(screen, camera)

        if self.state not in ("charge", "dash") or not self.path or self.dying:
            return

        if self._lines is None or self._lines.get_size() != screen.get_size():
            self._lines = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

        layer = self._lines
        layer.fill((0, 0, 0, 0))

        pts = [
            self._world_to_screen(camera, p.x, p.y)
            for p in [self.pos] + self.path
        ]

        count = len(pts) - 1

        if self.state == "charge":
            count = min(count, 1 + int(self.t / LINES_IN * count))

        width = max(2, int(self.base * 0.9 * camera.zoom))

        boss_fx.draw_lines(
            layer, pts, count, width, self.anim_t, self.state == "dash"
        )

        screen.blit(layer, (0, 0))

    def _s_summon(self, dt, target):

        self.t += dt

        self.size = self.base

        if self.t < SUMMON_WIND:

            k = self.t / SUMMON_WIND

            self.shake = 0.5 + 2.0 * k
            self.spin = (self.spin + 300.0 * k * dt) % 360.0

            return

        if not self.summoned:

            self.summoned = True
            self.summon_request = True
            self.shake = 0.0
            self.ring_t = 0.0
            self.flash = 0.15

            self._emit("summon")

        if self.t >= SUMMON_WIND + SUMMON_REST:

            self.state = "wait"
            self.t = 0.0

    def _s_wait(self, dt, target):
        """Sigue activo (rueda y se le puede pegar) mientras quedan invocados.

        Cuando se mataron todos, retoma el bucle desde el principio.
        """

        self.t += dt
        self.shake = 0.0

        self.size = self.base

        self._roll_move(dt, target)

        if self.minions <= 0 and self.t >= WAIT_MIN:

            self.state = "rest"
            self.t = 0.0
            self.vel.update(0, 0)
            self._goo_thrown = False

    # --- descanso y charcos

    def _s_rest(self, dt, target):

        # sin el multiplicador de la fase 2: el descanso dura lo mismo
        if self.phase == 2:
            dt /= PHASE2_SPEED

        before = self.t
        self.t += dt

        # el jadeo y el aplastado se hacen al dibujar (_tired_pose)
        self.size = self.base
        self.shake = 0.0

        # al final tiembla: se esta recuperando
        if self.t >= REST_TIME - REST_WARN:
            self.shake = 2.0

        elif int(before / PANT_PERIOD) != int(self.t / PANT_PERIOD) or before == 0:
            self._emit("pant")

        if not self._goo_thrown and self.t >= REST_THROW:

            self._goo_thrown = True

            if len(self.goos) < GOO_MAX:

                # sale para el lado contrario al tuyo, asi no te cae encima
                away = self.pos - target

                if away.length_squared() < 1.0:
                    away = pygame.Vector2(1, 0)

                away = away.normalize().rotate(random.uniform(-50, 50))

                self.goos.append(
                    [pygame.Vector2(self.pos), away * GOO_SPEED]
                )

                self.ring_t = 0.0
                self._emit("summon")

        if self.t >= REST_TIME:

            self.size = self.base
            self._go(0)

    def _move_goos(self, dt):

        for pos, vel in self.goos:

            pos += vel * dt

            for axis, low, high in (
                (0, self.room.left, self.room.right),
                (1, self.room.top, self.room.bottom),
            ):
                low += GOO_RADIUS
                high -= GOO_RADIUS

                if pos[axis] < low:
                    vel[axis] = abs(vel[axis])

                elif pos[axis] > high:
                    vel[axis] = -abs(vel[axis])

    def slow_at(self, point):
        """Multiplicador de velocidad del jugador en ese punto."""

        if self.dying:
            return 1.0

        for pos, _ in self.goos:

            if pos.distance_to(point) < GOO_RADIUS:
                return GOO_SLOW

        return 1.0

    def _draw_goos(self, screen, camera):

        r = max(2, int(GOO_RADIUS * camera.zoom))

        for i, (pos, _) in enumerate(self.goos):

            boss_fx.draw_cloud(
                screen, self._world_to_screen(camera, pos.x, pos.y),
                r, self.anim_t, i
            )

    # --- cambio de fase y muerte

    def _begin_phase(self):

        # Desde aca ya es fase 2 (puede bajar de la mitad) y recibe dano.
        self.phase = 2
        self.pending_phase = False

        self.fragments = []
        self.absorbed = 0
        self.summoned = False
        self.path = []

        self.vel.update(0, 0)

        self.state = "phase"
        self.t = 0.0
        self.ring_t = 0.0

        self._emit("phase")

    def _s_phase(self, dt, target):

        self.t += dt

        k = min(1.0, self.t / PHASE_TIME)

        self.shake = 1.0 + 3.0 * k
        self.size = _lerp(self.size, self.base * 1.15, min(1.0, 5.0 * dt))
        self.spin = (self.spin + 500.0 * k * dt) % 360.0

        self._clamp()

        if self.t >= PHASE_TIME:

            self.shake = 0.0
            self.size = self.base
            self.flash = 0.2
            self.ring_t = 0.0

            self._emit("roar")
            self._resume()

    def _begin_dying(self):

        self.dying = True
        self.dying_t = DYING_TIME

        self.fragments = []
        self.clones = []
        self.vel.update(0, 0)

        self._emit("die")

    def _update_dying(self, dt):

        self.dying_t -= dt

        self.fx_cd -= dt

        k = self.dying_k

        # tiembla cada vez mas, gira cada vez mas rapido
        self.shake = 1.2 + 3.8 * k ** 1.3
        self.spin = (self.spin + (150.0 + 950.0 * k ** 2) * dt) % 360.0

        # se hincha despacio hasta que esta por reventar
        self.size = self.base * (
            1.0 + 0.10 * k + 0.45 * max(0.0, k - 0.82) / 0.18
            + 0.03 * math.sin(self.anim_t * 9.0)
        )

        # cada crujido hace parpadear al jefe una sola vez
        self._crack_t += dt

        if self._crack_t >= CRACK_EVERY * (1.0 - 0.45 * k):

            self._crack_t = 0.0
            self.flash = 0.09

            self._emit("crack")

        self._sync_rect()

    # ----------------------------------------------------------------- dibujo

    def _sprite(self, frames, hit_img, px, key):
        """Imagen a pixeles reales; solo se escala si cambia el tamaño."""

        ck = (key, px, hit_img is not None)

        img = self._cache.get(ck)

        if img is None:

            if len(self._cache) > 120:
                self._cache.clear()

            img = hit_img if hit_img is not None else frames

            if img.get_width() != px:

                if img.get_width() > px:
                    # imagen mas grande que en pantalla: suavizar al achicar
                    img = pygame.transform.smoothscale(img, (px, px))
                else:
                    img = pygame.transform.scale(img, (px, px))

            self._cache[ck] = img

        return img

    def _world_to_screen(self, camera, x, y):

        return (
            int(x * camera.zoom - camera.x),
            int(y * camera.zoom - camera.y),
        )

    def _draw_ring(self, screen, camera, radius, color, width):

        cx, cy = self._world_to_screen(camera, self.pos.x, self.pos.y)

        pygame.draw.circle(
            screen, color, (cx, cy),
            max(1, int(radius * camera.zoom)), max(1, width)
        )

    def draw(self, screen, camera):
        """El cuerpo se dibuja en draw_fx, despues de la oscuridad."""

    def _draw_body(self, screen, camera):

        if self.dead:
            return

        z = camera.zoom

        if not FRAGS_ALWAYS_VISIBLE:

            for frag in self.fragments:
                self._draw_fragment(screen, camera, frag)

        if self.state == "frags":

            self._draw_telegraph(screen, camera)

            return

        p = self.phase - 1

        frames = self.art.body[p]

        n = len(frames)

        idx = int(self.anim_t / ANIM_FRAME) % n if n > 1 else 0

        px = max(4, int(round(self.size * z)))

        if self.flash > 0:
            img = self._sprite(None, self.art.hit[p], px, ("hit", p))
        else:
            img = self._sprite(frames[idx], None, px, ("body", p, idx))

        # cansada: solo la jefa, no los clones
        tired = self.state == "rest" and not hasattr(self, "owner")

        if ROTATE_SPRITE and not tired:
            img = pygame.transform.rotate(img, self.spin)

        if self.spawning:

            img = img.copy()

            k = 1.0 - max(0.0, self.spawn_t) / self.intro_time

            img.set_alpha(int(60 + 195 * max(0.0, min(1.0, k))))

        cx, cy = self._world_to_screen(camera, self.pos.x, self.pos.y)

        if self.shake > 0:

            cx += int(random.uniform(-self.shake, self.shake) * z)
            cy += int(random.uniform(-self.shake, self.shake) * z)

        # sombra
        sw = int(px * 1.15)
        sh = max(2, int(px * 0.45))

        shadow = self._shadow.get((sw, sh))

        if shadow is None:

            if len(self._shadow) > 60:
                self._shadow.clear()

            shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())

            self._shadow[(sw, sh)] = shadow

        screen.blit(shadow, shadow.get_rect(center=(cx, cy + int(px * 0.46))))

        # magia verde: la jefa mas fuerte que los clones, y mas en fase 2
        magic = None

        if not self.spawning and not self.dying:
            magic = (0.25 if not self.aura else 1.0 if p else 0.55)

            if tired:
                magic = None    # sin fuerzas: se le apaga la magia

            else:
                boss_fx.draw_magic(screen, cx, cy, px, self.anim_t, magic, False)

        if tired:
            img, rect = self._tired_pose(img, cx, cy, px)
            screen.blit(img, rect)
            self._draw_tired_fx(screen, cx, cy, px)
        else:
            screen.blit(img, img.get_rect(center=(cx, cy)))

        if magic is not None:
            boss_fx.draw_magic(screen, cx, cy, px, self.anim_t, magic, True)

        self._draw_telegraph(screen, camera)

    # --- cansancio

    def _breath(self):
        """0 = pulmones vacios, 1 = llenos."""

        return 0.5 - 0.5 * math.cos(self.t / PANT_PERIOD * math.tau)

    def _tired_pose(self, img, cx, cy, px):
        """Caida, jadeando y colorada. Los pies quedan en el piso."""

        b = self._breath()

        w = max(4, int(px * (1.18 - 0.14 * b)))
        h = max(4, int(px * (0.76 + 0.18 * b)))

        img = pygame.transform.smoothscale(img, (w, h))

        # colorada del esfuerzo (mas fuerte al soltar el aire)
        if self.flash <= 0:
            fade = int(70 + 60 * b)
            img.fill((255, fade + 80, fade + 80), special_flags=pygame.BLEND_RGB_MULT)

        # se tambalea
        img = pygame.transform.rotate(img, 7.0 * math.sin(self.t * 2.3))

        if self.shake > 0:
            cx += int(random.uniform(-3, 3))

        return img, img.get_rect(midbottom=(cx, cy + px // 2))

    def _draw_tired_fx(self, screen, cx, cy, px):
        """Gotas de sudor, bufidos, cartel y barra del tiempo que queda."""

        # sudor: gotas que saltan para los dos lados
        for i in range(6):

            k = (self.t * 1.4 + i / 6.0) % 1.0
            side = -1 if i % 2 else 1

            x = cx + side * px * (0.28 + 0.38 * k)
            y = cy - px * (0.28 + 0.04 * (i % 3)) + px * (0.75 * k * k - 0.18 * k)
            r = max(2, int(px * 0.045 * (1.0 - 0.5 * k)))

            pygame.draw.circle(screen, (20, 40, 80), (int(x), int(y)), r + 1)
            pygame.draw.polygon(screen, (20, 40, 80), [
                (x - r - 1, y), (x + r + 1, y), (x, y - 2 * r - 2)
            ])
            pygame.draw.circle(screen, (120, 200, 255), (int(x), int(y)), r)
            pygame.draw.polygon(screen, (120, 200, 255), [
                (x - r, y), (x + r, y), (x, y - 2 * r)
            ])

        # bufido: nubecitas cuando suelta el aire
        k = (self.t / PANT_PERIOD - 0.5) % 1.0

        if k < 0.6:

            puff = pygame.Surface((px, px), pygame.SRCALPHA)
            alpha = int(190 * (1.0 - k / 0.6))

            for dx, dy, s in ((0.0, 0.0, 1.0), (0.11, -0.05, 0.7), (0.19, 0.02, 0.5)):
                pygame.draw.circle(
                    puff, (235, 240, 245, alpha),
                    (int(px * (0.3 + dx + 0.2 * k)), int(px * (0.5 + dy))),
                    max(2, int(px * 0.09 * s * (0.6 + k)))
                )

            screen.blit(puff, (cx + int(px * 0.15), cy - int(px * 0.3)))

        left = max(0.0, 1.0 - self.t / REST_TIME)
        warn = self.t >= REST_TIME - REST_WARN

        color = (255, 90, 70) if warn else (255, 220, 90)
        label = "¡SE RECUPERA!" if warn else "¡ESTÁ CANSADA! ¡PEGALE!"

        bob = int(3 * math.sin(self.t * 7.0))
        top = max(40, cy - int(px * 0.78))

        _text(screen, label, 26, color, midbottom=(cx, top + bob))

        bar = pygame.Rect(0, 0, max(60, px), 8)
        bar.midtop = (cx, top + 4 + bob)

        pygame.draw.rect(screen, (22, 12, 12), bar.inflate(4, 4), border_radius=4)
        pygame.draw.rect(
            screen, color,
            (bar.x, bar.y, int(bar.width * left), bar.height), border_radius=3
        )

    def _draw_fragment(self, screen, camera, frag):

        z = camera.zoom

        px = max(4, int(round(frag.size * z)))

        frames = self.art.frags

        i = frag.index % len(frames)

        img = self._sprite(frames[i], None, px, ("frag", i))

        img = pygame.transform.rotate(img, frag.spin)

        cx, cy = self._world_to_screen(camera, frag.pos.x, frag.pos.y)

        shadow = pygame.Surface(
            (int(px * 1.1), max(2, int(px * 0.4))), pygame.SRCALPHA
        )
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())

        screen.blit(shadow, shadow.get_rect(center=(cx, cy + int(px * 0.45))))
        screen.blit(img, img.get_rect(center=(cx, cy)))

    def _draw_telegraph(self, screen, camera):

        if self.state in ("split", "summon") and not self.spawning:

            wind = SPLIT_WIND if self.state == "split" else SUMMON_WIND

            if self.t < wind:

                k = self.t / wind

                self._draw_ring(
                    screen, camera,
                    _lerp(self.base * 2.4, self.base * 0.7, k),
                    (255, 225, 90), 3
                )

        if self.ring_t < 0.6:

            k = self.ring_t / 0.6

            color = (255, 255, 255) if self.phase == 1 else (255, 170, 80)

            self._draw_ring(
                screen, camera,
                _lerp(self.base * 0.5, 120.0, 1.0 - (1.0 - k) ** 2),
                color, int(4 * (1.0 - k)) + 1
            )


# ------------------------------------------------------------------ clon verde

def _green(img):

    out = pygame.transform.grayscale(img)
    out.fill((100, 255, 100), special_flags=pygame.BLEND_RGB_MULT)
    out.fill((0, 30, 0), special_flags=pygame.BLEND_RGB_ADD)

    return out


def _green_art(art):

    green = getattr(art, "green", None)

    if green is None:

        green = copy.copy(art)
        body = [_green(f) for f in art.body[0]]
        hit = _green(art.hit[0])

        green.body = (body, body)
        green.hit = (hit, hit)
        green.frags = [_green(f) for f in art.frags]

        art.green = green

    return green


class GreenClone(PinaBoss):
    """Copia verde del jefe: mismo tamano y ataques, pero no se le puede
    pegar. La maneja el jefe (ver PinaBoss._run_clones)."""

    aura = False

    def _spawn_clone(self):
        """Un clon nunca crea otro clon."""

    def __init__(self, boss):

        super().__init__(
            boss.pos.x, boss.pos.y, boss.room, _green_art(boss.art),
            intro_time=CLONE_GRACE
        )

        self.owner = boss
        self.phase = 2
        self.state = "roll"
        self.vel = pygame.Vector2(ROLL_SPEED, 0).rotate(
            random.uniform(0, 360)
        )

    def begin(self, state):

        self.state = state
        self.t = 0.0

        if state == "charge":
            self.vel.update(0, 0)
            self.path = []

    def _go(self, step):
        # lo llaman _burst (partirse) y _s_frags (volver a juntarse)

        self.begin("frags" if self.state == "split" else "regroup")
        self.absorbed = 0

    def _next(self):

        self.begin("dash" if self.state == "charge" else "roll")

    def update(self, dt, target):

        self.anim_t += dt
        self.ring_t += dt

        if self.spawn_t > 0:

            self.spawn_t -= dt

            k = 1.0 - max(0.0, self.spawn_t) / self.intro_time

            self.size = _lerp(self.base * 0.35, self.base, _ease(k))
            self._roll_move(dt, target)

        elif self.state == "roll":

            boss = self.owner
            self.size = (
                boss.size if boss.state in ("grow", "hold", "shrink")
                else self.base
            )
            self.shake = 0.0
            self._roll_move(dt * PHASE2_SPEED, target)

        else:

            getattr(self, "_s_" + self.state)(dt * PHASE2_SPEED, target)

        self._sync_rect()


# ---------------------------------------------------------------- barra de vida

_fonts = {}


def _font(size):

    f = _fonts.get(size)

    if f is None:

        f = _fonts[size] = load_font(size)

    return f


def _text(screen, text, size, color, **anchor):

    font = _font(size)

    shadow = font.render(text, True, (0, 0, 0))
    label = font.render(text, True, color)

    rect = label.get_rect(**anchor)

    screen.blit(shadow, rect.move(2, 2))
    screen.blit(label, rect)

    return rect


# Barra de Ananthra hecha con imagenes (assets/maps/combate/). Las 5 miden
# 1120x192 y se apilan en el mismo lugar; en pantalla se ven a 560x96.
BAR_IMG_DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "combate"
BAR_IMG_NAMES = ("fondo", "golpe", "vida", "vida_fase2", "marco")
BAR_IMG_SIZE = (560, 96)
BAR_IMG_TOP = 82            # borde de arriba de la imagen en pantalla
BAR_IMG_FILL_X = 50         # donde empieza la vida dentro de la imagen
BAR_IMG_FILL_W = 460        # cuanto mide la vida llena
BAR_IMG_TEXT_TOP = 160      # nombre y fase, debajo de la barra

_bar_imgs = None


def _bar_images():
    """Carga una sola vez. Si falta alguna imagen devuelve {} (barra vieja)."""

    global _bar_imgs

    if _bar_imgs is None:

        imgs = {}

        try:
            for name in BAR_IMG_NAMES:
                img = pygame.image.load(
                    str(BAR_IMG_DIR / f"jefe_pina_barra_{name}.png")
                ).convert_alpha()
                imgs[name] = pygame.transform.smoothscale(img, BAR_IMG_SIZE)
        except (pygame.error, FileNotFoundError):
            imgs = {}

        _bar_imgs = imgs

    return _bar_imgs


def _draw_image_bar(screen, boss, imgs):

    w = screen.get_width()
    x = (w - BAR_IMG_SIZE[0]) // 2
    y = BAR_IMG_TOP

    frac = max(0.0, min(1.0, boss.hp / boss.max_hp))
    shown = max(frac, min(1.0, boss.shown_hp / boss.max_hp))

    screen.blit(imgs["fondo"], (x, y))

    fill = "vida" if boss.phase == 1 else "vida_fase2"

    for name, amount in (("golpe", shown), (fill, frac)):

        if amount > 0:

            cut = BAR_IMG_FILL_X + max(2, int(BAR_IMG_FILL_W * amount))
            screen.blit(imgs[name], (x, y), (0, 0, cut, BAR_IMG_SIZE[1]))

    screen.blit(imgs["marco"], (x, y))

    _text(
        screen, f"{boss.boss_name if hasattr(boss, 'boss_name') else BOSS_NAME}"
        f"  -  FASE {boss.phase}", 24,
        (255, 235, 190) if boss.phase == 1 else (255, 170, 110),
        midtop=(w // 2, BAR_IMG_TEXT_TOP)
    )


def draw_boss_bar(screen, boss):
    """Barra arriba y centrada, debajo de la barra de efectos (no la tapa).

    Se dibuja con dos mitades: la marca del medio es el cambio de fase.
    """

    if boss.dead or boss.spawning:
        return

    # las imagenes son solo de la Piña: el Golem sigue con su barra
    if getattr(boss, "boss_name", BOSS_NAME) == BOSS_NAME:

        imgs = _bar_images()

        if imgs:
            _draw_image_bar(screen, boss, imgs)
            return

    w = screen.get_width()

    bw = max(120, min(460, w - 80))
    x = (w - bw) // 2
    y = BAR_TOP

    _text(
        screen, getattr(boss, "boss_name", BOSS_NAME), 30, (255, 235, 190),
        midtop=(w // 2, BAR_NAME_TOP - 4)
    )

    back = pygame.Rect(x - 3, y - 3, bw + 6, BAR_HEIGHT + 6)

    pygame.draw.rect(screen, (22, 12, 12), back, border_radius=6)

    frac = max(0.0, min(1.0, boss.hp / boss.max_hp))
    shown = max(frac, min(1.0, boss.shown_hp / boss.max_hp))

    if shown > frac:

        pygame.draw.rect(
            screen, (236, 226, 200),
            pygame.Rect(x, y, int(bw * shown), BAR_HEIGHT),
            border_radius=4
        )

    if frac > 0:

        color = (40, 200, 75) if boss.phase == 1 else (20, 240, 90)

        pygame.draw.rect(
            screen, color,
            pygame.Rect(x, y, max(2, int(bw * frac)), BAR_HEIGHT),
            border_radius=4
        )

        light = (120, 255, 145) if boss.phase == 1 else (150, 255, 175)

        pygame.draw.rect(
            screen, light,
            pygame.Rect(x + 3, y + 3, max(1, int(bw * frac) - 6), 4),
            border_radius=2
        )

    mid = x + bw // 2

    pygame.draw.line(
        screen, (255, 255, 255), (mid, y - 5), (mid, y + BAR_HEIGHT + 5), 2
    )

    pygame.draw.rect(screen, (96, 62, 52), back, 2, border_radius=6)

    _text(
        screen, f"FASE {boss.phase}", 22,
        (255, 210, 160) if boss.phase == 1 else (255, 150, 90),
        midtop=(w // 2, y + BAR_HEIGHT + 6)
    )