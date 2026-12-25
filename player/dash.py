"""Dash: el poder de la primera gema de Orkun.

Impulso corto en la direccion en que te mueves, con siluetas y destellos
verdes que quedan atras. Respeta las paredes (usa el mismo movimiento de
siempre) y no da invulnerabilidad.
"""
import math
import random

import pygame


DASH_SPEED = 380.0      # px del mundo por segundo (caminando son 95)
DASH_TIME = 0.16        # dura: unos 60 px de recorrido
DASH_COOLDOWN = 0.7

GHOST_EVERY = 0.025
GHOST_LIFE = 0.28
SPARK_LIFE = 0.45

GREEN = (80, 255, 140)
GREEN_CORE = (215, 255, 225)

FACING = {
    "left": (-1, 0),
    "right": (1, 0),
    "up": (0, -1),
    "down": (0, 1),
}


def draw_spark(surface, x, y, r, alpha, color=GREEN, core=GREEN_CORE):
    """Destello de 4 puntas, como el brillo de la gema."""

    size = int(r * 2) + 4
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2
    thin = r * 0.22

    pygame.draw.polygon(layer, (*color, alpha), [
        (c, c - r), (c + thin, c - thin), (c + r, c), (c + thin, c + thin),
        (c, c + r), (c - thin, c + thin), (c - r, c), (c - thin, c - thin),
    ])
    pygame.draw.circle(layer, (*core, alpha), (c, c), max(1, r * 0.25))

    surface.blit(layer, (x - c, y - c))


def green_silhouette(frame, size):
    """El personaje teñido de verde (para las estelas)."""

    img = pygame.transform.smoothscale(frame, size)
    img.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
    img.fill((*GREEN, 0), special_flags=pygame.BLEND_RGBA_ADD)

    return img


class Dash:

    def __init__(self):

        self.reset()

    def reset(self):

        self.left = 0.0
        self.cooldown = 0.0
        self.vec = (0, 0)
        self.ghosts = []     # [image_rect, cuadro, vida]
        self.sparks = []     # [x, y, vx, vy, vida, radio]
        self._ghost_t = 0.0
        self._rest = [0.0, 0.0]

    @property
    def active(self):

        return self.left > 0

    def start(self, player):

        if self.active or self.cooldown > 0 or player.grabbed or player.trapped:
            return False

        dx, dy = player.movement._read_input()

        if not dx and not dy:
            dx, dy = FACING.get(player.direction, (0, 1))

        length = math.hypot(dx, dy)

        self.vec = (dx / length, dy / length)
        self.left = DASH_TIME
        self.cooldown = DASH_COOLDOWN
        self._ghost_t = 0.0
        self._rest = [0.0, 0.0]

        player.kb_vel = pygame.Vector2()

        return True

    def move(self, dt, player, collision_map):
        """Avanza el impulso (reemplaza al caminar mientras dura)."""

        step = min(dt, self.left)
        self.left -= step

        steps = []

        for i in range(2):
            self._rest[i] += self.vec[i] * DASH_SPEED * step
            steps.append(int(self._rest[i]))
            self._rest[i] -= steps[i]

        player.movement._move(player.rect, collision_map, steps[0], 0)
        player.movement._move(player.rect, collision_map, 0, steps[1])

    def update(self, dt, player):
        """Estelas y destellos; se llama despues de mover al personaje."""

        self.cooldown = max(0.0, self.cooldown - dt)

        for g in self.ghosts:
            g[2] -= dt

        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt

        self.ghosts = [g for g in self.ghosts if g[2] > 0]
        self.sparks = [s for s in self.sparks if s[4] > 0]

        if not self.active:
            return

        self._ghost_t -= dt

        if self._ghost_t <= 0:
            self._ghost_t = GHOST_EVERY
            self.ghosts.append(
                [player.image_rect.copy(), player.current_frame(), GHOST_LIFE]
            )

        for _ in range(3):
            self.sparks.append([
                player.rect.centerx + random.uniform(-7, 7),
                player.rect.centery + random.uniform(-14, 4),
                -self.vec[0] * 30 + random.uniform(-18, 18),
                -self.vec[1] * 30 + random.uniform(-18, 18),
                SPARK_LIFE * random.uniform(0.6, 1.0),
                random.uniform(1.5, 3.5),
            ])

    def draw(self, screen, camera):

        for rect, frame, life in self.ghosts:

            dest = camera.apply(rect)

            # el personaje se dibuja sin el zoom de la camara (ver Player.draw)
            h = rect.height
            w = max(1, round(frame.get_width() * h / frame.get_height()))

            img = green_silhouette(frame, (w, h))
            img.set_alpha(int(130 * life / GHOST_LIFE))

            screen.blit(img, img.get_rect(midbottom=dest.midbottom))

        for x, y, _, _, life, radius in self.sparks:

            k = min(1.0, life / SPARK_LIFE)

            draw_spark(
                screen,
                x * camera.zoom - camera.x,
                y * camera.zoom - camera.y,
                max(2.0, radius * camera.zoom * (0.4 + 0.6 * k)),
                int(255 * k),
            )