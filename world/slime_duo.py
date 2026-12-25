"""Segundo mini jefe de la zona de Orkun: dos slimes que pelean en equipo.
Sale despues de la oleada 8 (es la "8,5"). Una sola fase, vida compartida.

Inspirado en los duelos de Hollow Knight. No hay bichos ni curacion: cada
golpe te cuesta una flame, asi que todo se avisa y los arcos son lentos.
Solo se le puede pegar al que tiene estrellas amarillas.

  tajo      el alto levanta la daga y tira tres arcos seguidos
  abanico   el alto tira tres arcos abiertos: pasas por los huecos
  inflar    el bajo se infla (se marca hasta donde llega): alejate
  estirar   el bajo se estira como un brazo hasta la pared
  muralla   el bajo se queda estirado y el alto tira arcos: rodealos
  resorte   el bajo lanza al alto, que suelta arcos en circulo desde arriba

Imagenes reemplazables en assets/maps/combate/ (fondo transparente):
  orkun_slime_bajo.png, orkun_slime_alto.png, orkun_slime_daga.png
  (la punta hacia la derecha), orkun_slime_arco.png (la panza hacia la
  derecha), orkun_slimes.png (retrato del dialogo)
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
HP = 70                  # vida compartida (Stump King tiene 40)
RISE_TIME = 2.0
WARN_TIME = 1.2
DIE_TIME = 1.4

LOW_SIZE = (40, 28)      # ancho, alto en el mundo
TALL_SIZE = (28, 48)
LOW_R = 15
TALL_R = 14

AIM_TIME = 0.75          # aviso antes de cada tajo
ARC_SPEED = 68           # lentos a proposito (tu corres a 95)
SLASHES = 3

PUFF_WARN = 0.9          # aviso antes de inflarse
PUFF_R = 58
PUFF_HOLD = 0.8

STRETCH_WARN = 0.8
STRETCH_GROW = 0.2
STRETCH_HOLD = 0.7
STRETCH_HALF = 10        # medio grosor del brazo

WALL_HOLD = 2.6          # cuanto aguanta la muralla
JUMP_TIME = 1.5
JUMP_HEIGHT = 80
RING_ARCS = 6

OPEN_TIME = 1.8          # ventana para pegarle despues de cada ataque
REST = 0.55
ATTACKS = ("tajo", "abanico", "inflar", "estirar", "muralla", "resorte")


class _Body:
    """Un slime del duo, tambien es el blanco de tus golpes."""

    spawning = False
    attached = False
    dead = False

    def __init__(self, duo, size, radius):

        self.duo = duo
        self.size = size
        self.radius = radius
        self.pos = pygame.Vector2()
        self.vel = pygame.Vector2()
        self.z = 0.0             # altura en el aire
        self.squash = 0.0        # + aplastado, - estirado
        self.stun = 0.0
        self.flash = 0.0
        self.rect = pygame.Rect(0, 0, size[0] - 6, size[1] - 8)

    @property
    def hp(self):

        return self.duo.hp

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
    sub = "Uno golpea, el otro remata"
    title = (NAME, "NUNCA PELEAN SOLOS")
    size = 48

    def __init__(self, room, intro_time=RISE_TIME, hold_time=WARN_TIME):

        self.room = room.copy()
        self.intro_time = float(intro_time)
        self.hold_time = float(hold_time)
        self.spawn_t = self.intro_time
        self.hp = self.max_hp = HP
        self.state = "rise"
        self.t = 0.0
        self.time = 0.0
        self.step = 0
        self.last_attack = None
        self.events = []
        self.message = None
        self.push = None
        self.flash = 0.0

        self.low = _Body(self, LOW_SIZE, LOW_R)
        self.tall = _Body(self, TALL_SIZE, TALL_R)
        self.open = set()        # a quien se le puede pegar ahora

        self.arcs = []
        self.mark = None         # donde va a caer el alto
        self.aim = pygame.Vector2(1, 0)
        self.blade = pygame.Vector2(1, 0)     # hacia donde apunta la daga
        self.radius = 0.0        # tamano del bajo inflado
        self.length = 0.0        # largo del bajo estirado
        self.reach = 0.0         # hasta donde puede llegar

        self.pos = pygame.Vector2(room.center)
        self.rect = pygame.Rect(0, 0, 40, 40)
        self._img = {}

    # ---- consultas ---------------------------------------------------------
    @property
    def spawning(self):

        return self.state == "rise"

    @property
    def shielded(self):

        return False

    @property
    def vulnerable(self):

        return bool(self.open)

    def hit_targets(self):

        if self.state in ("rise", "warn", "die"):
            return []

        return [b for b in (self.low, self.tall) if b in self.open]

    def lights(self):

        return [(b.pos.x, b.pos.y, 70) for b in (self.low, self.tall)]

    def damage(self, body, amount):

        if body not in self.hit_targets() or self.dead:
            return

        self.hp -= amount
        body.flash = 0.12
        self.events.append(("hit", body.pos + pygame.Vector2(0, -12)))

        if self.hp <= 0:
            self.hp = 0
            self.arcs, self.mark = [], None
            self.radius = self.length = 0.0
            self._go("die")
            self.events.append(("death", pygame.Vector2(body.pos)))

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
            key=lambda p: abs(p.distance_to(self.low.pos) - 70)))
        self._sync()
        audio.play("door_break")

    def _sync(self):

        self.low.sync()
        self.tall.sync()
        self.pos = (self.low.pos + self.tall.pos) / 2
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def _go(self, state):

        self.state = state
        self.t = 0.0
        self.step = 0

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

        for dx, dy in ((0, 0), (-10, 0), (10, 0), (0, -10), (0, 10)):

            if solid(pygame.Vector2(point.x + dx, point.y + dy)):
                return pygame.Vector2(fallback)

        return pygame.Vector2(point)

    def _rest(self):

        self.open = set()
        self.mark = None
        self.radius = self.length = 0.0
        self._go("rest")

    def _pick(self):

        attack = random.choice(
            [a for a in ATTACKS if a != self.last_attack])
        self.last_attack = attack
        self._go(attack)

    def _punish(self, *bodies):
        """El ataque termino: quedan cansados y se les puede pegar."""

        self.open = set(bodies)
        self.radius = self.length = 0.0
        self._go("tired")

    def _aim_at(self, origin, player):

        aim = pygame.Vector2(player) - origin

        if aim.length_squared():
            return aim.normalize()

        return pygame.Vector2(1, 0)

    def _slash(self, direction, origin=None):

        start = pygame.Vector2(origin or self.tall.pos)
        self.arcs.append({
            "pos": start + direction * 18,
            "vel": direction * ARC_SPEED,
            "age": 0.0,
        })
        self.tall.squash = 0.6
        self.events.append(("strike", start + direction * 18))
        audio.play("door_hit")

    def _ray(self, direction, solid):
        """Cuanto puede estirarse el bajo antes de la pared."""

        length = 0.0

        while length < 260 and not solid(
                self.low.pos + direction * (length + 12)):
            length += 4

        return length

    # ---- ataques -----------------------------------------------------------
    def _tajo(self, dt, player, solid):

        if self.t < AIM_TIME - 0.25:
            self.blade = self._aim_at(self.tall.pos, player)

        self.tall.squash = -0.4 * min(1.0, self.t / AIM_TIME)

        if self.t >= AIM_TIME:
            self._slash(self.blade)
            self.step += 1
            self.t = 0.2 if self.step < SLASHES else 0.0

            if self.step >= SLASHES:
                self._punish(self.tall)

    def _abanico(self, dt, player, solid):

        if self.t < AIM_TIME:
            self.blade = self._aim_at(self.tall.pos, player)

        self.tall.squash = -0.5 * min(1.0, self.t / AIM_TIME)

        if self.t >= AIM_TIME + 0.2:

            for angle in (-38, 0, 38):
                self._slash(self.blade.rotate(angle))

            self._punish(self.tall)

    def _inflar(self, dt, player, solid):

        low = self.low

        if self.t < PUFF_WARN:
            low.squash = 0.5 * math.sin(self.t * 40) * self.t

        elif self.t < PUFF_WARN + PUFF_HOLD:

            if self.radius == 0.0:
                self.events.append(("emerge", pygame.Vector2(low.pos)))
                audio.play("door_break")

            self.radius = PUFF_R * min(1.0, (self.t - PUFF_WARN) / 0.15)

        else:
            self._punish(low)

    def _stretch(self, player, solid, hold):
        """Apunta, se estira y aguanta. True cuando ya termino."""

        if self.t < STRETCH_WARN - 0.3:
            self.aim = self._aim_at(self.low.pos, player)

        self.reach = self._ray(self.aim, solid)

        if self.t < STRETCH_WARN:
            self.low.squash = min(0.8, self.t)
            return False

        t = self.t - STRETCH_WARN

        if self.length == 0.0:
            audio.play("door_hit")

        back = t - STRETCH_GROW - hold
        k = min(1.0, max(0.01, t / STRETCH_GROW))

        if back > 0:
            k = max(0.0, 1.0 - back / 0.25)

        self.length = max(0.01, self.reach * k)

        return back >= 0.25

    def _estirar(self, dt, player, solid):

        if self._stretch(player, solid, STRETCH_HOLD):
            self._punish(self.low)

    def _muralla(self, dt, player, solid):

        done = self._stretch(player, solid, WALL_HOLD)

        # mientras la muralla esta puesta, el alto tira dos arcos
        t = self.t - STRETCH_WARN

        if t < 0:
            return

        if self.step < 2:
            self.blade = self._aim_at(self.tall.pos, player)

            if t >= 0.6 + self.step * 1.2:
                self._slash(self.blade)
                self.step += 1

        if done:
            self._punish(self.low, self.tall)

    def _resorte(self, dt, player, solid):

        low, tall = self.low, self.tall

        if self.mark is None:
            self.start = pygame.Vector2(tall.pos)
            self.mark = self._free(player, tall.pos, solid)
            low.squash = -0.8
            audio.play("door_hit")

        if self.t < 0.5:
            self.mark = self._free(player, self.mark, solid)

        k = min(1.0, self.t / JUMP_TIME)
        tall.pos = self.start.lerp(self.mark, k)
        tall.z = math.sin(k * math.pi) * JUMP_HEIGHT

        # en lo mas alto suelta los arcos, con huecos para pasar
        if self.step == 0 and k >= 0.5:
            self.step = 1
            turn = random.uniform(0, 60)

            for i in range(RING_ARCS):
                self._slash(pygame.Vector2(1, 0).rotate(
                    turn + i * 360 / RING_ARCS))

        if k >= 1.0:
            tall.z = 0.0
            self.events.append(("emerge", tall.pos + pygame.Vector2(0, 8)))
            self.mark = None
            self._punish(tall)

    def update(self, dt, player, body, solid):

        self.time += dt
        self.t += dt
        low, tall = self.low, self.tall
        player = pygame.Vector2(player)

        for b in (low, tall):
            b.flash = max(0.0, b.flash - dt)
            b.squash *= max(0.0, 1.0 - 5.0 * dt)

        if self.state == "rise":

            self.spawn_t -= dt

            if self.spawn_t <= 0:
                self._go("warn")

        elif self.state == "warn":

            if self.t >= self.hold_time:
                self._rest()

        elif self.state == "die":

            if self.t >= DIE_TIME:
                self.dead = True

        elif self.state == "rest":

            # se acomodan separados
            apart = low.pos - tall.pos

            if 0 < apart.length() < 80:
                self._move(low, apart.normalize() * 60 * dt, solid)

            if self.t >= REST:
                self._pick()

        elif self.state == "tired":

            if self.t >= OPEN_TIME:
                self._rest()

        else:

            getattr(self, "_" + self.state)(dt, player, solid)

        hurt = self._hazards(dt, body, solid)
        self._sync()

        return hurt

    def _hazards(self, dt, body, solid):
        """Solo lastiman los ataques: arcos, el bajo inflado y estirado."""

        hurt = None

        for arc in self.arcs:

            arc["age"] += dt
            arc["pos"] += arc["vel"] * dt
            side = pygame.Vector2(arc["vel"]).rotate(90)
            side.scale_to_length(11)

            for p, r in ((arc["pos"] + arc["vel"] * 0.08, 5),
                         (arc["pos"] + side, 4), (arc["pos"] - side, 4)):

                if _touch(body, p, r):
                    hurt = (0.10, pygame.Vector2(arc["pos"]))

        self.arcs = [
            a for a in self.arcs
            if not solid(a["pos"]) and a["age"] < 6.0
        ]

        low = self.low

        if self.radius > 8 and _touch(body, low.pos, self.radius - 4):
            hurt = (0.15, pygame.Vector2(low.pos))

        if self.length > 8:

            for i in range(int(self.length // 8) + 1):

                p = low.pos + self.aim * min(self.length, i * 8)

                if _touch(body, p, STRETCH_HALF - 2):
                    hurt = (0.15, p)
                    break

        return hurt

    # ---- dibujo ------------------------------------------------------------
    def _image(self, name, size):

        key = (name, size)

        if key not in self._img:

            base = self._img.get(name)

            if base is None:
                base = self._img[name] = pygame.image.load(
                    str(DIR / f"orkun_slime_{name}.png")).convert_alpha()

            self._img[key] = pygame.transform.smoothscale(base, size)

        return self._img[key]

    def draw_fx(self, screen, camera):

        z = camera.zoom

        def at(p):
            return (int(p[0] * z - camera.x), int(p[1] * z - camera.y))

        low, tall = self.low, self.tall

        # ---- avisos en el piso
        if self.state == "inflar" and self.t < PUFF_WARN:

            r = PUFF_R * z
            x, y = at(low.pos)
            k = self.t / PUFF_WARN
            pygame.draw.circle(screen, (225, 95, 65), (x, y), int(r),
                               max(2, int(z)))
            pygame.draw.circle(screen, (225, 95, 65), (x, y), int(r * k),
                               max(1, int(z * 0.6)))

        if self.state in ("estirar", "muralla") and self.t < STRETCH_WARN:

            side = self.aim.rotate(90) * STRETCH_HALF
            end = low.pos + self.aim * self.reach

            for off in (side, -side):
                pygame.draw.line(screen, (225, 95, 65), at(low.pos + off),
                                 at(end + off), max(2, int(z)))

        if self.mark is not None:

            x, y = at(self.mark)
            pygame.draw.ellipse(
                screen, (225, 95, 65),
                (x - 18 * z, y - 9 * z, 36 * z, 18 * z), max(2, int(z)))

        # ---- los dos slimes (el de mas abajo, adelante)
        grow = 1.0

        if self.state == "rise":
            grow = max(0.05, 1.0 - self.spawn_t / max(0.01, self.intro_time))

        elif self.state == "die":
            grow = max(0.05, 1.0 - self.t / DIE_TIME)

        for b, name in sorted(
                ((low, "bajo"), (tall, "alto")), key=lambda p: p[0].pos.y):

            shadow = pygame.Surface(
                (int(b.size[0] * z), int(10 * z)), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
            screen.blit(shadow, shadow.get_rect(center=at(b.pos + (0, 7))))

            # inflado o estirado, el bajo se dibuja aparte
            if b is low and (self.radius > 0 or self.length > 0):

                if self.radius > 0:
                    side = max(4, int(self.radius * 2 * z) // 4 * 4)
                    img = self._image("bajo", (side, side))
                    screen.blit(img, img.get_rect(center=at(low.pos)))

                else:
                    size = (max(4, int(self.length * z) // 4 * 4),
                            int(STRETCH_HALF * 2.4 * z))
                    img = pygame.transform.rotate(
                        self._image("bajo", size),
                        -math.degrees(math.atan2(self.aim.y, self.aim.x)))
                    screen.blit(img, img.get_rect(center=at(
                        low.pos + self.aim * self.length / 2)))

                continue

            wobble = math.sin(self.time * 4 + b.radius) * 0.05
            s = max(-0.6, min(1.0, b.squash)) + wobble
            w = max(2, int(b.size[0] * (1 + 0.3 * s) * z))
            h = max(2, int(b.size[1] * (1 - 0.3 * s) * grow * z))

            img = self._image(name, (w // 3 * 3 + 3, h // 3 * 3 + 3))

            if b.flash > 0:
                img = img.copy()
                img.fill((120, 120, 120, 0),
                         special_flags=pygame.BLEND_RGBA_ADD)

            foot = at((b.pos.x, b.pos.y + 8 - b.z))
            screen.blit(img, img.get_rect(midbottom=foot))

            if b is tall and self.state != "die":

                winding = self.state in ("tajo", "abanico")
                angle = math.degrees(
                    math.atan2(self.blade.y, self.blade.x))

                if winding:
                    angle -= 70 * min(1.0, self.t / AIM_TIME)

                dagger = pygame.transform.rotate(
                    self._image("daga", (int(30 * z), int(10 * z))), -angle)
                hand = pygame.Vector2(tall.pos.x, tall.pos.y - 10 - tall.z)
                hand += pygame.Vector2(18, 0).rotate(angle)
                screen.blit(dagger, dagger.get_rect(center=at(hand)))

                # brillo en la punta: esta por tirar el arco
                if winding and self.t > AIM_TIME - 0.25:
                    tip = hand + pygame.Vector2(14, 0).rotate(angle)
                    pygame.draw.circle(
                        screen, (255, 250, 220), at(tip), max(3, int(3 * z)))

            # estrellas: ahora si se le puede pegar
            if b in self.hit_targets():

                for i in range(3):

                    a = self.time * 5 + i * math.tau / 3
                    c = pygame.Vector2(
                        foot[0] + math.cos(a) * 11 * z,
                        foot[1] - h - 2 * z + math.sin(a) * 4 * z)
                    pts = [
                        c + pygame.Vector2(
                            (3.2 if k % 2 == 0 else 1.3) * z, 0
                        ).rotate(k * 45)
                        for k in range(8)
                    ]
                    pygame.draw.polygon(screen, (255, 220, 90), pts)

        # ---- arcos de la daga
        for arc in self.arcs:

            angle = math.degrees(math.atan2(arc["vel"].y, arc["vel"].x))
            img = pygame.transform.rotate(
                self._image("arco", (int(14 * z), int(34 * z))), -angle)
            screen.blit(img, img.get_rect(center=at(arc["pos"])))