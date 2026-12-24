"""Mini jefe de la zona 1: Old Grimstump, el tronco cansado.

Sale entre la oleada 4 y la 5. Su bucle:

  sale del piso -> avisa bostezando -> ESCUDO (sus dos manos giran) y tira
  2 bolas -> se cansa (le puedes pegar) -> tira un palo que rebota -> se
  esconde y sale en otro lugar -> otra vez.

Las bolas y los palos no desaparecen hasta que lo derrotes. No tocan sus manos solas:
tienes que pegarle a una bola para mandarla contra una mano; eso rompe el
escudo. No tiene fase 2.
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

NAME = "OLD GRIMSTUMP"

# ---- animaciones: assets/maps/combate/grimstump_<nombre>.png -------------
# Son tiras horizontales: puedes reemplazarlas por las tuyas (mismo tamaño de
# cuadro; la cantidad de cuadros se calcula sola por el ancho).
FRAME = (200, 290)       # tamaño de cada cuadro del tronco
ANIMS = ("salir", "bostezo", "ojos", "escudo", "cansado", "escupir", "muerte")
SMALL = {"mano": 48, "bola": 40}
DIE_TIME = 1.4
EYES_TIME = 1.6          # lo que dura la animacion de tirar las bolas
# puntos del dibujo (en el mundo, respecto del centro del jefe)
EYES = ((-5.4, -17.4), (4.9, -16.9))
MOUTH = (-1.5, -5.6)

# ---- numeros para ajustar ------------------------------------------------
HP = 36                  # golpes (o daño de fuego) para vencerlo
HEIGHT = 66              # alto del tronco en el mundo (px)

RISE_TIME = 2.2          # sale del piso
WARN_TIME = 2.4          # aviso "vete..." antes de empezar
SHIELD_TIME = 14.0       # si no le rompes el escudo, se cansa solo
TIRED_TIME = 5.0         # le puedes pegar
BROKEN_TIME = 7.0        # le puedes pegar (si le rompiste el escudo)
WINDUP_TIME = 1.0        # prepara el palo
AFTER_STICK = 1.5        # espera antes de esconderse
HIDE_TIME = 1.4          # se hunde
GONE_TIME = 1.4          # bajo tierra (se ve donde va a salir)

HAND_R = 8               # radio de cada mano
HAND_ORBIT = 38          # distancia de las manos al tronco
HAND_SPIN = 2.4          # vueltas de las manos (radianes/s)

BALL_R = 6
BALL_SPEED = 70.0
HOT_SPEED = 190.0        # bola despues de que le pegas
HOT_TIME = 1.6
BALLS_PER_CYCLE = 2
MAX_BALLS = 10

STICK_LEN = 54
STICK_SPEED = 95.0
MAX_STICKS = 5           # los palos no desaparecen, como las bolas

# fraccion de la luz que quita cada cosa
BODY_DAMAGE = 0.12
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

    def update(self, dt, solid, player):

        self.player = pygame.Vector2(player)
        self.hit_cd = max(0.0, self.hit_cd - dt)
        self.spin += dt * (14 if self.hot > 0 else 5)

        if self.hot > 0:

            self.hot -= dt

            if self.hot <= 0:
                self.velocity.scale_to_length(BALL_SPEED)

        _bounce(self.pos, self.velocity, BALL_R, dt, solid)
        self.rect.center = (round(self.pos.x), round(self.pos.y))


def _bounce(pos, velocity, radius, dt, solid):
    """Mueve y rebota contra las paredes, un eje por vez."""

    for axis in (0, 1):

        step = velocity[axis] * dt
        probe = pygame.Vector2(pos)
        probe[axis] += step + math.copysign(radius, step)

        if solid(probe):
            velocity[axis] = -velocity[axis]

        else:
            pos[axis] += step


class TreeMiniBoss(_Hittable):

    is_boss = True
    contact_damage = False
    fixed = False
    codex_key = None
    touch_cd = 0.0
    boss_name = NAME

    def __init__(self, room):

        self.room = room.copy()
        self.hp = self.max_hp = HP
        self.balls = []
        self.sticks = []
        self.hand_angle = 0.0
        self.t = 0.0
        self.time = 0.0
        self.state = "rise"
        self.thrown = False
        self.tired_for = TIRED_TIME
        self.message = None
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
    def vulnerable(self):

        return self.state in ("tired", "windup", "throw")

    @property
    def shielded(self):

        return self.state == "shield"

    def hit_targets(self):

        out = list(self.balls)

        if self.vulnerable:
            out.append(self)

        return out

    def lights(self):

        if self.state == "gone":
            return []

        return [(self.pos.x, self.pos.y, 90)]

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

        if self.hp <= 0:
            self.hp = 0
            self.balls = []
            self.sticks = []
            self._go("die")

    # ---- logica ----------------------------------------------------------
    def _sync(self):

        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def _go(self, state):

        self.state = state
        self.t = 0.0
        self.thrown = False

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
            self._ready = True
            self.pos = self._new_spot(solid, player)
            self._sync()
            audio.play("door_break")

        self.time += dt
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        self.message = None

        spin = HAND_SPIN if self.shielded else 0.5
        self.hand_angle += spin * dt

        state = self.state

        if state == "die":

            if self.t >= DIE_TIME:
                self.dead = True

            return None

        if state == "rise" and self.t >= RISE_TIME:
            self._go("warn")

        elif state == "warn" and self.t >= WARN_TIME:
            self._go("shield")

        elif state == "shield":

            if not self.thrown and self.t >= 1.2:

                self.thrown = True
                aim = player - self.pos
                base = math.atan2(aim.y, aim.x)

                for i, off in enumerate((0.7, -0.7)[:BALLS_PER_CYCLE]):

                    if len(self.balls) < MAX_BALLS:

                        d = (math.cos(base + off), math.sin(base + off))
                        start = self.pos + EYES[i]

                        if solid(start):
                            start = pygame.Vector2(self.pos)

                        self.balls.append(Ball(start, d))

                audio.play("shot")

            if self.t >= SHIELD_TIME:
                self.tired_for = TIRED_TIME
                self._go("tired")

        elif state == "tired" and self.t >= self.tired_for:
            self._go("windup")

        elif state == "windup" and self.t >= WINDUP_TIME:

            aim = player - self.pos

            if aim.length_squared() < 0.01:
                aim = pygame.Vector2(1, 0)

            if len(self.sticks) < MAX_STICKS:

                self.sticks.append({
                    "pos": (
                        pygame.Vector2(self.pos) if solid(self.pos + MOUTH)
                        else self.pos + MOUTH
                    ),
                    "vel": aim.normalize() * STICK_SPEED,
                    "angle": 0.0,
                })

            audio.play("shot")
            self._go("throw")

        elif state == "throw" and self.t >= AFTER_STICK:
            self._go("hide")

        elif state == "hide" and self.t >= HIDE_TIME:
            self.next_pos = self._new_spot(solid, player)
            self._go("gone")

        elif state == "gone" and self.t >= GONE_TIME:
            self.pos = pygame.Vector2(self.next_pos)
            self._sync()
            audio.play("door_hit")
            self._go("rise_again")

        elif state == "rise_again" and self.t >= HIDE_TIME:
            self._go("shield")

        return self._attacks(dt, body, solid, player)

    def _attacks(self, dt, body, solid, player):

        hurt = None

        for ball in self.balls:

            ball.update(dt, solid, player)

            if ball.hot > 0:

                # solo una bola que golpeaste choca con las manos
                if self.shielded and any(
                    ball.pos.distance_to(h) <= HAND_R + BALL_R + 2
                    for h in self.hands()
                ):
                    ball.hot = 0.0
                    ball.velocity.scale_to_length(BALL_SPEED)
                    ball.velocity *= -1
                    self.tired_for = BROKEN_TIME
                    self._go("tired")
                    audio.play("door_break")

            elif body.clipline(ball.pos, ball.pos) or _touch(
                body, ball.pos, BALL_R
            ):
                hurt = (BALL_DAMAGE, ball.pos)

        for stick in self.sticks:

            stick["angle"] += dt * 7.0
            _bounce(stick["pos"], stick["vel"], 8, dt, solid)

            half = pygame.Vector2(STICK_LEN / 2, 0).rotate_rad(stick["angle"])

            if body.inflate(8, 8).clipline(
                stick["pos"] - half, stick["pos"] + half
            ):
                hurt = (STICK_DAMAGE, stick["pos"])

        under = self.state in ("rise", "rise_again") and self._emerge() <= 0

        if not under and self.state not in ("gone", "hide"):

            if self.shielded and any(
                _touch(body, h, HAND_R) for h in self.hands()
            ):
                hurt = (BODY_DAMAGE, self.pos)

            if self.rect.colliderect(body):
                hurt = (BODY_DAMAGE, self.pos)

        return hurt

    # ---- dibujo ----------------------------------------------------------
    def _ground_k(self):
        """(progreso 0-1, hundiendose) mientras sale o se mete."""

        if self.state == "rise":
            return min(1.0, self.t / RISE_TIME), False

        if self.state == "rise_again":
            return min(1.0, self.t / HIDE_TIME), False

        if self.state == "hide":
            return min(1.0, self.t / HIDE_TIME), True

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
            return once("salir", t / RISE_TIME)

        if self.state == "rise_again":
            return once("salir", t / HIDE_TIME)

        if self.state == "hide":
            return once("salir", 1.0 - t / HIDE_TIME)

        if self.state == "warn":
            return once("bostezo", t / WARN_TIME)

        if self.state == "shield":

            if t < EYES_TIME:
                return once("ojos", t / EYES_TIME)

            return loop("escudo", 6)

        if self.state == "windup":
            return once("escupir", t / WINDUP_TIME, 0, half)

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
                self._draw_ball(screen, at(ball.pos), ball, z)

            for stick in self.sticks:
                self._draw_stick(screen, stick, at, z)

        if self.state == "gone":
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

        if self.state not in ("rise", "rise_again", "hide", "die"):
            self._draw_hands(screen, at, z)

        things()

        if self.vulnerable:

            for i in range(3):
                a = self.time * 3 + i * math.tau / 3
                p = (cx + math.cos(a) * 16 * z, cy - 40 * z + math.sin(a) * 4 * z)
                pygame.draw.circle(screen, (255, 230, 120), p, max(2, int(2 * z)))

        if self.state == "warn":
            self._bubble(screen, cx, cy - int(44 * z), z)

    def _bubble(self, screen, x, y, z):

        font = pygame.font.Font(None, 30)
        text = font.render(
            "Uuaah... vete... tengo mucho sueño...", True, (40, 25, 15)
        )
        box = text.get_rect(midbottom=(x, y - int(6 * z))).inflate(20, 12)
        box.clamp_ip(screen.get_rect())

        pygame.draw.rect(screen, (240, 228, 200), box, border_radius=10)
        pygame.draw.rect(screen, (60, 38, 24), box, 3, border_radius=10)
        screen.blit(text, text.get_rect(center=box.center))

    def _dust(self, screen, center, z, warn=False):

        x, y = center

        if warn:

            grow = min(1.0, self.t / GONE_TIME)
            r = (10 + 17 * grow) * z
            y += 26 * z
            jig = math.sin(self.time * 30) * z

            pygame.draw.ellipse(
                screen, (34, 46, 34),
                (x - r, y - r * 0.32, r * 2, r * 0.8)
            )
            pygame.draw.ellipse(
                screen, (78, 102, 74),
                (x - r * 0.85 + jig, y - r * 0.45 * grow, r * 1.7, r * 0.55)
            )
            pygame.draw.ellipse(
                screen, (230, 90, 60),
                (x - r * 1.3, y - r * 0.55, r * 2.6, r * 1.1),
                max(2, int(z))
            )

        for i in range(7):

            k = (self.time * 1.6 + i / 7) % 1.0
            px = x + math.cos(i * 2.4) * (10 + 16 * k) * z
            py = y - k * 12 * z

            pygame.draw.circle(
                screen, (150, 120, 90), (px, py),
                max(1, int(4 * z * (1 - k)))
            )

    def _draw_hands(self, screen, at, z):

        if self.shielded:

            r = int((HAND_ORBIT + HAND_R) * z)
            pulse = 0.5 + 0.5 * math.sin(self.time * 7)

            layer = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
            c = (r + 4, r + 4)

            pygame.draw.circle(layer, (190, 140, 80, int(30 + 25 * pulse)), c, r)
            pygame.draw.circle(layer, (240, 200, 120, 200), c, r, 3)

            screen.blit(layer, layer.get_rect(center=at(self.pos)))

        for i, hand in enumerate(self.hands()):

            # estela del giro
            if self.shielded:

                for k in range(1, 6):

                    a = self.hand_angle + math.pi * i - k * 0.16
                    p = self.pos + pygame.Vector2(HAND_ORBIT, 0).rotate_rad(a)

                    pygame.draw.circle(
                        screen, (150, 105, 66), at(p),
                        max(1, int(HAND_R * z * (1 - k / 7)))
                    )

            side = int(HAND_R * z) * 2 + 2
            n = int(self.time * (12 if self.shielded else 4)) % 4
            img = self._sized("mano", n, side, side)

            screen.blit(img, img.get_rect(center=at(hand)))

    def _draw_ball(self, screen, p, ball, z):

        r = int(BALL_R * z)

        if ball.hot > 0:

            tail = ball.velocity.normalize() * -5 * z

            for k in range(4, 0, -1):
                pygame.draw.circle(
                    screen, (255, 130 + 25 * k, 60),
                    (p[0] + tail.x * k, p[1] + tail.y * k),
                    max(1, r - k * 2)
                )

        side = r * 2 + 2
        img = self._sized("bola", int(ball.spin * 2) % 4, side, side)

        screen.blit(img, img.get_rect(center=p))

        if ball.hot > 0:
            pygame.draw.circle(screen, (255, 200, 90), p, r + 2, max(2, int(z)))

    def _draw_stick(self, screen, stick, at, z):

        width = int((STICK_LEN + 6) * z)
        img = self._sized("palo", 0, width, width * 48 // 216)
        img = pygame.transform.rotate(img, -math.degrees(stick["angle"]))

        screen.blit(img, img.get_rect(center=at(stick["pos"])))


def _touch(body, center, radius):

    x = max(body.left, min(center[0], body.right))
    y = max(body.top, min(center[1], body.bottom))

    return (x - center[0]) ** 2 + (y - center[1]) ** 2 <= radius * radius