"""Escena de la pelea contra Ysmar (sala central).

Mientras Ysmar esta en la sala (hasta que lo venzas): Tumbaldo se esconde en su
casita, Ostragar se mete en la suya (la cueva de arriba
a la izquierda), el reloj y las velas se hunden y los slimes huyen. Al terminar
la pelea (cuando lo vences) todo vuelve.
"""

import math

import pygame

from core.audio_manager import audio
from ui.npc_dialog import NPCDialog, NPC_DIALOGS
from world.reloj_cera import CLOCK_BLOCK
from world.npcs import NPC_SPOTS, DOOR_DEPTH, DOOR_SPEED

LINE_TIME = 0.6          # lo que Ostragar tarda en irse
CAVE_DOOR = (857, 429)   # frente al agujero de su cueva
CAVE_IN = (835, 407)     # bien adentro
SINK_TIME = 2.2          # reloj y velas: cuanto tardan en hundirse
LEAVE_SPEED = 34.0       # paso de Ostragar
ELDER_WAIT = 0.9         # Tumbaldo tarda un momento en reaccionar


class YsmarScene:

    def __init__(self):

        self.active = False
        self.t = 0.0
        self.ostragar = None
        self.returning = False   # Ostragar saliendo de su cueva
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

        elif self.returning:
            self._return(dt, game, self.ostragar)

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
            if (game.reloj.sink > 0
                    or npc.state in ("inside", "enter", "exit")):
                return

            # que el reloj no te deje trabado al subir
            if game.player.rect.colliderect(CLOCK_BLOCK):
                game.player.rect.top = CLOCK_BLOCK.bottom
                px, py = game.player.rect.center

            # se acerca todo lo que puede sin salir de su zona
            area = npc.area
            gx, gy = px, py + 6

            if area.inflate(24, 24).collidepoint(px, py):
                gx = px + (22 if px < area.centerx else -22)

            self.path = [(max(area.left, min(area.right, gx)),
                          max(area.top, min(area.bottom, gy)))]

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
        self.returning = False
        self.ostragar.scripted = True
        self.ostragar.facing = self.ostragar.last_facing = "right"

        elder.scripted = True

        if elder.state == "exit":        # justo salia: vuelve a entrar
            elder.state = "enter"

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

    @staticmethod
    def _walk(dt, npc, goal):
        """Un paso de Ostragar hacia `goal`; True si ya llego."""

        dx, dy = goal[0] - npc.x, goal[1] - npc.y
        dist = math.hypot(dx, dy)
        step = LEAVE_SPEED * dt

        if dist <= step:
            npc.x, npc.y = goal
            return True

        npc.x += dx / dist * step
        npc.y += dy / dist * step
        npc.moving = True
        npc.walk_t += dt

        if abs(dx) > abs(dy) * 0.8:
            npc.facing = "left" if dx < 0 else "right"
        else:
            npc.facing = "up" if dy < 0 else "down"

        npc.last_facing = npc.facing

        return False

    @staticmethod
    def _depth(npc):
        """Cuanto se metio en la cueva (0 en la entrada, 1 adentro)."""

        left = math.hypot(npc.x - CAVE_IN[0], npc.y - CAVE_IN[1])

        return max(0.0, min(1.0, 1.0 - left / math.dist(CAVE_DOOR, CAVE_IN)))

    def _leave(self, dt, npc):
        """Camina hasta su cueva y entra por el agujero."""

        npc.moving = False

        if self.t < LINE_TIME or npc.ghost <= 0:
            return

        at_door = npc.cave > 0 or (npc.x, npc.y) == CAVE_DOOR

        if not at_door:
            self._walk(dt, npc, CAVE_DOOR)
            return

        arrived = self._walk(dt, npc, CAVE_IN)
        npc.cave = self._depth(npc)
        npc.alpha = 255 * (1.0 - npc.cave)

        if arrived:
            npc.ghost = npc.alpha = 0.0      # ya esta adentro

    def _return(self, dt, game, npc):
        """Sale de la cueva y vuelve a su puesto."""

        npc.moving = False
        post = NPC_SPOTS["guerrero"]["feet"]

        if not game._m1_here():
            npc.x, npc.y = post
            npc.cave = 0.0

        npc.ghost = 1.0

        if npc.cave > 0:
            arrived = self._walk(dt, npc, CAVE_DOOR)
            npc.cave = 0.0 if arrived else max(0.001, self._depth(npc))
            npc.alpha = 255 * (1.0 - npc.cave)
            return

        npc.alpha = 255.0

        if self._walk(dt, npc, post):
            self.returning = False
            npc.scripted = False
            npc.moving = False
            npc.state = "idle"
            npc.timer = 8.0

    def _finish(self, elder):

        # Ostragar sale de su cueva y vuelve caminando (ver _return)
        self.returning = True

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