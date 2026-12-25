"""Ysmar, el Cereo verde: mini jefe de mision (sala central del mapa 1).

Un circulo rojo te encierra y una cruz verde gira sin parar alrededor del
reloj. Ysmar camina por fuera y te dispara apuntando adonde vas a estar.

  orbe verde   le pegas y vuelve hacia el (la unica forma de alcanzarlo)
  orbe oscuro  no se puede devolver: esquivalo
  3 devueltos  cae dentro del circulo, la cruz se frena y le pegas de cerca

La cruz cambia de sentido cada tanto: antes parpadea en blanco.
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

from core.audio_manager import audio
from world.miniboss import _Hittable, _touch, draw_bar
from world.reloj_cera import CLOCK_CENTER

DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "combate"

CENTER = pygame.Vector2(CLOCK_CENTER)
RADIUS = 88              # circulo rojo del que no sales
ORBIT = 110              # por donde camina Ysmar (a los costados)
ORBIT_Y = 96             # arriba y abajo, para que no salga de la pantalla

# ---- numeros para ajustar ------------------------------------------------
HP = 70                  # igual que los gemelos slime
REFLECT_DAMAGE = 5       # cada orbe devuelto que le llega
NEEDED = 3               # orbes devueltos para tirarlo
DOWN_TIME = 4.0

CROSS_SPEED = 0.7        # radianes por segundo (tu corres mas rapido)
CROSS_HALF = 4           # medio grosor de cada brazo
FLIP_EVERY = (6.0, 9.0)  # cada cuanto cambia de sentido
FLIP_WARN = 0.9

ORB_SPEED = 78.0
REFLECT_SPEED = 200.0
ORB_R = 6
CAST_WARN = 0.65         # brilla antes de disparar
CAST_EVERY = 2.0

TRIGGER_R = 55           # acercarte al reloj empieza la pelea
INTRO_TIME = 2.0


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


class Ysmar(_Hittable):

    boss_name = "YSMAR, EL CEREO VERDE"
    bar_color = (150, 235, 150)
    codex_key = None
    is_boss = True
    contact_damage = False
    fixed = True

    def __init__(self):

        self.pos = pygame.Vector2(CENTER.x, CENTER.y - ORBIT)
        self.rect = pygame.Rect(0, 0, 20, 30)
        self._img = {}
        self.reset()

    @staticmethod
    def _orbit(angle):

        return CENTER + pygame.Vector2(
            math.cos(angle) * ORBIT, math.sin(angle) * ORBIT_Y)

    def reset(self):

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

    @property
    def fighting(self):

        return self.state not in ("idle", "done")

    @property
    def vulnerable(self):

        return self.state == "down"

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

        self._hurt(amount)

    def _hurt(self, amount):

        if self.state in ("die", "done", "idle"):
            return

        self.hp = max(0, self.hp - amount)
        self.flash = 0.12

        if self.hp <= 0:
            self.orbs = []
            self._go("die")
            audio.play("door_break")

    def _go(self, state):

        self.state = state
        self.t = 0.0

    def _sync(self):

        self.rect.center = (round(self.pos.x), round(self.pos.y - 6))

    def start(self):

        self.reset()
        self.pos = self._orbit(-math.pi / 2)
        self._sync()
        self._go("intro")
        audio.play("door_break")

    def arms(self):
        """Puntas de los cuatro brazos de la cruz."""

        return [
            CENTER + pygame.Vector2(RADIUS, 0).rotate_rad(
                self.cross + i * math.pi / 2)
            for i in range(4)
        ]

    # ---- logica ------------------------------------------------------------
    def keep_inside(self, player):
        """El circulo rojo no te deja salir."""

        away = pygame.Vector2(player.rect.center) - CENTER

        if away.length() > RADIUS - 7:
            away.scale_to_length(RADIUS - 7)
            player.rect.center = (
                round(CENTER.x + away.x), round(CENTER.y + away.y))
            player.kb_vel = pygame.Vector2()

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
        direction = self.aim(self.pos, player, velocity)
        angry = self.hp <= self.max_hp / 2

        # cada tercer disparo es un abanico: solo el del medio se devuelve
        if self.shots % 3 == 0:
            spread = ((-26, True), (0, False), (26, True))

        else:
            spread = ((0, angry and self.shots % 4 == 0),)

        for turn, dark in spread:
            self.orbs.append(Orb(
                self, self.pos + direction * 12,
                direction.rotate(turn) * ORB_SPEED, dark))

        audio.play("shot")

    def update(self, dt, player, body, velocity):
        """Devuelve el punto que te golpeo, o None."""

        self.time += dt
        self.t += dt
        self.flash = max(0.0, self.flash - dt)

        if self.state == "intro":

            if self.t >= INTRO_TIME:
                self._go("fight")

            return None

        if self.state == "die":

            if self.t >= 1.2:
                self.dead = True
                self._go("done")

            return None

        hurt = None

        if self.state == "fight":
            hurt = self._fight(dt, player, body, velocity)

        elif self.state == "down" and self.t >= DOWN_TIME:
            # vuelve a salir del circulo
            self.pos = self._orbit(self.angle)
            self.cast_t = CAST_EVERY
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

        return hurt

    def _fall(self, player):
        """Cae adentro, del lado contrario a ti."""

        away = CENTER - player

        if not away.length_squared():
            away = pygame.Vector2(1, 0)

        self.pos = CENTER + away.normalize() * RADIUS * 0.55
        self.orbs = []
        self.reflected = 0
        self._go("down")
        audio.play("door_hit")

    def _fight(self, dt, player, body, velocity):

        angry = self.hp <= self.max_hp / 2

        # camina por fuera, sin quedarse quieto
        self.angle += dt * 0.5 * self.direction * -1
        spot = self._orbit(self.angle)
        self.facing = 1 if player.x > spot.x else -1
        self.pos = spot

        self.flip_t -= dt

        if self.flip_t <= 0:
            self.direction *= -1
            self.flip_t = random.uniform(*FLIP_EVERY)

        # un instante antes de girar al reves la cruz se frena
        slow = 0.25 if self.flip_t < FLIP_WARN else 1.0
        speed = CROSS_SPEED * (1.2 if angry else 1.0)
        self.cross += speed * slow * self.direction * dt

        self.cast_t -= dt

        if self.cast_t <= 0:
            self._cast(player, velocity)
            self.cast_t = CAST_EVERY * (0.75 if angry else 1.0)

        for tip in self.arms():

            if body.inflate(CROSS_HALF, CROSS_HALF).clipline(CENTER, tip):
                return pygame.Vector2(CENTER)

        return None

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

    def draw(self, screen, camera):

        if not self.fighting:
            return

        z = camera.zoom

        def at(p):
            return (int(p[0] * z - camera.x), int(p[1] * z - camera.y))

        side = int(RADIUS * 2 * z)
        ring = self._image("_circulo", (side, side))
        screen.blit(ring, ring.get_rect(center=at(CENTER)))

        # ---- la cruz
        arm = self._image(
            "_cruz_brazo", (int(RADIUS * z), int(CROSS_HALF * 2.6 * z)))

        if self.state == "down" or self.state == "intro":
            arm = arm.copy()
            arm.set_alpha(70)

        elif self.flip_t < FLIP_WARN and int(self.time * 12) % 2:
            arm = arm.copy()
            arm.fill((160, 160, 160, 0), special_flags=pygame.BLEND_RGBA_ADD)

        for i in range(4):

            angle = self.cross + i * math.pi / 2
            img = pygame.transform.rotate(arm, -math.degrees(angle))
            mid = CENTER + pygame.Vector2(RADIUS / 2, 0).rotate_rad(angle)
            screen.blit(img, img.get_rect(center=at(mid)))

        # ---- Ysmar
        sheet = self._image("", (950, 856))

        if self.state == "down":
            row, col = 1, 0

        else:
            look = CENTER - self.pos

            if abs(look.x) > abs(look.y):
                row = 3 if look.x > 0 else 2
            else:
                row = 1 if look.y > 0 else 0

            col = int(self.time * 8) % 5

        frame = sheet.subsurface((col * 190, row * 214, 190, 214))
        h = 34 * z
        img = pygame.transform.smoothscale(
            frame, (int(h * 190 / 214), int(h)))

        if self.state == "down":
            img = pygame.transform.rotate(img, 80)

        if self.flash > 0:
            img = img.copy()
            img.fill((110, 110, 110, 0), special_flags=pygame.BLEND_RGBA_ADD)

        grow = 1.0

        if self.state == "intro":
            grow = self.t / INTRO_TIME

        elif self.state == "die":
            grow = 1.0 - self.t / 1.2

        img.set_alpha(int(255 * max(0.0, min(1.0, grow))))
        foot = at(self.pos + pygame.Vector2(0, 9))
        screen.blit(img, img.get_rect(midbottom=foot))

        # brillo: esta por disparar
        if self.state == "fight" and self.cast_t < CAST_WARN:
            k = 1.0 - self.cast_t / CAST_WARN
            pygame.draw.circle(
                screen, (170, 255, 170), at(self.pos - (0, 28)),
                int((2 + 4 * k) * z), max(2, int(z)))

        if self.state == "down":
            for i in range(3):
                a = self.time * 5 + i * math.tau / 3
                p = self.pos + (math.cos(a) * 12, -26 + math.sin(a) * 4)
                pygame.draw.circle(screen, (255, 220, 90), at(p), int(2 * z))

        # ---- orbes
        size = int(ORB_R * 2.6 * z)

        for orb in self.orbs:

            img = self._image(
                "_orbe_oscuro" if orb.dark else "_orbe", (size, size))
            screen.blit(img, img.get_rect(center=at(orb.pos)))

    def draw_bar(self, screen):

        if self.fighting:
            draw_bar(screen, self)