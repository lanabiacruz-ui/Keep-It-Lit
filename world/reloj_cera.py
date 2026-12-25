"""El reloj de cera: puzzle de la mision 11 de Tumbaldo.

Estructura nueva en la sala central del mapa 1: un reloj de cera rodeado de 4
velas de colores. Esta parado desde el principio del juego. El jugador
tiene que repararlo con un puzzle de memoria tipo Simon:

  * 3 rondas, con secuencias de 2, 3 y 4 velas (ROUNDS).
  * El reloj muestra la secuencia encendiendo las velas una por una.
  * El jugador las enciende en el mismo orden: se para junto a la vela y
    aprieta la tecla de uso (la misma que abre cofres y habla con NPCs).
  * Si se equivoca, las velas largan humo y se repite LA MISMA secuencia.
    No hay limite de intentos ni castigo.
  * Si se aleja demasiado, el puzzle se cancela (la ronda arranca de nuevo).

Como se usa (ver INTEGRACION_MISION_11.md para el detalle):

    self.reloj = RelojCera(self.save_data.get("reloj_cera"))
    self.reloj.attach(self.collision_map, self.show_message)
    self.reloj.on_solved = self._reloj_resuelto      # cobra la mision

    self.reloj.aparecer()    # al completar la mision 10
    self.reloj.activar()     # al aceptar la mision 11

Todas las coordenadas son del mundo del mapa 1 (1920x1080 px).
Todos los tiempos y distancias estan en las constantes de abajo.
"""

import math
import random
from pathlib import Path

import pygame

from core.audio_manager import audio


_MAPS = Path(__file__).resolve().parent.parent / "assets" / "maps"

# Los dibujos del reloj, las velas y el papel estan en assets/maps/hud
# (antes se buscaban en assets/maps/mago, que no existe: por eso no se veia
# nada y no se podia empezar el puzzle). Se prueba cada carpeta en orden.
ASSET_DIRS = (_MAPS / "hud", _MAPS / "mago")
ASSET_DIR = ASSET_DIRS[0]

# ----------------------------------------------------------------------
# DONDE ESTA TODO (coordenadas del mundo; marcadas por vos en el mapa)
# ----------------------------------------------------------------------

CLOCK_CENTER = (943, 496)      # el punto rojo
CLOCK_SIZE = (28, 42)          # tamano del dibujo en el mundo
# lo que bloquea el paso: solo la base del reloj (los pies)
CLOCK_BLOCK = pygame.Rect(931, 506, 24, 11)

# nombre del color -> centro de la vela. Hasta 4 velas; el orden de esta
# lista es el orden de los numeros de la secuencia (0, 1, 2, 3).
CANDLES = (
    ("rosa",     (917, 478)),
    ("azul",     (969, 478)),
    ("amarillo", (917, 518)),
    ("celeste",  (969, 518)),
)
CANDLE_SIZE = (10, 20)

# ----------------------------------------------------------------------
# REGLAS DEL PUZZLE
# ----------------------------------------------------------------------

ROUNDS = (2, 3, 4)             # largo de la secuencia de cada ronda
SHOW_START_DELAY = 0.8         # pausa antes de mostrar la secuencia
SHOW_ON = 0.6                  # cuanto se enciende cada vela al mostrarla
SHOW_GAP = 0.3                 # pausa entre vela y vela
ERROR_TIME = 1.5               # humo + pausa tras equivocarse
ROUND_OK_TIME = 0.9            # todas encendidas al acertar una ronda
END_TIME = 1.2                 # pausa tras la ultima ronda, antes de arrancar

CLOCK_REACH = 34               # distancia (mundo) para hablarle al reloj
CANDLE_REACH = 16              # distancia al centro de la vela para prenderla
CANCEL_DIST = 90               # si te alejas mas que esto, se cancela

# sonido de cada vela (nombres de core/audio_manager.py)
CANDLE_SOUNDS = ("tick", "tick_high", "light_on", "click")
SND_ERROR = "deny"
SND_ROUND_OK = "wave_clear"
SND_SOLVED = "chest_win"

# hojas del diario que salen volando al arrancar el reloj
PAGES_COUNT = 4
PAGES_TIME = 2.6
PAGE_SIZE = (6, 6)

# luz que dan las velas prendidas y el reloj funcionando (radio en el mundo)
CANDLE_LIGHT = 26
CLOCK_LIGHT = 60

CLOCK_FPS = 4                  # cuadros por segundo del reloj funcionando
FLAME_PERIOD = 0.18            # titileo de las velas

MSG_PARADO = "El reloj de cera está parado"
MSG_YA_ARREGLADO = "El reloj marca la hora otra vez"
MSG_HINT = "Enciende las velas en el mismo orden"

STATES = ("oculto", "parado", "reparado")


def _load(name):

    for folder in ASSET_DIRS:

        path = folder / name

        if path.exists():
            return pygame.image.load(str(path)).convert_alpha()

    raise FileNotFoundError(name)


def _split(sheet, frames):
    w = sheet.get_width() // frames
    return [
        sheet.subsurface(pygame.Rect(i * w, 0, w, sheet.get_height()))
        for i in range(frames)
    ]


_CANDLE_COLORS = {
    "rosa": (194, 124, 143),
    "azul": (98, 115, 163),
    "amarillo": (199, 172, 90),
    "celeste": (109, 165, 189),
}


def _fallback_sources():
    """Dibujos simples por si faltan los png: el puzzle se ve y se puede
    jugar igual (reloj gris, velas de color, llama y humo)."""

    clock = pygame.Surface((32, 48), pygame.SRCALPHA)
    pygame.draw.rect(clock, (214, 196, 160), (2, 2, 28, 44), border_radius=6)
    pygame.draw.circle(clock, (245, 238, 220), (16, 18), 11)
    pygame.draw.line(clock, (60, 50, 40), (16, 18), (16, 11), 2)
    pygame.draw.line(clock, (60, 50, 40), (16, 18), (21, 18), 2)

    run = []

    for k in range(3):

        f = clock.copy()
        pygame.draw.line(
            f, (200, 60, 50), (16, 18), (16 + (k - 1) * 5, 10), 2
        )
        run.append(f)

    candles = {}

    for name, _pos in CANDLES:

        body = _CANDLE_COLORS.get(name, (230, 230, 230))
        frames = []

        for k in range(4):

            f = pygame.Surface((8, 16), pygame.SRCALPHA)
            pygame.draw.rect(f, body, (2, 7, 4, 9))

            if k in (1, 2):
                pygame.draw.ellipse(f, (255, 190, 70), (2, 1 + k % 2, 4, 6))

            elif k == 3:
                pygame.draw.ellipse(f, (120, 120, 120), (1, 0, 6, 6))

            frames.append(f)

        candles[name] = frames

    page = pygame.Surface((8, 8), pygame.SRCALPHA)
    page.fill((240, 232, 205))

    return {"stopped": clock, "run": run, "page": page, "candles": candles}


class RelojCera:

    def __init__(self, data=None):

        data = data if isinstance(data, dict) else {}

        # el reloj esta desde el principio del juego (parado); las partidas
        # viejas guardadas como "oculto" tambien lo muestran
        estado = data.get("estado", "parado")
        self.state = estado if estado in ("parado", "reparado") else "parado"

        # la mision 11 fue aceptada (el reloj se puede usar)
        self.activo = bool(data.get("activo", False))

        # gancho para la mision 12: las hojas ya salieron volando
        self.paginas_sueltas = bool(data.get("paginas_sueltas", False))

        self.on_solved = None          # se llama una vez al reparar el reloj

        self._cmap = None
        self._msg = None
        self._block_added = False

        # el reloj solo existe en el mapa 1: en el mapa 2 no bloquea nada
        self.here = True

        # 0 = afuera, 1 = hundido en el piso (escenas): no choca ni alumbra
        self.sink = 0.0

        self._t = 0.0
        self._rng = random.Random()

        # puzzle (no se guarda: si cerras el juego, arranca de cero)
        self._reset_puzzle()

        self._pages = []
        self._solved_called = self.state == "reparado"

        # dibujos
        self._zoom = None
        self._clock_stopped = None
        self._clock_run = []
        self._candle_frames = {}
        self._page_sprite = None
        self._src = None
        self._load_sources()

        self.rect = pygame.Rect(0, 0, *CLOCK_SIZE)
        self.rect.center = CLOCK_CENTER

        self.candle_rects = []

        for _name, (cx, cy) in CANDLES:

            r = pygame.Rect(0, 0, *CANDLE_SIZE)
            r.center = (cx, cy)
            self.candle_rects.append(r)

    # ------------------------------------------------------------------
    # conexion con el juego
    # ------------------------------------------------------------------

    def attach(self, collision_map, show_message=None):
        """Guarda la colision y la funcion que muestra mensajes cortos."""

        self._cmap = collision_map
        self._msg = show_message
        self._sync_block()

    def _sync_block(self):

        if self._cmap is None:
            return

        obstacles = self._cmap.obstacles
        present = self.visible and self.here and self.sink <= 0

        if present and not self._block_added:

            obstacles.append(CLOCK_BLOCK)
            self._block_added = True

        elif not present and self._block_added:

            if CLOCK_BLOCK in obstacles:
                obstacles.remove(CLOCK_BLOCK)

            self._block_added = False

    def set_here(self, here):
        """El juego avisa si el jugador esta en el mapa 1 (donde esta el
        reloj). Al irse, el bloque deja de existir y el puzzle se cancela."""

        here = bool(here)

        if here == self.here:
            return

        self.here = here

        if not here:
            self._reset_puzzle()

        self._sync_block()

    def set_sink(self, value):

        value = max(0.0, min(1.0, value))

        if value == self.sink:
            return

        if self.sink <= 0:
            self._reset_puzzle()

        self.sink = value
        self._sync_block()

    def cancel(self):
        """Corta el puzzle en curso (al morir, por ejemplo)."""

        if self.state == "parado":
            self._reset_puzzle()

    def _say(self, text):

        if self._msg is not None:
            self._msg(text)

    # ------------------------------------------------------------------
    # estado de la mision
    # ------------------------------------------------------------------

    @property
    def visible(self):

        return self.state != "oculto"

    def aparecer(self):
        """Mision 10 completada: el reloj aparece, parado y mordido."""

        if self.state == "oculto":

            self.state = "parado"
            self._sync_block()

    def activar(self):
        """Mision 11 aceptada: ahora se puede hacer el puzzle."""

        self.aparecer()
        self.activo = True

    def reparado(self):

        return self.state == "reparado"

    def save_data(self):

        return {
            "estado": self.state,
            "activo": self.activo,
            "paginas_sueltas": self.paginas_sueltas,
        }

    # ------------------------------------------------------------------
    # puzzle
    # ------------------------------------------------------------------

    def _reset_puzzle(self):

        self.phase = "idle"       # idle / start / show / turn / error / ok / end
        self.round = 0
        self.sequence = []
        self.step = 0             # cuantas velas acerto en el turno
        self.timer = 0.0
        self.show_i = 0
        self.lit = [False] * len(CANDLES)
        self.smoke = False
        self.show_on = False      # la vela show_i esta encendida (fase show)

    def _new_sequence(self):

        size = ROUNDS[min(self.round, len(ROUNDS) - 1)]
        self.sequence = [
            self._rng.randrange(len(CANDLES)) for _ in range(size)
        ]

    def _begin_show(self):

        self.phase = "show"
        self.timer = SHOW_START_DELAY
        self.show_i = 0
        self.show_on = False
        self.step = 0
        self.smoke = False
        self.lit = [False] * len(CANDLES)

    def _play_candle(self, i):

        audio.play(CANDLE_SOUNDS[i % len(CANDLE_SOUNDS)])

    def start(self):
        """Empieza (o reinicia) el puzzle desde la ronda 1."""

        self._reset_puzzle()
        self.round = 0
        self._new_sequence()
        self._begin_show()

    # ------------------------------------------------------------------
    # distancias
    # ------------------------------------------------------------------

    @staticmethod
    def _dist(a, b):

        return math.hypot(a[0] - b[0], a[1] - b[1])

    def near_clock(self, player_rect):

        return self._dist(player_rect.center, CLOCK_CENTER) <= CLOCK_REACH

    def candle_in_reach(self, player_rect):
        """Indice de la vela mas cercana al alcance, o None."""

        best = None
        best_d = CANDLE_REACH + 1

        for i, (_name, pos) in enumerate(CANDLES):

            d = self._dist(player_rect.center, pos)

            if d <= CANDLE_REACH and d < best_d:
                best, best_d = i, d

        return best

    def in_reach(self, player_rect):
        """Hay algo con lo que interactuar (para mostrar el icono F)."""

        if not self.visible or self.sink > 0:
            return False

        if self.state == "reparado":
            return self.near_clock(player_rect)

        if self.phase == "turn" and self.candle_in_reach(player_rect) is not None:
            return True

        return self.near_clock(player_rect)

    # ------------------------------------------------------------------
    # interaccion (tecla de uso)
    # ------------------------------------------------------------------

    def interact(self, player_rect):
        """True si la tecla de uso se gasto aca (no seguir con otras cosas)."""

        if not self.visible or self.sink > 0:
            return False

        if self.state == "reparado":

            if self.near_clock(player_rect):
                self._say(MSG_YA_ARREGLADO)
                return True

            return False

        # parado
        if self.phase == "turn":

            i = self.candle_in_reach(player_rect)

            if i is not None:
                self._press(i)
                return True

            if self.near_clock(player_rect):
                self._say(MSG_HINT)
                return True

            return False

        if not self.near_clock(player_rect):
            return False

        if not self.activo:

            self._say(MSG_PARADO)
            return True

        if self.phase == "idle":

            self.start()
            return True

        return True      # durante show / error / ok: la tecla no hace nada

    def _press(self, i):

        self.lit[i] = True
        self._play_candle(i)

        if i != self.sequence[self.step]:

            self._fail()
            return

        self.step += 1

        if self.step >= len(self.sequence):
            self._round_done()

    def _fail(self):

        self.phase = "error"
        self.timer = ERROR_TIME
        self.smoke = True
        self.lit = [False] * len(CANDLES)
        audio.play(SND_ERROR)

    def _round_done(self):

        self.lit = [True] * len(CANDLES)
        audio.play(SND_ROUND_OK)

        if self.round + 1 >= len(ROUNDS):

            self.phase = "end"
            self.timer = END_TIME

        else:

            self.phase = "ok"
            self.timer = ROUND_OK_TIME

    def _solved(self):

        self.state = "reparado"
        self.phase = "idle"
        self.lit = [True] * len(CANDLES)
        self.smoke = False

        audio.play(SND_SOLVED)

        self._launch_pages()
        self.paginas_sueltas = True

        if not self._solved_called:

            self._solved_called = True

            if self.on_solved is not None:
                self.on_solved()

    def _launch_pages(self):

        cx, cy = CLOCK_CENTER
        self._pages = []

        for k in range(PAGES_COUNT):

            ang = math.radians(-90 + (k - (PAGES_COUNT - 1) / 2) * 55)

            self._pages.append({
                "x": float(cx),
                "y": float(cy - 8),
                "vx": math.cos(ang) * 22 + self._rng.uniform(-4, 4),
                "vy": math.sin(ang) * 22 + self._rng.uniform(-4, 4),
                "t": 0.0,
                "spin": self._rng.uniform(-6, 6),
            })

    # ------------------------------------------------------------------
    # update
    # ------------------------------------------------------------------

    def update(self, dt, player_rect=None):

        self._t += dt

        for page in self._pages:

            page["t"] += dt
            page["x"] += page["vx"] * dt
            page["y"] += page["vy"] * dt
            page["vy"] += 6.0 * dt          # un poquito de caida

        self._pages = [p for p in self._pages if p["t"] < PAGES_TIME]

        if self.state != "parado" or self.phase == "idle":
            return

        # alejarse cancela el puzzle
        if (
            player_rect is not None
            and self._dist(player_rect.center, CLOCK_CENTER) > CANCEL_DIST
        ):

            self._reset_puzzle()
            return

        self.timer -= dt

        if self.phase == "show":

            self._update_show()

        elif self.phase == "error" and self.timer <= 0:

            self._begin_show()          # la MISMA secuencia

        elif self.phase == "ok" and self.timer <= 0:

            self.round += 1
            self._new_sequence()
            self._begin_show()

        elif self.phase == "end" and self.timer <= 0:

            self._solved()

    def _update_show(self):

        if self.timer > 0:
            return

        if not self.show_on:

            if self.show_i >= len(self.sequence):

                self.phase = "turn"
                self.step = 0
                self.lit = [False] * len(CANDLES)
                self.show_on = False
                return

            i = self.sequence[self.show_i]
            self.lit = [False] * len(CANDLES)
            self.lit[i] = True
            self.show_on = True
            self.timer = SHOW_ON
            self._play_candle(i)

        else:

            self.lit = [False] * len(CANDLES)
            self.show_on = False
            self.show_i += 1
            self.timer = SHOW_GAP

    # ------------------------------------------------------------------
    # luz para la pasada de oscuridad
    # ------------------------------------------------------------------

    def light_sources(self):
        """Lista de (x, y, radio) en el mundo, igual que los placeables."""

        out = []

        if not self.visible or self.sink > 0:
            return out

        flick = 1.0 + 0.05 * math.sin(self._t * 9.0)

        for i, (_name, (cx, cy)) in enumerate(CANDLES):

            if self.lit[i]:
                out.append((cx, cy - 4, CANDLE_LIGHT * flick))

        if self.state == "reparado":

            out.append((CLOCK_CENTER[0], CLOCK_CENTER[1] - 16, CLOCK_LIGHT * flick))

        return out

    # ------------------------------------------------------------------
    # dibujo
    # ------------------------------------------------------------------

    def _load_sources(self):

        try:

            self._src = {
                "stopped": _load("reloj_cera_parado.png"),
                "run": _split(_load("reloj_cera_funcionando.png"), 12),
                "page": _load("papel_mago.png"),
                "candles": {
                    name: _split(_load(f"vela_{name}.png"), 4)
                    for name, _pos in CANDLES
                },
            }

        except (pygame.error, FileNotFoundError) as error:

            print(f"[reloj_cera] faltan dibujos en {ASSET_DIRS}: {error}")
            self._src = _fallback_sources()

    def _prepare(self, zoom):

        if self._src is None or self._zoom == zoom:
            return

        def sc(surf, size):

            return pygame.transform.smoothscale(
                surf,
                (max(1, int(size[0] * zoom)), max(1, int(size[1] * zoom)))
            )

        self._clock_stopped = sc(self._src["stopped"], CLOCK_SIZE)
        self._clock_run = [sc(f, CLOCK_SIZE) for f in self._src["run"]]
        self._candle_frames = {
            name: [sc(f, CANDLE_SIZE) for f in frames]
            for name, frames in self._src["candles"].items()
        }
        self._page_sprite = sc(self._src["page"], PAGE_SIZE)
        self._zoom = zoom

    def _candle_frame(self, i):

        if self.smoke:
            return 3

        if self.lit[i]:
            return 1 + int(self._t / FLAME_PERIOD + i) % 2

        return 0

    def draw(self, screen, camera, player_bottom, front=False):
        """Dibuja lo que va detras del jugador (front=False) o delante
        (front=True), igual que los NPCs: el que tiene los pies mas arriba
        que el jugador va detras."""

        if not self.visible or self._src is None:
            return

        self._prepare(camera.zoom)

        items = []

        items.append((self.rect.bottom, self._draw_clock))

        for i, r in enumerate(self.candle_rects):
            items.append((r.bottom, lambda s, c, i=i: self._draw_candle(s, c, i)))

        items.sort(key=lambda it: it[0])

        for bottom, fn in items:

            if (bottom <= player_bottom) != front:
                fn(screen, camera)

        if front:
            self._draw_pages(screen, camera)

    def _draw_clock(self, screen, camera):

        if self.state == "reparado":

            idx = int(self._t * CLOCK_FPS) % len(self._clock_run)
            sprite = self._clock_run[idx]

        else:

            sprite = self._clock_stopped

        self._blit_sinking(screen, sprite, camera.apply(self.rect))

    def _draw_candle(self, screen, camera, i):

        name = CANDLES[i][0]
        sprite = self._candle_frames[name][self._candle_frame(i)]

        self._blit_sinking(
            screen, sprite, camera.apply(self.candle_rects[i]))

    def _blit_sinking(self, screen, sprite, dest):
        """Hundiendose: baja temblando y lo que queda bajo el piso no se ve."""

        if self.sink <= 0:
            screen.blit(sprite, dest.topleft)
            return

        w, h = sprite.get_size()
        down = int(h * self.sink)
        shake = int(math.sin(self._t * 40.0) * 2) if self.sink < 1 else 0

        if down < h:
            screen.blit(
                sprite, (dest.x + shake, dest.y + down), (0, 0, w, h - down))

        if self.sink < 1:

            # el piso se abre un poco donde se mete
            hole = pygame.Rect(0, 0, int(w * 0.9), max(4, w // 5))
            hole.center = (dest.x + w // 2, dest.y + h - 2)
            pygame.draw.ellipse(screen, (32, 42, 32), hole, 3)

    def _draw_pages(self, screen, camera):

        for page in self._pages:

            k = page["t"] / PAGES_TIME
            sprite = pygame.transform.rotate(
                self._page_sprite, math.degrees(page["spin"] * page["t"])
            )
            sprite.set_alpha(int(255 * max(0.0, 1.0 - k * k)))

            r = pygame.Rect(0, 0, *PAGE_SIZE)
            r.center = (int(page["x"]), int(page["y"]))
            dest = camera.apply(r)

            screen.blit(
                sprite,
                sprite.get_rect(center=dest.center)
            )

    def draw_prompt(self, screen, camera, player_rect, icon):
        """El icono de la tecla de uso sobre lo que se puede usar (solo
        cuando la mision ya te pidio arreglar el reloj)."""

        if not self.activo or self.state != "parado":
            return

        if icon is None or not self.in_reach(player_rect):
            return

        if self.phase == "turn":

            i = self.candle_in_reach(player_rect)
            target = self.candle_rects[i] if i is not None else self.rect

        else:

            target = self.rect

        dest = camera.apply(target)

        screen.blit(
            icon,
            (dest.centerx - icon.get_width() // 2,
             dest.top - icon.get_height() - 4)
        )