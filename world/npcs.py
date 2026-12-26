"""NPCs de la sala central del mapa 1: el guerrero (izquierda, con el dibujo
del encapuchado) y el viejo enano (derecha). Son parecidos al jugador, son
solidos y se les habla con la tecla de uso (igual que al vendedor). El guerrero
da unos pasos cerca de su lugar; el viejo (Emberbeard) camina un poco por el
centro del mapa y de vez en cuando entra a su casita (la puerta oscura) un rato
y vuelve a salir.

Para agregar otro NPC: dibujos {sprite}_up/down/left/right.png en
assets/maps/npcs, una linea en NPC_SPOTS (aca) y sus textos en NPC_DIALOGS
(ui/npc_dialog.py). Si falta la linea de NPC_SPOTS el NPC no aparece.
`sprite` es el nombre de los dibujos (si no se pone, es la misma clave).

Para moverlos: cambia `feet` (x, y del mundo, donde pisan) en NPC_SPOTS.
Para que uno camine: `wander` = True y, si quieres, `area` = (x, y, ancho, alto)
por donde da sus pasos. Con `home` = (x, y) (la puerta de su casita) tambien
entra y sale de ahi. Las constantes WANDER_* de mas abajo son la
zona por donde camina, su velocidad y cuanto espera o se queda adentro.
Para cambiarles el tamaño: `scale` (1.0 = el alto del jugador).
Para que alumbren: `light` = radio de su luz (el fosforo del jugador tiene 100,
la vela 200 y la antorcha 250); 0 = no alumbra.
Los dibujos salen de tools/make_npc_sprites.py -> assets/maps/npcs/*.png
(se pueden retocar a mano). Los textos estan en ui/npc_dialog.py.
"""

import math
import random
import time
from pathlib import Path

import pygame

from core.fonts import load_font
from world.shop import Shopkeeper


NPC_DIR = (
    Path(__file__).resolve().parent.parent / "assets" / "maps" / "npcs"
)

# El jugador se dibuja con 74 px de alto para una celda de 226 de la hoja
# (player/player.py): mismo factor para que midan igual, sin zoom.
PLAYER_PX_PER_SHEET_PX = 74 / 226.0

SHEET_SIZE = (260, 300)    # medida de los png de los NPCs

DIRECTIONS = ("up", "down", "left", "right")

# clave -> donde pisan (mundo), escala y hacia donde miran de base
NPC_SPOTS = {
    # Ostragar usa los dibujos del encapuchado (encapuchado_*.png)
    "guerrero": {
        "feet": (841, 489), "scale": 1.15, "facing": "right",
        "sprite": "encapuchado", "light": 170,
        # monta guardia: casi siempre quieto en su puesto; de vez en
        # cuando da un pasito cerca y se queda parado un buen rato
        "wander": True, "area": (829, 481, 30, 18), "idle": (12.0, 25.0),
    },
    # cada uno sobrevive con su propia luz: alumbran como el jugador, pero
    # menos (el fosforo del jugador tiene 100, la vela 200, la antorcha 250)
    "enano": {
        "feet": (1041, 464), "scale": 0.78, "facing": "left",
        "sprite": "enano", "light": 80,
        # camina por el centro y entra a su casita (la puerta oscura de la
        # derecha de la sala central). `home` es donde pisa frente a la puerta
        "wander": True, "home": (1046, 423),
        # no sale de este recuadro (delante de su casita)
        "area": (1020, 412, 32, 86),
    },
    # Phosk: simpatico, no da misiones. Pasea en su rincon, abajo a la izquierda
    "phosk": {
        "feet": (904, 616), "scale": 0.95, "facing": "down",
        "sprite": "phosk", "light": 85,
        "wander": True, "area": (858, 606, 52, 18),
    },
}

# ---- el viejo camina (solo si el NPC tiene "wander")
WANDER_AREA = pygame.Rect(955, 415, 95, 110)    # cerca de su casita (mundo)
WANDER_FAR_AREA = pygame.Rect(880, 425, 160, 175)   # paseos largos, a veces
WANDER_FAR_CHANCE = 0.12     # probabilidad de un paseo largo
DOOR_EDGE_X = 1070           # borde del agujero oscuro de su casita (mundo)
DOOR_DEPTH = 30              # cuanto camina hacia adentro del agujero
DOOR_SPEED = 24.0            # velocidad al entrar o salir (px por segundo)
WANDER_SPEED = 26.0          # px por segundo (es un viejo: va despacio)
GUARD_POSE_TIME = 1.6        # segundos en guardia si intentas pegarle
WANDER_IDLE = (2.0, 5.0)     # segundos que se queda parado entre paseos
WANDER_INSIDE = (8.0, 16.0)  # segundos que se queda adentro de su casita
WANDER_HOME_CHANCE = 0.30    # probabilidad de ir a casa tras pasear un poco

# a que distancia (mundo) se da vuelta para mirarte
LOOK_RADIUS = 80

_prompt_icon = [None]
_marker_font = [None]


class TalkNPC:

    HITBOX = (12, 6)             # caja solida en los pies (mundo)
    TALK = pygame.Rect(-26, -32, 52, 44)   # zona para hablarle (mundo)

    def __init__(self, key, feet, scale=1.0, facing="down", light=0,
                 sprite=None, wander=False, home=None, area=None,
                 idle=None):

        self.key = key
        self.sprite = sprite or key      # nombre de los dibujos
        self.light = float(light)       # radio de su luz (0 = no alumbra)
        self.x, self.y = feet
        self.scale = scale
        self.default_facing = facing
        self.facing = facing

        self.met = False         # ya hablaste con el (primera charla larga)
        self.repeat_i = 0

        # "!" (tiene una mision nueva) o "?" (ya la cumpliste) sobre la
        # cabeza; None = nada. Lo actualiza el juego (states/new_game.py).
        self.marker = None

        self._t = 0.0
        self._phase = (self.x * 0.013) % 6.28
        self._src = {}
        self._scaled = {}
        self._rot = {}

        # caminata (solo con wander=True)
        self.wander = bool(wander)
        self.home = home         # puerta de su casita (None = no tiene)
        self.area = pygame.Rect(area) if area else WANDER_AREA.copy()
        # segundos parado entre paseos (por NPC; si no, el general)
        self.idle = tuple(idle) if idle else WANDER_IDLE
        self.state = "idle"      # idle, walk, to_home, enter, inside, exit
        self.timer = random.uniform(*self.idle)
        self.target = None
        self.alpha = 255.0       # se desvanece al entrar a su casita
        self.cave = 0.0          # cuanto esta metido en su cueva (0..1)
        self.moving = False
        self.walk_t = 0.0
        self.last_facing = facing
        self.stuck_t = 0.0
        self.trips = 0           # paseos desde la ultima vez que fue a casa

        # escenas (world/ysmar_scene.py): scripted = lo mueve la escena;
        # ghost = que tan visible es (0 nada, 1 normal)
        self.scripted = False
        self.ghost = 1.0

        self.guard_until = 0.0   # pose de defensa (ver defend)

    @property
    def inside(self):
        """True mientras esta adentro de su casita (no se ve ni choca)."""

        return self.state == "inside" or self.ghost <= 0

    # ---- datos

    @property
    def screen_height(self):
        """Alto en pantalla (sin zoom, como el sprite del jugador)."""

        return int(round(
            SHEET_SIZE[1] * PLAYER_PX_PER_SHEET_PX * self.scale
        ))

    def hitbox(self):

        if self.inside or self.scripted:
            return pygame.Rect(0, 0, 0, 0)

        r = pygame.Rect(0, 0, *self.HITBOX)
        r.midbottom = (int(self.x), int(self.y))

        return r

    def body_rect(self, zoom):
        """El cuerpo que se ve (mundo): hasta donde llegaria un golpe."""

        if self.inside or self.scripted:
            return pygame.Rect(0, 0, 0, 0)

        zoom = max(0.1, float(zoom))

        r = pygame.Rect(
            0, 0,
            max(10, int(self.screen_height * 0.6 / zoom)),
            max(12, int(self.screen_height * 0.65 / zoom)),
        )
        r.midbottom = (int(self.x), int(self.y))

        return r

    def defend(self, from_pos):
        """Se cubre: te mira y se agacha detras de su guardia."""

        dx = from_pos[0] - self.x
        dy = from_pos[1] - self.y

        if abs(dx) > abs(dy):
            face = "left" if dx < 0 else "right"
        else:
            face = "up" if dy < 0 else "down"

        self.facing = self.last_facing = face
        self.guard_until = time.monotonic() + GUARD_POSE_TIME

    def solid_rect(self):
        """El cuerpo contra el que rebotan los items (mundo): mas ancho y
        alto que la caja de los pies, que es solo para frenar al jugador."""

        if self.inside or self.scripted:
            return pygame.Rect(0, 0, 0, 0)

        w = max(12, int(self.screen_height * 0.19))

        r = pygame.Rect(0, 0, w, int(w * 0.95))
        r.midbottom = (int(self.x), int(self.y) + 1)

        return r

    def talk_rect(self):

        return self.TALK.move(int(self.x), int(self.y))

    def can_talk(self, player):

        if self.inside or self.scripted:
            return False

        return player.rect.colliderect(self.talk_rect())

    def light_source(self, zoom=1.0):
        """(x, y, radio) de su luz para la pasada de oscuridad, o None.
        Parpadea muy poco, como una llama quieta.

        El dibujo mide `screen_height` px de pantalla (no crece con el zoom),
        pero la posicion de la luz si se multiplica por el zoom: por eso el
        desplazamiento hacia arriba (el pecho) se divide por el zoom, y la luz
        queda justo sobre el cuerpo con cualquier zoom de la camara."""

        if self.light < 2 or self.inside:
            return None

        flicker = 1.0 + 0.03 * math.sin(self._t * 5.0 + self._phase)

        up = self.screen_height * 0.45 / max(0.05, float(zoom))

        fade = max(0.0, min(1.0, self.alpha / 255.0))

        return (self.x, self.y - up, self.light * flicker * fade)

    # ---- logica

    def update(self, dt, player=None, game=None):

        self._t += dt

        if self.scripted:
            return

        self.moving = False

        if self.wander and game is not None:
            self._update_wander(dt, player, game)

        if self.moving:
            self.walk_t += dt

        # parado: mira hacia donde estaba yendo (o hacia ti si estas cerca)
        face = self.last_facing if self.wander else self.default_facing

        if self.moving:
            face = self.facing

        elif player is not None:

            dx = player.rect.centerx - self.x
            dy = player.rect.centery - self.y

            if math.hypot(dx, dy) < LOOK_RADIUS:

                # se da vuelta hacia donde estas, en las 4 direcciones:
                # si estas arriba de el, queda de espaldas (sprite "up")
                if abs(dx) > abs(dy):
                    face = "left" if dx < 0 else "right"
                else:
                    face = "up" if dy < 0 else "down"

        self.facing = face

    # ---- caminata del viejo

    def _free(self, x, y, player, game):
        """True si puede pararse en (x, y): piso libre, sin slimes ni jugador."""

        probe = pygame.Rect(0, 0, *self.HITBOX)
        probe.midbottom = (int(x), int(y))

        if not game.collision_map.can_move(probe):
            return False

        wide = probe.inflate(14, 14)

        for s in game.slimes.slimes:

            if not s.dead and not s.gone and wide.colliderect(s.rect):
                return False

        # tampoco se mete en el otro NPC
        for other in getattr(game, "npcs", ()):

            if other is not self and not other.inside:

                if wide.colliderect(other.hitbox().inflate(20, 20)):
                    return False

        if player is not None:

            cur = self.hitbox()

            if wide.colliderect(player.rect) and not cur.inflate(14, 14).colliderect(player.rect):
                return False

        return True

    def _pick_spot(self, player, game):

        for _ in range(14):

            area = self.area

            x = random.randint(area.left, area.right)
            y = random.randint(area.top, area.bottom)

            min_step = min(30, max(area.width, area.height) * 0.6)

            if math.hypot(x - self.x, y - self.y) < min_step:
                continue

            if self._free(x, y, player, game):
                return (x, y)

        return None

    def _step_toward(self, dt, player, game):
        """Un paso hacia self.target. Devuelve True si llego."""

        tx, ty = self.target
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)

        if dist < 2.0:
            return True

        step = min(dist, WANDER_SPEED * dt)
        mx, my = dx / dist * step, dy / dist * step

        moved = False

        for nx, ny in ((self.x + mx, self.y + my),
                       (self.x + mx, self.y),
                       (self.x, self.y + my)):

            if (nx, ny) != (self.x, self.y) and self._free(nx, ny, player, game):
                self.x, self.y = nx, ny
                moved = True
                break

        if moved:
            self.stuck_t = 0.0
            self.moving = True

            if abs(dx) > abs(dy):
                self.facing = "left" if dx < 0 else "right"
            else:
                self.facing = "up" if dy < 0 else "down"

            self.last_facing = self.facing
        else:
            self.stuck_t += dt

        return False

    def _update_wander(self, dt, player, game):

        # si le estas hablando (o estas pegado a el) se queda quieto
        if (
            player is not None
            and self.state in ("idle", "walk", "to_home")
            and self.can_talk(player)
        ):
            return

        st = self.state

        if st == "idle":

            self.timer -= dt

            if self.timer > 0:
                return

            go_home = self.home is not None and self.trips >= 2 and (
                self.trips >= 5 or random.random() < WANDER_HOME_CHANCE
            )

            if go_home:
                self.target = self.home
                self.state = "to_home"
            else:
                spot = self._pick_spot(player, game)

                if spot is None:
                    self.timer = 1.0
                    return

                self.target = spot
                self.state = "walk"
                self.trips += 1

            self.stuck_t = 0.0

        elif st in ("walk", "to_home"):

            arrived = self._step_toward(dt, player, game)

            if self.home is not None or self.key == "phosk":     # ni para esquivar sale de su zona
                self.x = max(self.area.left, min(self.area.right, self.x))
                self.y = max(self.area.top, min(self.area.bottom, self.y))

            if arrived and st == "to_home":
                self.state = "enter"
                self.y = self.home[1]      # justo por el agujero
                self.facing = self.last_facing = "right"    # hacia el agujero

            elif arrived or self.stuck_t > 1.2:
                self.state = "idle"
                self.timer = random.uniform(*self.idle)

        elif st == "enter":

            # camina hacia adentro del agujero oscuro: el dibujo se recorta
            # en el borde (ver draw), asi se va metiendo de verdad
            self.x += DOOR_SPEED * dt
            self.moving = True
            self.facing = self.last_facing = "right"

            k = (self.x - self.home[0]) / float(DOOR_DEPTH)
            self.alpha = max(0.0, 255.0 * (1.0 - k))     # solo para su luz

            if self.x >= self.home[0] + DOOR_DEPTH:
                self.state = "inside"
                self.moving = False
                self.alpha = 0.0
                self.timer = random.uniform(*WANDER_INSIDE)

        elif st == "inside":

            self.timer -= dt

            # no sale si hay alguien parado en la puerta
            if self.timer <= 0 and self._free(
                self.home[0], self.home[1], player, game
            ):
                self.x = self.home[0] + DOOR_DEPTH
                self.y = self.home[1]
                self.state = "exit"
                self.facing = self.last_facing = "left"

        elif st == "exit":

            # sale caminando del agujero (se va viendo a medida que sale)
            self.x -= DOOR_SPEED * dt
            self.moving = True
            self.facing = self.last_facing = "left"

            k = (self.x - self.home[0]) / float(DOOR_DEPTH)
            self.alpha = max(0.0, min(255.0, 255.0 * (1.0 - k)))

            if self.x <= self.home[0]:
                self.x = float(self.home[0])
                self.state = "idle"
                self.alpha = 255.0
                self.timer = random.uniform(1.0, 2.5)
                self.trips = 0

    # ---- dibujo

    def _source(self, facing):

        img = self._src.get(facing)

        if img is not None:
            return img

        img = None

        # primero el nombre exacto; si no esta, cualquiera que empiece igual
        # (por ejemplo "encapuchado_down__1_.png" de una descarga repetida)
        paths = [NPC_DIR / f"{self.sprite}_{facing}.png"]

        try:
            paths += sorted(NPC_DIR.glob(f"{self.sprite}_{facing}*.png"))
        except OSError:
            pass

        for path in paths:

            try:
                img = pygame.image.load(str(path)).convert_alpha()
                break
            except (pygame.error, FileNotFoundError, OSError):
                img = None

        if img is None:

            print(f"[npc] no se encontro el dibujo de {self.sprite} "
                  f"({facing}) en {NPC_DIR}")

            # falta esa direccion: se usa otra del mismo NPC antes que un bulto
            for other in ("down",) + DIRECTIONS:

                if other == facing:
                    continue

                got = self._src.get(other)

                if got is None:

                    try:
                        got = pygame.image.load(
                            str(NPC_DIR / f"{self.sprite}_{other}.png")
                        ).convert_alpha()
                    except (pygame.error, FileNotFoundError, OSError):
                        got = None

                if got is not None:
                    img = got
                    break

        if img is None:
            # sin dibujo: un bulto simple para que no se rompa el juego
            img = pygame.Surface(SHEET_SIZE, pygame.SRCALPHA)
            pygame.draw.ellipse(img, (150, 150, 160), (60, 60, 140, 230))
            pygame.draw.ellipse(img, (20, 20, 24), (60, 60, 140, 230), 5)

        self._src[facing] = img

        return img

    def _sprite(self, facing, height, level):

        key = (facing, height, level)

        img = self._scaled.get(key)

        if img is None:

            src = self._source(facing)

            k = 1.0 + 0.012 * level

            h = max(2, int(height * k))
            w = max(2, int(height * src.get_width() / src.get_height()
                           * (2.0 - k)))

            img = pygame.transform.smoothscale(src, (w, h))

            self._scaled[key] = img

        return img

    def draw(self, screen, camera):

        ax, ay = camera.apply(
            pygame.Rect(int(self.x), int(self.y), 1, 1)
        ).topleft

        height = self.screen_height

        # fuera de pantalla: no se dibuja
        if not screen.get_rect().inflate(height * 2, height * 2).collidepoint(
            ax, ay
        ):
            return

        if self.inside:
            return

        level = int(round(math.sin(self._t * 2.0 + self._phase) * 2))

        img = self._sprite(self.facing, height, level)

        # en guardia: agachado y un poco echado hacia atras
        if time.monotonic() < self.guard_until:

            img = pygame.transform.smoothscale(
                img,
                (int(img.get_width() * 1.08), int(img.get_height() * 0.88)),
            )

        # al caminar: saltito en cada paso y un balanceo de un lado a otro
        hop = 0

        if self.moving:

            wave = math.sin(self.walk_t * 9.0)
            hop = int(round(abs(wave) * 3))
            angle = int(round(wave * 4))

            if angle:
                rkey = (self.facing, height, level, angle)
                rot = self._rot.get(rkey)

                if rot is None:
                    rot = pygame.transform.rotate(img, angle)
                    self._rot[rkey] = rot

                img = rot

        shadow_w = max(6, int(img.get_width() * 0.55))
        shadow = pygame.Surface((shadow_w, max(3, shadow_w // 3)), pygame.SRCALPHA)

        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())

        # entrando o saliendo: solo se ve lo que esta a la izquierda del
        # borde del agujero oscuro
        clip_old = None

        if self.state in ("enter", "exit"):

            edge = camera.apply(
                pygame.Rect(DOOR_EDGE_X, int(self.y), 1, 1)
            ).left

            clip_old = screen.get_clip()
            screen.set_clip(
                clip_old.clip(pygame.Rect(0, 0, max(0, edge), screen.get_height()))
            )

        if self.cave > 0:
            # se mete en el agujero en diagonal: desaparece primero lo de
            # arriba a la izquierda y se va oscureciendo
            img = img.copy()
            shade = int(255 * (1.0 - 0.75 * self.cave))
            img.fill((shade, shade, shade, 255),
                     special_flags=pygame.BLEND_RGBA_MULT)
            cut = (max(0.0, self.cave - 0.3) / 0.7
                   * (img.get_width() + img.get_height()))
            pygame.draw.polygon(img, (0, 0, 0, 0), [(0, 0), (cut, 0), (0, cut)])

        if self.ghost < 1.0:
            img = img.copy()
            img.set_alpha(int(255 * self.ghost))

        elif self.cave < 0.4:
            screen.blit(shadow, shadow.get_rect(center=(ax, ay - 2)))

        screen.blit(img, img.get_rect(midbottom=(ax, ay - hop)))

        if clip_old is not None:
            screen.set_clip(clip_old)

        if self.marker and not self.scripted and self.state not in ("enter", "exit"):
            self._draw_marker(screen, ax, ay - img.get_height() - 4)

    def _draw_marker(self, screen, x, y):
        """El signo de mision, que sube y baja un poquito."""

        key = self.marker

        font = _marker_font[0]

        if font is None:
            font = _marker_font[0] = load_font(46)

        bob = int(round(math.sin(self._t * 4.0) * 3))

        color = (255, 214, 96) if key == "!" else (150, 255, 170)

        text = font.render(key, True, color)
        edge = font.render(key, True, (30, 22, 8))

        rect = text.get_rect(midbottom=(x, y + bob))

        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            screen.blit(edge, rect.move(dx, dy))

        screen.blit(text, rect)

    def draw_prompt(self, screen, camera):
        """El icono de la tecla de uso arriba de la cabeza."""

        if _prompt_icon[0] is None:
            _prompt_icon[0] = Shopkeeper._load_f_icon()

        icon = _prompt_icon[0]

        ax, ay = camera.apply(
            pygame.Rect(int(self.x), int(self.y), 1, 1)
        ).topleft

        screen.blit(
            icon,
            icon.get_rect(midbottom=(ax, ay - self.screen_height - 6)),
        )


def make_npcs():

    return [
        TalkNPC(
            key, spot["feet"], spot["scale"], spot["facing"],
            spot.get("light", 0), spot.get("sprite"),
            spot.get("wander", False), spot.get("home"), spot.get("area"),
            spot.get("idle")
        )
        for key, spot in NPC_SPOTS.items()
    ]