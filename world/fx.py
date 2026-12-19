import math
import random

import pygame

from core.fonts import load_font
from core.accessibility import flash_level

_GLOW_STEPS = (3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96)

COIN_COLORS = {
    1: (255, 215, 90),
    5: (110, 190, 255),
    10: (255, 105, 90),
}

# particulas de la sombra rota: negro tinta con un borde violeta claro para
# que se vean tambien sobre el piso oscuro
INK = (12, 9, 16)
INK_RIM = (96, 84, 124)


def _step(radius):
    for s in _GLOW_STEPS:
        if radius <= s:
            return s
    return _GLOW_STEPS[-1]


class FxManager:

    def __init__(self):

        self.particles = []
        self.chips = []
        self.rings = []
        self.popups = []
        self.pulses = []
        self.queue = []

        self.hitstop = 0.0
        self.hurt_t = 0.0

        self.flash_t = 0.0
        self.flash_dur = 0.0
        self.flash_color = (255, 220, 160)

        self.shake_t = 0.0
        self.shake_dur = 0.0
        self.shake_amp = 0.0

        self.title = None
        self.vignette_t = 0.0

        self._glow_cache = {}
        self._ring_cache = {}
        self._fonts = {}
        self._emit_acc = {}
        self._yshield_cache = {}
        self._chip_cache = {}
        self._yblock_cd = 0.0
        self._yblock_text_cd = 0.0


    def _font(self, size):

        font = self._fonts.get(size)

        if font is None:
            font = load_font(size)
            self._fonts[size] = font

        return font

    def glow_sprite(self, radius, color):

        radius = _step(max(2, int(radius)))
        key = (radius, color)

        spr = self._glow_cache.get(key)

        if spr is None:

            size = radius * 2
            spr = pygame.Surface((size, size))
            spr.fill((0, 0, 0))

            for r in range(radius, 0, -1):

                t = 1.0 - r / radius
                k = t * t

                pygame.draw.circle(
                    spr,
                    (int(color[0] * k), int(color[1] * k), int(color[2] * k)),
                    (radius, radius), r
                )

            self._glow_cache[key] = spr

        return spr

    def _ring_sprite(self, radius, color):

        radius = max(8, int(round(radius / 8)) * 8)
        key = (radius, color)

        spr = self._ring_cache.get(key)

        if spr is None:

            if len(self._ring_cache) > 40:
                self._ring_cache.clear()

            pad = 14
            size = radius * 2 + pad * 2
            c = size // 2

            spr = pygame.Surface((size, size), pygame.SRCALPHA)

            band = int(min(radius * 0.35, 46))

            for k in range(band, 0, -1):

                a = int(70 * (1 - k / band) ** 2)

                pygame.draw.circle(
                    spr, (*color, a), (c, c), radius - k + 1, 2
                )

            for k in range(1, pad):

                a = int(150 * (1 - k / pad) ** 2)

                pygame.draw.circle(
                    spr, (*color, a), (c, c), radius + k, 2
                )

            pygame.draw.circle(spr, (*color, 235), (c, c), radius, 3)

            white = tuple(min(255, v + 90) for v in color)
            pygame.draw.circle(spr, (*white, 200), (c, c), radius, 1)

            self._ring_cache[key] = spr

        return spr


    def _spark(self, x, y, angle, speed, life, color, size=2.0, drag=3.0,
               grav=0.0, delay=0.0, streak=False):

        self.particles.append({
            "x": x, "y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": life, "max": life,
            "color": color, "size": size,
            "drag": drag, "grav": grav,
            "delay": delay, "streak": streak,
        })

        if len(self.particles) > 700:
            del self.particles[:100]

    def _ring(self, x, y, r0, r1, dur, color, width=3, delay=0.0):

        self.rings.append({
            "x": x, "y": y, "r0": r0, "r1": r1,
            "t": -delay, "dur": dur, "color": color, "width": width,
        })

    PALETTES = {
        "normal": ((255, 190, 80), (255, 245, 220), (255, 120, 40)),
        "torch": ((255, 165, 55), (255, 250, 225), (255, 95, 30)),
        "fury": ((255, 100, 45), (255, 225, 160), (225, 45, 30)),
        "heavy": ((110, 185, 255), (235, 248, 255), (40, 110, 255)),
    }

    def _embers(self, x, y, count, color, speed=(25, 70), life=(0.5, 1.0),
                lift=60, size=(1.6, 2.6), spread=0.9):

        for _ in range(count):

            self._spark(
                x + random.uniform(-3, 3), y + random.uniform(-2, 2),
                -math.pi / 2 + random.uniform(-spread, spread),
                random.uniform(*speed), random.uniform(*life),
                color, size=random.uniform(*size), drag=1.5, grav=-lift,
            )

    def hit(self, x, y, angle=None, heavy=False, color=None, fury=False,
            light=None, fire=False):

        torch = light == "antorcha" and not fire

        if heavy:
            kind = "heavy"
        elif fury:
            kind = "fury"
        elif torch:
            kind = "torch"
        else:
            kind = "normal"

        base_color, core, hot = self.PALETTES[kind]

        if color is None:
            color = base_color

        base = angle if angle is not None else random.uniform(0, math.tau)

        power = 1.6 if heavy else (1.25 if torch else 1.0)

        n = 17 if fury else int(14 * power)

        spread = math.pi * (1.6 if fire else (1.3 if heavy else 0.85))

        for _ in range(n):

            a = base + random.uniform(-spread / 2, spread / 2)
            sp = random.uniform(90, 300 if heavy else 240)

            self._spark(
                x, y, a, sp, random.uniform(0.2, 0.5),
                random.choice((color, core, hot)),
                size=random.uniform(1.5, 3.2), drag=3.2, streak=True,
            )

        for _ in range(5 if fury else (7 if heavy else 4)):

            a = base + random.uniform(-0.6, 0.6)

            self._spark(
                x, y, a, random.uniform(260, 430), 0.16,
                core, size=2.4, drag=6.0, streak=True,
            )

        if not fire:

            lines = 2 if heavy else 1

            for i in range(lines):

                tilt = (i - (lines - 1) / 2) * 0.9

                for sign in (-1, 1):

                    self._spark(
                        x, y, base + math.pi / 2 * sign + tilt,
                        random.uniform(330, 440), 0.13,
                        core, size=2.8, drag=5.0, streak=True,
                    )

        if heavy:

            for i in range(8):

                self._spark(
                    x, y, math.tau * i / 8 + random.uniform(-0.1, 0.1),
                    random.uniform(260, 340), 0.2,
                    core, size=2.2, drag=7.0, streak=True,
                )

        for _ in range(2 if fury else (6 if heavy else 3)):

            a = base + random.uniform(-1.4, 1.4)

            self._spark(
                x, y, a, random.uniform(40, 120), random.uniform(0.35, 0.7),
                hot, size=random.uniform(1.8, 3.0), drag=2.0, grav=260,
            )

        if fury:
            self._embers(x, y, 8, hot, speed=(30, 90), life=(0.4, 0.8), lift=90)
        elif heavy:
            self._embers(x, y, 7, color, lift=40, size=(1.4, 2.4))
        elif torch:
            self._embers(x, y, 5, hot)
        else:
            self._embers(x, y, 2, hot, life=(0.35, 0.7))

        self._spark(x, y, 0, 0, 0.16, core, size=26 if heavy else (18 if torch else 15), drag=0)
        self._spark(x, y, 0, 0, 0.30, color, size=34 if heavy else (24 if torch else 20), drag=0)

        if fury:
            self._spark(x, y, 0, 0, 0.22, hot, size=30, drag=0)

        self._ring(x, y, 3, 32 if heavy else (24 if torch else 20), 0.26, core, 3)

        self._ring(x, y, 2, 50 if heavy else (36 if torch else 30), 0.38, color, 2, delay=0.04)

        if heavy:
            self._ring(x, y, 2, 66, 0.46, hot, 2, delay=0.09)

        if fury:
            self._ring(x, y, 2, 44, 0.34, hot, 2, delay=0.07)

        if fury:
            return

        self.hitstop = max(self.hitstop, 0.085 if heavy else 0.04)

        self.shake(5.0 if heavy else 2.0, 0.2 if heavy else 0.11)

    def swing_sparks(self, x, y, angle, heavy=False, fury=False, light=None):

        torch = light == "antorcha"

        if heavy:
            colors = self.PALETTES["heavy"][:2]
        elif fury:
            colors = ((255, 110, 45), (255, 210, 120))
        elif torch:
            colors = ((255, 160, 50), (255, 245, 200))
        else:
            colors = ((255, 195, 100), (255, 245, 210))

        for _ in range(1 if fury else (3 if (heavy or torch) else 2)):

            a = angle - math.pi / 2 + random.uniform(-0.9, 0.9)

            self._spark(
                x, y, a, random.uniform(25, 90), random.uniform(0.18, 0.4),
                random.choice(colors), size=random.uniform(1.4, 2.6),
                drag=3.0, streak=True,
            )

        if (fury or torch or heavy) and random.random() < 0.55:

            self._embers(
                x, y, 1, colors[0], speed=(20, 55), life=(0.4, 0.8),
                lift=70, size=(1.4, 2.2), spread=0.6,
            )

    def fire_trail(self, x, y, angle, heavy=False, fury=False):

        if heavy:
            colors = self.PALETTES["heavy"]
        elif fury:
            colors = self.PALETTES["fury"]
        else:
            colors = self.PALETTES["torch"]

        back = angle + math.pi

        for _ in range(2 if heavy else 1):

            self._spark(
                x, y, back + random.uniform(-0.5, 0.5),
                random.uniform(10, 45), random.uniform(0.14, 0.3),
                random.choice(colors), size=random.uniform(1.6, 2.8),
                drag=3.0,
            )

        if random.random() < 0.5:

            self._embers(
                x, y, 1, colors[0], speed=(10, 30), life=(0.3, 0.6),
                lift=40, size=(1.4, 2.0), spread=0.7,
            )

    def fire_burst(self, x, y, heavy=False):

        color, core, hot = self.PALETTES["heavy" if heavy else "torch"]

        for _ in range(22 if heavy else 14):

            self._spark(
                x, y, random.uniform(0, math.tau), random.uniform(90, 260),
                random.uniform(0.2, 0.45), random.choice((color, core, hot)),
                size=random.uniform(1.5, 3.0), drag=3.4, streak=True,
            )

        self._embers(x, y, 8 if heavy else 5, hot, lift=50)

        self._spark(x, y, 0, 0, 0.18, core, size=24 if heavy else 16, drag=0)
        self._spark(x, y, 0, 0, 0.32, color, size=34 if heavy else 24, drag=0)

        self._ring(x, y, 3, 34 if heavy else 22, 0.26, core, 3)
        self._ring(x, y, 2, 54 if heavy else 36, 0.4, color, 2, delay=0.04)

    def poof(self, x, y):
        """Efecto suave cuando un item del piso se esfuma."""

        for _ in range(10):

            self._spark(
                x + random.uniform(-4, 4), y + random.uniform(-3, 3),
                -math.pi / 2 + random.uniform(-1.2, 1.2),
                random.uniform(15, 55), random.uniform(0.4, 0.8),
                random.choice(((200, 220, 255), (235, 242, 255))),
                size=random.uniform(1.4, 2.6), drag=2.2, grav=-35,
            )

        self._spark(x, y, 0, 0, 0.3, (225, 236, 255), size=16, drag=0)

        self._ring(x, y, 2, 18, 0.35, (200, 220, 255), 2)

    def muzzle(self, x, y, angle, heavy=False):

        color, core, hot = self.PALETTES["heavy" if heavy else "torch"]

        for _ in range(8 if heavy else 5):

            self._spark(
                x, y, angle + random.uniform(-0.45, 0.45),
                random.uniform(120, 260), random.uniform(0.12, 0.22),
                random.choice((color, core, hot)),
                size=random.uniform(1.4, 2.6), drag=5.0, streak=True,
            )

        self._spark(x, y, 0, 0, 0.1, core, size=14 if heavy else 10, drag=0)

    def player_hurt(self, x, y):

        self.hurt_t = 0.45
        self.shake(3.0, 0.18)

        for _ in range(10):

            self._spark(
                x, y - 4, random.uniform(0, math.tau),
                random.uniform(40, 120), random.uniform(0.25, 0.5),
                random.choice(((255, 60, 50), (255, 130, 110))),
                size=random.uniform(1.6, 2.6), drag=3.0, streak=True,
            )

        self._ring(x, y, 3, 22, 0.3, (255, 70, 60), 2)

    @staticmethod
    def item_color(item):

        value = int(getattr(item, "value", 1) or 1)

        if item.item_id in ("gema", "gema_verde"):
            return (120, 210, 255) if item.item_id == "gema" else (110, 255, 160)

        if item.item_id == "llave_oro":
            return (255, 215, 90)

        if item.item_id.startswith("moneda"):
            return COIN_COLORS.get(
                10 if value >= 10 else 5 if value >= 5 else 1
            )

        return (150, 200, 255)

    def draw_item_glow(self, screen, camera, item, t):

        f = getattr(item, "fly", None)

        if f is not None:
            return

        color = self.item_color(item)

        pulse = 0.65 + 0.35 * math.sin(t * 5 + item.rect.x * 0.37)

        radius = int((9 + 2 * pulse) * camera.zoom)

        spr = self.glow_sprite(radius, tuple(int(v * pulse) for v in color))

        sx = int(item.rect.centerx * camera.zoom - camera.x)
        sy = int(item.rect.centery * camera.zoom - camera.y)

        screen.blit(
            spr, spr.get_rect(center=(sx, sy + int(2 * camera.zoom))),
            special_flags=pygame.BLEND_RGB_ADD
        )

    def coin(self, x, y, value=1):

        value = int(value)

        color = COIN_COLORS.get(
            10 if value >= 10 else 5 if value >= 5 else 1
        )

        white = (255, 255, 235)

        for _ in range(8 + min(8, value)):

            a = -math.pi / 2 + random.uniform(-1.3, 1.3)

            self._spark(
                x, y - 2, a, random.uniform(35, 110),
                random.uniform(0.35, 0.7),
                random.choice((color, white)),
                size=random.uniform(1.5, 2.6),
                drag=2.5, grav=140,
            )

        self._spark(x, y, 0, 0, 0.18, color, size=10, drag=0)
        self._ring(x, y, 2, 16, 0.3, color, 2)

        self.popups.append({
            "x": x, "y": y - 8, "text": f"+{value}",
            "t": 0.0, "dur": 0.9, "color": color,
        })

    def damage_number(self, x, y, amount, heavy=False, fury=False):
        """Numero de dano que salta hacia arriba y cae (estilo arcade)."""

        try:
            value = float(amount)
        except (TypeError, ValueError):
            return

        if value <= 0:
            return

        text = str(int(value)) if value == int(value) else f"{value:.1f}"

        if heavy:
            color = (150, 215, 255)
            size = 12.0
            text += "!"
        elif fury:
            color = (255, 120, 70)
            size = 9.5
        else:
            color = (255, 240, 200)
            size = 8.5

        self.popups.append({
            "x": x + random.uniform(-6, 6),
            "y": y - 10,
            "text": text,
            "t": 0.0,
            "dur": 0.75 if heavy else 0.6,
            "color": color,
            "vx": random.uniform(-26, 26),
            "vy": random.uniform(-135, -105) if heavy else random.uniform(-110, -85),
            "grav": 340.0,
            "size": size,
            "pop": 0.12,
        })

        if len(self.popups) > 60:
            del self.popups[:10]

    def gem(self, x, y, color=(120, 210, 255), value=1):
        """Destello al juntar una gema."""

        white = (240, 255, 255)

        for _ in range(14):

            a = random.uniform(0, math.tau)

            self._spark(
                x, y, a, random.uniform(40, 130), random.uniform(0.35, 0.75),
                random.choice((color, white)),
                size=random.uniform(1.6, 2.8), drag=2.6, grav=-30,
                streak=True,
            )

        self._spark(x, y, 0, 0, 0.22, white, size=14, drag=0)
        self._spark(x, y, 0, 0, 0.40, color, size=24, drag=0)
        self._ring(x, y, 2, 24, 0.36, color, 2)
        self._ring(x, y, 2, 38, 0.5, white, 2, delay=0.06)

        self.popups.append({
            "x": x, "y": y - 8, "text": f"+{int(value)}",
            "t": 0.0, "dur": 1.0, "color": color,
        })

    def potion_burst(self, x, y, color):
        """Burbujas y destello al tomar una pocion."""

        light = tuple(min(255, c + 70) for c in color)
        white = (255, 252, 240)

        for _ in range(22):

            a = -math.pi / 2 + random.uniform(-1.3, 1.3)

            self._spark(
                x, y - 6, a, random.uniform(50, 170), random.uniform(0.45, 0.9),
                random.choice((color, light, white)),
                size=random.uniform(1.8, 3.0), drag=2.0, grav=-30,
                streak=False,
            )

        self._spark(x, y, 0, 0, 0.30, light, size=30, drag=0)
        self._ring(x, y, 3, 36, 0.40, color, 3)
        self._ring(x, y, 3, 56, 0.55, light, 2, delay=0.06)

    def chest_burst(self, x, y):
        """Explosion dorada al abrir un cofre."""

        gold = (255, 215, 90)
        white = (255, 252, 225)
        hot = (255, 160, 50)

        for _ in range(34):

            a = -math.pi / 2 + random.uniform(-1.5, 1.5)

            self._spark(
                x, y - 4, a, random.uniform(80, 260), random.uniform(0.5, 1.0),
                random.choice((gold, white, hot)),
                size=random.uniform(1.8, 3.2), drag=2.2, grav=260,
                streak=True,
            )

        for _ in range(10):

            self._spark(
                x + random.uniform(-10, 10), y - random.uniform(0, 8),
                -math.pi / 2 + random.uniform(-0.3, 0.3),
                random.uniform(120, 200), random.uniform(0.7, 1.1),
                white, size=2.6, drag=1.6, grav=40,
            )

        self._spark(x, y, 0, 0, 0.25, white, size=26, drag=0)
        self._spark(x, y, 0, 0, 0.55, gold, size=44, drag=0)

        self._ring(x, y, 3, 34, 0.32, white, 3)
        self._ring(x, y, 3, 58, 0.50, gold, 3, delay=0.05)
        self._ring(x, y, 3, 82, 0.70, hot, 2, delay=0.12)

        self.flash(0.18, (255, 235, 170), 0.35)
        self.shake(2.5, 0.16)

        self.popups.append({
            "x": x, "y": y - 16, "text": "\u00a1CAJA ABIERTA!",
            "t": 0.0, "dur": 1.3, "color": gold,
            "size": 8.5,
        })

    def wave_start(self, cx, cy, wave, room=None, enemy_positions=()):

        reach = 190

        if room is not None:
            reach = int(max(room.width, room.height) * 0.6)

        for i in range(3):
            self._ring(cx, cy, 8, reach, 0.9 + i * 0.12,
                       (255, 120, 60) if i else (255, 230, 170),
                       5 - i, delay=i * 0.12)

        for _ in range(40):

            a = random.uniform(0, math.tau)

            self._spark(
                cx, cy, a, random.uniform(80, 230),
                random.uniform(0.5, 1.0),
                random.choice(((255, 140, 60), (255, 210, 120),
                               (255, 255, 255))),
                size=random.uniform(1.8, 3.2), drag=2.2,
            )

        for k, (ex, ey) in enumerate(enemy_positions):

            d = 0.15 * k

            self._ring(ex, ey, 2, 20, 0.45, (255, 80, 60), 2, delay=d)

            for _ in range(5):
                self._spark(
                    ex, ey, random.uniform(0, math.tau),
                    random.uniform(20, 60), random.uniform(0.3, 0.6),
                    (255, 90, 70), size=2.0, drag=3.0, delay=d,
                )

        self.shake(5.0, 0.45)
        self.vignette_t = 1.4
        self.title = [0.0, f"OLEADA {wave}", (255, 225, 150)]

    def flash(self, dur, color=(255, 255, 255), strength=1.0):

        strength *= flash_level()

        self.flash_t = dur
        self.flash_dur = dur
        self.flash_color = color
        self._flash_strength = strength

    def shake(self, amp, dur):

        if amp >= self.shake_amp * (self.shake_t / max(0.001, self.shake_dur)):
            self.shake_amp = amp
            self.shake_t = dur
            self.shake_dur = dur

    def pulse(self, name):

        self.pulses.append([0.0, name])

    def emit_aura(self, name, wx, wy, radius_world, color, dt, rate=18.0,
                  inward=False):

        acc = self._emit_acc.get(name, 0.0) + dt * rate

        while acc >= 1.0:

            acc -= 1.0

            a = random.uniform(0, math.tau)
            r = radius_world * random.uniform(0.9, 1.02)

            px = wx + math.cos(a) * r
            py = wy + math.sin(a) * r

            if inward:
                # nacen en el borde y caen hacia el centro, rapido
                vx, vy = -math.cos(a) * 95, -math.sin(a) * 95
            else:
                vx, vy = random.uniform(-8, 8), random.uniform(-45, -15)

            self.particles.append({
                "x": px, "y": py, "vx": vx, "vy": vy,
                "life": random.uniform(0.5, 1.0), "max": 1.0,
                "color": color, "size": random.uniform(1.5, 2.6),
                "drag": 1.0, "grav": 0.0, "delay": 0.0,
            })

        self._emit_acc[name] = acc


    # ---------- sombra ----------

    def _ink(self, x, y, angle, speed, life, size, drag=3.0, grav=0.0):

        # particula negra: se dibuja con color normal (ver draw) porque el
        # brillo aditivo de las demas la dejaria invisible
        self._spark(x, y, angle, speed, life, INK,
                    size=size, drag=drag, grav=grav)

        self.particles[-1]["ink"] = True

    def _chip_sprite(self, icon):

        key = id(icon)

        spr = self._chip_cache.get(key)

        if spr is None:

            w, h = icon.get_size()
            s = 11.0 / max(1, max(w, h))

            spr = pygame.transform.smoothscale(
                icon, (max(2, int(w * s)), max(2, int(h * s)))
            )

            self._chip_cache[key] = spr

        return spr

    def shadow_chips(self, x, y, icons, count):

        """Items chiquitos que saltan despedidos de la sombra (son los
        mismos items que guardaba)."""

        if not icons:
            return

        for _ in range(int(count)):

            spr = self._chip_sprite(random.choice(icons))

            a = -math.pi / 2 + random.uniform(-1.2, 1.2)
            sp = random.uniform(55, 150)
            life = random.uniform(0.5, 0.85)

            self.chips.append({
                "x": x + random.uniform(-4, 4),
                "y": y + random.uniform(-6, 2),
                "vx": math.cos(a) * sp,
                "vy": math.sin(a) * sp,
                "life": life, "max": life,
                "grav": 280.0, "drag": 1.4,
                "surf": spr,
                "rot": random.uniform(0, 360),
                "spin": random.uniform(-420, 420),
            })

        if len(self.chips) > 120:
            del self.chips[:30]

    def shadow_dust(self, x, y, amount):

        # particulas negras que salen con cada golpe: un par al primero y
        # cada vez mas cuanto mas rota (2, 4, 6, 8, 10)
        for _ in range(int(amount) * 2):

            self._ink(
                x + random.uniform(-6, 6), y + random.uniform(-6, 2),
                random.uniform(0, math.tau), random.uniform(50, 140),
                random.uniform(0.45, 0.8), size=random.uniform(2.2, 3.8),
                drag=2.4, grav=140,
            )

    def shadow_wisp(self, x, y):

        # un hilito de humo negro que sale del piso mientras se hunde
        self._ink(
            x + random.uniform(-8, 8), y + random.uniform(-2, 4),
            -math.pi / 2 + random.uniform(-0.6, 0.6),
            random.uniform(10, 35), random.uniform(0.6, 1.1),
            size=random.uniform(1.4, 2.4), drag=1.2, grav=-10,
        )

    def shadow_blast(self, x, y):

        """Explosion de la sombra: particulas negras en todas direcciones,
        humo que sube y dos ondas negras."""

        for _ in range(42):

            self._ink(
                x + random.uniform(-4, 4), y + random.uniform(-4, 4),
                random.uniform(0, math.tau), random.uniform(90, 300),
                random.uniform(0.45, 0.95), size=random.uniform(2.0, 4.2),
                drag=3.4, grav=120,
            )

        for _ in range(14):

            self._ink(
                x + random.uniform(-10, 10), y + random.uniform(-6, 6),
                -math.pi / 2 + random.uniform(-1.1, 1.1),
                random.uniform(20, 70), random.uniform(0.9, 1.6),
                size=random.uniform(4.5, 8.0), drag=1.5, grav=-35,
            )

        self._ring(x, y, 6, 58, 0.5, INK, 5)
        self._ring(x, y, 4, 44, 0.4, INK_RIM, 2, delay=0.06)
        self._ring(x, y, 2, 30, 0.3, INK, 3, delay=0.14)

        self.shake(7.0, 0.36)

    def draw_shadow_loot(self, screen, camera, items):

        """Estela y brillo de los items que la sombra escupio y que vuelan
        hacia el jugador."""

        z = camera.zoom

        for item in items:

            if getattr(item, "_sh_t", None) is None:
                continue

            color = self.item_color(item)

            trail = getattr(item, "_sh_trail", None) or []

            n = len(trail)

            for i, (tx, ty) in enumerate(trail):

                k = (i + 1) / (n + 1)

                rad = max(3, int((2 + 5 * k) * z))

                tint = tuple(int(v * k * 0.7) for v in color)

                spr = self.glow_sprite(rad, tint)

                sx = int(tx * z - camera.x)
                sy = int(ty * z - camera.y)

                screen.blit(
                    spr, spr.get_rect(center=(sx, sy)),
                    special_flags=pygame.BLEND_RGB_ADD
                )

            pulse = 0.7 + 0.3 * math.sin(item._sh_t * 14)

            spr = self.glow_sprite(
                int(12 * z), tuple(int(v * 0.55 * pulse) for v in color)
            )

            sx = int(item.rect.centerx * z - camera.x)
            sy = int((item.rect.centery - item._lift) * z - camera.y)

            screen.blit(
                spr, spr.get_rect(center=(sx, sy)),
                special_flags=pygame.BLEND_RGB_ADD
            )

    # ---------- iman ----------

    def magnet_grab(self, x, y, color):

        # el objeto "despierta": un destello chico y chispas hacia arriba
        self._spark(x, y, 0, 0, 0.16, color, size=7, drag=0)

        for _ in range(4):

            self._spark(
                x, y, -math.pi / 2 + random.uniform(-0.9, 0.9),
                random.uniform(30, 70), random.uniform(0.2, 0.4),
                color, size=1.6, drag=3.0
            )

    def magnet_absorb(self, x, y, color):

        # al llegar al jugador: ondas y chispas que salen disparadas
        white = (235, 245, 255)

        self._spark(x, y, 0, 0, 0.2, white, size=11, drag=0)

        for i in range(9):

            a = math.tau * i / 9 + random.uniform(-0.25, 0.25)

            self._spark(
                x, y, a, random.uniform(70, 150), random.uniform(0.22, 0.4),
                random.choice((color, white, (120, 190, 255))),
                size=random.uniform(1.4, 2.4), drag=4.5, streak=True
            )

    def draw_magnet_field(self, screen, cx, cy, radius, phase, strength=1.0):

        # anillos que se achican hacia el jugador + arcos que giran:
        # se ve como un campo que succiona hacia adentro
        if radius < 12:
            return

        size = int(radius * 2 + 16)
        layer = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2

        for i in range(3):

            k = (phase * 0.9 + i / 3.0) % 1.0

            rr = int(radius * (1.0 - k * 0.92))

            if rr < 4:
                continue

            alpha = int(150 * math.sin(math.pi * k) ** 1.5 * strength)

            pygame.draw.circle(
                layer, (120, 190, 255, alpha), (c, c), rr,
                max(1, int(2 * (1.0 - k) + 1))
            )

        for i in range(4):

            a0 = phase * 2.2 + i * math.pi / 2

            rect = pygame.Rect(0, 0, radius * 2 - 6, radius * 2 - 6)
            rect.center = (c, c)

            pygame.draw.arc(
                layer, (200, 230, 255, int(170 * strength)), rect,
                a0, a0 + 0.55, 3
            )
            pygame.draw.arc(
                layer, (110, 175, 255, int(90 * strength)), rect,
                a0 - 0.35, a0, 2
            )

        screen.blit(
            layer, layer.get_rect(center=(int(cx), int(cy))),
        )

    def draw_magnet_pull(self, screen, camera, items, player_pos):

        # estela de cada objeto que esta siendo atraido
        z = camera.zoom

        for item in items:

            trail = getattr(item, "_mag_trail", None)

            if not trail or getattr(item, "_mag_t", 0) <= 0:
                continue

            color = self.item_color(item)

            n = len(trail)

            for i, (tx, ty) in enumerate(trail):

                k = (i + 1) / (n + 1)

                rad = max(3, int((3 + 6 * k) * z))

                tint = tuple(int(v * k * 0.8) for v in color)

                spr = self.glow_sprite(rad, tint)

                sx = int(tx * z - camera.x)
                sy = int(ty * z - camera.y)

                screen.blit(
                    spr, spr.get_rect(center=(sx, sy)),
                    special_flags=pygame.BLEND_RGB_ADD
                )

    def update(self, dt):

        if self._yblock_cd > 0:
            self._yblock_cd = max(0.0, self._yblock_cd - dt)

        if self._yblock_text_cd > 0:
            self._yblock_text_cd = max(0.0, self._yblock_text_cd - dt)

        for p in self.particles:

            if p["delay"] > 0:
                p["delay"] -= dt
                continue

            p["life"] -= dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt

            k = max(0.0, 1 - p["drag"] * dt)
            p["vx"] *= k
            p["vy"] = p["vy"] * k + p["grav"] * dt

        self.particles = [p for p in self.particles if p["life"] > 0]

        for c in self.chips:

            c["life"] -= dt
            c["x"] += c["vx"] * dt
            c["y"] += c["vy"] * dt

            k = max(0.0, 1 - c["drag"] * dt)
            c["vx"] *= k
            c["vy"] = c["vy"] * k + c["grav"] * dt

            c["rot"] += c["spin"] * dt

        self.chips = [c for c in self.chips if c["life"] > 0]

        for r in self.rings:
            r["t"] += dt

        self.rings = [r for r in self.rings if r["t"] < r["dur"]]

        for p in self.popups:
            p["t"] += dt

            if "vy" in p:
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                p["vy"] += p["grav"] * dt

        self.popups = [p for p in self.popups if p["t"] < p["dur"]]

        for p in self.pulses:
            p[0] += dt

        self.pulses = [p for p in self.pulses if p[0] < 0.6]

        if self.flash_t > 0:
            self.flash_t = max(0.0, self.flash_t - dt)

        if self.shake_t > 0:
            self.shake_t = max(0.0, self.shake_t - dt)

        if self.hurt_t > 0:
            self.hurt_t = max(0.0, self.hurt_t - dt)

        if self.vignette_t > 0:
            self.vignette_t = max(0.0, self.vignette_t - dt)

        if self.title is not None:

            self.title[0] += dt

            if self.title[0] > 1.8:
                self.title = None

    def shake_offset(self):

        if self.shake_t <= 0:
            return 0, 0

        k = self.shake_t / max(0.001, self.shake_dur)
        a = self.shake_amp * k

        return (
            int(random.uniform(-a, a)),
            int(random.uniform(-a, a)),
        )


    def draw(self, screen, camera):

        z = camera.zoom
        sw, sh = screen.get_size()

        for r in self.rings:

            if r["t"] < 0:
                continue

            k = r["t"] / r["dur"]
            e = 1 - (1 - k) ** 3

            radius = int((r["r0"] + (r["r1"] - r["r0"]) * e) * z)
            alpha = int(255 * (1 - k))

            if radius < 2 or alpha <= 0:
                continue

            sx = int(r["x"] * z - camera.x)
            sy = int(r["y"] * z - camera.y)

            if sx + radius < 0 or sx - radius > sw \
                    or sy + radius < 0 or sy - radius > sh:
                continue

            layer = pygame.Surface(
                (radius * 2 + 12, radius * 2 + 12), pygame.SRCALPHA
            )

            c = radius + 6

            width = max(1, int(r["width"] * (1 - k) * z * 0.5) + 1)

            pygame.draw.circle(
                layer, (*r["color"], alpha), (c, c), radius, width
            )

            screen.blit(layer, layer.get_rect(center=(sx, sy)))

        for p in self.particles:

            if p["delay"] > 0:
                continue

            a = max(0.0, p["life"] / p["max"])

            sx = int(p["x"] * z - camera.x)
            sy = int(p["y"] * z - camera.y)

            if sx < -40 or sx > sw + 40 or sy < -40 or sy > sh + 40:
                continue

            if p.get("ink"):

                # negro tinta: color normal, sin brillo, con borde claro
                r = max(1, int(p["size"] * z * 0.5 * (0.35 + 0.65 * a) + 1))

                pygame.draw.circle(screen, p["color"], (sx, sy), r)

                if r >= 2:
                    pygame.draw.circle(screen, INK_RIM, (sx, sy), r, 1)

                continue

            rad = max(2, int(p["size"] * z * (0.4 + 0.6 * a) * 1.6))

            spr = self.glow_sprite(rad * 2, tuple(
                int(v * (0.35 + 0.65 * a)) for v in p["color"]
            ))

            screen.blit(
                spr, spr.get_rect(center=(sx, sy)),
                special_flags=pygame.BLEND_RGB_ADD
            )

            if p.get("streak"):

                tx = sx - int(p["vx"] * 0.045 * z)
                ty = sy - int(p["vy"] * 0.045 * z)

                pygame.draw.line(
                    screen, p["color"], (sx, sy), (tx, ty),
                    max(1, int(p["size"] * a * z * 0.35))
                )

            pygame.draw.circle(
                screen, p["color"], (sx, sy), max(1, int(p["size"] * z * 0.5 * a + 1))
            )

        for c in self.chips:

            a = max(0.0, c["life"] / c["max"])

            spr = pygame.transform.rotozoom(c["surf"], c["rot"], z)
            spr.set_alpha(int(255 * min(1.0, a * 1.6)))

            sx = int(c["x"] * z - camera.x)
            sy = int(c["y"] * z - camera.y)

            if sx < -60 or sx > sw + 60 or sy < -60 or sy > sh + 60:
                continue

            screen.blit(spr, spr.get_rect(center=(sx, sy)))

        for p in self.popups:

            k = p["t"] / p["dur"]

            sx = int(p["x"] * z - camera.x)

            if "vy" in p:
                sy = int(p["y"] * z - camera.y)
            else:
                sy = int((p["y"] - 14 * k) * z - camera.y)

            base = p.get("size", 7)

            pop = p.get("pop", 0.0)

            if pop and p["t"] < pop:
                base *= 1.0 + 0.55 * (1.0 - p["t"] / pop)

            font = self._font(max(18, int(base * z)))

            txt = font.render(p["text"], True, p["color"])
            shade = font.render(p["text"], True, (20, 10, 0))

            alpha = int(255 * (1 - max(0.0, (k - 0.6) / 0.4)))

            txt.set_alpha(alpha)
            shade.set_alpha(alpha)

            screen.blit(shade, shade.get_rect(center=(sx + 2, sy + 2)))
            screen.blit(txt, txt.get_rect(center=(sx, sy)))

    def draw_aura(self, screen, name, cx, cy, radius, color, phase,
                  strength=1.0):

        if radius < 8:
            return

        pulse = 0.5 + 0.5 * math.sin(phase * 5)

        spr = self._ring_sprite(radius, color)

        spr.set_alpha(int((150 + 90 * pulse) * strength))

        screen.blit(spr, spr.get_rect(center=(int(cx), int(cy))))

        for t, n in self.pulses:

            if n != name:
                continue

            k = t / 0.6
            rr = int(radius * (0.15 + 0.85 * k))

            if rr < 3:
                continue

            layer = pygame.Surface((rr * 2 + 8, rr * 2 + 8), pygame.SRCALPHA)

            pygame.draw.circle(
                layer, (*color, int(160 * (1 - k) * strength)),
                (rr + 4, rr + 4), rr, 3
            )

            screen.blit(layer, layer.get_rect(center=(int(cx), int(cy))))

    def yshield_burst(self, x, y):

        gold = (255, 215, 60)
        pale = (255, 245, 190)
        amber = (255, 175, 40)

        self.flash(0.22, (90, 75, 20), 0.6)
        self.shake(2.0, 0.14)

        self._spark(x, y, 0, 0, 0.3, pale, size=16, drag=0)
        self._ring(x, y, 4, 36, 0.45, gold, 4)
        self._ring(x, y, 2, 24, 0.32, pale, 2, delay=0.06)
        self._ring(x, y, 2, 48, 0.6, amber, 2, delay=0.12)

        for i in range(18):

            a = math.tau * i / 18 + random.uniform(-0.12, 0.12)

            self._spark(
                x, y, a, random.uniform(80, 170), random.uniform(0.3, 0.55),
                random.choice((gold, pale, amber)),
                size=random.uniform(1.6, 2.8), drag=4.0, streak=True
            )

        for _ in range(8):

            self._spark(
                x, y, -math.pi / 2 + random.uniform(-0.9, 0.9),
                random.uniform(30, 80), random.uniform(0.5, 0.9),
                pale, size=1.8, drag=2.0, grav=-30
            )

    def yshield_block(self, x, y, angle):

        if self._yblock_cd > 0:
            return

        self._yblock_cd = 0.12

        gold = (255, 215, 60)
        pale = (255, 245, 190)
        white = (255, 255, 235)

        self.pulse("yshield")
        self.shake(1.6, 0.1)

        self._ring(x, y, 12, 26, 0.22, pale, 2)

        ax = x + math.cos(angle) * 15
        ay = y + math.sin(angle) * 15

        self._spark(ax, ay, 0, 0, 0.14, white, size=12, drag=0)

        for _ in range(9):

            self._spark(
                ax, ay, angle + random.uniform(-1.1, 1.1),
                random.uniform(60, 140), random.uniform(0.18, 0.36),
                random.choice((gold, pale, white)),
                size=random.uniform(1.4, 2.4), drag=4.0, streak=True
            )

        if self._yblock_text_cd <= 0:

            self._yblock_text_cd = 0.6

            self.popups.append({
                "x": x, "y": y - 22, "text": "BLOQUEADO",
                "t": 0.0, "dur": 0.7, "color": gold,
            })

    def yshield_break(self, x, y):

        gold = (255, 215, 60)
        pale = (255, 245, 190)
        amber = (255, 175, 40)

        self.shake(1.5, 0.1)

        self._spark(x, y, 0, 0, 0.2, pale, size=14, drag=0)
        self._ring(x, y, 10, 40, 0.5, gold, 3)
        self._ring(x, y, 6, 26, 0.35, pale, 2, delay=0.05)

        for _ in range(24):

            self._spark(
                x, y, random.uniform(0, math.tau), random.uniform(70, 180),
                random.uniform(0.5, 0.9),
                random.choice((gold, pale, amber)),
                size=random.uniform(2.0, 3.4), drag=2.5, grav=90,
                streak=True
            )

    def _yshield_sprite(self, radius):

        radius = max(10, int(round(radius / 3)) * 3)

        spr = self._yshield_cache.get(radius)

        if spr is not None:
            return spr

        if len(self._yshield_cache) > 30:
            self._yshield_cache.clear()

        pad = 18
        size = radius * 2 + pad * 2
        c = size // 2

        spr = pygame.Surface((size, size), pygame.SRCALPHA)

        for k in range(pad, 0, -1):

            a = int(70 * (1 - k / pad) ** 2)

            pygame.draw.circle(spr, (255, 220, 80, a), (c, c), radius + k)

        for k in range(radius, 0, -1):

            t = k / radius
            a = int(16 + 84 * t ** 3)

            pygame.draw.circle(spr, (255, 214, 70, a), (c, c), k)

        pygame.draw.circle(
            spr, (255, 238, 140, 235), (c, c), radius, max(2, radius // 9)
        )

        box = pygame.Rect(0, 0, radius * 2, radius * 2)
        box.center = (c, c)
        box = box.inflate(-int(radius * 0.5), -int(radius * 0.5))

        pygame.draw.arc(
            spr, (255, 255, 255, 220), box, 2.3, 3.2, max(2, radius // 8)
        )

        pygame.draw.circle(
            spr, (255, 255, 255, 200),
            (c - int(radius * 0.5), c - int(radius * 0.55)),
            max(1, radius // 9)
        )

        self._yshield_cache[radius] = spr

        return spr

    def draw_yshield(self, screen, cx, cy, radius, now, left, age, flash):

        pop = 1.0

        if age < 0.35:

            k = age / 0.35
            pop = 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2

        r = radius * pop * (1.0 + 0.04 * math.sin(now * 6))

        if left < 0.3:
            r *= 0.82 + 0.18 * (left / 0.3)

        r = max(8.0, r)

        alpha = 1.0

        if left < 2.0:

            rate = 9 + (2.0 - left) * 9
            alpha = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(now * rate))

        alpha *= 0.35 + 0.65 * min(1.0, age / 0.15)

        level = max(0.25, round(alpha * 4) / 4)

        px, py = int(cx), int(cy)

        floor_color = (
            int((80 + 60 * flash) * level),
            int((62 + 50 * flash) * level),
            int(12 * level),
        )

        floor = self.glow_sprite(r * 2.1, floor_color)

        screen.blit(
            floor, floor.get_rect(center=(px, py)),
            special_flags=pygame.BLEND_RGB_ADD
        )

        spr = self._yshield_sprite(r)

        spr.set_alpha(int(255 * alpha))

        screen.blit(spr, spr.get_rect(center=(px, py)))

        layer = pygame.Surface(spr.get_size(), pygame.SRCALPHA)

        c = spr.get_width() // 2
        ar = max(6, int(r) - 2)

        box = pygame.Rect(0, 0, ar * 2, ar * 2)
        box.center = (c, c)

        spin = now * 2.2

        for i in range(2):

            a0 = spin + i * math.pi

            pygame.draw.arc(
                layer, (255, 250, 205, 210), box, a0, a0 + 0.8, 3
            )
            pygame.draw.arc(
                layer, (255, 255, 255, 235), box, a0 + 0.15, a0 + 0.5, 2
            )

        layer.set_alpha(int(255 * alpha))

        screen.blit(layer, layer.get_rect(center=(px, py)))

        spark = self.glow_sprite(max(5, int(r * 0.4)), (255, 225, 110))

        for i in range(3):

            a = now * 2.6 + i * math.tau / 3

            ox = int(px + math.cos(a) * r * 0.98)
            oy = int(py + math.sin(a) * r * 0.88)

            screen.blit(
                spark, spark.get_rect(center=(ox, oy)),
                special_flags=pygame.BLEND_RGB_ADD
            )

            pygame.draw.circle(screen, (255, 255, 235), (ox, oy), 2)

        lvl = round(flash * 4) / 4

        if lvl > 0:

            glare = self.glow_sprite(
                r * 1.5, (int(255 * lvl), int(240 * lvl), int(170 * lvl))
            )

            screen.blit(
                glare, glare.get_rect(center=(px, py)),
                special_flags=pygame.BLEND_RGB_ADD
            )

        for t, n in self.pulses:

            if n != "yshield":
                continue

            k = t / 0.6
            rr = int(r * (1.0 + 0.45 * k))

            ring = pygame.Surface((rr * 2 + 8, rr * 2 + 8), pygame.SRCALPHA)

            pygame.draw.circle(
                ring, (255, 245, 190, int(200 * (1 - k))),
                (rr + 4, rr + 4), rr, 3
            )

            screen.blit(ring, ring.get_rect(center=(px, py)))

    def draw_overlay(self, screen):

        sw, sh = screen.get_size()

        if self.flash_t > 0:

            k = self.flash_t / max(0.001, self.flash_dur)

            layer = pygame.Surface((sw, sh))
            layer.fill(tuple(
                int(v * k * getattr(self, "_flash_strength", 1.0))
                for v in self.flash_color
            ))

            screen.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        if self.hurt_t > 0:

            k = min(1.0, self.hurt_t / 0.45)

            vig = pygame.Surface((sw, sh), pygame.SRCALPHA)

            for i in range(12):

                a = int(150 * k * (1 - i / 12) ** 2)

                pygame.draw.rect(
                    vig, (220, 20, 20, a),
                    pygame.Rect(i * 5, i * 5, sw - i * 10, sh - i * 10), 5
                )

            screen.blit(vig, (0, 0))

        if self.vignette_t > 0:

            k = min(1.0, self.vignette_t / 1.4)

            vig = pygame.Surface((sw, sh), pygame.SRCALPHA)

            steps = 14

            for i in range(steps):

                a = int(70 * k * (1 - i / steps) ** 2)

                pygame.draw.rect(
                    vig, (200, 20, 10, a),
                    pygame.Rect(i * 6, i * 6, sw - i * 12, sh - i * 12), 6
                )

            screen.blit(vig, (0, 0))

        if self.title is not None:

            t, text, color = self.title

            if t < 0.25:
                alpha = t / 0.25
                scale = 1.6 - 0.6 * (t / 0.25)
            elif t > 1.4:
                alpha = max(0.0, 1 - (t - 1.4) / 0.4)
                scale = 1.0
            else:
                alpha = 1.0
                scale = 1.0 + 0.03 * math.sin(t * 6)

            font = self._font(96)

            txt = font.render(text, True, color)
            shade = font.render(text, True, (30, 8, 0))

            w = max(1, int(txt.get_width() * scale))
            h = max(1, int(txt.get_height() * scale))

            txt = pygame.transform.smoothscale(txt, (w, h))
            shade = pygame.transform.smoothscale(shade, (w, h))

            txt.set_alpha(int(255 * alpha))
            shade.set_alpha(int(255 * alpha))

            pos = (sw // 2, int(sh * 0.22))

            screen.blit(shade, shade.get_rect(center=(pos[0] + 4, pos[1] + 4)))
            screen.blit(txt, txt.get_rect(center=pos))