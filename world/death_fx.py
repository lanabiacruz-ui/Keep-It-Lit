"""Muertes epicas de jefes y mini jefes.

Cada una tiene dos partes: la CARGA (rayos de luz que salen del cuerpo,
cada vez mas fuertes) y el ESTALLIDO. Los pedazos que ya cayeron se
dibujan en el piso (draw_floor), debajo del jugador.
"""

import math
import random
from pathlib import Path

import pygame

from core.accessibility import flash_level
from core.audio_manager import audio

# luz: color de los rayos; partes: (forma, colores, cantidad, tamaño)
THEMES = {
    "stump": dict(               # revienta en astillas y hojas
        light=(170, 255, 110), rays=9, waves=1,
        parts=(("splinter", ((150, 100, 55), (196, 148, 92), (96, 62, 36)), 46, 7),
               ("leaf", ((108, 160, 70), (160, 200, 80), (70, 120, 50)), 38, 5))),
    "pina": dict(                # varias explosiones de fuego y semillas
        light=(255, 165, 55), rays=12, waves=3,
        parts=(("splinter", ((200, 130, 40), (140, 90, 30), (230, 180, 60)), 22, 8),
               ("seed", ((255, 210, 90), (255, 140, 50), (90, 55, 25)), 30, 4))),
    "golem": dict(               # columna de luz y rocas que rebotan
        light=(110, 255, 170), rays=7, waves=1, pillar=True,
        parts=(("rock", ((130, 130, 140), (95, 95, 108), (165, 165, 172)), 34, 10),
               ("splinter", ((110, 255, 170), (200, 255, 220)), 30, 7))),
    "grom": dict(                # salpicon verde que mancha el piso
        light=(160, 245, 110), rays=8, waves=1,
        parts=(("goo", ((76, 122, 62), (110, 165, 85), (170, 220, 130)), 55, 7),)),
    "vex": dict(                 # salpicon alto y azulado
        light=(100, 230, 200), rays=8, waves=1,
        parts=(("goo", ((72, 128, 108), (100, 175, 150), (170, 235, 210)), 55, 5),)),
}

DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "combate"

# dibujo de cada uno y su alto en el mundo: de aca salen los pedazos
ART = {"stump": ("grimstump", 64), "pina": ("jefe_pina", 80),
       "golem": ("jefe_golem", 100), "grom": ("orkun_slime_bajo", 31),
       "vex": ("orkun_slime_alto", 52)}
CELLS = 4            # el cuerpo se parte en hasta CELLS x CELLS pedazos
OUTLINE = (30, 22, 28)
RES = 4              # las luces se dibujan chicas y se agrandan: quedan suaves

_cache = {}


def _image(name):

    if name not in _cache:
        try:
            img = pygame.image.load(str(DIR / f"{name}.png")).convert_alpha()
            img = img.subsurface(img.get_bounding_rect()).copy()
        except (pygame.error, OSError, ValueError):
            img = None
        _cache[name] = img

    return _cache[name]


def _fragments(kind, height):
    """Corta el dibujo en pedazos irregulares con borde oscuro.
    Devuelve [(imagen, dx, dy)] en pixeles del mundo desde el centro."""

    img = _image(ART[kind][0])

    if img is None:
        return []

    # 3 pixeles de imagen por pixel del mundo: se ven nitidos con el zoom
    h = max(12, int(height * 3))
    w = max(12, round(img.get_width() * h / img.get_height()))
    img = pygame.transform.smoothscale(img, (w, h))

    grid = [[(w * i / CELLS + (random.uniform(-0.3, 0.3) * w / CELLS
                               if 0 < i < CELLS else 0),
              h * j / CELLS + (random.uniform(-0.3, 0.3) * h / CELLS
                               if 0 < j < CELLS else 0))
             for i in range(CELLS + 1)] for j in range(CELLS + 1)]
    out = []

    for j in range(CELLS):
        for i in range(CELLS):

            poly = (grid[j][i], grid[j][i + 1],
                    grid[j + 1][i + 1], grid[j + 1][i])
            mask = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.polygon(mask, (255, 255, 255, 255), poly)
            piece = img.copy()
            piece.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            box = piece.get_bounding_rect()

            if box.width < 5 or box.height < 5:
                continue

            piece = piece.subsurface(box)
            final = pygame.Surface((box.w + 4, box.h + 4), pygame.SRCALPHA)
            dark = pygame.mask.from_surface(piece).to_surface(
                setcolor=OUTLINE, unsetcolor=(0, 0, 0, 0))

            for ox, oy in ((0, 2), (4, 2), (2, 0), (2, 4)):
                final.blit(dark, (ox, oy))

            final.blit(piece, (2, 2))
            out.append((final, (box.centerx - w / 2) / 3,
                        (box.centery - h / 2) / 3))

    return out


WAVE_GAP = 0.28      # entre explosiones seguidas
AFTER = 3.0          # lo que duran los restos


class DeathFx:

    def __init__(self, kind, where, charge, ready=None, size=None):
        """`where` devuelve la posicion del jefe; `ready` (opcional) avisa
        que ya desaparecio. Si no, estalla a los `charge` segundos."""

        self.theme = THEMES[kind]
        self.kind = kind
        self.size = size or ART[kind][1]
        self.puffs = []          # humo / polvo
        self.where = where
        self.pos = pygame.Vector2(where())
        self.charge = charge
        self.ready = ready
        self.t = 0.0
        self.burst_t = None
        self.waves_done = 0
        self.parts = []
        self.angles = [random.uniform(0, math.tau)
                       for _ in range(self.theme["rays"])]

    @property
    def done(self):

        return self.burst_t is not None and self.t - self.burst_t > AFTER

    def update(self, dt, game):

        self.t += dt

        if self.burst_t is None:

            self.pos.update(self.where())
            game.fx.shake(1.0 + 3.0 * min(1.0, self.t / self.charge), 0.1)

            gone = self.ready() if self.ready else self.t >= self.charge

            if gone:
                self.burst_t = self.t

        if self.burst_t is None:
            return

        since = self.t - self.burst_t

        if (self.waves_done < self.theme["waves"]
                and since >= self.waves_done * WAVE_GAP):
            self._burst(game)

        for q in self.puffs:
            q["age"] += dt
            q["x"] += q["vx"] * dt
            q["y"] += q["vy"] * dt
            q["vx"] *= max(0.0, 1.0 - 2.5 * dt)
            q["vy"] *= max(0.0, 1.0 - 2.5 * dt)

        self.puffs = [q for q in self.puffs if q["age"] < q["life"]]

        for p in self.parts:

            if p["rest"]:
                continue

            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["z"] += p["vz"] * dt
            p["vz"] -= p["grav"] * dt
            p["rot"] += p["spin"] * dt

            if p["shape"] == "leaf":          # las hojas planean
                p["vz"] = max(p["vz"], -26)
                p["x"] += math.sin(self.t * 5 + p["rot"]) * 22 * dt

            if p["z"] <= 0:

                p["z"] = 0

                if p["shape"] in ("rock", "body") and p["vz"] < -60:
                    p["vz"] *= -0.45
                    p["vx"] *= 0.6
                    p["vy"] *= 0.6
                    p["spin"] *= 0.5
                else:
                    p["rest"] = True

    def _burst(self, game):

        first = self.waves_done == 0
        self.waves_done += 1

        audio.play("explosion")
        game.fx.shake(14.0 if first else 9.0, 0.8 if first else 0.4)
        game.fx.flash(0.4 if first else 0.15, (255, 250, 235),
                      0.7 if first else 0.3)

        for _ in range(16 if first else 7):

            a = random.uniform(0, math.tau)
            speed = random.uniform(30, 150)
            self.puffs.append(dict(
                x=self.pos.x + math.cos(a) * 8, y=self.pos.y + 6,
                vx=math.cos(a) * speed, vy=math.sin(a) * speed * 0.5,
                r=random.uniform(9, 20), age=0.0,
                life=random.uniform(0.7, 1.4)))

        if first:

            for img, dx, dy in _fragments(self.kind, self.size):

                a = math.atan2(dy, dx) + random.uniform(-0.4, 0.4)
                speed = random.uniform(45, 130)
                self.parts.append(dict(
                    shape="body", img=img, color=None, size=0,
                    x=self.pos.x + dx, y=self.pos.y + 14,
                    z=max(2.0, 14 - dy),
                    vx=math.cos(a) * speed, vy=math.sin(a) * speed * 0.5,
                    vz=random.uniform(80, 230), grav=420, rot=0.0,
                    spin=random.uniform(-6, 6), rest=False))

        for shape, colors, count, size in self.theme["parts"]:

            for _ in range(max(1, count // self.theme["waves"] // 2)):

                a = random.uniform(0, math.tau)
                speed = random.uniform(30, 190)

                self.parts.append(dict(
                    shape=shape, color=random.choice(colors),
                    size=size * random.uniform(0.6, 1.3),
                    x=self.pos.x, y=self.pos.y + 8, z=random.uniform(8, 30),
                    vx=math.cos(a) * speed, vy=math.sin(a) * speed * 0.6,
                    vz=random.uniform(60, 260),
                    grav=90 if shape == "leaf" else 420,
                    rot=random.uniform(0, math.tau),
                    spin=random.uniform(-12, 12), rest=False))

    # ---- dibujo ------------------------------------------------------------
    def _fade(self):

        if self.burst_t is None:
            return 1.0

        return max(0.0, min(1.0, AFTER - (self.t - self.burst_t)))

    def _draw_part(self, screen, camera, p):

        z = camera.zoom
        x = p["x"] * z - camera.x
        y = (p["y"] - p["z"]) * z - camera.y
        fade = self._fade()

        if p["shape"] == "body":

            img = pygame.transform.rotozoom(
                p["img"], math.degrees(p["rot"]), z / 3.0)
            img.set_alpha(int(255 * fade))
            screen.blit(img, img.get_rect(center=(x, y)))
            return

        s = max(1.0, p["size"] * z * fade)
        color = p["color"]
        shine = [min(255, v + 55) for v in color]
        c, sn = math.cos(p["rot"]), math.sin(p["rot"])
        line = max(1, int(z * 0.7))

        if p["shape"] in ("goo", "seed"):

            stain = _image("orkun_slime_baba") if p["shape"] == "goo" else None

            if p["rest"] and stain is not None:

                key = ("stain", color, int(s * 3.2))

                if key not in _cache:
                    img = pygame.transform.smoothscale(
                        stain, (max(2, key[2]), max(2, key[2] // 2)))
                    # su dibujo, teñido del color de cada hermano
                    img = pygame.transform.grayscale(img)
                    img.fill([min(255, int(v * 1.7)) for v in color],
                             special_flags=pygame.BLEND_RGB_MULT)
                    _cache[key] = img

                img = _cache[key].copy()
                img.set_alpha(int(230 * fade))
                screen.blit(img, img.get_rect(center=(x, y)))
                return

            r = s * 0.75
            pygame.draw.circle(screen, OUTLINE, (x, y), r + line)
            pygame.draw.circle(screen, color, (x, y), r)
            pygame.draw.circle(screen, shine, (x - r * 0.3, y - r * 0.3),
                               r * 0.35)
            return

        if p["shape"] == "rock":
            shape = ((1, 0), (0.3, 0.9), (-0.8, 0.6), (-0.9, -0.5), (0.2, -1))
        elif p["shape"] == "leaf":
            shape = ((1.4, 0), (0.6, 0.55), (-0.4, 0.6), (-1.3, 0),
                     (-0.4, -0.6), (0.6, -0.55))
        else:
            shape = ((1.6, 0), (-0.8, 0.45), (-0.5, 0), (-0.8, -0.45))

        points = [(x + (u * c - v * sn) * s, y + (u * sn + v * c) * s)
                  for u, v in shape]

        pygame.draw.polygon(screen, color, points)
        pygame.draw.line(screen, shine, points[0], points[len(points) // 2],
                         line)
        pygame.draw.polygon(screen, OUTLINE, points, line)

    def draw_floor(self, screen, camera):

        if self._fade() > 0:
            for p in self.parts:
                if p["rest"]:
                    self._draw_part(screen, camera, p)

    def _glow(self, layer, center, radius, strength):
        """Resplandor con caida suave (circulos sumados)."""

        light = self.theme["light"]
        steps = 10
        dot = pygame.Surface((int(radius * 2) + 2,) * 2)

        for i in range(steps):
            k = strength * ((i + 1) / steps) ** 2
            pygame.draw.circle(
                dot, [int(min(1.0, k) * v) for v in light],
                (dot.get_width() // 2,) * 2,
                max(1, int(radius * (1 - i / steps))))

        layer.blit(dot, dot.get_rect(center=center),
                   special_flags=pygame.BLEND_RGB_ADD)

    def draw(self, screen, camera):

        z = camera.zoom / RES
        center = (self.pos.x * z - camera.x / RES,
                  self.pos.y * z - camera.y / RES)
        light = self.theme["light"]
        level = flash_level()
        size = (screen.get_width() // RES, screen.get_height() // RES)
        layer = pygame.Surface(size)                 # negro = no suma nada

        def tint(k):
            k = max(0.0, min(1.0, k * level))
            return [int(v * k) for v in light]

        if self.burst_t is None:

            k = min(1.0, self.t / self.charge)
            count = max(1, int(len(self.angles) * min(1.0, k * 1.3)))
            rays = pygame.Surface(size)

            for i, a in enumerate(self.angles[:count]):

                a += self.t * (0.35 if i % 2 else -0.35)
                length = (40 + 130 * k) * z * (1.0 if i % 3 else 1.4)
                half = 0.025 + 0.025 * k
                one = pygame.Surface(size)

                # de largo a corto, cada vez mas brillante: se desvanece
                for n in range(10):
                    far = length * (1.0 - n * 0.09)
                    pygame.draw.polygon(one, tint((n + 1) * 0.045), (
                        center,
                        (center[0] + math.cos(a - half) * far,
                         center[1] + math.sin(a - half) * far),
                        (center[0] + math.cos(a + half) * far,
                         center[1] + math.sin(a + half) * far)))

                rays.blit(one, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

            layer.blit(rays, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

            pulse = 1.0 + 0.15 * math.sin(self.t * (8 + 18 * k))
            self._glow(layer, center, (20 + 30 * k) * pulse * z,
                       (0.15 + 0.4 * k) * level)

        else:

            since = self.t - self.burst_t

            if since < 0.5:
                k = 1.0 - since / 0.5
                self._glow(layer, center, (60 + 90 * since) * z, k * level)

            for n in range(self.theme["waves"]):

                k = (since - n * WAVE_GAP) / 0.55

                if 0.0 <= k < 1.0:
                    radius = (15 + 200 * k ** 0.5) * z
                    pygame.draw.circle(layer, tint(0.8 * (1.0 - k)), center,
                                       radius, max(1, int(9 * z * (1.0 - k))))

            if self.theme.get("pillar") and since < 1.4:

                k = 1.0 - since / 1.4

                for n in range(6):
                    width = 80 * z * k * (1.0 - n * 0.16)
                    one = pygame.Surface(size)
                    pygame.draw.rect(one, tint(0.14 * k), (
                        center[0] - width / 2, 0, width, center[1]))
                    layer.blit(one, (0, 0),
                               special_flags=pygame.BLEND_RGB_ADD)

        layer = pygame.transform.smoothscale(layer, screen.get_size())
        screen.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        self._draw_puffs(screen, camera)

        if self._fade() > 0:
            for p in self.parts:
                if not p["rest"]:
                    self._draw_part(screen, camera, p)

    def _draw_puffs(self, screen, camera):

        z = camera.zoom

        for q in self.puffs:

            k = q["age"] / q["life"]
            r = max(2, int(q["r"] * (0.6 + 1.2 * k) * z))

            if "puff" not in _cache:
                base = pygame.Surface((32, 32), pygame.SRCALPHA)
                for i in range(10):
                    pygame.draw.circle(base, (255, 255, 255, 28), (16, 16),
                                       16 - i)
                _cache["puff"] = base

            img = pygame.transform.smoothscale(_cache["puff"], (r * 2, r * 2))
            # humo del color del jefe, apagado
            img.fill((*[int(v * 0.45) + 50 for v in self.theme["light"]],
                      int(230 * (1.0 - k))),
                     special_flags=pygame.BLEND_RGBA_MULT)
            screen.blit(img, img.get_rect(center=(
                q["x"] * z - camera.x, q["y"] * z - camera.y)))