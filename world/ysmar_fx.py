"""Efectos verdes de Ysmar: brillos sumados y particulas, sin imagenes.
Todos reciben puntos ya en pantalla y el zoom `z`."""

import math
import random

import pygame

V = pygame.Vector2
_cache = {}


def dot(screen, p, radius, color, k=1.0):
    """Punto de luz difuso (suma color)."""

    r = max(1, int(radius))
    level = int(min(1.0, k) * 8 + 0.5)

    if level <= 0:
        return

    key = (r, color, level)

    if key not in _cache:
        s = pygame.Surface((r * 2, r * 2))

        for i in range(r, 0, -1):
            f = (1.0 - (i - 1) / r) ** 1.3 * level / 8
            pygame.draw.circle(s, [int(c * f) for c in color], (r, r), i)

        _cache[key] = s

    screen.blit(_cache[key], (int(p[0]) - r, int(p[1]) - r),
                special_flags=pygame.BLEND_RGB_ADD)


def ring(screen, center, radius, z, t):
    """El circulo: fuego verde que ondea, con chispas que suben."""

    c = V(center)

    for i in range(210):
        a = i * math.tau / 210
        wave = math.sin(a * 7 + t * 3) + math.sin(a * 13 - t * 5)
        p = c + V(math.cos(a), math.sin(a)) * (radius + wave * 0.9) * z
        dot(screen, p, (4.5 + wave) * z, (9, 50, 22))
        dot(screen, p, 1.8 * z, (55, 145, 80), 0.75 + wave * 0.12)

    for i in range(44):
        ph = (t * 0.8 + i * 0.618) % 1.0
        a = i * 2.399 + t * 0.12
        p = c + V(math.cos(a), math.sin(a)) * radius * z
        p += V(math.sin(ph * 6 + i) * 3, -ph * 17) * z
        dot(screen, p, (2.8 - 2.0 * ph) * z, (130, 255, 150), 1 - ph)


def beam(screen, center, angle, length, z, t, k=1.0, warn=False):
    """Un brazo de la cruz: rayo de energia."""

    c = V(center)
    d = V(math.cos(angle), math.sin(angle))
    n = V(-d.y, d.x)
    core = (190, 255, 200) if warn else (70, 180, 100)
    bolt = []

    rng = random.Random(int(t * 18) * 31 + int(angle * 10))

    for i in range(8, int(length) + 1, 3):
        wave = math.sin(i * 0.35 - t * 14) + 0.5 * math.sin(i * 0.9 + t * 23)
        p = c + (d * i + n * wave * 0.8) * z
        dot(screen, p, 5.5 * z, (8, 62, 26), k)
        dot(screen, p, 2.4 * z, core, k)
        jag = rng.uniform(-3.5, 3.5)
        if i % 9 == 8:
            bolt.append(c + (d * i + n * jag) * z)

    if k >= 1.0 and len(bolt) > 1:
        pygame.draw.lines(screen, (205, 255, 210), False, bolt,
                          max(1, int(z * 0.7)))

    for i in range(9):
        ph = (t * 0.9 + i / 9) % 1.0
        p = c + (d * ph * length + n * math.sin(i * 5 + t * 6) * 6) * z
        dot(screen, p, 2.4 * z, (150, 255, 170), k * (1 - ph * 0.6))

    dot(screen, c + d * length * z, 10 * z, (40, 170, 80), k)


def orb(screen, pos, velocity, z, t, dark=False, size=1.0):
    """Orbe con estela. El oscuro (no se devuelve) es negro y con puas."""

    p = V(pos)
    z *= size

    if velocity is not None and velocity.length_squared():
        d = velocity.normalize()
        n = V(-d.y, d.x)

        for i in range(9, 0, -1):
            q = p + (-d * i * 3.2 + n * math.sin(i * 1.3 - t * 14) * i * 0.25) * z

            if dark:
                pygame.draw.circle(screen, (8, 20, 12), q,
                                   max(1, int((4 - i * 0.4) * z)))
            else:
                dot(screen, q, (6 - i * 0.5) * z, (40, 160, 75), 1 - i / 10)

    if dark:
        dot(screen, p, 11 * z, (10, 80, 35))
        spikes = [
            p + V((8 if i % 2 == 0 else 4.5) * z, 0).rotate(i * 30 + t * 220)
            for i in range(12)
        ]
        pygame.draw.polygon(screen, (6, 14, 9), spikes)
        pygame.draw.polygon(screen, (120, 210, 130), spikes,
                            max(1, int(z * 0.6)))
        return

    dot(screen, p, 13 * z, (25, 120, 55))
    dot(screen, p, 7 * z, (110, 235, 140))
    dot(screen, p, 3.5 * z, (235, 255, 235))

    for i in range(4):
        q = p + V((7 + math.sin(t * 9 + i)) * z, 0).rotate(i * 90 + t * 300)
        dot(screen, q, 2.2 * z, (170, 255, 185))


def make_boom():
    """Particulas de la explosion: (angulo, velocidad, vida, tamaño)."""

    return [(random.uniform(0, math.tau), random.uniform(50, 270),
             random.uniform(0.5, 1.5), random.uniform(2.0, 4.5))
            for _ in range(130)]


def boom(screen, origin, parts, z, age):

    o = V(origin)

    if age < 0.35:
        dot(screen, o, 60 * z * (0.5 + age * 2), (150, 255, 170),
            1 - age / 0.35)

    # dos ondas expansivas
    for delay in (0.0, 0.18):
        k = (age - delay) / 0.6

        if 0 < k < 1:
            for i in range(60):
                p = o + V((8 + 100 * k) * z, 0).rotate(i * 6)
                dot(screen, p, 4 * z, (60, 210, 100), 1 - k)

    for angle, speed, life, size in parts:
        if age >= life:
            continue

        left = 1 - age / life
        d = speed * (1 - math.exp(-3 * age)) / 3
        p = o + V(math.cos(angle) * d,
                  math.sin(angle) * d + 30 * age * age) * z
        dot(screen, p, size * 2.2 * z * left, (50, 200, 90), left)
        pygame.draw.circle(screen, (180, 255, 190), p,
                           max(1, int(size * 0.55 * z * left)))


def flame(screen, pos, z, t, k):
    """Columna de fuego verde (las explosiones)."""

    p = V(pos)
    top = min(1.0, t * 7)
    dot(screen, p, 13 * z * k, (30, 140, 60), k)

    for i in range(11):
        u = (i / 11 + t * 1.8) % 1.0
        q = p + V(math.sin(u * 9 + p.x) * 4 * u, -u * 62 * top) * z
        dot(screen, q, (8 - 6 * u) * z, (45, 190, 85), k * (1 - u * 0.6))
        dot(screen, q, (3 - 2 * u) * z, (200, 255, 210), k * (1 - u))


def embers(screen, center, z, t, radius, inside, k):
    """Brasas verdes que suben en la zona peligrosa."""

    c = V(center)

    for i in range(90):
        ph = (t * 0.9 + i * 0.618) % 1.0
        f = (i * 0.754877) % 1.0
        r = radius * math.sqrt(f) if inside else radius + 5 + f * 80
        p = c + (V(r, 0).rotate(i * 137.5) + V(0, -ph * 18)) * z
        dot(screen, p, (3.6 - 2.6 * ph) * z, (90, 235, 120), k * (1 - ph))


def bolt(screen, points, z, k):
    """Relampago con brillo a lo largo de `points` (en pantalla)."""

    for a, b in zip(points, points[1:]):
        for i in range(4):
            dot(screen, V(a).lerp(V(b), i / 4), 6 * z, (20, 120, 50), k)

    if len(points) > 1:
        pygame.draw.lines(screen, (220, 255, 225), False, points,
                          max(1, int(z * k)))