"""Ysmar, el Cereo verde: mini jefe de mision (sala central del mapa 1).

Un circulo rojo te encierra y una cruz verde gira sin parar alrededor del
reloj. Ysmar camina por fuera y te dispara apuntando adonde vas a estar.

  orbe verde   le pegas y vuelve hacia el (la unica forma de alcanzarlo)
  orbe oscuro  no se puede devolver: esquivalo
  3 devueltos  cae dentro del circulo, la cruz se frena y le pegas de cerca

La cruz cambia de sentido cada tanto: antes parpadea en blanco.
Ademas tira un "+" que gira y rebota dentro del circulo sin salir nunca
(con media vida son dos). Cada tanto se abre el circulo: explota lo de
adentro (hay que salir) y despues lo de afuera (hay que volver a entrar).
Con media vida lo hace dos veces seguidas y mas rapido.
Cada golpe que recibes te cuesta una flame.

Imagenes reemplazables en assets/maps/combate/ (fondo transparente):
  ysmar.png (5 cuadros x 4 filas: atras, frente, izquierda, derecha),
  ysmar_orbe.png, ysmar_orbe_oscuro.png, ysmar_cruz_brazo.png (un brazo,
  desde el centro hacia la derecha), ysmar_circulo.png
"""

import math
import random
from pathlib import Path

import pygame

from core.controls import controls, SLOT_ACTIONS
from core.audio_manager import audio
from core.fonts import load_font
from world import ysmar_fx as fx
from world.miniboss import _Hittable, _touch, draw_bar
from world.reloj_cera import CLOCK_CENTER

DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "combate"

CENTER = pygame.Vector2(CLOCK_CENTER)
RADIUS = 88              # circulo rojo del que no sales
ORBIT = 110              # por donde camina Ysmar (a los costados)
ORBIT_Y = 96             # arriba y abajo, para que no salga de la pantalla

# ---- numeros para ajustar ------------------------------------------------
HP = 150                 # 5 desmayos para vencerlo
REFLECT_DAMAGE = 5       # cada orbe devuelto que le llega
NEEDED = 3               # orbes devueltos para tirarlo
DOWN_TIME = 3.0
DOWN_CAP = 15            # daño maximo por desmayo, por fuerte que pegues
CHEAT_DAMAGE = 10 ** 8   # el truco instakill (F6) se salta el tope

CROSS_SPEED = 0.7        # radianes por segundo (tu corres mas rapido)
CROSS_HALF = 4           # medio grosor de cada brazo
FLIP_EVERY = (6.0, 9.0)  # cada cuanto cambia de sentido
FLIP_WARN = 0.9

ORB_SPEED = 78.0
REFLECT_SPEED = 200.0
ORB_R = 6
CAST_WARN = 0.65         # brilla antes de disparar
CAST_EVERY = 2.0
CAST_ANIM = 0.35         # destello del cetro al soltar el ataque

# su luz: un cuadrado redondeado y difuso, de un verde apagado como el
GLOW_TINT = (168, 255, 192)    # color con que tiñe lo que alumbra
GLOW_ADD = (10, 36, 20)        # resplandor que suma
BODY_LIGHT = 76                # ancho de la luz de Ysmar (mundo)
STAFF_LIGHT = 30               # ancho de la luz del cetro
LIGHT_ROUND = 0.42             # esquinas: 0 = cuadrado, 0.5 = redondo

HEIGHT = 34                    # alto del dibujo de Ysmar en el mundo
DOWN_TILT = 80                 # cuanto se acuesta al caer
FALL_TIME = 0.55               # vuela por el golpe hasta el piso
FALL_HEIGHT = 30               # alto del vuelo
GETUP_TIME = 0.35              # cuanto tarda en pararse

# el "+" que tira
PLUS_FIRST = 2.5         # segundos de pelea antes de tirar el primero
PLUS_SPEED = 52.0        # con media vida va mas rapido (x1.25)
PLUS_ARM = 14            # largo de cada brazo
PLUS_SPIN = 3.6          # radianes por segundo
PLUS_CHARGE = 0.8        # se arma en el cetro antes de salir
PLUS_GRACE = 1.0         # no lastima justo despues de que se levanta

# el circulo que se abre: salir y volver a entrar
BLAST_FIRST = 8.0        # primera vez
BLAST_EVERY = 8.5        # despues, cada cuanto (con media vida x0.75)
WARN_OUT = 1.6           # aviso para salir (corriendo tardas 1 s)
WARN_IN = 1.2            # aviso para entrar
BOOM_TIME = 0.9          # cuanto dura el daño (maximo una flame)
ANGRY_WARN = 0.8         # con media vida los avisos duran esto (x)

TRIGGER_R = 55           # acercarte al reloj empieza la pelea
INTRO_TIME = 2.0
DIE_TIME = 0.7           # tiembla antes de explotar
DEATH_FX_TIME = 1.5
WALK_FROM = 110          # desde que distancia (izquierda) entra caminando
HIDE_WALK = 0.8          # cuanto tarda en meterse cuando explota lo de afuera
WALK_OUT = 0.9           # cuanto tarda en caminar del medio a su lugar


class Orb(_Hittable):

    def __init__(self, boss, pos, velocity, dark):

        self.boss = boss
        self.pos = pygame.Vector2(pos)
        self.velocity = pygame.Vector2(velocity)
        self.dark = dark
        self.back = False        # ya lo devolviste
        self.age = 0.0
        self.hp = 999
        self.rect = pygame.Rect(0, 0, ORB_R * 2 + 6, ORB_R * 2 + 6)
        self.rect.center = (round(pos[0]), round(pos[1]))

    def take_damage(self, amount):

        if self.back or self.dark:
            return

        self.back = True
        self.age = 0.0
        audio.play("stump_golpe")


class Plus:
    """El "+" que gira: rebota dentro del circulo y no sale mas."""

    def __init__(self, pos, velocity):

        self.pos = pygame.Vector2(pos)
        self.velocity = pygame.Vector2(velocity)
        self.angle = 0.0
        self.inside = False      # sale de su cetro, desde afuera

    def update(self, dt):

        self.angle += PLUS_SPIN * dt
        self.pos += self.velocity * dt

        away = self.pos - CENTER
        limit = RADIUS - PLUS_ARM

        if away.length() <= limit:
            self.inside = True

        elif self.inside:
            normal = away.normalize()
            self.pos = CENTER + normal * limit

            # rebota hacia adentro con un angulo que no se puede adivinar
            speed = self.velocity.length()
            self.velocity = (-normal).rotate(random.uniform(-55, 55)) * speed

    def hits(self, body):

        for i in range(4):
            tip = self.pos + pygame.Vector2(PLUS_ARM, 0).rotate_rad(
                self.angle + i * math.pi / 2)

            if body.inflate(2, 2).clipline(self.pos, tip):
                return True

        return False


class Ysmar(_Hittable):

    boss_name = "YSMAR, EL CEREO VERDE"
    bar_color = (150, 235, 150)
    bar_prefix = "ysmar_barra"      # ysmar_barra_{fondo,golpe,vida,marco}.png
    # textos de la presentacion en modo cine (world/boss_cinematic.py)
    tag = "MINIJEFE"
    sub = "El Céreo verde"
    title = ("YSMAR", "EL CÉREO VERDE")
    size = 34
    spawning = False
    codex_key = None
    is_boss = True
    contact_damage = False
    fixed = True

    def __init__(self):

        self._death = None       # (inicio, punto, particulas)
        self.pos = pygame.Vector2(CENTER.x, CENTER.y - ORBIT)
        self.rect = pygame.Rect(0, 0, 20, 30)
        self._img = {}
        self._glows = {}
        self._staffs = {}
        self._layer = None
        self.pillars = []
        self.bolts = []
        self.reset()

    @staticmethod
    def _orbit(angle):

        return CENTER + pygame.Vector2(
            math.cos(angle) * ORBIT, math.sin(angle) * ORBIT_Y)

    def reset(self):

        self.intro_len = INTRO_TIME
        self.walking_in = False
        self.out_from = None     # desde donde camina hacia afuera
        self.out_t = 0.0
        self.hide_from = None    # se mete al circulo: explota lo de afuera
        self.hide_t = 0.0
        self.down_left = DOWN_CAP
        self.fall_from = self.fall_to = None
        self.die_tilt = 0.0
        self.near = False        # puedes apretar F para pelear
        self.grace = 0.0
        self.cast_anim = 0.0
        self.edge_grace = 0.0    # recien cerrado: el borde no golpea
        self.fx_parts = []       # particulas de las explosiones
        self.rings = []
        self.events = []         # avisos para el juego (temblor, destello)
        self.state = "idle"
        self.hp = self.max_hp = HP
        self.shown_hp = 1.0
        self.orbs = []
        self.t = 0.0
        self.time = 0.0
        self.angle = -math.pi / 2
        self.cross = math.pi / 4
        self.direction = 1
        self.flip_t = FLIP_EVERY[1]
        self.cast_t = CAST_EVERY
        self.shots = 0
        self.reflected = 0
        self.flash = 0.0
        self.dead = False
        self.facing = 1
        self.pluses = []
        self.plus_t = PLUS_FIRST
        self.plus_grace = 0.0
        self.blast_t = BLAST_FIRST
        self.steps = []          # fases que faltan del circulo abierto
        self.step_t = 0.0

    @property
    def phase(self):
        """None, "salir", "boom_adentro", "entrar" o "boom_afuera"."""

        return self.steps[0][0] if self.steps else None

    @property
    def fighting(self):

        return self.state not in ("idle", "waiting", "done")

    @property
    def present(self):
        """Esta en la sala: peleando o esperandote en el medio."""

        return self.state not in ("idle", "done")

    def wait(self):
        """Se queda en el medio hasta que aprietes F."""

        self.reset()
        self.pos = pygame.Vector2(CENTER)
        self._sync()
        self._go("waiting")

    @property
    def vulnerable(self):

        return self.state == "down" and self.fall_from is None

    def tilt(self):
        """Cuanto esta acostado: se inclina al volar y se para al final."""

        if self.state == "die":
            return self.die_tilt

        if self.state != "down":
            return 0.0

        falling = self.t / FALL_TIME
        getting_up = (FALL_TIME + DOWN_TIME - self.t) / GETUP_TIME

        return DOWN_TILT * max(0.0, min(1.0, falling, getting_up))

    def height(self):
        """Cuanto esta en el aire mientras vuela."""

        if self.fall_from is None:
            return 0.0

        k = min(1.0, self.t / FALL_TIME)

        return math.sin(math.pi * k) * FALL_HEIGHT

    def targets(self):

        if not self.fighting:
            return []

        out = [o for o in self.orbs if not o.back and not o.dark]

        if self.vulnerable:
            out.append(self)

        return out

    def take_damage(self, amount):

        if not self.vulnerable:
            return

        if amount < CHEAT_DAMAGE:
            amount = min(amount, self.down_left)

            if amount <= 0:
                return

            self.down_left -= amount

            # ya aguanto lo suficiente: se levanta enseguida
            if self.down_left <= 0:
                self.t = max(self.t, FALL_TIME + DOWN_TIME - GETUP_TIME)

        self._hurt(amount)

    def _hurt(self, amount):

        if self.state in ("die", "done", "idle"):
            return

        self.hp = max(0, self.hp - amount)
        self.flash = 0.12
        audio.play("ysmar_c")

        if self.hp <= 0:
            self.orbs = []
            self.pluses = []
            self.steps = []
            self.die_tilt = self.tilt()     # explota como este
            self._go("die")
            audio.play("door_break")

    def _go(self, state):

        self.state = state
        self.t = 0.0

    def _sync(self):

        self.rect.center = (round(self.pos.x), round(self.pos.y - 6))

    def start(self, intro_len=INTRO_TIME, walk=True):

        self.reset()
        self._death = None
        self.intro_len = intro_len
        self.walking_in = walk   # en la revancha ya esta parado en el medio
        self.pos = CENTER - (WALK_FROM if walk else 0, 0)
        self._sync()
        self._go("intro")
        audio.play("door_break")
        audio.play("ysmar_a")

    def arms(self):
        """Puntas de los cuatro brazos de la cruz."""

        return [
            CENTER + pygame.Vector2(RADIUS, 0).rotate_rad(
                self.cross + i * math.pi / 2)
            for i in range(4)
        ]

    # ---- logica ------------------------------------------------------------
    def solid_rect(self):
        """Su cuerpo: no se puede atravesar. None si no esta o va volando."""

        if not self.present or self.fall_from is not None:
            return None

        box = pygame.Rect(0, 0, 30, 14) if self.tilt() > 40 \
            else pygame.Rect(0, 0, 18, 16)
        box.midbottom = (round(self.pos.x), round(self.pos.y + 9))

        return box

    def push_out(self, rect):
        """Si el se mueve encima tuyo, te corre por el lado mas corto."""

        box = self.solid_rect()

        if box is None or not rect.colliderect(box):
            return

        dx = min(box.left - rect.right, box.right - rect.left, key=abs)
        dy = min(box.top - rect.bottom, box.bottom - rect.top, key=abs)

        if abs(dx) < abs(dy):
            rect.x += dx
        else:
            rect.y += dy

    def keep_inside(self, player):
        """El circulo no te deja salir (salvo cuando se abre). Si lo
        intentas te golpea: devuelve desde donde, o None."""

        if self.steps:
            return None

        away = pygame.Vector2(player.rect.center) - CENTER

        if away.length() > RADIUS - 7:
            # 0.75 de margen: el redondeo solo no cuenta como querer salir
            tried = (away.length() > RADIUS - 6.25
                     and self.edge_grace <= 0 and self.grace <= 0)
            push = pygame.Vector2(player.rect.center) + away
            away.scale_to_length(RADIUS - 7)
            player.rect.center = (
                round(CENTER.x + away.x), round(CENTER.y + away.y))
            player.kb_vel = pygame.Vector2()
            return push if tried else None

        return None

    def aim(self, origin, target, velocity):
        """Apunta adonde vas a estar, no adonde estas."""

        lead = origin.distance_to(target) / ORB_SPEED
        spot = target + velocity * min(1.0, lead)
        away = spot - CENTER

        if away.length() > RADIUS - 6:
            away.scale_to_length(RADIUS - 6)
            spot = CENTER + away

        direction = spot - origin

        if not direction.length_squared():
            direction = CENTER - origin

        return direction.normalize()

    def _cast(self, player, velocity):

        self.shots += 1
        tip = self.staff_pos()                 # sale de su cetro
        direction = self.aim(tip, player, velocity)
        self.cast_anim = CAST_ANIM
        angry = self.hp <= self.max_hp / 2

        # cada tercer disparo es un abanico: solo el del medio se devuelve
        if self.shots % 3 == 0:
            spread = ((-26, True), (0, False), (26, True))

        else:
            spread = ((0, angry and self.shots % 4 == 0),)

        for turn, dark in spread:
            self.orbs.append(Orb(
                self, tip,
                direction.rotate(turn) * ORB_SPEED, dark))

        audio.play("shot")
        audio.play("ysmar_b", 0.6)

    def begin_fight(self):
        """Termino la presentacion: sale del medio y empieza."""

        self._walk_out()
        self.grace = 1.3         # para apartarte de la cruz
        self._sync()
        self._go("fight")
        audio.play("ysmar_a")

    def _walk_out(self):

        self.out_from = pygame.Vector2(self.pos)
        self.out_t = 0.0

    def update(self, dt, player, body, velocity):
        """Devuelve el punto que te golpeo, o None."""

        self.time += dt
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        self.edge_grace -= dt
        self.cast_anim = max(0.0, self.cast_anim - dt)
        self._update_fx(dt)

        if self.state == "intro":

            if self.walking_in:
                k = min(1.0, self.t / self.intro_len)
                self.pos = CENTER - (WALK_FROM * (1.0 - k), 0)
                self._sync()

            if self.t >= self.intro_len:
                self._go("ready")     # espera a que termine el cine

            return None

        if self.state in ("waiting", "ready"):
            return None

        if self.state == "die":

            if self.t >= DIE_TIME:
                self.dead = True
                self._death = (pygame.time.get_ticks(),
                               self.pos - pygame.Vector2(0, 8),
                               fx.make_boom())
                self.events.append("boom")
                audio.play("explosion")
                self._go("done")

            return None

        hurt = None

        if self.state == "down" and self.fall_from is not None:
            k = min(1.0, self.t / FALL_TIME)
            self.pos = self.fall_from.lerp(self.fall_to, 1 - (1 - k) ** 2)

            if k >= 1.0:            # golpea el piso: ya le puedes pegar
                self.fall_from = None
                self._burst(self.pos, 45)
                self.events.append("boom")
                audio.play("door_hit")

        if self.state == "fight":
            hurt = self._fight(dt, player, body, velocity)

        elif self.state == "down" and self.t >= FALL_TIME + DOWN_TIME:
            # vuelve a salir del circulo
            self._burst(self.pos, 40)
            self._walk_out()
            self.cast_t = CAST_EVERY
            self.plus_grace = PLUS_GRACE
            self.blast_t = max(self.blast_t, 4.0)
            self._go("fight")

        for orb in list(self.orbs):

            orb.age += dt

            if orb.back:

                to_me = self.pos - pygame.Vector2(0, 6) - orb.pos

                if to_me.length() <= 12:
                    self.orbs.remove(orb)
                    self.reflected += 1
                    self._hurt(REFLECT_DAMAGE)

                    if self.reflected >= NEEDED and self.state == "fight":
                        self._fall(player)

                    continue

                orb.velocity = to_me.normalize() * REFLECT_SPEED

            orb.pos += orb.velocity * dt
            orb.rect.center = (round(orb.pos.x), round(orb.pos.y))

            if not orb.back and _touch(body, orb.pos, ORB_R - 1):
                hurt = pygame.Vector2(orb.pos)
                self.orbs.remove(orb)

            elif orb.age > 5.0 or orb.pos.distance_to(CENTER) > ORBIT + 40:
                if orb in self.orbs:
                    self.orbs.remove(orb)

        self._sync()

        if self.grace > 0:
            self.grace -= dt
            return None

        return hurt

    def _fall(self, player):
        """El golpe lo lanza hacia adentro, desde el lado donde estaba."""

        away = self.pos - CENTER

        if not away.length_squared():
            away = pygame.Vector2(1, 0)

        self.fall_from = pygame.Vector2(self.pos)
        self.fall_to = CENTER + away.normalize() * RADIUS * 0.55
        self.out_from = self.hide_from = None
        self._burst(self.pos, 30)
        self.orbs = []
        self.reflected = 0
        self.down_left = DOWN_CAP
        self._go("down")
        audio.play("door_hit")
        audio.play("ysmar_a")

    def _fight(self, dt, player, body, velocity):

        angry = self.hp <= self.max_hp / 2

        hurt_extra = self._update_pluses(dt, body)
        hurt_blast = self._update_blast(dt, player)

        # camina por fuera, sin quedarse quieto
        self.angle += dt * 0.5 * self.direction * -1
        spot = self._orbit(self.angle)
        self.facing = 1 if player.x > spot.x else -1
        # vuelve a su lugar caminando, sin saltos
        if self.out_from is not None:
            self.out_t += dt
            k = self.out_t / WALK_OUT

            if k >= 1.0:
                self.out_from = None
            else:
                spot = self.out_from.lerp(spot, k)

        # va a explotar lo de afuera: el tambien tiene que meterse
        if self.phase in ("entrar", "boom_afuera"):

            if self.hide_from is None:
                self.hide_from = pygame.Vector2(self.pos)
                self.hide_t = 0.0
                self.out_from = None

            self.hide_t += dt
            inside = CENTER + (self.hide_from - CENTER).normalize() \
                * RADIUS * 0.55
            spot = self.hide_from.lerp(
                inside, min(1.0, self.hide_t / HIDE_WALK))

        elif self.hide_from is not None:
            self.hide_from = None
            self._walk_out()         # y despues vuelve a salir

        self.pos = spot

        self.flip_t -= dt

        if self.flip_t <= 0:
            self.direction *= -1
            self.flip_t = random.uniform(*FLIP_EVERY)

        # un instante antes de girar al reves la cruz se frena
        slow = 0.25 if self.flip_t < FLIP_WARN else 1.0
        speed = CROSS_SPEED * (1.2 if angry else 1.0)
        self.cross += speed * slow * self.direction * dt

        # con el circulo abierto (o por abrirse) no dispara orbes
        if not self.steps and self.blast_t > 1.2:
            self.cast_t -= dt

        if self.cast_t <= 0:
            self._cast(player, velocity)
            self.cast_t = CAST_EVERY * (0.75 if angry else 1.0)

        if hurt_blast is not None:
            return hurt_blast

        for tip in self.arms():

            if body.inflate(CROSS_HALF, CROSS_HALF).clipline(CENTER, tip):
                return pygame.Vector2(CENTER)

        return hurt_extra

    def _update_pluses(self, dt, body):

        angry = self.hp <= self.max_hp / 2
        self.plus_grace = max(0.0, self.plus_grace - dt)
        room = len(self.pluses) < (2 if angry else 1)

        if room:
            self.plus_t -= dt

        if self.plus_t <= 0 and room:
            # lo tira torcido: no va derecho a ti, va a rebotar
            tip = self.staff_pos()
            aim = (CENTER - tip).normalize()
            self.cast_anim = CAST_ANIM
            turn = random.choice((-1, 1)) * random.uniform(15, 35)
            self.pluses.append(Plus(tip, aim.rotate(turn) * PLUS_SPEED))
            self.plus_t = 3.0
            audio.play("shot")
            audio.play("ysmar_b", 0.6)

        hurt = None

        for plus in self.pluses:
            want = PLUS_SPEED * (1.25 if angry else 1.0)
            plus.velocity.scale_to_length(want)
            plus.update(dt)

            if not self.plus_grace and plus.hits(body):
                hurt = pygame.Vector2(plus.pos)

        return hurt

    def _start_blast(self):

        angry = self.hp <= self.max_hp / 2
        k = ANGRY_WARN if angry else 1.0
        cycle = [("salir", WARN_OUT * k), ("boom_adentro", BOOM_TIME),
                 ("entrar", WARN_IN * k), ("boom_afuera", BOOM_TIME)]

        self.steps = cycle * (2 if angry else 1)
        self.step_t = 0.0
        self.orbs = []
        audio.play("ysmar_a")

    def _update_blast(self, dt, player):
        """Devuelve de donde vino el golpe de la explosion, o None."""

        if not self.steps:
            self.blast_t -= dt

            # espera a que llegue el orbe que ya le devolviste
            if self.blast_t <= 0 and not any(o.back for o in self.orbs):
                self._start_blast()

            return None

        self.step_t += dt

        if self.step_t >= self.steps[0][1]:
            self.steps.pop(0)
            self.step_t = 0.0

            if not self.steps:
                self.edge_grace = 0.5     # si quedaste afuera, te mete
                angry = self.hp <= self.max_hp / 2
                self.blast_t = BLAST_EVERY * (0.75 if angry else 1.0)
                self.cast_t = CAST_EVERY
                return None

            if self.phase.startswith("boom"):
                self._explode_fx(self.phase == "boom_adentro")

        away = player - CENTER

        if self.phase == "boom_adentro" and away.length() <= RADIUS:
            return pygame.Vector2(CENTER)

        if self.phase == "boom_afuera" and away.length() > RADIUS:
            # el golpe te empuja hacia adentro
            return player + away

        return None

    # ---- efectos -------------------------------------------------------------
    def _spark(self, pos, velocity, life, size):

        self.fx_parts.append([
            pygame.Vector2(pos), pygame.Vector2(velocity), life, life, size,
            random.choice(((90, 255, 140), (170, 255, 190), (40, 190, 90),
                           (230, 255, 235)))])

    def _burst(self, pos, count):

        for _ in range(count):
            self._spark(
                pos, pygame.Vector2(random.uniform(30, 120), 0).rotate(
                    random.uniform(0, 360)),
                random.uniform(0.3, 0.8), random.uniform(1.2, 2.8))

    def _danger_point(self, inside):

        if inside:
            r = math.sqrt(random.random()) * RADIUS
        else:
            r = random.uniform(RADIUS + 4, RADIUS + 75)

        return CENTER + pygame.Vector2(r, 0).rotate(random.uniform(0, 360))

    def _explode_fx(self, inside):

        self.cast_anim = CAST_ANIM
        audio.play("explosion")
        audio.play("door_break")
        self.events.append("boom")

        # tres ondas: de adentro hacia afuera, o desde el borde hacia lejos
        start = 4 if inside else RADIUS
        end = RADIUS + 6 if inside else RADIUS + 130
        self.rings = [[-0.09 * i, start, end] for i in range(3)]

        for _ in range(130):
            self._spark(
                self._danger_point(inside),
                (random.uniform(-18, 18), random.uniform(-110, -25)),
                random.uniform(0.35, 0.9), random.uniform(1.2, 3.2))

        # columnas de fuego verde
        self.pillars = [self._danger_point(inside) for _ in range(14)]
        self.bolts = []

        for i in range(10):
            a = math.tau * i / 10 + random.uniform(-0.2, 0.2)
            first, last = (0, RADIUS) if inside else (RADIUS, RADIUS + 90)
            points = []

            for k in range(6):
                r = first + (last - first) * k / 5
                bend = random.uniform(-0.12, 0.12) if 0 < k < 5 else 0
                points.append(CENTER + pygame.Vector2(r, 0).rotate_rad(a + bend))

            self.bolts.append(points)

    def _update_fx(self, dt):

        for p in self.fx_parts:
            p[0] += p[1] * dt
            p[2] -= dt

        self.fx_parts = [p for p in self.fx_parts if p[2] > 0]

        for ring in self.rings:
            ring[0] += dt

        self.rings = [r for r in self.rings if r[0] < 0.55]

    def _draw_magic(self, screen, at, z):
        """Columnas, rayos, ondas y chispas de su magia."""

        phase = self.phase
        size = screen.get_size()

        if self._layer is None or self._layer.get_size() != size:
            self._layer = pygame.Surface(size, pygame.SRCALPHA)

        layer = self._layer
        layer.fill((0, 0, 0, 0))

        if phase and phase.startswith("boom"):
            k = max(0.0, 1.0 - self.step_t / BOOM_TIME)

            inside = phase == "boom_adentro"
            fx.embers(screen, at(CENTER), z, self.time * 2, RADIUS, inside, k)

            for spot in self.pillars:
                fx.flame(screen, at(spot), z, self.step_t, k)

            # los rayos tiemblan
            for points in self.bolts:
                fx.bolt(screen, [
                    at(p + (random.uniform(-2, 2), random.uniform(-2, 2)))
                    for p in points], z, k)

        elif phase:
            # aviso: runas girando en el borde y chispas que se juntan
            k = self.step_t / self.steps[0][1]

            fx.embers(screen, at(CENTER), z, self.time, RADIUS,
                      phase == "salir", 0.3 + 0.6 * k)

            for i in range(12):
                a = self.time * (2 + 3 * k) + i * math.tau / 12
                p = CENTER + pygame.Vector2(RADIUS, 0).rotate_rad(a)
                fx.orb(screen, at(p), None, z, self.time, size=0.35 + 0.25 * k)

            if random.random() < 0.7:
                self._spark(self._danger_point(phase == "salir"),
                            (0, -35), 0.5, 1.5)

        for age, start, end in self.rings:

            if age < 0:
                continue

            u = age / 0.55
            radius = start + (end - start) * (1 - (1 - u) ** 3)
            pygame.draw.circle(
                layer, (190, 255, 205, int(255 * (1 - u))), at(CENTER),
                int(radius * z), max(1, int(7 * z * (1 - u))))

        for pos, _, life, total, psize, color in self.fx_parts:
            pygame.draw.circle(layer, (*color, int(255 * life / total)),
                               at(pos), max(1, int(psize * z * life / total)))

        if self.state == "fight":
            self._draw_casting(layer, at, z)

        screen.blit(layer, (0, 0))

    def _ray(self, layer, at, z, start, end, width, alpha):
        """Rayo de magia que tiembla, del cetro a donde ataca."""

        side = end - start

        if not side.length_squared():
            return

        normal = pygame.Vector2(-side.y, side.x).normalize()
        points = []

        for i in range(9):
            u = i / 8
            wave = math.sin(u * 14 - self.time * 22) * 4 * math.sin(u * math.pi)
            points.append(at(start + side * u + normal * wave))

        pygame.draw.lines(layer, (70, 240, 130, alpha), False, points,
                          max(1, int(width * z)))
        pygame.draw.lines(layer, (235, 255, 240, alpha), False, points,
                          max(1, int(width * z * 0.35)))

    def _draw_casting(self, layer, at, z):

        tip = self.staff_pos()
        angry = self.hp <= self.max_hp / 2
        room = len(self.pluses) < (2 if angry else 1)
        orb = (1.0 - self.cast_t / CAST_WARN
               if not self.steps and self.cast_t < CAST_WARN else 0.0)
        plus = (1.0 - self.plus_t / PLUS_CHARGE
                if room and self.plus_t < PLUS_CHARGE else 0.0)
        blast = self.phase is not None
        charge = max(orb, plus, 0.6 if blast else 0.0)

        # la cruz sale de su cetro: un hilo de magia hasta el centro
        self._ray(layer, at, z, tip, CENTER, 1.2, 130)

        # el circulo: apunta el cetro adentro, o a los bordes
        if blast:
            boom = self.phase.startswith("boom")
            width, alpha = (4.0, 240) if boom else (2.0, 190)

            if self.phase in ("salir", "boom_adentro"):
                self._ray(layer, at, z, tip, CENTER, width, alpha)
            else:
                # el cetro al cielo, y la magia cae fuera del circulo
                # (adentro queda limpio: es la zona segura)
                self._ray(layer, at, z, tip, tip - (0, 90), width, alpha)

                for i in range(6):
                    way = pygame.Vector2(1, 0).rotate(i * 60 + self.time * 40)
                    self._ray(layer, at, z, CENTER + way * RADIUS,
                              CENTER + way * (RADIUS + 55),
                              width * 0.6, alpha)

        if charge > 0:
            # las chispas se meten en el cetro
            for i in range(10):
                u = (self.time * 1.8 + i / 10) % 1.0
                spot = tip + pygame.Vector2(22 * (1 - u), 0).rotate(
                    i * 36 + self.time * 90)
                pygame.draw.circle(layer, (170, 255, 190, int(255 * u)),
                                   at(spot), max(1, int(1.6 * z)))

            pygame.draw.circle(layer, (190, 255, 205, 220), at(tip),
                               int((5 + 5 * charge) * z), max(1, int(z)))

        if plus > 0:            # el "+" se va armando en la punta
            arm = PLUS_ARM * plus

            for i in range(4):
                end = tip + pygame.Vector2(arm, 0).rotate(
                    i * 90 + self.time * 300)
                pygame.draw.line(layer, (170, 255, 190, 255), at(tip),
                                 at(end), max(1, int(3 * z)))

        if self.cast_anim > 0:  # destello al soltarlo
            u = 1.0 - self.cast_anim / CAST_ANIM
            fade = int(255 * (1 - u))
            pygame.draw.circle(layer, (230, 255, 235, fade), at(tip),
                               int((4 + 18 * u) * z), max(1, int(3 * z)))

            for i in range(8):
                way = pygame.Vector2(1, 0).rotate(i * 45)
                pygame.draw.line(layer, (150, 255, 180, fade),
                                 at(tip + way * (4 + 10 * u)),
                                 at(tip + way * (10 + 18 * u)),
                                 max(1, int(z)))

    # ---- dibujo ------------------------------------------------------------
    def _image(self, name, size):

        key = (name, size)

        if key not in self._img:

            if name not in self._img:
                self._img[name] = pygame.image.load(
                    str(DIR / f"ysmar{name}.png")).convert_alpha()

            self._img[key] = pygame.transform.smoothscale(
                self._img[name], size)

        return self._img[key]

    def _frame(self):
        """Fila y columna del cuadro que toca mostrar."""

        if self.state == "down":
            return 1, 0

        # presentandose o esperandote en el medio: siempre de frente
        if self.state in ("intro", "ready", "waiting"):
            walking = self.state == "intro" and self.walking_in
            if walking:              # de costado, caminando a la derecha
                return 3, int(self.time * 8) % 5

            return 1, 0

        # refugiado adentro: camina hacia el circulo y queda de frente
        if self.hide_from is not None:

            if self.hide_t >= HIDE_WALK:
                return 1, 0

            move = CENTER - self.hide_from

            if abs(move.x) > abs(move.y):
                row = 3 if move.x > 0 else 2
            else:
                row = 1 if move.y > 0 else 0

            return row, int(self.time * 8) % 5

        # saliendo del medio: mira hacia donde camina
        if self.out_from is not None:
            move = self.pos - self.out_from

            if move.length_squared() > 1:
                if abs(move.x) > abs(move.y):
                    row = 3 if move.x > 0 else 2
                else:
                    row = 1 if move.y > 0 else 0

                return row, int(self.time * 8) % 5

        look = CENTER - self.pos

        if abs(look.x) > abs(look.y):
            row = 3 if look.x > 0 else 2
        else:
            row = 1 if look.y > 0 else 0

        return row, int(self.time * 8) % 5

    def _sheet(self):

        return self._image("", (950, 856))

    def _staff_spot(self, row, col):
        """Busca en el dibujo la punta verde clara del cetro (0..1)."""

        key = (row, col)

        if key not in self._staffs:

            frame = self._sheet().subsurface((col * 190, row * 214, 190, 214))
            xs, ys = [], []

            for x in range(0, 190, 2):
                for y in range(0, 214, 2):
                    r, g, b, a = frame.get_at((x, y))

                    if a > 200 and g >= 95 and g - r >= 30 and g - b >= 15:
                        xs.append(x)
                        ys.append(y)

            self._staffs[key] = (
                ((min(xs) + max(xs)) / 2 / 190, (min(ys) + max(ys)) / 2 / 214)
                if xs else (0.82, 0.25))

        return self._staffs[key]

    def staff_pos(self):
        """Donde esta la punta del cetro, en el mundo."""

        fx, fy = self._staff_spot(*self._frame())
        width = HEIGHT * 190 / 214
        offset = pygame.Vector2((fx - 0.5) * width, (fy - 0.5) * HEIGHT)
        height = HEIGHT

        if self.tilt() > 0:
            turn = math.radians(self.tilt())
            height = (width * abs(math.sin(turn))
                      + HEIGHT * abs(math.cos(turn)))
            offset = offset.rotate(-self.tilt())

        return (self.pos + pygame.Vector2(0, 9 - height / 2 - self.height())
                + offset)

    def _glow_power(self):
        """Aparece en la entrada y se apaga al morir."""

        if self.state == "intro":
            return min(1.0, self.t / 0.6) if self.walking_in else 1.0

        return 1.0

    def _death_age(self):

        if self._death is None:
            return None

        age = (pygame.time.get_ticks() - self._death[0]) / 1000.0

        if age >= DEATH_FX_TIME:
            self._death = None
            return None

        return age

    def lit_rects(self):
        """Cuadrados que le sacan la oscuridad (ver PlayerLight.draw)."""

        age = self._death_age()

        if age is not None:
            rect = pygame.Rect(0, 0, 50, 50)
            rect.center = (round(self._death[1].x), round(self._death[1].y))
            return [(rect, 1.0 - age / DEATH_FX_TIME, 70)]

        if not self.present:
            return []

        power = self._glow_power()
        out = []

        for center, side, strength, feather in (
                (self.pos - (0, 8), BODY_LIGHT, 0.7, BODY_LIGHT * 0.42),
                (self.staff_pos(), STAFF_LIGHT, 0.9, STAFF_LIGHT * 0.42)):

            core = side - feather * 2
            rect = pygame.Rect(0, 0, core, core)
            rect.center = (round(center.x), round(center.y))
            out.append((rect, strength * power, feather))

        return out

    def _glow(self, screen, point, side, power):
        """Luz verde cuadrada: tiñe el piso y suma un brillo suave."""

        level = int(round(power * 10))

        if level <= 0:
            return

        side = max(8, int(side) // 4 * 4)
        key = (side, level)

        if key not in self._glows:

            if len(self._glows) > 80:
                self._glows.clear()

            k = level / 10
            n, steps = 128, 60
            tint = pygame.Surface((n, n))
            tint.fill((255, 255, 255))
            add = pygame.Surface((n, n))
            add.fill((0, 0, 0))

            # de afuera hacia adentro: arranca en cero, sin ningun borde
            for i in range(steps):
                u = (i + 1) / steps
                t = u * u * (3 - 2 * u) * k
                box = pygame.Rect(i, i, n - i * 2, n - i * 2)
                corner = int(box.w * LIGHT_ROUND)
                pygame.draw.rect(tint, [int(255 - (255 - c) * t)
                                        for c in GLOW_TINT], box,
                                 border_radius=corner)
                pygame.draw.rect(add, [int(c * t) for c in GLOW_ADD], box,
                                 border_radius=corner)

            self._glows[key] = tuple(
                pygame.transform.smoothscale(s, (side, side))
                for s in (tint, add))

        tint, add = self._glows[key]
        rect = tint.get_rect(center=point)
        screen.blit(tint, rect, special_flags=pygame.BLEND_RGB_MULT)
        screen.blit(add, rect, special_flags=pygame.BLEND_RGB_ADD)

    def draw(self, screen, camera):

        z = camera.zoom

        def at(p):
            return (int(p[0] * z - camera.x), int(p[1] * z - camera.y))

        age = self._death_age()

        if age is not None:
            fx.boom(screen, at(self._death[1]), self._death[2], z, age)

        if not self.present:
            return

        power = self._glow_power()
        beat = 1.0 + 0.04 * math.sin(self.time * 2.4)

        self._glow(screen, at(self.pos - (0, 8)), BODY_LIGHT * z * beat, power)

        arena = self.fighting and self.state not in ("intro", "ready")
        side = int(RADIUS * 2 * z)
        ring = self._image("_circulo", (side, side))

        if arena:
            screen.blit(ring, ring.get_rect(center=at(CENTER)))

        self._draw_blast(screen, at(CENTER), int(RADIUS * z))

        # ---- la cruz
        arm = self._image(
            "_cruz_brazo", (int(RADIUS * z), int(CROSS_HALF * 2.6 * z)))

        if self.state == "down" or self.state == "intro":
            arm = arm.copy()
            arm.set_alpha(70)

        elif self.flip_t < FLIP_WARN and int(self.time * 12) % 2:
            arm = arm.copy()
            arm.fill((160, 160, 160, 0), special_flags=pygame.BLEND_RGBA_ADD)

        for i in range(4 if arena else 0):

            angle = self.cross + i * math.pi / 2
            img = pygame.transform.rotate(arm, -math.degrees(angle))
            mid = CENTER + pygame.Vector2(RADIUS / 2, 0).rotate_rad(angle)
            screen.blit(img, img.get_rect(center=at(mid)))

        # ---- Ysmar
        sheet = self._sheet()
        row, col = self._frame()

        frame = sheet.subsurface((col * 190, row * 214, 190, 214))
        h = HEIGHT * z
        img = pygame.transform.smoothscale(
            frame, (int(h * 190 / 214), int(h)))

        if self.tilt() > 0:
            img = pygame.transform.rotate(img, self.tilt())

        if self.flash > 0:
            img = img.copy()
            img.fill((110, 110, 110, 0), special_flags=pygame.BLEND_RGBA_ADD)

        grow = 1.0

        if self.state == "intro":
            grow = self.t / 0.4 if self.walking_in else 1.0

        img.set_alpha(int(255 * max(0.0, min(1.0, grow))))
        shake = 0

        if self.state == "die":
            shake = math.sin(self.t * 80) * 3 * self.t / DIE_TIME

            if int(self.t * 16) % 2:
                img = img.copy()
                img.fill((60, 200, 90, 0), special_flags=pygame.BLEND_RGBA_ADD)

        if self.fall_from is not None:       # sombra mientras vuela
            x, y = at(self.pos + pygame.Vector2(0, 9))
            pygame.draw.ellipse(screen, (10, 16, 12),
                                (x - 8 * z, y - 2 * z, 16 * z, 5 * z))

        foot = at(self.pos + pygame.Vector2(shake, 9 - self.height()))
        screen.blit(img, img.get_rect(midbottom=foot))

        # el cetro brilla encima del dibujo (late mas al disparar)
        charge = 1.0

        if self.state == "fight" and self.cast_t < CAST_WARN:
            charge += 0.5 * (1.0 - self.cast_t / CAST_WARN)

        tip = at(self.staff_pos())
        size = STAFF_LIGHT * z * charge * (1.0 + 0.08 * math.sin(self.time * 5))
        self._glow(screen, tip, size, power)
        self._glow(screen, tip, size * 0.45, power)

        # brillo: esta por disparar
        if self.state == "fight" and self.cast_t < CAST_WARN:
            k = 1.0 - self.cast_t / CAST_WARN
            pygame.draw.circle(
                screen, (170, 255, 170), at(self.pos - (0, 28)),
                int((2 + 4 * k) * z), max(2, int(z)))

        if self.vulnerable:
            for i in range(3):
                a = self.time * 5 + i * math.tau / 3
                p = self.pos + (math.cos(a) * 12, -26 + math.sin(a) * 4)
                pygame.draw.circle(screen, (255, 220, 90), at(p), int(2 * z))

        # ---- los "+"
        if self.pluses:
            small = self._image(
                "_cruz_brazo", (int(PLUS_ARM * z), int(CROSS_HALF * 2.2 * z)))
            faded = self.state == "down" or self.plus_grace > 0
            small = small.copy()          # verde vivo: que no se confunda
            small.fill((20, 110, 45, 0), special_flags=pygame.BLEND_RGBA_ADD)

            for plus in self.pluses:

                for i in range(4):
                    angle = plus.angle + i * math.pi / 2
                    img = pygame.transform.rotate(small, -math.degrees(angle))

                    if faded:
                        img.set_alpha(70)

                    mid = plus.pos + pygame.Vector2(
                        PLUS_ARM / 2, 0).rotate_rad(angle)
                    screen.blit(img, img.get_rect(center=at(mid)))

        # ---- orbes
        size = int(ORB_R * 2.6 * z)

        for orb in self.orbs:

            img = self._image(
                "_orbe_oscuro" if orb.dark else "_orbe", (size, size))
            screen.blit(img, img.get_rect(center=at(orb.pos)))

        self._draw_magic(screen, at, z)

    def _draw_blast(self, screen, center, radius):
        """Verde que parpadea = va a explotar. Verde fuerte = lastima."""

        phase = self.phase

        if phase is None:
            return

        boom = phase.startswith("boom")

        if boom:
            alpha = 105
        else:
            # se va llenando y parpadea cada vez mas rapido
            k = self.step_t / self.steps[0][1]
            alpha = int(45 + 60 * k + 30 * math.sin(k * k * 40))

        size = screen.get_size()

        if self._layer is None or self._layer.get_size() != size:
            self._layer = pygame.Surface(size, pygame.SRCALPHA)

        color = (50, 235, 110, alpha)

        if phase in ("salir", "boom_adentro"):
            self._layer.fill((0, 0, 0, 0))
            pygame.draw.circle(self._layer, color, center, radius)
        else:
            self._layer.fill(color)
            pygame.draw.circle(self._layer, (0, 0, 0, 0), center, radius)

        screen.blit(self._layer, (0, 0))
        pygame.draw.circle(screen, (200, 255, 215), center, radius, 3)

    def draw_bar(self, screen):

        if self.state == "waiting" and self.near:
            text = f"{controls.label('use')} - Enfrentar a Ysmar"
            font = load_font(34)
            spot = (screen.get_width() // 2, int(screen.get_height() * 0.72))

            for color, shift in (((8, 40, 18), 3), ((200, 255, 215), 0)):
                img = font.render(text, True, color)
                screen.blit(img, img.get_rect(
                    center=(spot[0] + shift, spot[1] + shift)))

        if not self.fighting or self.state in ("intro", "ready"):
            return

        draw_bar(screen, self)