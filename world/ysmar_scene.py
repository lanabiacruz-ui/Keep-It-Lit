"""Escena de la pelea contra Ysmar (sala central).

Mientras Ysmar esta en la sala (hasta que lo venzas): Tumbaldo se esconde en su
casita, Ostragar se va atravesando la pared (todavia no
tiene casa), el reloj y las velas se hunden y los slimes huyen. Al terminar
la pelea (cuando lo vences) todo vuelve.
"""

import math

import pygame

from core.audio_manager import audio
from ui.npc_dialog import NPCDialog, NPC_DIALOGS
from world.reloj_cera import CLOCK_BLOCK, CLOCK_CENTER
from world.npcs import NPC_SPOTS, DOOR_DEPTH, DOOR_SPEED

LINE_TIME = 0.6          # lo que Ostragar tarda en irse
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
        self.reward = None       # None, "wait", "walk" o "talk"
        self.path = []
        self.dialog = None

    def tick(self, dt, game):

        want = game.ysmar.present and game._m1_here()

        fighting = want and game.ysmar.fighting
        game.ysmar_clear = fighting

        npcs = {npc.key: npc for npc in game.npcs}
        elder, self.ostragar = npcs["enano"], npcs["guerrero"]

        if want and not self.active:
            self._start(elder)

        elif not want and self.active:
            self._finish(elder)

            if game.ysmar.dead:      # ganaste: Tumbaldo viene a pagarte
                self.reward = "wait"

        self.active = want
        self.t += dt

        game.reloj.set_sink(
            game.reloj.sink + (dt if want else -dt) / SINK_TIME)

        if want:
            if fighting:
                game.slimes.flee_scene(dt)

            self._hide_elder(dt, elder)
            # se va recien cuando terminan de hablar
            if game.ysmar.state in ("intro", "ready"):
                self.t = min(self.t, ELDER_WAIT + 0.5)

            self._leave(dt, self.ostragar)

        elif self.ostragar.ghost < 1.0:
            # reaparece en su puesto
            self.ostragar.ghost = min(1.0, self.ostragar.ghost + dt / 1.5)
            self.ostragar.alpha = 255 * self.ostragar.ghost

        if self.reward:
            self._reward(dt, game, elder)

    def _reward(self, dt, game, npc):
        """Con el reloj arriba, Tumbaldo sale, camina hasta ti y te paga."""

        if not game._m1_here():
            self._release(npc)
            return

        if self.reward == "talk":
            if game.tutorial is not self.dialog or not self.dialog.active:
                self._release(npc)
            return

        px, py = game.player.rect.center

        if self.reward == "wait":
            if (game.reloj.sink > 0 or self.ostragar.ghost < 1.0
                    or npc.state in ("inside", "enter", "exit")):
                return

            # que el reloj no te deje trabado al subir
            if game.player.rect.colliderect(CLOCK_BLOCK):
                game.player.rect.top = CLOCK_BLOCK.bottom
                px, py = game.player.rect.center

            side = 28 if npc.x >= px else -28
            goal = (px + side, py + 6)
            clock = pygame.Rect(0, 0, 60, 56)
            clock.center = CLOCK_CENTER
            self.path = [goal]

            # rodea el reloj por abajo en vez de atravesarlo
            if clock.clipline((npc.x, npc.y), goal):
                self.path.insert(0, (clock.centerx, clock.bottom + 12))

            npc.scripted = True
            self.reward = "walk"

        tx, ty = self.path[0]
        dx, dy = tx - npc.x, ty - npc.y
        dist = math.hypot(dx, dy)

        if dist > 1.5:
            step = min(dist, 42.0 * dt)
            npc.x += dx / dist * step
            npc.y += dy / dist * step
            npc.moving = True
            npc.walk_t += dt
        else:
            self.path.pop(0)

        if self.path:
            if abs(dx) > abs(dy):
                npc.facing = "left" if dx < 0 else "right"
            else:
                npc.facing = "up" if dy < 0 else "down"
            npc.last_facing = npc.facing
            return

        npc.moving = False
        npc.facing = npc.last_facing = "left" if px < npc.x else "right"

        # si justo hay otro panel abierto, espera a que se cierre
        if game.tutorial is not None and game.tutorial.active:
            return

        book = game.quests
        quest = book.current()

        if quest is None or quest["id"] != "ysmar" or not book.is_ready(game):
            self._release(npc)
            return

        pages, on_close = book.talk(game)
        audio.play(NPC_DIALOGS["enano"]["greet"])
        self.dialog = NPCDialog(
            (game.width, game.height), "enano", pages=pages)
        self.dialog.on_close = on_close
        game.tutorial = self.dialog
        self.reward = "talk"

    def _release(self, npc):

        if self.reward in ("walk", "talk"):
            npc.scripted = False
            npc.moving = False
            npc.state = "idle"
            npc.timer = 3.0

        self.reward = None
        self.dialog = None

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