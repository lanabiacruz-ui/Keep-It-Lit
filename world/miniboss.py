"""Mini jefe de la zona 1: Stump King, el tronco cansado.

Sale entre la oleada 4 y la 5. Su bucle:

  sale del piso -> te habla -> GUARDIA: sus manos giran y tira 2 bolas. Si
  le mandas una bola contra las manos queda aturdido (el gran premio).

  Despues encadena ataques, cada uno con su aviso y un hueco para pegarle:
    palo       junta hojas en la boca y lanza un palo que rebota
    raices     el piso se marca bajo tus pies y salen puas: no te quedes
    emboscada  se hunde, te sigue bajo tierra, frena y sale de golpe
  Al terminar se esconde y vuelve a la guardia. A media vida encadena mas
  ataques y mas rapido.
"""

import math
import random
from pathlib import Path

import pygame

from core.audio_manager import audio

IMAGE = (
    Path(__file__).resolve().parent.parent
    / "assets" / "maps" / "combate" / "grimstump.png"
)

NAME = "STUMP KING"

# ---- barra de vida: 4 imagenes de 920x192 que se apilan en el mismo lugar
# (assets/maps/combate/). En pantalla se ven a 460x96.
#   grimstump_barra_fondo.png   hueco oscuro
#   grimstump_barra_golpe.png   rastro del daño
#   grimstump_barra_vida.png    relleno (se recorta segun la vida)
#   grimstump_barra_marco.png   marco y cara (va arriba de todo)
BAR_SIZE = (460, 96)
BAR_TOP = 82
BAR_FILL_X = 50
BAR_FILL_W = 360

_bar = {}


def draw_bar(screen, boss):

    # cada mini jefe puede traer su propia barra (mismos 4 archivos)
    prefix = getattr(boss, "bar_prefix", "grimstump_barra")
    bar = _bar.get(prefix)

    if bar is None:

        bar = _bar[prefix] = {}

        for name in ("fondo", "golpe", "vida", "marco"):
            img = pygame.image.load(str(
                IMAGE.parent / f"{prefix}_{name}.png"
            )).convert_alpha()
            bar[name] = pygame.transform.smoothscale(img, BAR_SIZE)

    x = (screen.get_width() - BAR_SIZE[0]) // 2
    frac = max(0.0, min(1.0, boss.hp / boss.max_hp))

    # el rastro claro baja de a poco despues de cada golpe
    now = pygame.time.get_ticks() / 1000.0
    dt = min(0.1, now - getattr(boss, "_bar_time", now))
    boss._bar_time = now
    boss.shown_hp = max(frac, getattr(boss, "shown_hp", 1.0) - 0.35 * dt)

    screen.blit(bar["fondo"], (x, BAR_TOP))

    for name, amount in (("golpe", boss.shown_hp), ("vida", frac)):

        if amount > 0:
            cut = BAR_FILL_X + max(2, int(BAR_FILL_W * amount))
            screen.blit(bar[name], (x, BAR_TOP), (0, 0, cut, BAR_SIZE[1]))

    screen.blit(bar["marco"], (x, BAR_TOP))

    font = pygame.font.Font(None, 34)

    for color, off in (((0, 0, 0), 2), (getattr(boss, "bar_color", (255, 224, 170)), 0)):
        text = font.render(boss.boss_name, True, color)
        screen.blit(text, text.get_rect(
            midtop=(screen.get_width() // 2 + off, BAR_TOP + 80 + off)
        ))

# ---- animaciones: assets/maps/combate/grimstump_<nombre>.png -------------
# Son tiras horizontales: puedes reemplazarlas por las tuyas (mismo tamaño de
# cuadro; la cantidad de cuadros se calcula sola por el ancho).
FRAME = (200, 290)       # tamaño de cada cuadro del tronco
ANIMS = ("salir", "bostezo", "ojos", "escudo", "cansado", "escupir", "muerte")
SMALL = {"mano": 48, "bola": 40}
DIE_TIME = 1.4
EYES_TIME = 1.6          # lo que dura la animacion de tirar las bolas
# puntos del dibujo (en el mundo, respecto del centro del jefe)
# medidos sobre los cuadros de grimstump_ojos / grimstump_escupir
EYES = ((11.0, -23.6), (-7.2, 11.6))     # arriba derecha, abajo izquierda
MOUTH = (4.1, -4.6)
EYE_OPEN = 0.3           # se abren los ojos
EYE_SHOOT = 0.75         # salen las bolas
EYE_CLOSE = 0.95         # empiezan a cerrarse
STICK_OUT = 0.22         # lo que tarda el palo en asomar de la boca

# ---- numeros para ajustar ------------------------------------------------
HP = 40                  # golpes (o daño de fuego) para vencerlo
HEIGHT = 66              # alto del tronco en el mundo (px)

RISE_TIME = 2.2          # sale del piso
WARN_TIME = 1.2          # pausa despues de hablar, antes de empezar
SHIELD_TIME = 9.0        # tiempo para romperle las manos
BROKEN_TIME = 6.0        # le puedes pegar (si le frenaste las manos)
WINDUP_TIME = 1.0        # prepara el palo
AFTER_STICK = 1.5        # espera antes de esconderse
HIDE_TIME = 1.4          # se hunde
GONE_TIME = 1.4          # bajo tierra (se ve donde va a salir)

HAND_R = 8               # radio de cada mano
HAND_ORBIT = 38          # distancia de las manos al tronco
HAND_SPIN = 19.0         # giro de las manos al maximo (radianes/s)
SPIN_UP = 0.8            # tarda esto en acelerar (todavia se puede pasar)
BARRIER_R = HAND_ORBIT + HAND_R     # no puedes entrar en este radio
PUSH_FORCE = 330.0       # cuanto te empuja hacia atras
PUSH_FX = 0.28           # duracion del destello del empujon

BALL_R = 6
BALL_SPEED = 70.0
HOT_SPEED = 190.0        # bola despues de que le pegas
HOT_TIME = 1.6
BALLS_PER_CYCLE = 2
MAX_BALLS = 4

STICK_LEN = 54
STICK_SPEED = 95.0
MAX_STICKS = 2           # sale uno nuevo y se va el mas viejo

ROOT_R = 13              # radio de cada grupo de raices
ROOT_WARN = 0.7          # marca en el piso antes de que salgan
ROOT_UP = 0.45           # tiempo que quedan afuera
ROOT_DAMAGE = 0.15

DIVE_TIME = 0.35         # se hunde para emboscarte
HUNT_TIME = 0.9          # te sigue bajo tierra
HUNT_LOCK = 0.46         # frena este rato antes de salir: ahi te corres
BURST_TIME = 0.4         # sale de golpe
BURST_R = 22
BURST_DAMAGE = 0.20

# despues de cada ataque queda quieto un momento: ahi se le pega
RECOVER = {"raices": 1.3, "emboscada": 1.6}

# fraccion de la luz que quita cada cosa
BODY_DAMAGE = 0.12
HAND_DAMAGE = 0.10
BALL_DAMAGE = 0.10
STICK_DAMAGE = 0.20


class _Hittable:
    """Lo minimo que piden los golpes y las bolas de fuego."""

    spawning = False
    attached = False
    dead = False
    flash = 0.0


class Ball(_Hittable):

    def __init__(self, pos, direction):

        self.pos = pygame.Vector2(pos)
        self.velocity = pygame.Vector2(direction) * BALL_SPEED
        self.hot = 0.0
        self.hit_cd = 0.0
        self.spin = random.uniform(0, math.tau)
        self.hp = 999
        self.player = pygame.Vector2(pos)
        self.trail = []
        self.struck = False       # le acabas de pegar
        self.bounced = False      # choco con la pared este cuadro

        self.rect = pygame.Rect(0, 0, BALL_R * 2 + 4, BALL_R * 2 + 4)
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def take_damage(self, amount):
        """Un golpe la manda lejos de ti: asi se apunta a las manos."""

        if self.hit_cd > 0:
            return

        away = self.pos - self.player

        if away.length_squared() < 0.01:
            away = pygame.Vector2(0, -1)

        self.velocity = away.normalize() * HOT_SPEED
        self.hot = HOT_TIME
        self.hit_cd = 0.25
        self.struck = True

    def update(self, dt, solid, player):

        self.player = pygame.Vector2(player)
        self.hit_cd = max(0.0, self.hit_cd - dt)
        self.spin += dt * (14 if self.hot > 0 else 5)

        if self.hot > 0:

            self.hot -= dt

            if self.hot <= 0:
                self.velocity.scale_to_length(BALL_SPEED)

        self.trail = (self.trail + [pygame.Vector2(self.pos)])[-7:]
        self.bounced = _bounce(self.pos, self.velocity, BALL_R, dt, solid)
        self.rect.center = (round(self.pos.x), round(self.pos.y))


def _bounce(pos, velocity, radius, dt, solid):
    """Mueve y rebota contra las paredes, un eje por vez."""

    hit = False

    for axis in (0, 1):

        step = velocity[axis] * dt
        probe = pygame.Vector2(pos)
        probe[axis] += step + math.copysign(radius, step)

        if solid(probe):
            velocity[axis] = -velocity[axis]
            hit = True

        else:
            pos[axis] += step

    return hit


class TreeMiniBoss(_Hittable):

    is_boss = True
    contact_damage = False
    fixed = False
    codex_key = "grimstump"      # su ficha en la enciclopedia
    touch_cd = 0.0
    boss_name = NAME
    # textos de la entrada de jefe (world/boss_cinematic.py)
    tag = "MINI JEFE"
    sub = "Rompe su guardia con sus propias armas"
    title = (NAME, "REY DE LOS TRONCOS")
    size = HEIGHT

    def __init__(self, room, intro_time=RISE_TIME, hold_time=WARN_TIME):

        self.intro_time = float(intro_time)    # lo que tarda en salir
        self.hold_time = float(hold_time)      # quieto mientras se presenta
        self.spawn_t = self.intro_time

        self.room = room.copy()
        self.hp = self.max_hp = HP
        self.balls = []
        self.sticks = []
        self.hand_angle = 0.0
        self.t = 0.0
        self.time = 0.0
        self.state = "rise"
        self.thrown = False
        self.roots = []
        self.queue = []              # ataques que faltan en la cadena
        self.last_attack = None
        self.recover_for = 1.0
        self._roots_left = 0
        self._root_cd = 0.0
        self.message = None
        self.spin_power = 0.0        # 0 quietas, 1 a toda velocidad
        self.push = None             # empujon de este cuadro
        self.push_t = 0.0
        self.push_at = pygame.Vector2()
        self.events = []
        self._whoosh = 0.0
        self.hit_fx = 0.0            # reaccion al recibir un golpe
        self._crumble = 0.0
        self._ready = False
        self._spots = None

        self.pos = pygame.Vector2(room.centerx, room.centery)
        self.next_pos = pygame.Vector2(self.pos)

        self.rect = pygame.Rect(0, 0, 30, 46)
        self._sync()

        self._img = None
        self._scaled = {}

    # ---- consultas -------------------------------------------------------
    @property
    def spawning(self):

        return self.state == "rise"

    def place(self, solid, player):
        """Elige donde sale (la camara necesita saberlo antes)."""

        self._ready = True
        self.pos = self._new_spot(solid, pygame.Vector2(player))
        self._sync()
        audio.play("door_break")

    @property
    def vulnerable(self):

        return self.state in ("tired", "windup", "throw", "recover")

    @property
    def shielded(self):

        return self.state == "shield"

    def hit_targets(self):

        out = list(self.balls)

        if self.vulnerable:
            out.append(self)

        return out

    def lights(self):

        if self.state in ("gone", "hunt"):
            return []

        return [(self.pos.x, self.pos.y, 90)]

    @property
    def hands_hurt(self):
        """Las manos lastiman salvo cuando esta aturdido, recuperandose o
        presentandose (ahi se ven transparentes)."""

        return self.state in ("shield", "windup", "throw", "raices")

    def hands(self):

        out = []

        for k in (0, 1):

            a = self.hand_angle + math.pi * k

            out.append(pygame.Vector2(
                self.pos.x + math.cos(a) * HAND_ORBIT,
                self.pos.y + math.sin(a) * HAND_ORBIT,
            ))

        return out

    def take_damage(self, amount):

        if not self.vulnerable or self.dead:
            return

        self.hp -= amount
        self.flash = 0.12

        if self.hit_fx <= 0:
            self.hit_fx = 0.2
            self.events.append(("hit", self.pos + pygame.Vector2(0, -12)))

        if self.hp <= 0:
            self.hp = 0
            self.balls = []
            self.sticks = []
            self.roots = []
            self.queue = []
            self._go("die")
            self.events.append(("death", pygame.Vector2(self.pos)))

    # ---- logica ----------------------------------------------------------
    def _sync(self):

        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def _go(self, state):

        self.state = state
        self.t = 0.0
        self.thrown = False

    def _windup_time(self):

        return WINDUP_TIME * (0.7 if self.enraged else 1.0)

    @property
    def enraged(self):

        return self.hp <= self.max_hp / 2

    def _chain(self):
        """Arma la proxima cadena de ataques, sin repetir dos seguidos."""

        for _ in range(3 if self.enraged else 2):

            attack = random.choice([
                a for a in ("palo", "raices", "emboscada")
                if a != self.last_attack
            ])
            self.last_attack = attack
            self.queue.append(attack)

        self._next_attack()

    def _next_attack(self):

        if not self.queue:
            self._go("hide")
            return

        attack = self.queue.pop(0)

        if attack == "palo":
            self._go("windup")

        elif attack == "raices":
            self._roots_left = 6 if self.enraged else 4
            self._root_cd = 0.35
            self._go("raices")
            self.events.append(("slam", pygame.Vector2(self.pos)))
            audio.play("door_hit")

        else:
            self._go("dive")
            audio.play("door_hit")

    def _recover(self, attack):

        self.recover_for = RECOVER[attack] * (0.75 if self.enraged else 1.0)
        self._go("recover")

    def _spots_for(self, solid):
        """Lugares donde entra ENTERO (tronco incluido) sin pisar ninguna
        columna ni pared. Se calculan una vez."""

        if self._spots is None:

            area = self.room

            self._spots = [
                pygame.Vector2(x, y)
                for x in range(area.left + 26, area.right - 25, 6)
                for y in range(area.top + 46, area.bottom - 33, 6)
                if not any(
                    solid(pygame.Vector2(x + dx, y + dy))
                    for dx in range(-24, 25, 6)
                    for dy in range(-42, 33, 6)
                )
            ]

        return self._spots

    def _new_spot(self, solid, player):
        """Un lugar libre al azar, lejos de ti."""

        spots = self._spots_for(solid)

        if not spots:
            return pygame.Vector2(self.pos)

        good = [
            p for p in spots
            if p.distance_to(player) > 90 and p.distance_to(self.pos) > 70
        ]

        if good:
            return pygame.Vector2(random.choice(good))

        # si estas en el medio de todo: el mas lejano de ti
        return pygame.Vector2(max(spots, key=lambda p: p.distance_to(player)))

    def update(self, dt, player, body, solid):
        """Devuelve (daño, origen) si algo te toca, o None."""

        player = pygame.Vector2(player)

        if not self._ready:
            self.place(solid, player)

        self.time += dt
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        self.message = None
        self.push = None
        self.push_t = max(0.0, self.push_t - dt)
        self.hit_fx = max(0.0, self.hit_fx - dt)

        # aceleran de a poco: el jugador lo ve venir
        self.spin_power = min(1.0, self.t / SPIN_UP) if self.shielded else 0.0
        spin = 0.5 + (HAND_SPIN - 0.5) * self.spin_power ** 2

        if self.spin_power > 0:

            self._whoosh -= dt

            if self._whoosh <= 0:
                self._whoosh = 0.3
                audio.play("stump_giro")
        self.hand_angle += spin * dt

        state = self.state

        if state == "die":

            # se deshace en astillas
            self._crumble -= dt

            if self._crumble <= 0:
                self._crumble = 0.18
                self.events.append(("crumble", self.pos + pygame.Vector2(
                    random.uniform(-14, 14), random.uniform(-30, 14)
                )))

            if self.t >= DIE_TIME:
                self.dead = True

            return None

        if state == "rise":

            self.spawn_t = max(0.0, self.intro_time - self.t)

            if self.t >= self.intro_time:
                self._go("warn")
                self.events.append(("slam", pygame.Vector2(self.pos)))

        elif state == "warn" and self.t >= self.hold_time:
            self._go("shield")

        elif state == "shield":

            if not self.thrown and self.t >= EYE_SHOOT:

                self.thrown = True
                aim = player - self.pos
                base = math.atan2(aim.y, aim.x)

                # el ojo de la derecha tira hacia la derecha: no se cruzan
                offsets = sorted(
                    (0.7, -0.7), key=lambda o: -math.cos(base + o))

                for i, off in enumerate(offsets[:BALLS_PER_CYCLE]):

                    d = (math.cos(base + off), math.sin(base + off))
                    start = self.pos + EYES[i]

                    if solid(start):
                        start = pygame.Vector2(self.pos)

                    self.balls.append(Ball(start, d))
                    del self.balls[:-MAX_BALLS]
                    self.events.append(("throw", pygame.Vector2(start)))

                audio.play("shot")

            # no le rompiste las manos: sin descanso, ataca y se va
            if self.t >= SHIELD_TIME:
                self._chain()

        elif state == "tired" and self.t >= BROKEN_TIME:
            self._chain()

        elif state == "windup" and self.t >= self._windup_time():

            aim = player - self.pos

            if aim.length_squared() < 0.01:
                aim = pygame.Vector2(1, 0)

            self.sticks.append({
                "pos": (
                    pygame.Vector2(self.pos) if solid(self.pos + MOUTH)
                    else self.pos + MOUTH
                ),
                "vel": aim.normalize() * STICK_SPEED,
                "angle": math.atan2(aim.y, aim.x),
                "out": 0.0,
            })
            del self.sticks[:-MAX_STICKS]

            audio.play("shot")
            self._go("throw")
            self.events.append(("throw", self.pos + MOUTH))

        elif state == "throw" and self.t >= AFTER_STICK:
            self._next_attack()

        elif state == "raices":

            self._root_cd -= dt

            if self._roots_left > 0 and self._root_cd <= 0:
                self._roots_left -= 1
                self._root_cd = 0.3 if self.enraged else 0.42
                self.roots.append({"pos": pygame.Vector2(player), "t": 0.0})

            elif self._roots_left == 0 and not self.roots:
                self._recover("raices")

        elif state == "recover" and self.t >= self.recover_for:
            self._next_attack()

        elif state == "dive" and self.t >= DIVE_TIME:
            self.next_pos = pygame.Vector2(self.pos)
            self._go("hunt")

        elif state == "hunt":

            spots = self._spots_for(solid)

            if self.t < HUNT_TIME - HUNT_LOCK:

                if not solid(player):
                    self.next_pos = pygame.Vector2(player)

                elif spots:
                    self.next_pos = pygame.Vector2(
                        min(spots, key=lambda p: p.distance_to(player)))

            if self.t >= HUNT_TIME:
                self.pos = pygame.Vector2(self.next_pos)
                self._sync()
                self._go("burst")
                audio.play("door_break")
                self.events.append(
                    ("emerge", self.pos + pygame.Vector2(0, 24)))

        elif state == "burst" and self.t >= BURST_TIME:
            self._recover("emboscada")

        elif state == "hide" and self.t >= HIDE_TIME:
            self.next_pos = self._new_spot(solid, player)
            self._go("gone")

        elif state == "gone" and self.t >= GONE_TIME:
            self.pos = pygame.Vector2(self.next_pos)
            self._sync()
            audio.play("door_hit")
            self._go("rise_again")
            self.events.append(("emerge", self.pos + pygame.Vector2(0, 24)))

        elif state == "rise_again" and self.t >= HIDE_TIME:
            self._go("shield")

        return self._attacks(dt, body, solid, player)

    def _attacks(self, dt, body, solid, player):

        hurt = None

        for root in self.roots:

            before = root["t"]
            root["t"] += dt

            if before < ROOT_WARN <= root["t"]:
                self.events.append(("crumble", pygame.Vector2(root["pos"])))

            if root["t"] >= ROOT_WARN and _touch(body, root["pos"], ROOT_R):
                hurt = (ROOT_DAMAGE, root["pos"])

        self.roots = [r for r in self.roots if r["t"] < ROOT_WARN + ROOT_UP]

        if (self.state == "burst" and self.t < 0.3
                and _touch(body, self.pos, BURST_R)):
            hurt = (BURST_DAMAGE, self.pos)

        for ball in self.balls:

            ball.update(dt, solid, player)

            if ball.struck:
                ball.struck = False
                self.events.append(("strike", pygame.Vector2(ball.pos)))
                audio.play("stump_golpe")

            elif ball.bounced:
                self.events.append(("bounce", pygame.Vector2(ball.pos)))

            inside = ball.pos.distance_to(self.pos) <= BARRIER_R + BALL_R

            if ball.hot <= 0:
                ball.outside = not inside

            if ball.hot > 0:

                # una bola que golpeaste desde afuera frena las manos
                if self.spin_power >= 1 and inside and ball.outside:
                    ball.hot = 0.0
                    ball.velocity.scale_to_length(BALL_SPEED)
                    ball.velocity *= -1
                    self._go("tired")
                    self.spin_power = 0.0
                    self.events.append(("break", pygame.Vector2(ball.pos)))
                    audio.play("door_break")

            elif body.clipline(ball.pos, ball.pos) or _touch(
                body, ball.pos, BALL_R
            ):
                hurt = (BALL_DAMAGE, ball.pos)

        for stick in self.sticks:

            # todavia esta saliendo de la boca: no vuela ni gira
            if stick["out"] < STICK_OUT:
                stick["out"] += dt

                if stick["out"] >= STICK_OUT:
                    tip = stick["pos"] + pygame.Vector2(
                        STICK_LEN / 2, 0).rotate_rad(stick["angle"])

                    if not solid(tip):
                        stick["pos"] += (tip - stick["pos"])

                continue

            stick["angle"] += dt * 7.0

            if _bounce(stick["pos"], stick["vel"], 8, dt, solid):
                self.events.append(("bounce", pygame.Vector2(stick["pos"])))

            half = pygame.Vector2(STICK_LEN / 2, 0).rotate_rad(stick["angle"])

            if body.inflate(8, 8).clipline(
                stick["pos"] - half, stick["pos"] + half
            ):
                hurt = (STICK_DAMAGE, stick["pos"])

        under = self.state in ("rise", "rise_again") and self._emerge() <= 0

        if not under and self.state not in (
                "gone", "hide", "dive", "hunt", "burst"):

            if self.shielded and self.spin_power >= 0.6 and _touch(
                body, self.pos, BARRIER_R
            ):
                away = pygame.Vector2(body.center) - self.pos

                if away.length_squared() < 0.01:
                    away = pygame.Vector2(0, 1)

                away.normalize_ip()
                self.push = away * PUSH_FORCE
                hurt = (BODY_DAMAGE, self.pos)

                if self.push_t <= 0:
                    self.push_t = PUSH_FX
                    self.push_at = self.pos + away * BARRIER_R
                    self.events.append(("push", pygame.Vector2(self.push_at)))
                    audio.play("stump_golpe")

            if self.hands_hurt and any(
                _touch(body, hand, HAND_R) for hand in self.hands()
            ):
                hurt = (HAND_DAMAGE, self.pos)

            if self.rect.colliderect(body):
                hurt = (BODY_DAMAGE, self.pos)

        return hurt

    # ---- dibujo ----------------------------------------------------------
    def _ground_k(self):
        """(progreso 0-1, hundiendose) mientras sale o se mete."""

        if self.state == "rise":
            return min(1.0, self.t / self.intro_time), False

        if self.state == "rise_again":
            return min(1.0, self.t / HIDE_TIME), False

        if self.state == "hide":
            return min(1.0, self.t / HIDE_TIME), True

        if self.state == "dive":
            return min(1.0, self.t / DIVE_TIME), True

        if self.state == "burst":
            # arranca con el piso ya abierto: el aviso fue la marca
            return min(1.0, 0.34 + 0.66 * self.t / BURST_TIME), False

        return None, False

    def _emerge(self):
        """Cuanto asoma: 0 nada, 1 entero (se pasa un poco al salir)."""

        k, down = self._ground_k()

        if k is None:
            return 1.0

        if down:
            # toma impulso hacia arriba y se clava
            if k < 0.22:
                return 1.0 + 0.08 * math.sin(k / 0.22 * math.pi)

            return max(0.0, 1.0 - ((k - 0.22) / 0.62) ** 2)

        if k < 0.34:            # primero solo se hincha el piso
            return 0.0

        u = min(1.0, (k - 0.34) / 0.52) - 1.0

        return 1.0 + 2.4 * u ** 3 + 1.4 * u ** 2    # salta y se acomoda

    def _floor(self, screen, center, z, front):
        """El piso verde abriendose: atras el agujero, adelante el borde."""

        k, down = self._ground_k()
        x, y = center

        if down:
            size = 1.0 if k < 0.8 else max(0.0, (1.0 - k) / 0.2)
            burst = max(0.0, (k - 0.22) / 0.78)
        else:
            size = min(1.0, k / 0.34) if k < 0.9 else max(0.0, (1.0 - k) / 0.1)
            burst = max(0.0, (k - 0.34) / 0.66)

        if size <= 0:
            return

        rx, ry = 27 * size * z, 10 * size * z

        def oval(color, sx, sy, dy=0):
            pygame.draw.ellipse(
                screen, color,
                (x - rx * sx, y - ry * sy + dy, rx * 2 * sx, ry * 2 * sy)
            )

        if not front:

            oval((46, 62, 47), 1.35, 1.45)
            oval((30, 40, 30), 1.05, 1.1)
            oval((22, 18, 12), 0.82, 0.8)

            # grietas
            for i in range(9):

                a = i * math.tau / 9 + 0.3
                pts = [
                    (x + math.cos(a + w) * rx * d, y + math.sin(a + w) * ry * d)
                    for d, w in ((1.0, 0), (1.4, 0.16), (1.85, -0.08))
                ]
                pygame.draw.lines(
                    screen, (26, 36, 27), False, pts, max(1, int(z))
                )

            return

        # borde levantado por delante: tapa la base del tronco
        for i in range(11):

            a = math.pi * i / 10
            jump = 0.0 if k > 0.86 else abs(math.sin(self.time * 22 + i)) * z
            px = x + math.cos(a) * rx
            py = y + math.sin(a) * ry - jump
            r = (4.6 + 1.6 * math.sin(i * 2.1)) * size * z

            pygame.draw.circle(screen, (30, 42, 30), (px, py + z), r + z * 0.6)
            pygame.draw.circle(screen, (70, 92, 68), (px, py), r)
            pygame.draw.circle(
                screen, (88, 112, 82), (px - r * 0.25, py - r * 0.3), r * 0.45
            )

            # pastitos
            if i % 2 == 0:

                for lean in (-3, 0, 3):
                    pygame.draw.line(
                        screen, (116, 146, 96), (px, py - r * 0.5),
                        (px + lean * z, py - r - 4 * size * z),
                        max(1, int(z * 0.8))
                    )

        # pedazos de piso que vuelan y caen
        if 0 < burst < 1:

            for i in range(16):

                side = math.cos(i * 2.4)
                px = x + side * (14 + 34 * burst) * z
                up = (22 + 26 * (i % 4) / 3) * 4 * burst * (1 - burst)
                py = y + math.sin(i * 1.7) * 7 * z - up * z
                r = max(1, int((3.4 - 2.2 * burst) * z * (1 - 0.3 * (i % 2))))
                color = ((76, 100, 72), (52, 70, 52), (104, 80, 56))[i % 3]

                pygame.draw.rect(screen, color, (px - r, py - r, r * 2, r * 2))

    def _load(self):

        folder = IMAGE.parent

        def strip(name, size):

            sheet = pygame.image.load(
                str(folder / f"grimstump_{name}.png")
            ).convert_alpha()

            w, h = size

            return [
                sheet.subsurface((i * w, 0, w, h))
                for i in range(sheet.get_width() // w)
            ]

        self._img = {name: strip(name, FRAME) for name in ANIMS}

        for name, side in SMALL.items():
            self._img[name] = strip(name, (side, side))

        self._img["palo"] = [pygame.image.load(
            str(folder / "grimstump_palo.png")
        ).convert_alpha()]

    def _sized(self, name, index, width, height):

        key = (name, index, width, height)
        out = self._scaled.get(key)

        if out is None:

            if len(self._scaled) > 300:
                self._scaled.clear()

            if self._img is None:
                self._load()

            out = self._scaled[key] = pygame.transform.smoothscale(
                self._img[name][index], (max(1, width), max(1, height))
            )

        return out

    def _frame(self):
        """(animacion, cuadro) segun lo que esta haciendo."""

        if self._img is None:
            self._load()

        def once(name, k, first=0, count=None):

            total = len(self._img[name])
            count = total if count is None else count
            i = first + int(max(0.0, min(0.999, k)) * count)

            return name, min(total - 1, i)

        def loop(name, fps):

            return name, int(self.time * fps) % len(self._img[name])

        t = self.t
        half = max(1, len(self._img["escupir"]) // 2)

        if self.state == "rise":
            return once("salir", t / self.intro_time)

        if self.state == "rise_again":
            return once("salir", t / HIDE_TIME)

        if self.state == "hide":
            return once("salir", 1.0 - t / HIDE_TIME)

        if self.state == "dive":
            return once("salir", 1.0 - t / DIVE_TIME)

        if self.state == "burst":
            return once("salir", t / BURST_TIME)

        if self.state == "raices":
            return once("ojos", t / EYES_TIME)

        if self.state == "warn":
            return once("bostezo", t / WARN_TIME)

        if self.state == "shield":

            # cuadros de "ojos": 0 entreabiertos, 1 abiertos, 2-3 cerrando
            if t < EYE_OPEN:
                return "ojos", 0

            if t < EYE_CLOSE:
                return "ojos", 1

            if t < EYES_TIME:
                return once("ojos", (t - EYE_CLOSE) / (EYES_TIME - EYE_CLOSE),
                            2, 2)

            return loop("escudo", 6)

        if self.state == "windup":
            return once("escupir", t / self._windup_time(), 0, half)

        if self.state == "throw" and t < 0.6:
            return once("escupir", t / 0.6, half, half)

        if self.state == "die":
            return once("muerte", t / DIE_TIME)

        return loop("cansado", 5)

    def draw(self, screen, camera):
        """Todo se dibuja en draw_fx, despues de la oscuridad."""

    def draw_fx(self, screen, camera):

        z = camera.zoom

        def at(p):
            return (int(p[0] * z - camera.x), int(p[1] * z - camera.y))

        def things():

            for ball in self.balls:
                self._draw_ball(screen, at, ball, z)

            for stick in self.sticks:
                self._draw_stick(screen, stick, at, z)

        self._draw_roots(screen, at, z)

        if self.state in ("gone", "hunt"):
            self._dust(screen, at(self.next_pos), z, warn=True)
            things()
            return

        cx, cy = at(self.pos)
        name, index = self._frame()

        # 257 px del dibujo original = HEIGHT px del mundo
        scale = HEIGHT * z / 257.0
        w, h = int(FRAME[0] * scale), int(FRAME[1] * scale)
        img = self._sized(name, index, w, h)

        ground = self._ground_k()[0] is not None
        emerge = self._emerge()

        bottom = cy + int(26 * z)
        margin = int(10 * scale)
        shake = 0

        if ground:

            self._floor(screen, (cx, bottom), z, False)

            if emerge > 0:
                shake = int(math.sin(self.time * 48) * 1.6 * z)

        if self.hit_fx > 0:
            # se sacude y se aplasta con cada golpe
            k = self.hit_fx / 0.2
            shake += int(math.sin(self.time * 70) * 2.5 * k * z)
            w, h = int(w * (1 + 0.10 * k)), int(h * (1 - 0.08 * k))
            img = pygame.transform.scale(img, (w, h))

        if self.flash > 0:
            img = img.copy()
            img.fill((110, 110, 110, 0), special_flags=pygame.BLEND_RGBA_ADD)

        if emerge > 0:

            # lo que sigue bajo tierra no se dibuja
            seen = max(1, int(h * min(1.0, emerge)))
            lift = int(h * max(0.0, emerge - 1.0) * 0.6)

            screen.blit(
                img, (cx - w // 2 + shake, bottom + margin - seen - lift),
                (0, 0, w, seen)
            )

        if ground:
            self._floor(screen, (cx, bottom), z, True)

        if self.state not in (
                "rise", "rise_again", "hide", "die", "dive", "burst"):
            self._draw_hands(screen, at, z)

        things()

        self._draw_charge(screen, at, z)

    # Imagenes en assets/maps/combate/ (se pueden reemplazar por otras; se
    # respeta la proporcion del archivo):
    #   grimstump_aviso_raices.png     marca antes de los pinchos
    #   grimstump_pinchos.png          los pinchos (la base va abajo)
    #   grimstump_aviso_emboscada.png  marca de donde va a salir
    def _draw_roots(self, screen, at, z):
        """Primero la marca en el piso, despues los pinchos."""

        for root in self.roots:

            x, y = at(root["pos"])
            width = int(ROOT_R * 2 * z)

            if root["t"] < ROOT_WARN:

                k = root["t"] / ROOT_WARN

                # entera y clarita, y encima una que crece hasta llenarla
                for side, alpha in ((width, 110),
                                    (int(width * k) // 4 * 4, 255)):

                    if side < 4:
                        continue

                    img = self._fx_image("aviso_raices", side)
                    img.set_alpha(alpha)
                    screen.blit(img, img.get_rect(center=(x, y)))
                    img.set_alpha(255)

                continue

            img = self._fx_image("pinchos", int(30 * z))
            # salen del piso en un instante
            rise = min(1.0, (root["t"] - ROOT_WARN) / 0.08)
            seen = max(1, int(img.get_height() * rise))
            bottom = y + int(4 * z)
            screen.blit(
                img, (x - img.get_width() // 2, bottom - seen),
                (0, 0, img.get_width(), seen))

    def _dust(self, screen, center, z, warn=False):

        x, y = center

        if warn:

            total = HUNT_TIME if self.state == "hunt" else GONE_TIME
            grow = min(1.0, self.t / total)
            side = int((20 + 34 * grow) * 1.3 * z) // 4 * 4
            img = self._fx_image("aviso_emboscada", side)

            # al frenar parpadea en blanco: ahi te corres
            if (self.state == "hunt" and self.t >= HUNT_TIME - HUNT_LOCK
                    and int(self.time * 16) % 2):
                img = img.copy()
                img.fill((150, 150, 150, 0),
                         special_flags=pygame.BLEND_RGBA_ADD)

            jig = math.sin(self.time * 30) * z
            screen.blit(img, img.get_rect(center=(x + jig, y + 26 * z)))

        for i in range(7):

            k = (self.time * 1.6 + i / 7) % 1.0
            px = x + math.cos(i * 2.4) * (10 + 16 * k) * z
            py = y - k * 12 * z

            pygame.draw.circle(
                screen, (150, 120, 90), (px, py),
                max(1, int(4 * z * (1 - k)))
            )

    def _fx_image(self, name, side, angle=0):
        """Imagen de efecto escalada y girada (con cache)."""

        key = ("fx", name, side, angle)
        out = self._scaled.get(key)

        if out is None:

            if len(self._scaled) > 300:
                self._scaled.clear()

            raw = self._scaled.get(("raw", name))

            if raw is None:
                raw = self._scaled[("raw", name)] = pygame.image.load(
                    str(IMAGE.parent / f"grimstump_{name}.png")
                ).convert_alpha()

            height = max(1, side * raw.get_height() // raw.get_width())
            out = pygame.transform.smoothscale(raw, (max(1, side), height))

            if angle:
                out = pygame.transform.rotate(out, angle)

            self._scaled[key] = out

        return out

    def _draw_hands(self, screen, at, z):

        power = self.spin_power
        center = at(self.pos)

        def blit(img, p, alpha=255):
            img.set_alpha(alpha)
            screen.blit(img, img.get_rect(center=p))

        if power > 0:

            # el viento: dos capas que giran a distinta velocidad
            side = int((BARRIER_R + 6) * 2 * z)

            for speed, alpha in ((1.0, 235), (0.6, 150)):
                deg = int(-math.degrees(self.hand_angle) * speed) % 360
                blit(self._fx_image("torbellino", side, deg // 12 * 12),
                     center, int(alpha * power))

        hand_side = int(HAND_R * z) * 2 + 2
        frame = int(self.time * (16 if power else 4)) % 4

        self._draw_leaf_trail(screen, at, z)

        for i in range(2):

            # estela: copias de la mano cada vez mas transparentes
            for k in range(int(7 * power), -1, -1):

                a = self.hand_angle + math.pi * i - k * 0.27
                p = self.pos + pygame.Vector2(HAND_ORBIT, 0).rotate_rad(a)

                blit(self._sized("mano", frame, hand_side, hand_side),
                     at(p), (255 if self.hands_hurt else 110) - k * 32)

                self._img["mano"][frame].set_alpha(255)

            self._sized("mano", frame, hand_side, hand_side).set_alpha(255)

        if power > 0:

            # hojas arrastradas por el remolino
            for i in range(9):

                a = self.time * (6.0 + i % 3) + i * 2.4
                r = BARRIER_R + 3 * math.sin(self.time * 5 + i)
                p = self.pos + pygame.Vector2(r, 0).rotate_rad(a)
                deg = int(-math.degrees(a) - 90) % 360

                blit(self._fx_image("hoja", int(7 * z), deg // 20 * 20),
                     at(p), int(255 * power))

        # destello donde te rechazo
        if self.push_t > 0:

            k = 1.0 - self.push_t / PUSH_FX
            blit(self._fx_image("impacto", int((12 + 22 * k) * z)),
                 at(self.push_at), int(255 * (1.0 - k)))

    def _draw_leaf_trail(self, screen, at, z):
        """Lo que dejan las manos al moverse: una rafaga de viento y hojas
        que dan vueltas, se abren y se apagan."""

        side = int((HAND_ORBIT + 16) * 2 * z)
        wind = pygame.Surface((side, side), pygame.SRCALPHA)
        mid = pygame.Vector2(side / 2, side / 2)
        length = 1.3 + 0.6 * self.spin_power

        for i in range(2):

            head = self.hand_angle + math.pi * i

            # dos cintas que se afinan hacia la cola
            for offset, width, color in (
                (0.0, 6.0, (170, 205, 120)), (6.0, 2.2, (232, 214, 160)),
            ):
                for k in range(14):

                    fade = 1.0 - k / 14
                    points = [
                        mid + pygame.Vector2(
                            (HAND_ORBIT + offset) * z, 0
                        ).rotate_rad(head - length * (k + step) / 14)
                        for step in (0, 1)
                    ]
                    pygame.draw.line(
                        wind, (*color, int(120 * fade)), *points,
                        max(1, int(width * fade * z)))

        screen.blit(wind, wind.get_rect(center=at(self.pos)))

        for i in range(2):

            for k in range(7):

                # cada hoja nace en la mano y se va quedando atras
                life = (self.time * 1.5 + k / 7 + i * 0.07) % 1.0
                a = self.hand_angle + math.pi * i - life * length * 1.3
                r = HAND_ORBIT + math.sin(k * 2.3 + self.time * 3) * 5 \
                    + life * 8
                size = int((11 - 5 * life + (k % 3)) * z)
                turn = int(-math.degrees(a) + self.time * 260 + k * 70) % 360

                leaf = self._fx_image("hoja", size, turn // 15 * 15)
                leaf.set_alpha(int(255 * min(1.0, (1.0 - life) * 1.6)))
                screen.blit(leaf, leaf.get_rect(
                    center=at(self.pos + pygame.Vector2(r, 0).rotate_rad(a))))
                leaf.set_alpha(255)

    def _draw_charge(self, screen, at, z):
        """Antes de tirar: las hojas se juntan en los ojos o en la boca, y
        las bolas crecen dentro de cada ojo hasta que salen."""

        if self.state == "shield" and not self.thrown:
            k, spots = min(1.0, self.t / EYE_SHOOT), EYES

        elif self.state == "windup":
            k, spots = min(1.0, self.t / self._windup_time()), (MOUTH,)

        else:
            return

        for spot in spots:

            center = self.pos + spot

            # hojas que se meten hacia adentro
            for i in range(5):

                a = i * math.tau / 5 + self.time * 4
                r = 14 * (1.0 - (self.time * 1.8 + i / 5) % 1.0)
                leaf = self._fx_image("hoja", int(5 * z))
                leaf.set_alpha(int(255 * k))
                screen.blit(leaf, leaf.get_rect(
                    center=at(center + pygame.Vector2(r, 0).rotate_rad(a))
                ))
                leaf.set_alpha(255)

            if self.state == "shield" and self.t >= EYE_OPEN:

                grow = min(1.0, (self.t - EYE_OPEN) / (EYE_SHOOT - EYE_OPEN))
                side = max(2, int((BALL_R * 2 * z + 2) * (0.3 + 0.7 * grow)))
                img = self._sized("bola", int(self.time * 10) % 4, side, side)
                screen.blit(img, img.get_rect(center=at(center)))

    def _draw_ball(self, screen, at, ball, z):

        p = at(ball.pos)
        r = int(BALL_R * z)
        frame = int(ball.spin * 2) % 4

        # estela: copias cada vez mas chicas y transparentes
        for i, old in enumerate(ball.trail):

            k = (i + 1) / (len(ball.trail) + 1)
            side = max(2, int((r * 2 + 2) * (0.35 + 0.6 * k)))
            ghost = self._sized("bola", frame, side, side)
            ghost.set_alpha(int(150 * k))
            screen.blit(ghost, ghost.get_rect(center=at(old)))
            ghost.set_alpha(255)


        side = r * 2 + 2
        img = self._sized("bola", frame, side, side)

        screen.blit(img, img.get_rect(center=p))


    def _draw_stick(self, screen, stick, at, z):

        width = int((STICK_LEN + 6) * z)
        img = self._sized("palo", 0, width, width * 48 // 216)

        if stick["out"] < STICK_OUT:

            # la cola queda en la boca y la punta avanza
            k = max(0.15, stick["out"] / STICK_OUT)
            img = pygame.transform.smoothscale(
                img, (max(2, int(width * k)),
                      max(2, int(img.get_height() * (0.5 + 0.5 * k)))))
            tip = pygame.Vector2(STICK_LEN * k / 2, 0).rotate_rad(
                stick["angle"])
            img = pygame.transform.rotate(img, -math.degrees(stick["angle"]))
            screen.blit(img, img.get_rect(center=at(stick["pos"] + tip)))
            return

        img = pygame.transform.rotate(img, -math.degrees(stick["angle"]))

        screen.blit(img, img.get_rect(center=at(stick["pos"])))


def _touch(body, center, radius):

    x = max(body.left, min(center[0], body.right))
    y = max(body.top, min(center[1], body.bottom))

    return (x - center[0]) ** 2 + (y - center[1]) ** 2 <= radius * radius