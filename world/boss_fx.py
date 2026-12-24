"""Efectos visuales de la Piña jefa: magia verde, nube toxica y lineas.

Solo dibujan (no cambian golpes ni tiempos). Las superficies se guardan para
no rehacerlas en cada cuadro.
"""

import math
import random

import pygame

_cache = {}

CLOUD_FRAMES = 12


def _remember(key, make):

    surf = _cache.get(key)

    if surf is None:

        if len(_cache) > 200:
            _cache.clear()

        surf = _cache[key] = make()

    return surf


def _glow(radius, color, alpha):
    """Disco difuminado: mas intenso hacia el centro."""

    def make():

        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)

        for i in range(8, 0, -1):
            pygame.draw.circle(
                s, (*color, int(alpha * (9 - i) / 8)),
                (radius, radius), max(1, radius * i // 8)
            )

        return s

    return _remember(("glow", radius, color, alpha), make)


def _spark(screen, x, y, size, color):
    """Estrellita de cuatro puntas."""

    thin = max(1, size // 3)

    pygame.draw.polygon(screen, color, (
        (x, y - size), (x + thin, y - thin), (x + size, y),
        (x + thin, y + thin), (x, y + size), (x - thin, y + thin),
        (x - size, y), (x - thin, y - thin),
    ))


# ------------------------------------------------------------------ nube

def _cloud(r, frame):

    def make():

        s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)

        phase = math.tau * frame / CLOUD_FRAMES
        line = max(2, r // 22)

        # bolas de la nube: (x, y, radio). Ninguna pasa del radio que frena
        puffs = [(r, r, r * 0.62)]

        for i in range(8):

            a = math.tau * i / 8
            size = r * (0.34 + 0.05 * math.sin(phase + i * 2.3))
            dist = r - size - line

            puffs.append((
                r + math.cos(a) * dist, r + math.sin(a) * dist, size
            ))

        # borde, relleno y luces: queda una sola silueta de nube
        for x, y, size in puffs:
            pygame.draw.circle(s, (24, 74, 42), (x, y), size + line)

        for x, y, size in puffs:
            pygame.draw.circle(s, (58, 150, 72), (x, y), size)

        for x, y, size in puffs:
            pygame.draw.circle(
                s, (86, 188, 84), (x - size * 0.10, y - size * 0.16),
                size * 0.74
            )

        for i, (x, y, size) in enumerate(puffs[1::2]):
            wob = math.sin(phase + i * 1.7) * size * 0.08
            pygame.draw.circle(
                s, (150, 232, 116), (x - size * 0.22 + wob, y - size * 0.30),
                size * 0.34
            )

        # remolino en el medio
        for arm in range(3):

            pts = []

            for k in range(10):
                a = phase / 3 + math.tau * arm / 3 + k * 0.32
                d = r * (0.08 + 0.042 * k)
                pts.append((r + math.cos(a) * d, r + math.sin(a) * d))

            pygame.draw.lines(s, (188, 255, 140), False, pts, line)

        # transparencia grabada en los pixeles (mucho mas rapido de dibujar)
        s.fill((255, 255, 255, 165), special_flags=pygame.BLEND_RGBA_MULT)

        return s.premul_alpha()

    return _remember(("cloud", r, frame), make)


def draw_cloud(screen, center, r, t, seed):

    cx, cy = center

    frame = int(t * 8 + seed * 5) % CLOUD_FRAMES
    screen.blit(
        _cloud(r, frame), (cx - r, cy - r),
        special_flags=pygame.BLEND_PREMULTIPLIED
    )

    # burbujitas que suben
    for i in range(6):

        k = (t * 0.55 + i / 6 + seed * 0.37) % 1.0
        x = cx + math.sin(i * 2.4 + seed) * r * 0.65
        y = cy + r * 0.45 - k * r * 1.2
        size = max(1, int(r * 0.07 * math.sin(k * math.pi)))

        pygame.draw.circle(screen, (200, 255, 150), (x, y), size, 2)


# ------------------------------------------------------------------ lineas

def draw_lines(layer, pts, count, width, t, dashing):
    """El recorrido de la embestida como un rayo de magia."""

    segments = list(zip(pts[:count], pts[1:count + 1]))
    pulse = 0.5 + 0.5 * math.sin(t * 14.0)

    # la franja que pega: borde oscuro, resplandor y centro
    for color, w in (
        ((20, 120, 50, 110), width),
        ((45, 215, 80, int(80 + 40 * pulse)), int(width * 0.80)),
        ((150, 255, 120, 75), int(width * 0.42)),
    ):

        for a, b in segments:

            # un cuadrilatero: mucho mas rapido que una linea gruesa
            d = pygame.Vector2(b) - pygame.Vector2(a)

            if d.length_squared() > 1:
                n = pygame.Vector2(-d.y, d.x).normalize() * (w / 2)
                pygame.draw.polygon(layer, color, (
                    pygame.Vector2(a) + n, pygame.Vector2(b) + n,
                    pygame.Vector2(b) - n, pygame.Vector2(a) - n,
                ))
            pygame.draw.circle(layer, color, a, w // 2)
            pygame.draw.circle(layer, color, b, w // 2)

    rng = random.Random(int(t * 18))

    for n, (a, b) in enumerate(segments):

        a = pygame.Vector2(a)
        b = pygame.Vector2(b)
        length = a.distance_to(b)

        if length < 4:
            continue

        along = (b - a) / length
        side = pygame.Vector2(-along.y, along.x)
        steps = max(2, int(length // 34))

        # rayo que chisporrotea por el medio
        bolt = [a]

        for i in range(1, steps):
            bolt.append(
                a.lerp(b, i / steps) + side * rng.uniform(-0.16, 0.16) * width
            )

        bolt.append(b)

        pygame.draw.lines(layer, (110, 255, 100, 230), False, bolt, 7)
        pygame.draw.lines(layer, (240, 255, 215, 255), False, bolt, 3)

        # flechas que avanzan: muestran para donde va
        gap = max(40.0, width * 0.9)
        d = (t * 260.0) % gap
        size = width * 0.24

        while d < length:

            tip = a + along * d
            back = tip - along * size

            pygame.draw.lines(layer, (215, 255, 160, 235), False, (
                back + side * size, tip, back - side * size
            ), 5)

            d += gap

    # sellos magicos girando en cada quiebre
    for n, p in enumerate(pts[1:count + 1]):

        r = int(width * (0.46 + 0.05 * pulse))
        spin = t * (2.5 if n % 2 == 0 else -2.5)

        pygame.draw.circle(layer, (170, 255, 120, 230), p, r, 3)
        pygame.draw.circle(layer, (170, 255, 120, 150), p, int(r * 0.6), 2)

        for k in range(6):

            a = spin + math.tau * k / 6

            _spark(
                layer, p[0] + math.cos(a) * r, p[1] + math.sin(a) * r,
                max(3, r // 6), (235, 255, 200, 255)
            )


# ------------------------------------------------------------------ magia

def draw_magic(screen, cx, cy, px, t, strength, front):
    """Aura, esferas en orbita y chispas. Se llama dos veces: detras del
    cuerpo (front=False) y delante (front=True)."""

    if not front:

        pulse = 0.5 + 0.5 * math.sin(t * 3.4)
        r = max(4, int(px * (0.66 + 0.10 * pulse)) // 4 * 4)
        glow = _glow(r, (80, 255, 110), int(60 + 50 * strength))
        screen.blit(glow, glow.get_rect(center=(cx, cy)))

    orbs = 3 + int(strength * 4)
    size = max(2, px // 18)

    for i in range(orbs):

        base = t * 2.2 + math.tau * i / orbs

        # estela de la esfera (de la punta mas vieja a la mas nueva)
        for k in range(4, -1, -1):

            a = base - k * 0.17

            if (math.sin(a) > 0) != front:
                continue

            x = cx + math.cos(a) * px * 0.66
            y = cy + math.sin(a) * px * 0.24 + math.sin(t * 3 + i) * px * 0.08

            color = (90, 220 + 7 * (4 - k), 90)

            pygame.draw.circle(
                screen, color, (x, y), max(1, size * (5 - k) // 5)
            )

        a = base

        if (math.sin(a) > 0) == front:

            x = cx + math.cos(a) * px * 0.66
            y = cy + math.sin(a) * px * 0.24 + math.sin(t * 3 + i) * px * 0.08

            pygame.draw.circle(screen, (232, 255, 200), (x, y), max(1, size // 2))

    if front:

        for i in range(4 + int(strength * 8)):

            k = (t * 0.7 + i * 0.381) % 1.0
            x = cx + math.sin(i * 12.9) * px * 0.55
            y = cy + px * 0.40 - k * px * 1.15
            s = int(size * 1.4 * math.sin(k * math.pi))

            if s >= 2:
                _spark(screen, x, y, s, (170, 255, 130))
