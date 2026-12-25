"""Golpe cargado verde: el poder de la gema de Stonun.

Se mantiene el click, el personaje junta energia y al soltar lanza un tajo
largo y ancho que empuja a todo lo que alcanza y a lo que tenga encima.
"""
import math
import random

import pygame

from player.dash import GREEN, GREEN_CORE, draw_spark


CHARGE_TIME = 1.0      # segundos manteniendo el click
SHOW_AFTER = 0.25      # un click normal no muestra nada

REACH = 72             # largo del tajo (el golpe normal llega a 26)
ARC = math.radians(130)     # ancho (el normal es de 100 grados)
AROUND = 40            # los que estan encima se empujan aunque esten atras

DAMAGE_MULT = 3        # sobre el daño de tu luz

PUSH_SPEED = 360.0     # px del mundo por segundo al empezar el empujon
PUSH_TIME = 0.28
WAVE_TIME = 0.42


class ChargeAttack:

    def __init__(self):

        self.reset()

    def reset(self):

        self.holding = False
        self.t = 0.0
        self.clock = 0.0
        self.ready_at = 0.0
        self.waves = []     # [x, y, angulo, edad]
        self.pushes = []    # [enemigo, direccion, tiempo, resto_x, resto_y]

    @property
    def ready(self):

        return self.t >= CHARGE_TIME

    def cancel(self):

        self.holding = False
        self.t = 0.0

    def hold(self, dt):
        """Suma carga; True justo en el instante en que se completa."""

        was = self.ready
        self.t = min(CHARGE_TIME, self.t + dt)

        if self.ready and not was:
            self.ready_at = self.clock
            return True

        return False

    @staticmethod
    def zone(target, pivot, aim):
        """'tajo' si lo corta, 'cerca' si solo lo empuja, None si no llega."""

        dx = target.rect.centerx - pivot[0]
        dy = target.rect.centery - pivot[1]
        dist = math.hypot(dx, dy)
        size = max(target.rect.width, target.rect.height) / 2

        diff = abs((math.atan2(dy, dx) - aim + math.pi) % math.tau - math.pi)

        if dist <= REACH + size and diff <= ARC / 2 + size / max(dist, 1.0):
            return "tajo"

        return "cerca" if dist <= AROUND + size else None

    def release(self, pivot, aim):

        self.waves.append([pivot[0], pivot[1], aim, 0.0])
        self.cancel()

    def push(self, target, origin):

        away = pygame.Vector2(target.rect.center) - pygame.Vector2(origin)

        if away.length_squared() < 0.01:
            away = pygame.Vector2(0, 1)

        self.pushes.append([target, away.normalize(), PUSH_TIME, 0.0, 0.0])

    def update(self, dt, movement, collision_map):

        self.clock += dt

        for w in self.waves:
            w[3] += dt

        self.waves = [w for w in self.waves if w[3] < WAVE_TIME]

        for p in self.pushes:

            target, direction = p[0], p[1]
            speed = PUSH_SPEED * max(0.0, p[2] / PUSH_TIME)
            p[2] -= dt
            p[3] += direction.x * speed * dt
            p[4] += direction.y * speed * dt
            sx, sy = int(p[3]), int(p[4])
            p[3] -= sx
            p[4] -= sy

            # se mueve una copia: respeta las paredes
            moved = target.rect.copy()
            movement._move(moved, collision_map, sx, 0)
            movement._move(moved, collision_map, 0, sy)

            dx = moved.x - target.rect.x
            dy = moved.y - target.rect.y
            target.rect.topleft = moved.topleft

            pos = getattr(target, "pos", None)

            if pos is not None:
                pos.x += dx
                pos.y += dy

        self.pushes = [p for p in self.pushes if p[2] > 0]

    def draw(self, screen, camera, pivot):

        zoom = camera.zoom

        if self.holding and self.t >= SHOW_AFTER:
            self._draw_charging(
                screen,
                pivot[0] * zoom - camera.x,
                pivot[1] * zoom - camera.y,
                zoom,
            )

        for x, y, aim, age in self.waves:
            draw_wave(
                screen, (x * zoom - camera.x, y * zoom - camera.y),
                aim, age / WAVE_TIME, REACH * zoom,
            )

    def glow(self):
        """(fuerza, listo, destello) para pintar el cuerpo, o None."""

        if not self.holding or self.t < SHOW_AFTER:
            return None

        k = min(1.0, (self.t - SHOW_AFTER) / (CHARGE_TIME - SHOW_AFTER))
        since = self.clock - self.ready_at
        flash = max(0.0, 1 - since / 0.2) if self.ready else 0.0

        return k, self.ready, flash

    def _draw_charging(self, screen, cx, cy, zoom):
        """Motas de luz que se juntan en el cuerpo y, ya cargado, suben."""

        k = min(1.0, (self.t - SHOW_AFTER) / (CHARGE_TIME - SHOW_AFTER))

        for i in range(12):
            p = (self.clock * (0.8 if self.ready else 1.5) + i * 0.381 + (i % 3) * 0.11) % 1.0

            if self.ready:
                x = cx + math.sin(i * 2.4 + p * 3) * 11 * zoom
                y = cy + (9 - 30 * p) * zoom
                alpha = math.sin(math.pi * p)

            else:
                a = i * 2.39996 + p * 1.6
                r = (30 - 24 * p) * zoom
                x = cx + math.cos(a) * r
                y = cy + math.sin(a) * r
                alpha = p * (0.4 + 0.6 * k)

            mote(screen, x, y, max(1.0, (0.3 + 0.3 * k) * zoom), alpha)


def mote(surface, x, y, r, alpha):
    """Punto de luz suave."""

    size = int(r * 6) + 2
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2

    for mult, color, a in ((3, GREEN, 40), (1.8, GREEN, 110),
                           (0.9, GREEN_CORE, 255)):
        pygame.draw.circle(layer, (*color, int(a * alpha)), (c, c), r * mult)

    surface.blit(layer, (x - c, y - c))


def draw_wave(surface, center, aim, k, reach):
    """Media luna verde que sale disparada desde `center`. k va de 0 a 1."""

    out = 1 - (1 - min(1.0, k * 1.6)) ** 3
    fade = 1.0 if k < 0.45 else max(0.0, (1 - k) / 0.55)
    radius = reach * (0.35 + 0.65 * out)

    size = int(reach * 2.3)
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2

    for thick, color, alpha in (
        (0.52, GREEN, 60),
        (0.34, (30, 200, 110), 170),
        (0.22, GREEN, 235),
        (0.08, GREEN_CORE, 255),
    ):
        outer, inner = [], []

        for i in range(25):
            u = i / 24
            a = aim - ARC / 2 + ARC * u
            half = reach * thick * math.sin(math.pi * u) / 2

            for r, pts in ((radius + half * 0.4, outer),
                           (radius - half * 1.6, inner)):
                pts.append((c + math.cos(a) * r, c + math.sin(a) * r))

        pygame.draw.polygon(
            layer, (*color, int(alpha * fade)), outer + inner[::-1]
        )

    # lineas de velocidad detras del tajo
    for i in range(7):
        a = aim - ARC * 0.42 + ARC * 0.84 * i / 6
        r0, r1 = radius * 0.35, radius * (0.7 + 0.08 * (i % 3))
        pygame.draw.line(
            layer, (*GREEN_CORE, int(130 * fade)),
            (c + math.cos(a) * r0, c + math.sin(a) * r0),
            (c + math.cos(a) * r1, c + math.sin(a) * r1),
            max(1, int(reach / 90)),
        )

    surface.blit(layer, (center[0] - c, center[1] - c))

    for i in range(9):
        a = aim - ARC / 2 + ARC * i / 8 + random.uniform(-0.05, 0.05)
        r = radius * random.uniform(0.95, 1.15)
        draw_spark(
            surface, center[0] + math.cos(a) * r, center[1] + math.sin(a) * r,
            max(2.0, reach * 0.055 * fade), int(255 * fade),
        )