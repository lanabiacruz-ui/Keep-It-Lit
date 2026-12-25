"""Segundo mini jefe de la zona de Orkun: GEMELOS DE ORKUN.
Sale despues de la oleada 8 (es la "8,5"). Vida compartida, dos fases.

  GROM (el bajo) es el peso: embiste, aplasta y hace olas.
  VEX (el alto) es el filo: estocadas, abanicos, bumeran.

Atacan A LA VEZ, en combinaciones. Solo se le puede pegar al que esta
cansado o aturdido (tiene un contorno claro y gotea).

LA JUGADA: si la embestida de Grom atropella a Vex, los dos quedan
aturdidos un buen rato. Ponte detras de Vex.

  olas en el piso y charcos -> SALTA
  arcos, estocadas, embestida -> correte de lado

Imagenes en assets/maps/combate/ (se pueden reemplazar):
  orkun_slime_bajo / alto / daga / arco / baba / marca .png
  orkun_barra_fondo / golpe / vida / marco .png   (barra de vida)
"""

import math
import random
from pathlib import Path

import pygame

from core.audio_manager import audio
from world.miniboss import TreeMiniBoss, _touch

DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "combate"

NAME = "GEMELOS DE ORKUN"

# ---- numeros para ajustar ------------------------------------------------
HP = 110                 # vida compartida (Stump King tiene 40)
HIT_GAP = 0.22           # minimo entre dos golpes al mismo slime
DIE_TIME = 1.6
PHASE_TIME = 1.8         # grito a media vida

LOW_SIZE = (44, 31)      # ancho, alto en el mundo
TALL_SIZE = (30, 52)
LOW_R = 16
TALL_R = 14

TIRED = (1.25, 1.0)      # ventana para pegar: fase 1, fase 2
STUN = (3.4, 2.9)        # despues del choque entre ellos
REST = (0.55, 0.3)       # pausa entre combinaciones

CHARGE_WARN = (0.8, 0.62)
CHARGE_SPEED = (225, 265)
CHARGES = (2, 3)

DASH_WARN = (0.6, 0.45)
DASH_SPEED = 330
DASHES = (2, 3)

ARC_SPEED = (105, 125)
VOLLEYS = (2, 3)

SLAM_AIR = (0.9, 0.75)
SLAM_R = 27
SLAMS = (2, 3)
WAVE_SPEED = (105, 125)
# momento de cada ola (las pausas desparejas son a proposito)
WAVE_TIMES = ((0.7, 1.45, 1.95), (0.6, 1.1, 1.65, 2.5))

PUDDLE_LIFE = 5.0
PUDDLE_R = 14
MAX_PUDDLES = 4

BOOMERANG_TIME = 1.7

# daño a la luz (ademas cada golpe quita un fueguito)
CONTACT_DAMAGE = 0.12
ARC_DAMAGE = 0.14
DASH_DAMAGE = 0.18
CHARGE_DAMAGE = 0.20
SLAM_DAMAGE = 0.20
WAVE_DAMAGE = 0.15
PUDDLE_DAMAGE = 0.10

# cada combinacion: (espera, quien, ataque)
COMBOS = {
    "caceria":  ((0.0, "low", "embestida"), (0.2, "tall", "filos")),
    "acero":    ((0.0, "tall", "estocada"), (1.0, "low", "aplaston")),
    "marea":    ((0.0, "low", "olas"), (0.8, "tall", "abanico")),
    "resorte":  ((0.0, "tall", "resorte"), (1.5, "low", "embestida")),
    "tenaza":   ((0.0, "low", "aplaston"), (0.4, "tall", "bumeran")),
    # solo en la segunda fase
    "furia":    ((0.0, "low", "embestida"), (0.35, "tall", "estocada")),
    "diluvio":  ((0.0, "low", "olas"), (0.3, "tall", "bumeran"),
                 (2.4, "tall", "abanico")),
}
PHASE2_ONLY = ("furia", "diluvio")

ARROW_COLOR = {"low": (58, 104, 46), "tall": (38, 92, 90)}
WARN_COLOR = (232, 92, 62)


class _Body:
    """Un slime del duo, tambien es el blanco de tus golpes."""

    spawning = False
    attached = False
    dead = False

    def __init__(self, duo, key, size, radius):

        self.duo = duo
        self.key = key
        self.size = size
        self.radius = radius
        self.pos = pygame.Vector2()
        self.z = 0.0             # altura en el aire
        self.squash = 0.0        # + aplastado, - estirado
        self.flash = 0.0
        self.hit_cd = 0.0
        self.rect = pygame.Rect(0, 0, size[0] - 6, size[1] - 8)

        self.act = None          # ataque en curso (None = libre)
        self.t = 0.0
        self.step = 0
        self.left = 0            # repeticiones que faltan
        self.dir = pygame.Vector2(1, 0)
        self.start = pygame.Vector2()
        self.goal = pygame.Vector2()
        self.moving = False
        self.travel = 0.0

    def do(self, act):

        self.act = act
        self.t = 0.0
        self.step = 0
        self.moving = False
        self.z = 0.0

    @property
    def exposed(self):

        return self.act in ("tired", "stun")

    @property
    def hp(self):

        return self.duo.hp

    @hp.setter
    def hp(self, value):
        # el daño en area resta vida directo: que pase por las mismas reglas
        self.duo.damage(self, self.duo.hp - value)

    def sync(self):

        self.rect.midbottom = (round(self.pos.x), round(self.pos.y + 8))

    def take_damage(self, amount):

        self.duo.damage(self, amount)


class SlimeDuo(TreeMiniBoss):
    """Hereda de TreeMiniBoss para que la arena lo trate como mini jefe
    (barra, camara, luces), pero toda la pelea es propia."""

    codex_key = None
    boss_name = NAME
    tag = "MINI JEFE"
    sub = "Haz que choquen entre ellos"
    title = (NAME, "LOS VERDUGOS DE ORKUN")
    size = 48
    bar_prefix = "orkun_barra"
    bar_color = (200, 255, 200)
    spark_colors = ((120, 200, 90), (196, 244, 150), (70, 150, 130))

    def __init__(self, room, intro_time=2.0, hold_time=1.2):

        self.room = room.copy()
        self.intro_time = float(intro_time)
        self.hold_time = float(hold_time)
        self.spawn_t = self.intro_time
        self.hp = self.max_hp = HP
        self.state = "rise"
        self.t = 0.0
        self.time = 0.0
        self.p2 = 0              # 0 primera fase, 1 segunda
        self.events = []
        self.message = None
        self.push = None
        self.flash = 0.0
        self.airborne = False    # la arena avisa si estas saltando

        self.low = _Body(self, "low", LOW_SIZE, LOW_R)
        self.tall = _Body(self, "tall", TALL_SIZE, TALL_R)

        self.script = []         # ataques pendientes de la combinacion
        self.script_t = 0.0
        self.rest_t = 0.0
        self.recent = []
        self.arcs = []
        self.waves = []
        self.puddles = []
        self.blades = []         # bumeranes

        self.pos = pygame.Vector2(room.center)
        self.rect = pygame.Rect(0, 0, 40, 40)
        self._img = {}
        self._cache = {}

    # ---- consultas ---------------------------------------------------------
    @property
    def spawning(self):

        return self.state == "rise"

    @property
    def shielded(self):

        return False

    @property
    def vulnerable(self):

        return bool(self.hit_targets())

    def hit_targets(self):

        if self.state != "fight":
            return []

        return [b for b in (self.low, self.tall) if b.exposed]

    def lights(self):

        return [(b.pos.x, b.pos.y, 70) for b in (self.low, self.tall)]

    def damage(self, body, amount):

        if (amount <= 0 or self.dead or body.hit_cd > 0
                or body not in self.hit_targets()):
            return

        body.hit_cd = HIT_GAP
        body.flash = 0.12
        self.hp = max(0, self.hp - amount)
        self.events.append(("hit", body.pos + pygame.Vector2(0, -12)))

        if self.hp <= 0:
            self._clear()
            self._go("die")
            self.events.append(("death", pygame.Vector2(body.pos)))

        elif not self.p2 and self.hp <= self.max_hp / 2:
            self.p2 = 1
            self._clear()
            self._go("phase")
            self.events.append(("crash", pygame.Vector2(self.low.pos)))
            audio.play("boss_roar")

    def take_damage(self, amount):
        """El duo en si no recibe golpes: van a cada slime."""

    # ---- logica ------------------------------------------------------------
    def place(self, solid, player):

        center = pygame.Vector2(self.room.center)

        spots = [
            pygame.Vector2(x, y)
            for x in range(self.room.left + 30, self.room.right - 30, 16)
            for y in range(self.room.top + 45, self.room.bottom - 20, 16)
            if not any(
                solid(pygame.Vector2(x + dx, y + dy))
                for dx in (-22, 0, 22) for dy in (-24, 0, 8)
            )
        ] or [center]

        far = sorted(spots, key=lambda p: -p.distance_to(player))[
            :max(1, len(spots) // 3)]

        self.low.pos = pygame.Vector2(random.choice(far))
        self.tall.pos = pygame.Vector2(min(
            spots,
            key=lambda p: abs(p.distance_to(self.low.pos) - 62)))
        self.low.z = self.tall.z = 400.0
        self._sync()

    def _sync(self):

        self.low.sync()
        self.tall.sync()
        self.pos = (self.low.pos + self.tall.pos) / 2
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def _go(self, state):

        self.state = state
        self.t = 0.0

    def _clear(self):

        self.arcs, self.waves, self.puddles, self.blades = [], [], [], []
        self.script = []
        self.rest_t = 0.0

        for b in (self.low, self.tall):
            b.do(None)

    def _blocked(self, point, radius, solid):

        return any(
            solid(pygame.Vector2(point.x + dx, point.y + dy))
            for dx, dy in ((-radius, 0), (radius, 0), (0, -radius * 0.6),
                           (0, radius * 0.5), (0, 0))
        )

    def _move(self, body, delta, solid):
        """Mueve sin atravesar paredes. True si choco."""

        hit = False

        for axis in (0, 1):

            if not delta[axis]:
                continue

            probe = pygame.Vector2(body.pos)
            probe[axis] += delta[axis] + math.copysign(body.radius,
                                                       delta[axis])

            if solid(probe):
                hit = True
            else:
                body.pos[axis] += delta[axis]

        return hit

    def _free(self, point, fallback, solid):

        if self._blocked(point, 12, solid):
            return pygame.Vector2(fallback)

        return pygame.Vector2(point)

    def _aim(self, origin, player):

        aim = pygame.Vector2(player) - origin

        if aim.length_squared():
            return aim.normalize()

        return pygame.Vector2(1, 0)

    def _arc(self, origin, direction):

        self.arcs.append({
            "pos": pygame.Vector2(origin) + direction * 16,
            "vel": direction * ARC_SPEED[self.p2],
            "age": 0.0,
        })

    def _wave(self, pos):

        self.waves.append({"pos": pygame.Vector2(pos), "r": 14.0})
        self.events.append(("land", pygame.Vector2(pos)))
        audio.play("door_break")

    def _tire(self, body):

        body.do("tired")

    def _next_combo(self):

        names = [
            n for n in COMBOS
            if (self.p2 or n not in PHASE2_ONLY) and n not in self.recent
        ]

        # la primera siempre enseña la jugada del choque
        if not self.recent:
            name = "caceria"
        elif self.p2 and "furia" not in self.recent and len(self.recent) < 9:
            name = random.choice(names + ["furia"])
        else:
            name = random.choice(names)

        self.recent = (self.recent + [name])[-2:]
        self.script = [list(step) for step in COMBOS[name]]
        self.script_t = 0.0

    def _direct(self, dt):
        """Lanza los ataques de la combinacion cuando toca."""

        self.script_t += dt

        for step in list(self.script):

            delay, who, act = step
            body = getattr(self, who)

            if self.script_t >= delay and body.act is None:

                body.do(act)
                body.left = {
                    "embestida": CHARGES, "estocada": DASHES,
                    "aplaston": SLAMS, "abanico": VOLLEYS,
                }.get(act, (1, 1))[self.p2]
                self.script.remove(step)

        if (not self.script and self.low.act is None
                and self.tall.act is None):

            self.rest_t += dt

            if self.rest_t >= REST[self.p2]:
                self.rest_t = 0.0
                self._next_combo()

    def _drift(self, body, dt, player, solid):
        """Libres: te rodean sin quedarse quietos."""

        to = pygame.Vector2(player) - body.pos

        if not to.length_squared():
            return

        want = 70 if body.key == "low" else 105
        forward = to.normalize()
        side = forward.rotate(90 if body.key == "low" else -90)
        move = side * 0.6

        if to.length() > want + 15:
            move += forward
        elif to.length() < want - 15:
            move -= forward

        # no se amontonan
        other = self.tall if body is self.low else self.low
        apart = body.pos - other.pos

        if 0 < apart.length() < 65:
            move += apart.normalize() * 1.4

        # lejos se apuran: la pelea no se sale de la pantalla
        speed = 82 if to.length() > 130 else 40

        self._move(body, move * speed * (1.0 + 0.3 * self.p2) * dt, solid)

    # ---- ataques de Grom ---------------------------------------------------
    def _embestida(self, b, dt, player, solid):

        warn = CHARGE_WARN[self.p2] * (1.0 if b.step == 0 else 0.75)

        if not b.moving:

            if b.t < warn - 0.28:
                b.dir = self._aim(b.pos, player)

            b.squash = 0.7 * min(1.0, b.t / warn)

            if b.t >= warn:
                b.moving = True
                b.travel = 0.0
                self.events.append(("dash", pygame.Vector2(b.pos)))
                audio.play("door_hit")

            return

        b.squash = -0.45
        dist = CHARGE_SPEED[self.p2] * dt
        steps = max(1, int(dist // 4) + 1)
        other = self.tall

        for _ in range(steps):

            nxt = b.pos + b.dir * (dist / steps)

            # atropello a Vex: los dos al piso
            if (other.z < 8 and other.act != "stun"
                    and (other.pos - b.pos).dot(b.dir) > 0
                    and nxt.distance_to(other.pos) < b.radius + other.radius):

                b.do("stun")
                other.do("stun")
                self.script = []
                push = self._free(other.pos + b.dir * 18, other.pos, solid)
                other.pos = push
                where = (b.pos + other.pos) / 2
                self.events.append(("crash", where))
                audio.play("golem_thud")
                return

            wall = self._blocked(nxt + b.dir * 6, b.radius - 4, solid)
            b.travel += dist / steps

            if wall or b.travel > 420:

                self.events.append(("crash", b.pos + b.dir * b.radius))
                audio.play("door_break")
                b.left -= 1

                if b.left > 0:
                    b.do("embestida")
                    b.step = 1
                else:
                    self._tire(b)

                return

            b.pos = nxt

    def _aplaston(self, b, dt, player, solid):

        air = SLAM_AIR[self.p2]
        crouch = 0.3

        if b.t < crouch:
            b.squash = 0.8 * b.t / crouch
            return

        if not b.moving:
            b.moving = True
            b.start = pygame.Vector2(b.pos)
            b.goal = self._free(player, b.pos, solid)
            audio.play("door_hit")

        k = min(1.0, (b.t - crouch) / air)

        if k < 0.62:
            b.goal = self._free(player, b.goal, solid)

        b.pos = b.start.lerp(b.goal, k)
        b.z = math.sin(k * math.pi) * 90
        b.squash = -0.35

        if k >= 1.0:

            b.z = 0.0
            b.squash = 1.0
            self._wave(b.pos)
            self.puddles.append({"pos": pygame.Vector2(b.pos), "t": 0.0})
            del self.puddles[:-MAX_PUDDLES]

            if b.pos.distance_to(player) < SLAM_R:
                self._slam_hit = pygame.Vector2(b.pos)

            b.left -= 1

            if b.left > 0:
                left = b.left
                b.do("aplaston")
                b.left = left
            else:
                self._tire(b)

    def _olas(self, b, dt, player, solid):

        times = WAVE_TIMES[self.p2]

        if b.step < len(times):

            wait = times[b.step] - b.t

            # se levanta justo antes de golpear: ahi preparas el salto
            if wait < 0.3:
                b.z = math.sin(max(0.0, min(1.0, 1 - wait / 0.3))
                               * math.pi) * 22
                b.squash = -0.5
            else:
                b.z = 0.0
                b.squash = 0.3

            if wait <= 0:
                b.z = 0.0
                b.squash = 1.0
                b.step += 1
                self._wave(b.pos)

        elif b.t >= times[-1] + 0.25:
            self._tire(b)

    # ---- ataques de Vex ----------------------------------------------------
    def _filos(self, b, dt, player, solid):
        """Molesta con arcos sueltos mientras Grom rueda. Se queda quieto:
        es el momento de ponerlo en el camino."""

        every = (0.9, 0.65)[self.p2]
        b.dir = self._aim(b.pos, player)
        b.squash = -0.35 * min(1.0, (b.t % every) / every)

        if b.t >= every * (b.step + 1):
            b.step += 1
            self._arc(b.pos, b.dir)
            self.events.append(("strike", b.pos + b.dir * 16))
            audio.play("door_hit")

        charging = self.low.act == "embestida" or any(
            s[2] == "embestida" for s in self.script)

        if not charging:
            b.do(None)

    def _estocada(self, b, dt, player, solid):

        warn = DASH_WARN[self.p2] * (1.0 if b.step == 0 else 0.7)

        if not b.moving:

            if b.t < warn - 0.2:
                b.dir = self._aim(b.pos, player)
                b.travel = min(300.0, b.pos.distance_to(player) + 65)

            b.squash = -0.55 * min(1.0, b.t / warn)

            if b.t >= warn:
                b.moving = True
                self.events.append(("dash", pygame.Vector2(b.pos)))
                audio.play("door_hit")

            return

        dist = DASH_SPEED * dt
        steps = max(1, int(dist // 4) + 1)
        done = False

        for _ in range(steps):

            nxt = b.pos + b.dir * (dist / steps)

            if (b.travel <= 0
                    or self._blocked(nxt + b.dir * 4, b.radius - 4, solid)):
                done = True
                break

            b.pos = nxt
            b.travel -= dist / steps

        if done:

            # enojado: al frenar suelta un arco para cada lado
            if self.p2:
                for turn in (90, -90):
                    self._arc(b.pos, b.dir.rotate(turn))

            b.left -= 1

            if b.left > 0:
                left = b.left
                b.do("estocada")
                b.left, b.step = left, 1
            else:
                self._tire(b)

    def _abanico(self, b, dt, player, solid):

        warn = 0.55

        if b.t < warn - 0.15 and b.step == 0:
            b.dir = self._aim(b.pos, player)

        b.squash = -0.5 * min(1.0, b.t / warn)

        if b.left > 0 and b.t >= warn + b.step * 0.42:

            # cada tanda tapa los huecos de la anterior
            angles = ((-50, -25, 0, 25, 50) if b.step % 2 == 0
                      else (-37, -12, 12, 37))

            for angle in angles:
                self._arc(b.pos, b.dir.rotate(angle))

            b.step += 1
            b.left -= 1
            self.events.append(("strike", b.pos + b.dir * 16))
            audio.play("door_hit")

        if b.left <= 0 and b.t >= warn + b.step * 0.42 + 0.1:
            self._tire(b)

    def _bumeran(self, b, dt, player, solid):

        warn = 0.55

        if not b.moving:

            b.dir = self._aim(b.pos, player)
            b.squash = -0.5 * min(1.0, b.t / warn)

            if b.t >= warn:

                b.moving = True
                reach = max(90.0, min(230.0, b.pos.distance_to(player) + 50))

                for side in ((1,) if not self.p2 else (1, -1)):
                    self.blades.append({
                        "from": pygame.Vector2(b.pos),
                        "pos": pygame.Vector2(b.pos),
                        "dir": pygame.Vector2(b.dir),
                        "reach": reach, "side": side, "t": 0.0,
                    })

                audio.play("shot")

        elif b.t >= warn + BOOMERANG_TIME:
            self._tire(b)

    def _resorte(self, b, dt, player, solid):

        hop, fly = 0.35, 1.15
        low = self.low

        if not b.moving:
            b.moving = True
            b.start = pygame.Vector2(b.pos)

        if b.t < hop:
            # salta encima de Grom
            k = b.t / hop
            b.pos = b.start.lerp(low.pos, k)
            b.z = math.sin(k * math.pi * 0.5) * 24

            if low.act is None:
                low.squash = 0.8

            return

        if b.step == 0:
            b.step = 1
            b.start = pygame.Vector2(b.pos)
            b.goal = self._free(player, b.start, solid)
            low.squash = -0.8
            audio.play("door_hit")

        k = min(1.0, (b.t - hop) / fly)

        if k < 0.6:
            b.goal = self._free(player, b.goal, solid)

        b.pos = b.start.lerp(b.goal, k)
        b.z = (1 - k) * 24 + math.sin(k * math.pi) * 85

        if b.step == 1 and k >= 0.45:

            b.step = 2
            count = 8 + 2 * self.p2
            turn = random.uniform(0, 45)

            for i in range(count):
                self._arc(b.pos, pygame.Vector2(1, 0).rotate(
                    turn + i * 360 / count))

            audio.play("shot")

        if k >= 1.0:
            b.z = 0.0
            self._wave(b.pos)

            if b.pos.distance_to(player) < SLAM_R:
                self._slam_hit = pygame.Vector2(b.pos)

            self._tire(b)

    # ---- actualizar --------------------------------------------------------
    def update(self, dt, player, body, solid):
        """Devuelve (daño, origen) si algo te toca, o None."""

        self.time += dt
        self.t += dt
        player = pygame.Vector2(player)
        self._solid = solid
        self._slam_hit = None
        low, tall = self.low, self.tall

        for b in (low, tall):
            b.flash = max(0.0, b.flash - dt)
            b.hit_cd = max(0.0, b.hit_cd - dt)
            b.squash *= max(0.0, 1.0 - 5.0 * dt)

        if self.state == "rise":

            self.spawn_t = max(0.0, self.intro_time - self.t)
            k = min(1.0, self.t / self.intro_time)

            # primero crecen las sombras y despues caen del techo
            low.z = 400.0 * (1 - max(0.0, min(1.0, (k - 0.55) / 0.37)) ** 2)
            tall.z = 400.0 * (1 - max(0.0, min(1.0, (k - 0.66) / 0.34)) ** 2)

            if self.t >= self.intro_time:
                low.z = tall.z = 0.0
                low.squash = tall.squash = 1.0
                self._go("warn")
                # sin este aviso la presentacion no termina nunca
                self.events.append(("slam", pygame.Vector2(self.pos)))

        elif self.state == "warn":

            if self.t >= self.hold_time:
                self._go("fight")
                self.rest_t = 0.0

        elif self.state == "phase":

            for b in (low, tall):
                b.squash = 0.35 * math.sin(self.t * 24)

            if self.t >= PHASE_TIME:
                self._go("fight")

        elif self.state == "die":

            if self.t >= DIE_TIME:
                self.dead = True

        else:

            self._direct(dt)

            for b in (low, tall):

                if b.act is None:
                    self._drift(b, dt, player, solid)
                    continue

                b.t += dt

                if b.act in ("tired", "stun"):

                    b.z = 0.0
                    b.squash = (0.45 + 0.12 * math.sin(self.time * 9))
                    limit = TIRED if b.act == "tired" else STUN

                    if b.t >= limit[self.p2]:
                        b.do(None)

                else:
                    getattr(self, "_" + b.act)(b, dt, player, solid)

        hurt = self._hazards(dt, body, solid)
        self._sync()

        return hurt

    def _hazards(self, dt, body, solid):

        hurt = None
        feet = pygame.Vector2(body.centerx, body.bottom - 5)

        for arc in self.arcs:

            arc["age"] += dt
            arc["pos"] += arc["vel"] * dt
            side = pygame.Vector2(arc["vel"]).rotate(90)
            side.scale_to_length(11)

            for p, r in ((arc["pos"] + arc["vel"] * 0.06, 5),
                         (arc["pos"] + side, 4), (arc["pos"] - side, 4)):

                if _touch(body, p, r):
                    hurt = (ARC_DAMAGE, pygame.Vector2(arc["pos"]))

        self.arcs = [
            a for a in self.arcs
            if not solid(a["pos"]) and a["age"] < 6.0
        ]

        for wave in self.waves:

            wave["r"] += WAVE_SPEED[self.p2] * dt

            if (not self.airborne
                    and abs(wave["pos"].distance_to(feet) - wave["r"]) < 6):
                hurt = (WAVE_DAMAGE, pygame.Vector2(wave["pos"]))

        self.waves = [w for w in self.waves if w["r"] < 330]

        for puddle in self.puddles:

            puddle["t"] += dt

            if (puddle["t"] > 0.7 and not self.airborne
                    and puddle["pos"].distance_to(feet) < PUDDLE_R):
                hurt = (PUDDLE_DAMAGE, pygame.Vector2(puddle["pos"]))

        self.puddles = [p for p in self.puddles if p["t"] < PUDDLE_LIFE]

        for blade in self.blades:

            blade["t"] += dt
            s = min(1.0, blade["t"] / BOOMERANG_TIME)
            perp = blade["dir"].rotate(90) * blade["side"]
            blade["pos"] = (
                blade["from"]
                + blade["dir"] * (blade["reach"] * math.sin(math.pi * s))
                + perp * (48 * math.sin(math.tau * s)))

            if _touch(body, blade["pos"], 8):
                hurt = (ARC_DAMAGE, pygame.Vector2(blade["pos"]))

        self.blades = [
            b for b in self.blades if b["t"] < BOOMERANG_TIME]

        if self.state == "fight":

            for b in (self.low, self.tall):

                # cansado o aturdido no lastima: acercate sin miedo
                if b.exposed or b.z > 10:
                    continue

                if b.moving and b.act == "embestida":
                    if _touch(body, b.pos, b.radius):
                        hurt = (CHARGE_DAMAGE, pygame.Vector2(b.pos))

                elif b.moving and b.act == "estocada":
                    if (_touch(body, b.pos, b.radius)
                            or _touch(body, b.pos + b.dir * 18, 6)):
                        hurt = (DASH_DAMAGE, pygame.Vector2(b.pos))

                elif _touch(body, b.pos, b.radius - 5):
                    hurt = (CONTACT_DAMAGE, pygame.Vector2(b.pos))

        if self._slam_hit is not None:
            hurt = (SLAM_DAMAGE, self._slam_hit)

        return hurt

    # ---- dibujo ------------------------------------------------------------
    def _image(self, name, size, red=False):

        key = (name, size, red)
        out = self._cache.get(key)

        if out is None:

            if len(self._cache) > 500:
                self._cache.clear()

            base = self._img.get(name)

            if base is None:
                base = self._img[name] = pygame.image.load(
                    str(DIR / f"orkun_slime_{name}.png")).convert_alpha()

            out = pygame.transform.smoothscale(base, size)

            if red:
                out.fill((55, 0, 0, 0), special_flags=pygame.BLEND_RGBA_ADD)

            self._cache[key] = out

        return out

    def draw_fx(self, screen, camera):

        z = camera.zoom

        def at(p):
            return (int(p[0] * z - camera.x), int(p[1] * z - camera.y))

        low, tall = self.low, self.tall
        thick = max(2, int(z))
        blink = WARN_COLOR if int(self.time * 12) % 2 else (255, 170, 120)

        room = pygame.Rect(at(self.room.topleft),
                           (int(self.room.w * z), int(self.room.h * z)))
        clip = screen.get_clip()
        screen.set_clip(room)

        # ---- charcos
        for puddle in self.puddles:

            grow = min(1.0, puddle["t"] / 0.25)
            fade = min(1.0, (PUDDLE_LIFE - puddle["t"]) / 0.6)
            img = self._image("baba", (
                max(4, int(PUDDLE_R * 2.6 * grow * z) // 4 * 4),
                max(2, int(PUDDLE_R * 1.3 * grow * z) // 2 * 2))).copy()
            img.set_alpha(int(235 * max(0.0, fade)))
            screen.blit(img, img.get_rect(center=at(puddle["pos"])))

        # ---- olas: hay que saltarlas
        for wave in self.waves:

            r = int(wave["r"] * z)
            c = at(wave["pos"])

            for color, extra, width in (
                    ((24, 52, 26), 2, 7), ((112, 190, 80), 1, 5),
                    ((214, 255, 170), 0, 2)):
                pygame.draw.circle(screen, color, c, r + int(extra * z),
                                   max(2, int(width * z)))

        screen.set_clip(clip)

        # ---- avisos en el piso
        for b in (low, tall):

            charge = b.act == "embestida" and not b.moving
            dash = b.act == "estocada" and not b.moving

            if charge or dash:

                length, probe = 0.0, b.pos
                limit = b.travel if dash else 420
                walk = self._walk

                while length < limit and walk(probe + b.dir * 8):
                    probe = probe + b.dir * 8
                    length += 8

                half = b.radius if charge else 7
                side = b.dir.rotate(90) * half
                end = b.pos + b.dir * length
                lane = [at(b.pos + side), at(end + side),
                        at(end - side), at(b.pos - side)]
                warn = CHARGE_WARN if charge else DASH_WARN
                k = min(1.0, b.t / warn[self.p2])

                for off in (side, -side):
                    pygame.draw.line(screen, blink, at(b.pos + off),
                                     at(end + off), thick)

                pygame.draw.line(screen, WARN_COLOR, at(b.pos),
                                 at(b.pos + b.dir * length * k),
                                 max(2, int(half * z * 0.5)))
                pygame.draw.lines(screen, blink, False, lane[1:3], thick)

            mark = None

            if b.act == "aplaston" and b.moving:
                mark = b.goal
            elif b.act == "resorte" and b.step:
                mark = b.goal

            if mark is not None:
                img = self._image("marca", (int(SLAM_R * 2 * z),
                                            int(SLAM_R * z)))
                screen.blit(img, img.get_rect(center=at(mark)))

            if b.act == "abanico" and b.step == 0:

                for angle in (-50, -25, 0, 25, 50):
                    d = b.dir.rotate(angle)
                    pygame.draw.line(screen, blink, at(b.pos + d * 18),
                                     at(b.pos + d * 40), thick)

            if b.act == "bumeran" and not b.moving:
                pygame.draw.line(screen, blink, at(b.pos + b.dir * 16),
                                 at(b.pos + b.dir * 55), thick)

        # ---- los dos slimes (el de mas abajo, adelante)
        grow = 1.0

        if self.state == "die":
            grow = max(0.05, 1.0 - self.t / DIE_TIME)

        for b in sorted((low, tall), key=lambda b: b.pos.y):

            name = "bajo" if b is low else "alto"

            near = max(0.25, 1.0 - b.z / 260)

            if self.state == "rise":
                near = max(0.2, min(1.0, self.t / (self.intro_time * 0.6)))

            shadow = pygame.Surface(
                (max(4, int(b.size[0] * near * z)),
                 max(2, int(11 * near * z))), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (0, 0, 0, 100), shadow.get_rect())
            screen.blit(shadow, shadow.get_rect(center=at(b.pos + (0, 7))))

            if b.z > 300:
                continue

            wobble = math.sin(self.time * 4 + b.radius) * 0.05
            s = max(-0.6, min(1.0, b.squash)) + wobble
            w = max(4, int(b.size[0] * (1 + 0.3 * s) * z) // 4 * 4)
            h = max(4, int(b.size[1] * (1 - 0.3 * s) * grow * z) // 4 * 4)

            rolling = b is low and b.act == "embestida" and b.moving
            img = self._image(name, (w, h), bool(self.p2))

            if rolling:
                side = int(b.size[0] * 0.95 * z) // 4 * 4
                img = pygame.transform.rotate(
                    self._image(name, (side, side), bool(self.p2)),
                    -math.copysign(1, b.dir.x) * (self.time * 900 % 360))

            if b.flash > 0:
                img = img.copy()
                img.fill((130, 130, 130, 0),
                         special_flags=pygame.BLEND_RGBA_ADD)

            foot = at((b.pos.x, b.pos.y + 8 - b.z))

            # estela al lanzarse
            if b.moving and b.act in ("embestida", "estocada"):

                for i in (3, 2, 1):
                    ghost = img.copy()
                    ghost.set_alpha(130 - i * 32)
                    back = b.dir * (i * 11 * z)
                    screen.blit(ghost, ghost.get_rect(
                        midbottom=(foot[0] - back.x, foot[1] - back.y)))

            rect = img.get_rect(midbottom=foot)
            screen.blit(img, rect)

            # cansado: contorno claro y gotas. Ahora se le pega
            if b.exposed and self.state == "fight":

                points = pygame.mask.from_surface(img).outline(3)

                if len(points) > 2:
                    width = 2 + int(1.5 + 1.5 * math.sin(self.time * 11))
                    pygame.draw.lines(
                        screen, (255, 244, 170), True,
                        [(rect.x + x, rect.y + y) for x, y in points], width)

                for i in range(3):
                    k = (self.time * 1.4 + i / 3) % 1.0
                    drop = (rect.centerx + (i - 1) * rect.w * 0.42,
                            rect.top + rect.h * (0.15 + 0.6 * k))
                    pygame.draw.circle(screen, (180, 235, 255), drop,
                                       max(2, int(2.2 * z * (1 - k * 0.6))))

            if b is tall and self.state != "die" and not b.exposed:

                if not self.blades:
                    self._dagger(screen, at, b, z)

        # ---- proyectiles
        for arc in self.arcs:

            angle = math.degrees(math.atan2(arc["vel"].y, arc["vel"].x))
            img = pygame.transform.rotate(
                self._image("arco", (int(14 * z), int(32 * z))), -angle)
            screen.blit(img, img.get_rect(center=at(arc["pos"])))

        for blade in self.blades:

            img = pygame.transform.rotate(
                self._image("daga", (int(36 * z), int(12 * z))),
                -self.time * 1100 % 360)
            screen.blit(img, img.get_rect(center=at(blade["pos"])))

        # ---- flecha hacia el que quedo fuera de la pantalla
        view = screen.get_rect().inflate(-70, -70)

        for b in (low, tall):

            spot = pygame.Vector2(at((b.pos.x, b.pos.y - b.z)))

            if view.collidepoint(spot) or self.state != "fight":
                continue

            edge = pygame.Vector2(
                max(view.left, min(spot.x, view.right)),
                max(view.top, min(spot.y, view.bottom)))
            way = spot - edge

            if not way.length_squared():
                continue

            way.normalize_ip()
            points = [edge + way * 20, edge + way.rotate(140) * 17,
                      edge + way.rotate(-140) * 17]
            color = (blink if b.act in ("embestida", "estocada")
                     else ARROW_COLOR[b.key])
            pygame.draw.polygon(screen, color, points)
            pygame.draw.polygon(screen, (240, 255, 230), points, 3)

    def _walk(self, point):
        """Para dibujar el carril de aviso hasta la pared."""

        return self.room.collidepoint(point) and not (
            self._solid and self._solid(point))

    _solid = None

    def _dagger(self, screen, at, b, z):

        aiming = b.act in ("estocada", "abanico", "filos", "bumeran")
        angle = math.degrees(math.atan2(b.dir.y, b.dir.x)) if aiming else (
            20 if math.sin(self.time * 0.7) > 0 else 160)

        if b.act == "abanico" and b.step == 0:
            angle -= 80 * min(1.0, b.t / 0.55)

        dagger = pygame.transform.rotate(
            self._image("daga", (int(32 * z), int(11 * z))), -angle)
        hand = pygame.Vector2(b.pos.x, b.pos.y - 11 - b.z)
        hand += pygame.Vector2(18, 0).rotate(angle)
        screen.blit(dagger, dagger.get_rect(center=at(hand)))