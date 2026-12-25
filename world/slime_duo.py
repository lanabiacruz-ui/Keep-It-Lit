"""Segundo mini jefe de la zona de Orkun: GEMELOS DE ORKUN.
Sale despues de la oleada 8 (es la "8,5"). Vida compartida, una sola fase.
Mas dificil que Stump King y mas facil que la Piña Colosal.

  GROM (el bajo) es el peso: embiste, aplasta y hace olas.
  VEX (el alto) es el filo: solo tira arcos (atraviesan paredes) y su espada. Apunta a DONDE
  VAS A ESTAR: cambia de direccion cuando marca el tiro.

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

NAME = "THE GLOOM TWINS"

# ---- numeros para ajustar ------------------------------------------------
# cada uno tiene su vida y hay que matar a los dos
GROM_HP = 55
VEX_HP = 40
FALL_TIME = 2.8          # lo que tarda en irse el primero que cae
LAST_HP = 20             # al que queda solo le queda como mucho esto
HIT_GAP = 0.22           # minimo entre dos golpes al mismo slime
DIE_TIME = 1.6

LOW_SIZE = (44, 31)      # ancho, alto en el mundo
TALL_SIZE = (30, 52)
LOW_R = 16
TALL_R = 14

TIRED = 2.5        # cuanto descansan (y se les puede pegar)
STUN = 3.2         # despues del choque entre ellos
REST = 1.0         # pausa entre combinaciones

CHARGE_WARN = 0.72
CHARGE_SPEED = 240
CHARGES = 2

DASH_WARN = 0.55
DASH_SPEED = 330
DASHES = 3

SWING_TIME = 0.28       # cuanto dura el tajo de Vex
VEX_GOO = (72, 128, 108)   # el color de su baba
ARC_SPEED = 125
VOLLEYS = 3

# punteria de Vex: cuanto se adelanta a tu movimiento (0 = a donde estas)
LEAD = 1.0

SLAM_AIR = 0.82
SLAM_R = 27
SLAMS = 2
WAVE_SPEED = 115
# momento de cada ola (las pausas desparejas son a proposito)
WAVE_TIMES = (0.7, 1.4, 1.95)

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
    "acero":    ((0.0, "tall", "bumeran"), (1.0, "low", "aplaston")),
    "marea":    ((0.0, "low", "olas"), (0.8, "tall", "abanico")),
    "resorte":  ((0.0, "tall", "corona"), (1.5, "low", "embestida")),
    "tenaza":   ((0.0, "low", "aplaston"), (0.4, "tall", "bumeran")),
    "furia":    ((0.0, "low", "embestida"), (0.35, "tall", "abanico")),
    "diluvio":  ((0.0, "low", "olas"), (0.3, "tall", "bumeran"),
                 (2.4, "tall", "abanico")),
    # la espada te corre, Grom te persigue y Vex remata con arcos
    "emboscada": ((0.0, "tall", "bumeran"), (0.7, "low", "embestida"),
                  (2.6, "tall", "filos")),
    "pinza":    ((0.0, "tall", "abanico"), (0.6, "low", "aplaston"),
                 (2.8, "tall", "corona")),
}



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
        # deslizamiento (inercia al andar) y animacion de gelatina
        self.glide = pygame.Vector2()
        self.speed = 0.0         # velocidad real, suavizada
        self.down = None         # cuando cayo (None = sigue en pie)
        self.fallen = False
        self.step_phase = 0.0
        self._was = None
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

        return self.own_hp

    @hp.setter
    def hp(self, value):
        # el daño en area resta vida directo: que pase por las mismas reglas
        self.duo.damage(self, self.own_hp - value)

    def sync(self):

        self.rect.midbottom = (round(self.pos.x), round(self.pos.y + 8))

    def take_damage(self, amount):

        self.duo.damage(self, amount)


class SlimeDuo(TreeMiniBoss):
    """Hereda de TreeMiniBoss para que la arena lo trate como mini jefe
    (barra, camara, luces), pero toda la pelea es propia."""

    codex_key = None
    always_draw = True        # la baba se dibuja aunque el centro no se vea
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
        self.hp = self.max_hp = GROM_HP + VEX_HP     # la barra suma las dos
        self.state = "rise"
        self.t = 0.0
        self.time = 0.0
        self.events = []
        self.message = None
        self.push = None
        self.flash = 0.0
        self.airborne = False    # la arena avisa si estas saltando

        self.low = _Body(self, "low", LOW_SIZE, LOW_R)
        self.tall = _Body(self, "tall", TALL_SIZE, TALL_R)
        self.low.own_hp, self.tall.own_hp = GROM_HP, VEX_HP

        self.script = []         # ataques pendientes de la combinacion
        self.script_t = 0.0
        self.rest_t = 0.0
        self.recent = []
        self.arcs = []
        self.waves = []
        self.puddles = []
        self.blades = []         # bumeranes

        # como te venis moviendo (para que Vex apunte adelantado)
        self.pvel = pygame.Vector2()
        self._last_player = None

        # camino hasta vos esquivando paredes (ver _way_to)
        self._grid = {}
        self._path_t = 0.0
        self._path_next = None
        self._seek_t = 0.0
        self.slime_trail = []    # [pos, edad]

        # el tajo de Vex al tirar arcos: [cuando, angulo, sentido, amplitud]
        self.swing = None
        self.swing_side = 1

        # particulas: [pos, vel, vida, vida_max, color, radio]
        self.sparks = []
        self.rings = []          # [pos, edad, color]
        self._glows = {}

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

        return [b for b in (self.low, self.tall)
                if b.exposed and b.down is None]

    def lights(self):

        # en el aire no alumbran: donde van a caer solo se ve la sombra
        return [
            (b.pos.x, b.pos.y, 70) for b in (self.low, self.tall)
            if not self._jumping(b) and b.down is None
        ] + [
            # los charcos alumbran un poco: estan debajo de la oscuridad
            (p["pos"].x, p["pos"].y, PUDDLE_R * 2) for p in self.puddles
        ]

    def _jumping(self, b):

        return (self.state == "fight" and b.moving
                and b.act in ("aplaston",))

    def damage(self, body, amount):

        if (amount <= 0 or self.dead or body.hit_cd > 0
                or body not in self.hit_targets()):
            return

        body.hit_cd = HIT_GAP
        body.flash = 0.12
        body.own_hp = max(0, body.own_hp - amount)
        self.hp = self.low.own_hp + self.tall.own_hp
        self.events.append(("hit", body.pos + pygame.Vector2(0, -12)))
        self._effect("hit", body.pos + pygame.Vector2(0, -12))

        other = self.tall if body is self.low else self.low

        if body.own_hp <= 0 and other.down is None:
            self._fall(body, other)

        elif self.hp <= 0:
            self._clear()
            self._go("die")
            self._fallen = False
            self.events.append(("death", pygame.Vector2(body.pos)))

    def _fall(self, body, other):
        """Cae uno solo: el otro sigue peleando, ya muy lastimado."""

        body.do(None)
        body.down = self.time
        body.fallen = body.gone = False
        body.squash = 0.0

        other.own_hp = min(other.own_hp, LAST_HP)
        self.hp = other.own_hp

        self.script = [s for s in self.script if s[1] != body.key]

        if body is self.tall:            # sus arcos y su espada se van con el
            self.arcs, self.blades, self.swing = [], [], None

        self.events.append(("death", pygame.Vector2(body.pos)))
        audio.play("golem_thud")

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

    def _track(self, dt, player):

        if self._last_player is not None and dt > 0:

            v = (player - self._last_player) / dt

            if v.length() < 400:     # un salto de posicion no es velocidad
                self.pvel = self.pvel.lerp(v, min(1.0, 8.0 * dt))

        self._last_player = pygame.Vector2(player)

    def _predict(self, origin, player, speed, delay=0.0):
        """Donde vas a estar cuando le llegue un tiro de velocidad `speed`
        que sale dentro de `delay` segundos."""

        player = pygame.Vector2(player)
        point = pygame.Vector2(player)

        for _ in range(3):

            t = min(1.3, delay + origin.distance_to(point) / speed)
            point = player + self.pvel * (t * LEAD)

            # contra la pared no seguis de largo
            point.x = max(self.room.left + 10, min(self.room.right - 10,
                                                   point.x))
            point.y = max(self.room.top + 10, min(self.room.bottom - 10,
                                                  point.y))

        return point

    def _arc(self, origin, direction):

        angle = math.degrees(math.atan2(direction.y, direction.x))

        if self.swing and self.time - self.swing[0] < 0.001:
            # varios a la vez: un tajo mas grande (todos lados = vuelta)
            self.swing[3] = 360 if self.act_ring() else 220
        else:
            self.swing_side = -self.swing_side      # de un lado y del otro
            self.swing = [self.time, angle, self.swing_side, 150]

        self.arcs.append({
            "pos": pygame.Vector2(origin) + direction * 16,
            "vel": direction * ARC_SPEED,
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
            if n not in self.recent
        ]

        # la primera siempre enseña la jugada del choque
        if not self.recent:
            name = "caceria"
        else:
            name = random.choice(names)

        self.recent = (self.recent + [name])[-2:]
        self.script = [
            list(step) for step in COMBOS[name]
            if getattr(self, step[1]).down is None
        ]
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
                    "embestida": CHARGES, "corona": 2,
                    "aplaston": SLAMS, "abanico": VOLLEYS,
                }.get(act, 1)
                self.script.remove(step)

        if (not self.script and self.low.act is None
                and self.tall.act is None):

            self.rest_t += dt

            if self.rest_t >= REST:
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

        # Vex se sale de la linea entre Grom y vos: el choque hay que armarlo
        if (body.key == "tall" and self.low.act is None
                and self.low.down is None):

            line = pygame.Vector2(player) - self.low.pos

            if line.length_squared():

                line.normalize_ip()
                off = body.pos - self.low.pos
                across = off - line * off.dot(line)

                if off.dot(line) > 0 and across.length() < 45:
                    out = across if across.length_squared() else line.rotate(90)
                    move += out.normalize() * 1.2

        # no se amontonan
        other = self.tall if body is self.low else self.low
        apart = body.pos - other.pos

        if other.down is None and 0 < apart.length() < 65:
            move += apart.normalize() * 1.4

        # lejos se apuran: la pelea no se sale de la pantalla
        speed = 82 if to.length() > 130 else 40

        # Grom no empuja contra la pared: rodea por donde se puede pasar
        if body is self.low:

            way = self._way_to(body, player, dt, solid)

            if way is not None:
                move = way

        # arranca y frena de a poco: se desliza
        body.glide = body.glide.lerp(move * speed * 1.15, min(1.0, 4.0 * dt))

        if self._move(body, body.glide * dt, solid):
            body.glide *= 0.6

    # ---- camino de Grom ------------------------------------------------------
    CELL = 10

    def _open(self, cell, solid):
        """True si Grom cabe en esa celda de la sala (se guarda)."""

        ok = self._grid.get(cell)

        if ok is None:

            p = pygame.Vector2(self.room.left + (cell[0] + 0.5) * self.CELL,
                               self.room.top + (cell[1] + 0.5) * self.CELL)
            ok = self._grid[cell] = (
                self.room.collidepoint(p)
                and not self._blocked(p, self.low.radius - 5, solid))

        return ok

    def _clear_line(self, a, b, solid):
        """True si Grom puede ir derecho de `a` hasta `b`."""

        way = pygame.Vector2(b) - a
        length = way.length()

        if length < 16:
            return True

        # con margen (igual que el choque de la embestida); pegado a vos
        # no se mira: podes estar contra la pared
        ahead = way / length * 6
        n = int((length - 16) // 5) + 1

        return all(
            not self._blocked(a + way * ((length - 16) / length * i / n)
                              + ahead, self.low.radius - 3, solid)
            for i in range(1, n + 1))

    def _cell(self, p):

        return (int((p[0] - self.room.left) // self.CELL),
                int((p[1] - self.room.top) // self.CELL))

    def _near_open(self, cell, solid):

        for r in range(6):
            found = [
                (cell[0] + x, cell[1] + y)
                for x in range(-r, r + 1) for y in range(-r, r + 1)
                if max(abs(x), abs(y)) == r
                and self._open((cell[0] + x, cell[1] + y), solid)
            ]

            if found:
                return min(found, key=lambda c: (c[0] - cell[0]) ** 2
                           + (c[1] - cell[1]) ** 2)

        return None

    def _search(self, start, goal, solid):
        """Centro de la siguiente celda a pisar para llegar (BFS)."""

        start = self._near_open(start, solid)
        goal = self._near_open(goal, solid)

        if start is None or goal is None:
            return None

        # se busca desde la meta: el primer paso sale solo
        came = {goal: goal}
        queue = [goal]

        for cell in queue:

            if cell == start:
                break

            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                           (1, 1), (1, -1), (-1, 1), (-1, -1)):

                nxt = (cell[0] + dx, cell[1] + dy)

                if (nxt in came or not self._open(nxt, solid)
                        # sin cortar esquinas
                        or (dx and dy and not (
                            self._open((cell[0] + dx, cell[1]), solid)
                            and self._open((cell[0], cell[1] + dy), solid)))):
                    continue

                came[nxt] = cell
                queue.append(nxt)

        if start not in came:
            return None

        cell = came[start]

        return pygame.Vector2(
            self.room.left + (cell[0] + 0.5) * self.CELL,
            self.room.top + (cell[1] + 0.5) * self.CELL)

    def _way_to(self, body, player, dt, solid):
        """Hacia donde rodar para rodear las paredes, o None si puede ir
        derecho."""

        if self._clear_line(body.pos, player, solid):
            self._path_next = None
            return None

        self._path_t -= dt

        if (self._path_t <= 0 or self._path_next is None
                or body.pos.distance_to(self._path_next) < 4):
            self._path_t = 0.2
            self._path_next = self._search(
                self._cell(body.pos), self._cell(player), solid)

        if self._path_next is None:
            return None

        way = self._path_next - body.pos

        return way.normalize() if way.length_squared() else None

    def _unstick(self, body, dt, solid):
        """Si quedo metido contra la pared, sale de a poco."""

        if body.z > 0 or not self._blocked(body.pos, body.radius - 5, solid):
            return

        cell = self._near_open(self._cell(body.pos), solid)

        if cell is None:
            return

        way = pygame.Vector2(
            self.room.left + (cell[0] + 0.5) * self.CELL,
            self.room.top + (cell[1] + 0.5) * self.CELL) - body.pos

        if way.length_squared():
            way.scale_to_length(min(way.length(), 90 * dt))
            body.pos += way

    def _animate(self, dt):
        """Cuanto se esta moviendo cada uno (para estirarlo) y el rastro."""

        for b in (self.low, self.tall):

            if b._was is not None and dt > 0:
                v = min(400.0, (b.pos - b._was).length() / dt)
                b.speed += (v - b.speed) * min(1.0, 10 * dt)

            b._was = pygame.Vector2(b.pos)
            b.step_phase += dt * (5.0 + b.speed * 0.09)

            if b.speed > 18 and b.z <= 0 and self.state == "fight":

                last = next((t for t in reversed(self.slime_trail)
                             if t[2] is b), None)

                if last is None or last[0].distance_to(b.pos) > 11:
                    self.slime_trail.append([b.pos + (0, 7), 0.0, b])

        for t in self.slime_trail:
            t[1] += dt

        self.slime_trail = [t for t in self.slime_trail if t[1] < 0.8][-60:]

    # ---- ataques de Grom ---------------------------------------------------
    def _embestida(self, b, dt, player, solid):

        warn = CHARGE_WARN * (1.0 if b.step == 0 else 0.75)

        if not b.moving:

            # hay pared en el medio: primero te va a buscar (hasta 2.5 s)
            if b.t < 0.1 and self._seek_t < 2.5:

                way = self._way_to(b, player, dt, solid)

                if way is not None:
                    self._seek_t += dt
                    self._move(b, way * 105 * dt, solid)
                    b.t = 0.0
                    return

            if b.t < warn - 0.28:
                b.dir = self._aim(b.pos, player)

            b.squash = 0.7 * min(1.0, b.t / warn)

            if b.t >= warn:
                self._seek_t = 0.0
                b.moving = True
                b.travel = 0.0
                self.events.append(("dash", pygame.Vector2(b.pos)))
                audio.play("door_hit")

            return

        b.squash = -0.45
        dist = CHARGE_SPEED * dt
        steps = max(1, int(dist // 4) + 1)
        other = self.tall

        for _ in range(steps):

            nxt = b.pos + b.dir * (dist / steps)

            # atropello a Vex: los dos al piso
            if (other.z < 8 and other.act != "stun" and other.down is None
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

        air = SLAM_AIR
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

        times = WAVE_TIMES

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

        every = 0.65

        # uno adelantado y uno directo: frenar tampoco siempre sirve
        wait = every * (b.step + 1) - b.t

        if wait > 0.15:
            target = (self._predict(b.pos, player, ARC_SPEED, wait)
                      if b.step % 3 != 2 else player)
            b.dir = self._aim(b.pos, target)

        b.squash = -0.35 * min(1.0, (b.t % every) / every)

        if b.t >= every * (b.step + 1):
            b.step += 1
            self._arc(b.pos, b.dir)
            self.events.append(("strike", b.pos + b.dir * 16))
            audio.play("door_hit")

        charging = self.low.act == "embestida" or any(
            s[2] == "embestida" for s in self.script)

        # solo Vex: tira unos cuantos y cambia de ataque
        if self.low.down is not None:
            charging = b.step < 4

        if not charging:
            b.do(None)

    def _abanico(self, b, dt, player, solid):

        warn = 0.55

        # vuelve a apuntar antes de cada tanda
        wait = warn + b.step * 0.42 - b.t

        if b.left > 0 and wait > 0.13:
            b.dir = self._aim(
                b.pos, self._predict(b.pos, player, ARC_SPEED, wait))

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

            if b.t < warn - 0.12:
                b.goal = self._predict(
                    b.pos, player, 260, warn - b.t)
                b.dir = self._aim(b.pos, b.goal)

            b.squash = -0.5 * min(1.0, b.t / warn)

            if b.t >= warn:

                b.moving = True
                reach = max(90.0, min(230.0, b.pos.distance_to(b.goal) + 50))

                # dos, uno por cada lado: cierran como una tenaza
                for side in (1, -1):
                    self.blades.append({
                        "from": pygame.Vector2(b.pos),
                        "pos": pygame.Vector2(b.pos),
                        "dir": pygame.Vector2(b.dir),
                        "reach": reach, "side": side, "t": 0.0,
                    })

                audio.play("shot")

        elif b.t >= warn + BOOMERANG_TIME:
            self._tire(b)

    def _corona(self, b, dt, player, solid):
        """Una ronda de arcos para todos lados; la segunda sale girada,
        por donde estaban los huecos de la primera."""

        warn = 0.7 if b.step == 0 else 0.45

        b.squash = -0.6 * min(1.0, b.t / warn)

        if b.t >= warn:

            for i in range(10):
                self._arc(b.pos, b.dir.rotate(i * 36 + 18 * (b.step % 2)))

            audio.play("shot")
            b.step += 1
            b.left -= 1
            b.t = 0.0

            if b.left <= 0:
                self._tire(b)

    # ---- actualizar --------------------------------------------------------
    def update(self, dt, player, body, solid):
        """Devuelve (daño, origen) si algo te toca, o None."""

        self.time += dt
        self.t += dt
        player = pygame.Vector2(player)
        self._solid = solid
        self._slam_hit = None
        self._track(dt, player)
        before = len(self.events)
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

        elif self.state == "die":

            # el golpe contra el piso
            if not self._fallen and self.t >= DIE_TIME * 0.42:
                self._fallen = True

                for b in (low, tall):
                    if b.down is None:
                        b.z = 0.0
                        self.events.append(("land", pygame.Vector2(b.pos)))

                audio.play("golem_thud")

            if self.t >= DIE_TIME:
                self.dead = True

        else:

            self._direct(dt)

            for b in (low, tall):

                if b.down is not None:
                    continue

                if b.act is None:
                    self._drift(b, dt, player, solid)
                    continue

                b.t += dt

                if b.act in ("tired", "stun"):

                    b.z = 0.0
                    b.squash = (0.45 + 0.12 * math.sin(self.time * 9))
                    limit = TIRED if b.act == "tired" else STUN

                    if b.t >= limit:
                        b.do(None)

                else:
                    getattr(self, "_" + b.act)(b, dt, player, solid)

        hurt = self._hazards(dt, body, solid)
        self._sync()

        for name, where in self.events[before:]:
            if name != "hit":
                self._effect(name, where)

        if self.state == "fight":
            for b in (self.low, self.tall):
                if b.down is None:
                    self._unstick(b, dt, solid)

        # el que cayo: golpe contra el piso y despues estalla y no esta mas
        for b in (self.low, self.tall):

            if b.down is None:
                continue

            k = (self.time - b.down) / FALL_TIME

            if not b.fallen and k >= 0.22:
                b.fallen = True
                self.events.append(("land", pygame.Vector2(b.pos)))
                self._effect("land", b.pos)

            if not b.gone and k >= 0.8:
                b.gone = True
                self.events.append(("death", pygame.Vector2(b.pos)))
                self._effect("death", b.pos)
                audio.play("golem_thud")

        self._animate(dt)
        self._update_effects(dt)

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

        # atraviesan las paredes: se van recien lejos de la sala
        far = self.room.inflate(160, 160)

        self.arcs = [
            a for a in self.arcs
            if a["age"] < 6.0 and far.collidepoint(a["pos"])
        ]

        for wave in self.waves:

            wave["r"] += WAVE_SPEED * dt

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

    # ---- efectos (solo se ven, no cambian los golpes) -----------------------
    def _spray(self, pos, color, count, speed, radius=2.2, life=0.45):

        for _ in range(count):

            vel = pygame.Vector2(random.uniform(speed * 0.35, speed), 0).rotate(
                random.uniform(0, 360))
            t = life * random.uniform(0.6, 1.2)
            self.sparks.append(
                [pygame.Vector2(pos), vel, t, t, color, radius])

        del self.sparks[:-260]

    def _effect(self, name, pos):

        green, light = (120, 210, 90), (214, 255, 170)

        if name == "strike":             # fogonazo de Vex
            self._spray(pos, (170, 255, 235), 10, 90, 1.8, 0.3)

        elif name == "dash":
            self._spray(pos, light, 14, 80)

        elif name in ("land", "slam"):
            self._spray(pos, green, 22, 120, 3.0, 0.6)
            self.rings.append([pygame.Vector2(pos), 0.0, light])

        elif name == "crash":
            self._spray(pos, (255, 240, 160), 34, 170, 3.0, 0.7)
            self.rings.append([pygame.Vector2(pos), 0.0, (255, 240, 160)])

        elif name == "hit":
            self._spray(pos, light, 9, 110, 2.0, 0.3)

        elif name == "death":
            self._spray(pos, green, 60, 190, 3.5, 1.0)
            self.rings.append([pygame.Vector2(pos), 0.0, light])

    def _update_effects(self, dt):

        for p in self.sparks:
            p[0] += p[1] * dt
            p[1] *= max(0.0, 1.0 - 3.5 * dt)
            p[2] -= dt

        self.sparks = [p for p in self.sparks if p[2] > 0]

        for r in self.rings:
            r[1] += dt

        self.rings = [r for r in self.rings if r[1] < 0.35]

        # polvo que deja Grom rodando y brillo que deja Vex lanzado
        for b, color in ((self.low, (150, 190, 110)),
                         (self.tall, VEX_GOO)):

            if b.moving and b.act in ("embestida",):
                self._spray(b.pos + (0, 4), color, 2, 35, 2.6, 0.4)

    def _glow(self, radius, color):
        """Disco de luz para sumar encima (se guarda para no rehacerlo)."""

        radius = max(2, radius // 2 * 2)
        key = (radius, color)
        img = self._glows.get(key)

        if img is None:

            img = self._glows[key] = pygame.Surface(
                (radius * 2, radius * 2))

            for i in range(8, 0, -1):
                k = (9 - i) / 8 * 0.45
                pygame.draw.circle(
                    img, [int(c * k) for c in color], (radius, radius),
                    radius * i // 8)

        return img

    def _add_glow(self, screen, center, radius, color):

        img = self._glow(radius, color)
        screen.blit(img, img.get_rect(center=center),
                    special_flags=pygame.BLEND_RGB_ADD)

    def _aim_lines(self, screen, at, z):
        """Por donde va a venir el ataque: punteada mientras apunta y
        brillante cuando ya fijo (ahi es cuando hay que correrse)."""

        for b in (self.low, self.tall):

            if b.moving or self.state != "fight":
                continue

            if b.act == "embestida":
                warn, lock = CHARGE_WARN * (1 if b.step == 0 else 0.75), 0.28
                ways, color = (0,), (255, 190, 90)

            elif b.act == "corona":
                warn, lock = (0.7 if b.step == 0 else 0.45), 0.2
                ways = [i * 36 + 18 * (b.step % 2) for i in range(10)]
                color = (120, 255, 230)

            elif b.act == "abanico" and b.left > 0:
                warn, lock = 0.55 + b.step * 0.42, 0.13
                ways = ((-50, -25, 0, 25, 50) if b.step % 2 == 0
                        else (-37, -12, 12, 37))
                color = (120, 255, 230)

            elif b.act == "bumeran":
                warn, lock = 0.55, 0.12
                ways, color = (0,), (255, 240, 160)

            elif b.act == "filos":
                warn, lock = 0.65 * (b.step + 1), 0.15
                ways, color = (0,), (120, 255, 230)

            else:
                continue

            fixed = b.t >= warn - lock

            for angle in ways:

                way = b.dir.rotate(angle)
                reach = 14

                # los arcos de Vex pasan las paredes: su aviso tambien
                while reach < 260 and (
                        b is self.tall
                        or self._walk(b.pos + way * (reach + 8))):
                    reach += 8

                if fixed:
                    a, c = at(b.pos + way * 14), at(b.pos + way * reach)
                    pygame.draw.line(screen, color, a, c, max(2, int(z)))
                    pygame.draw.line(screen, (255, 255, 255), a, c, 1)
                    continue

                d = 14 + (self.time * 70) % 16

                while d < reach:
                    pygame.draw.circle(
                        screen, color, at(b.pos + way * d),
                        max(2, int(1.2 * z)))
                    d += 16

            # destello en la daga justo cuando fija
            if fixed and b.t < warn - lock + 0.1:
                c = at(b.pos + b.dir * 16 - (0, 11))
                size = int(9 * z)
                self._add_glow(screen, c, size, color)

                for dx, dy in ((size, 0), (0, size)):
                    pygame.draw.line(screen, (255, 255, 255),
                                     (c[0] - dx, c[1] - dy),
                                     (c[0] + dx, c[1] + dy), 2)

    def _draw_effects(self, screen, at, z):

        for pos, age, color in self.rings:

            k = age / 0.35
            pygame.draw.circle(
                screen, color, at(pos), int((6 + 34 * k) * z),
                max(1, int(3 * z * (1 - k))))

        for pos, _, life, full, color, radius in self.sparks:

            k = life / full
            c = at(pos)
            pygame.draw.circle(screen, color, c, max(1, int(radius * k * z)))

    def draw(self, screen, camera):
        """La baba va pegada al piso: se dibuja antes que el jugador (el
        resto de la pelea sigue en draw_fx)."""

        z = camera.zoom

        def at(p):
            return (int(p[0] * z - camera.x), int(p[1] * z - camera.y))

        clip = screen.get_clip()
        screen.set_clip(pygame.Rect(
            at(self.room.topleft),
            (int(self.room.w * z), int(self.room.h * z))))

        # ---- charcos
        for puddle in self.puddles:

            grow = min(1.0, puddle["t"] / 0.25)
            fade = min(1.0, (PUDDLE_LIFE - puddle["t"]) / 0.6)
            img = self._image("baba", (
                max(4, int(PUDDLE_R * 2.6 * grow * z) // 4 * 4),
                max(2, int(PUDDLE_R * 1.3 * grow * z) // 2 * 2))).copy()
            img.set_alpha(int(235 * max(0.0, fade)))
            screen.blit(img, img.get_rect(center=at(puddle["pos"])))

        # el rastro de baba que dejan al deslizarse
        for pos, age, b in self.slime_trail:

            k = 1.0 - age / 0.8
            blot = pygame.Surface(
                (max(2, int(20 * k * z)), max(2, int(8 * k * z))),
                pygame.SRCALPHA)
            # cada uno deja baba de su color
            color = (110, 200, 95) if b is self.low else VEX_GOO
            pygame.draw.ellipse(
                blot, (*color, int(150 * k)), blot.get_rect())
            screen.blit(blot, blot.get_rect(center=at(pos)))

        screen.set_clip(clip)

    def draw_fx(self, screen, camera):

        z = camera.zoom

        def at(p):
            return (int(p[0] * z - camera.x), int(p[1] * z - camera.y))

        low, tall = self.low, self.tall
        thick = max(2, int(z))

        room = pygame.Rect(at(self.room.topleft),
                           (int(self.room.w * z), int(self.room.h * z)))
        clip = screen.get_clip()
        screen.set_clip(room)

        # ---- olas: hay que saltarlas
        for wave in self.waves:

            r = int(wave["r"] * z)
            c = at(wave["pos"])

            for color, extra, width in (
                    ((24, 52, 26), 2, 7), ((112, 190, 80), 1, 5),
                    ((214, 255, 170), 0, 2)):
                pygame.draw.circle(screen, color, c, r + int(extra * z),
                                   max(2, int(width * z)))

        self._aim_lines(screen, at, z)

        screen.set_clip(clip)

        # ---- donde va a caer un slime: su sombra
        for b in (low, tall):

            if b.moving and (b.act == "aplaston"
                             ):

                spot = pygame.Surface(
                    (int(SLAM_R * 2 * z), int(SLAM_R * z)), pygame.SRCALPHA)
                pygame.draw.ellipse(spot, (0, 0, 0, 80), spot.get_rect())
                screen.blit(spot, spot.get_rect(center=at(b.goal + (0, 6))))

        # ---- los dos slimes (el de mas abajo, adelante)
        for b in sorted((low, tall), key=lambda b: b.pos.y):

            name = "bajo" if b is low else "alto"

            # al morir: un respingo, se desploma en el piso y se desvanece
            k = None

            if b.down is not None:
                k = (self.time - b.down) / FALL_TIME
            elif self.state == "die":
                k = self.t / DIE_TIME

            if b.down is not None and k >= 1.0:
                continue                      # ya no esta

            dying = k is not None
            hop = flat = fade = 0.0

            if dying:
                k = min(1.0, k)
                hop = math.sin(min(1.0, k / 0.22) * math.pi) * 34
                flat = max(0.0, min(1.0, (k - 0.16) / 0.12)) ** 2
                # tirado un rato, titilando, y recien ahi se borra
                fade = max(0.0, min(1.0, (k - 0.75) / 0.25))

                if 0.5 < k < 0.75 and int(k * 30) % 2:
                    fade = 0.55

            near = max(0.25, 1.0 - b.z / 260)

            if self.state == "rise":
                near = max(0.2, min(1.0, self.t / (self.intro_time * 0.6)))

            shadow = pygame.Surface(
                (max(4, int(b.size[0] * near * z)),
                 max(2, int(11 * near * z))), pygame.SRCALPHA)
            pygame.draw.ellipse(
                shadow, (0, 0, 0, int(100 * (1.0 - fade))), shadow.get_rect())
            # saltando, la unica sombra es la del lugar donde cae
            if not (self._jumping(b) and (b.act == "aplaston" or b.step)):
                screen.blit(
                    shadow, shadow.get_rect(center=at(b.pos + (0, 7))))

            if b.z > 300:
                continue

            wobble = math.sin(self.time * 4 + b.radius) * 0.05
            s = max(-0.6, min(1.0, b.squash)) + wobble
            # andando se estira y se junta, como una babosa
            if not b.moving and b.z <= 0:
                s += math.sin(b.step_phase) * min(1.0, b.speed / 50) * 0.55

            w = max(4, int(b.size[0] * (1 + 0.3 * s) * z) // 4 * 4)
            h = max(4, int(b.size[1] * (1 - 0.3 * s) * z) // 4 * 4)

            if dying:
                w = max(4, int(b.size[0] * (1 + 0.55 * flat) * z) // 4 * 4)
                h = max(4, int(b.size[1] * (1 - 0.74 * flat) * z) // 4 * 4)

            rolling = b is low and b.act == "embestida" and b.moving
            img = self._image(name, (w, h), False)

            if rolling:
                side = int(b.size[0] * 0.95 * z) // 4 * 4
                img = pygame.transform.rotate(
                    self._image(name, (side, side), False),
                    -math.copysign(1, b.dir.x) * (self.time * 900 % 360))

            if b.flash > 0:
                img = img.copy()
                img.fill((130, 130, 130, 0),
                         special_flags=pygame.BLEND_RGBA_ADD)

            if fade > 0:
                img = img.copy()
                img.set_alpha(int(255 * (1.0 - fade)))

            foot = at((b.pos.x, b.pos.y + 8 - b.z - hop))

            if (not b.moving and b.act in (
                    "embestida", "abanico", "bumeran")):
                foot = (foot[0] + int(math.sin(self.time * 55) * 1.5 * z),
                        foot[1])

            # estela al lanzarse
            if b.moving and b.act in ("embestida",):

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

            if (b is tall and self.state != "die" and not b.exposed
                    and b.down is None):

                if not self.blades:
                    self._dagger(screen, at, b, z)

        # ---- proyectiles
        for arc in self.arcs:

            angle = math.degrees(math.atan2(arc["vel"].y, arc["vel"].x))
            img = pygame.transform.rotate(
                self._image("arco", (int(14 * z), int(32 * z))), -angle)
            # brillo y estela
            tail = pygame.Vector2(arc["vel"]) / ARC_SPEED

            for i in (3, 2, 1):
                ghost = img.copy()
                ghost.set_alpha(120 - i * 30)
                screen.blit(ghost, ghost.get_rect(
                    center=at(arc["pos"] - tail * (i * 6))))

            self._add_glow(screen, at(arc["pos"]), int(14 * z), (90, 255, 200))
            screen.blit(img, img.get_rect(center=at(arc["pos"])))

        for blade in self.blades:

            img = pygame.transform.rotate(
                self._image("daga", (int(36 * z), int(12 * z))),
                -self.time * 1100 % 360)
            # estela curva: por donde acaba de pasar
            perp = blade["dir"].rotate(90) * blade["side"]

            for i in range(7, 0, -1):

                k = max(0.0, min(1.0, (blade["t"] - i * 0.035)
                                 / BOOMERANG_TIME))
                past = (blade["from"]
                        + blade["dir"] * (blade["reach"]
                                          * math.sin(math.pi * k))
                        + perp * (48 * math.sin(math.tau * k)))
                pygame.draw.circle(
                    screen, (255, 240 - i * 14, 150), at(past),
                    max(1, int((4.0 - i * 0.45) * z)))

            self._add_glow(screen, at(blade["pos"]), int(17 * z),
                           (255, 220, 110))
            screen.blit(img, img.get_rect(center=at(blade["pos"])))

        self._draw_effects(screen, at, z)

        if self.state == "fight" and self.tall.down is None:
            self._slash(screen, at, self.tall, z)

    def _walk(self, point):
        """Para dibujar el carril de aviso hasta la pared."""

        return self.room.collidepoint(point) and not (
            self._solid and self._solid(point))

    _solid = None

    def act_ring(self):

        return self.tall.act == "corona"

    def _slash(self, screen, at, b, z):
        """El tajo: la espada barre y deja una media luna detras. Devuelve
        False si no hay ninguno en curso."""

        if not self.swing:
            return False

        k = (self.time - self.swing[0]) / SWING_TIME

        if not 0.0 <= k < 1.0:
            return False

        _, aim, side, wide = self.swing
        ease = 1.0 - (1.0 - min(1.0, k / 0.65)) ** 3
        start = aim - side * wide / 2
        angle = start + side * wide * ease
        center = pygame.Vector2(b.pos.x, b.pos.y - 11 - b.z)

        # media luna: gruesa junto al filo y afinada en la cola
        tail = start + side * wide * max(0.0, ease - 0.75 - 0.2 * (1 - k))

        if k > 0.65:
            tail += (angle - tail) * (k - 0.65) / 0.35

        outer, inner = [], []

        for i in range(15):

            f = i / 14
            way = pygame.Vector2(1, 0).rotate(tail + (angle - tail) * f)
            outer.append(at(center + way * 37))
            inner.append(at(center + way * (37 - 15 * f)))

        layer = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        alpha = int(230 * (1.0 - k * k))
        pygame.draw.polygon(layer, (120, 255, 220, alpha * 2 // 3),
                            outer + inner[::-1])
        pygame.draw.lines(layer, (235, 255, 248, alpha), False, outer,
                          max(2, int(2 * z)))
        screen.blit(layer, (0, 0))

        dagger = pygame.transform.rotate(
            self._image("daga", (int(38 * z), int(13 * z))), -angle)
        hand = center + pygame.Vector2(24, 0).rotate(angle)
        screen.blit(dagger, dagger.get_rect(center=at(hand)))

        return True

    def _dagger(self, screen, at, b, z):

        if self.swing and self.time - self.swing[0] < SWING_TIME:
            return                  # la dibuja _slash, encima de los arcos

        aiming = b.act in ("corona", "abanico", "filos", "bumeran")
        angle = math.degrees(math.atan2(b.dir.y, b.dir.x)) if aiming else (
            20 if math.sin(self.time * 0.7) > 0 else 160)

        if b.act == "abanico" and b.step == 0:
            angle -= 80 * min(1.0, b.t / 0.55)

        dagger = pygame.transform.rotate(
            self._image("daga", (int(32 * z), int(11 * z))), -angle)
        hand = pygame.Vector2(b.pos.x, b.pos.y - 11 - b.z)
        hand += pygame.Vector2(18, 0).rotate(angle)
        screen.blit(dagger, dagger.get_rect(center=at(hand)))