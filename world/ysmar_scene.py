"""Escena de la pelea contra Ysmar (sala central).

Mientras Ysmar habla (y durante toda la pelea): Tumbaldo se esconde en su
casita, Ostragar dice que no se mete y se va atravesando la pared (todavia no
tiene casa), el reloj y las velas se hunden y los slimes huyen. Al terminar
la pelea (ganes o pierdas) todo vuelve.
"""

import math

import pygame

from world.arena import draw_text
from world.npcs import NPC_SPOTS, DOOR_DEPTH, DOOR_SPEED

LINE = "No me voy a meter en tus asuntos, niño."
LINE_TIME = 3.0          # lo que Ostragar se queda hablando
SINK_TIME = 2.2          # reloj y velas: cuanto tardan en hundirse
LEAVE_SPEED = 30.0       # paso de Ostragar
LEAVE_X = 765            # donde termina de atravesar la pared izquierda
WALL_X = 828             # donde empieza la pared
ELDER_WAIT = 0.9         # Tumbaldo tarda un momento en reaccionar
ELDER_FROM = (985, 462)  # desde donde corre si estaba en la puerta


class YsmarScene:

    def __init__(self):

        self.active = False
        self.t = 0.0
        self.ostragar = None

    def tick(self, dt, game):

        want = game.ysmar.fighting and game._m1_here()

        game.ysmar_clear = want

        npcs = {npc.key: npc for npc in game.npcs}
        elder, self.ostragar = npcs["enano"], npcs["guerrero"]

        if want and not self.active:
            self._start(elder)

        elif not want and self.active:
            self._finish(elder)

        self.active = want
        self.t += dt

        game.reloj.set_sink(
            game.reloj.sink + (dt if want else -dt) / SINK_TIME)

        if want:
            game.slimes.flee_scene(dt)
            self._hide_elder(dt, elder)
            self._leave(dt, self.ostragar)

        elif self.ostragar.ghost < 1.0:
            # reaparece en su puesto
            self.ostragar.ghost = min(1.0, self.ostragar.ghost + dt / 1.5)
            self.ostragar.alpha = 255 * self.ostragar.ghost

    def _start(self, elder):

        self.t = 0.0
        self.ostragar.scripted = True
        self.ostragar.facing = self.ostragar.last_facing = "right"

        elder.scripted = True

        # para que SE VEA como se esconde: si estaba adentro o pegado a la
        # puerta, arranca unos pasos afuera
        if elder.state in ("inside", "enter", "exit") \
                or elder.x > elder.home[0] - 45:
            elder.x, elder.y = ELDER_FROM
            elder.alpha = 255.0
            elder.state = "idle"

        if elder.state in ("idle", "walk", "to_home"):
            elder.state = "to_home"

    def _hide_elder(self, dt, npc):

        home_x, home_y = npc.home
        npc.moving = False

        # un momento de susto antes de salir corriendo
        if self.t < ELDER_WAIT:
            return

        if npc.state == "to_home":

            dx, dy = home_x - npc.x, home_y - npc.y
            dist = math.hypot(dx, dy)

            if dist < 1.5:
                npc.state = "enter"
                return

            step = min(dist, 34.0 * dt)      # apurado, para ser viejo
            npc.x += dx / dist * step
            npc.y += dy / dist * step
            npc.moving = True

            if abs(dx) > abs(dy):
                npc.facing = "left" if dx < 0 else "right"
            else:
                npc.facing = "up" if dy < 0 else "down"

        elif npc.state == "enter":

            npc.x += DOOR_SPEED * dt
            npc.moving = True
            npc.facing = "right"
            npc.alpha = max(0.0, 255.0 * (1.0 - (npc.x - home_x) / DOOR_DEPTH))

            if npc.x >= home_x + DOOR_DEPTH:
                npc.state = "inside"
                npc.alpha = 0.0
                npc.moving = False

        npc.last_facing = npc.facing

        if npc.moving:
            npc.walk_t += dt

    def _leave(self, dt, npc):

        npc.moving = False

        if self.t < LINE_TIME or npc.ghost <= 0:
            return

        npc.x -= LEAVE_SPEED * dt
        npc.facing = npc.last_facing = "left"
        npc.moving = True
        npc.walk_t += dt

        # se desvanece mientras atraviesa la pared
        npc.ghost = max(0.0, min(1.0, (npc.x - LEAVE_X) / (WALL_X - LEAVE_X)))
        npc.alpha = 255 * npc.ghost

    def _finish(self, elder):

        # Ostragar vuelve a su puesto, todavia invisible
        npc = self.ostragar
        npc.x, npc.y = NPC_SPOTS["guerrero"]["feet"]
        npc.scripted = False
        npc.moving = False
        npc.state = "idle"
        npc.timer = 8.0

        # Tumbaldo sale otra vez de su casita
        elder.scripted = False
        home_x, home_y = elder.home

        if elder.state in ("inside", "enter"):
            elder.x, elder.y = home_x + DOOR_DEPTH, home_y
            elder.state = "exit"
            elder.facing = elder.last_facing = "left"

        else:
            elder.state = "idle"
            elder.timer = 1.0

    def draw(self, screen, camera):

        npc = self.ostragar

        if not self.active or npc is None or self.t > LINE_TIME + 0.5:
            return

        x, y = camera.apply(pygame.Rect(int(npc.x), int(npc.y), 1, 1)).topleft

        box = pygame.Rect(0, 0, 440, 40)
        box.midbottom = (x, y - npc.screen_height - 8)
        box.clamp_ip(screen.get_rect().inflate(-16, -16))

        pygame.draw.rect(screen, (28, 22, 20), box, border_radius=10)
        pygame.draw.rect(screen, (170, 140, 100), box, 3, border_radius=10)
        draw_text(screen, LINE, 26, (240, 230, 210), center=box.center)