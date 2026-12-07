"""Agua del mapa 2.

Los charcos estan dibujados en mapa2.png, pero eran solo un dibujo quieto: el
jugador los atravesaba sin que pasara nada. Este modulo les da vida:

  * ANIMACION: ondas de luz que se desplazan y destellos que titilan sobre
    cada charco (se dibuja encima del dibujo, recortado a la forma del agua).
  * AL ENTRAR: salpicadura (gotas + ondas) y sonido.
  * AL CAMINAR: una onda y gotitas en cada pisada, con su sonido
    (el "water_step" lo reproduce core/sound_events.py).
  * QUIETO: de vez en cuando sale una ondita suave.
  * AL SALIR: salpicadura chica.
  * PIERNAS SUMERGIDAS: un velo de agua con un aro que "respira" tapa los pies.
  * Sin polvo mientras se pisa agua (Player.in_water).

DONDE ESTA EL AGUA: assets/maps/region_01/mapa2_agua.png (alpha 255 = agua).
Lo genera tools/make_map2_collision.py a partir de los charcos azules de
mapa2.png. Para agregar un charco nuevo: dibujalo azul en mapa2.png y volve a
correr esa herramienta.

AJUSTES: las constantes de abajo.
"""

import math
import random
from pathlib import Path

import pygame

from core.audio_manager import audio

REGION_DIR = (
    Path(__file__).resolve().parent.parent / "assets" / "maps" / "region_01"
)
MASK_FILE = "mapa2_agua.png"

# un charco con menos pixeles que esto se ignora
MIN_POOL_PIXELS = 200

# --- animacion de la superficie ---
FRAMES = 8              # cuadros del ciclo (se repite sin cortes)
FRAME_TIME = 0.16       # segundos por cuadro

TINT = (60, 112, 186)           # el agua se vuelve un poco mas azul
WAVE_COLOR = (170, 210, 245)    # lineas de luz que se desplazan
GLINT_COLOR = (225, 244, 255)   # destellos

# --- efectos del jugador ---
RIPPLE_COLOR = (215, 236, 255)
DROP_COLOR = (205, 232, 255)
DROP_GRAVITY = 190.0            # pixeles del mundo / s^2
IDLE_RIPPLE_EVERY = 1.1         # segundos entre ondas con el jugador quieto
SPLASH_COOLDOWN = 0.35          # evita salpicar 10 veces en el borde
MAX_RIPPLES = 40
MAX_DROPS = 80


class _Pool:
    """Un charco: su forma, su caja y sus cuadros de animacion."""

    def __init__(self, mask, rect, seed):

        self.rect = pygame.Rect(rect)

        # forma del charco: blanco con alpha 255 donde hay agua
        full = mask.to_surface(
            setcolor=(255, 255, 255, 255),
            unsetcolor=(255, 255, 255, 0),
        )

        self.shape = full.subsurface(self.rect).copy()

        rng = random.Random(seed)

        w, h = self.rect.size

        # destellos: (x, y, largo, desfase)
        self.glints = [
            (
                rng.randrange(0, w),
                rng.randrange(0, h),
                rng.randrange(3, 9),
                rng.random(),
            )
            for _ in range(max(12, (w * h) // 110))
        ]

        # lineas de ondas: (y base, desfase, sentido)
        self.waves = []

        for i, y in enumerate(range(5, h, 10)):
            self.waves.append(
                (
                    y + rng.randrange(-2, 3),
                    rng.random() * 6.28,
                    1 if i % 2 else -1,
                )
            )

        self._frames = {}

        # cuadro ya escalado a pantalla: (clave, superficie)
        self.scaled_key = None
        self.scaled = None

    def frame(self, index):

        surf = self._frames.get(index)

        if surf is None:
            surf = self._make_frame(index)
            self._frames[index] = surf

        return surf

    def _make_frame(self, index):

        w, h = self.rect.size
        t = index / FRAMES
        phase = 2.0 * math.pi * t

        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        # el agua "respira": el tinte sube y baja suave
        pulse = 0.5 + 0.5 * math.sin(phase)
        surf.fill(TINT + (int(30 + 16 * pulse),))

        # ondas anchas que se desplazan
        for y0, off, sign in self.waves:

            points = []

            for x in range(0, w + 4, 4):

                y = y0 + 1.6 * math.sin(x * 0.085 + sign * phase + off)

                points.append((x, y))

            pygame.draw.lines(surf, WAVE_COLOR + (58,), False, points, 1)

        # destellos que titilan
        for gx, gy, glen, off in self.glints:

            k = math.sin(2.0 * math.pi * (t + off))

            if k < 0.5:
                continue

            alpha = int(215 * (k - 0.5) / 0.5)

            pygame.draw.line(
                surf, GLINT_COLOR + (alpha,), (gx, gy), (gx + glen, gy)
            )

        # recorta todo a la forma del agua
        surf.blit(self.shape, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        return surf


class Water:

    def __init__(self):

        self.clip = None            # mascara de agua como imagen
        self.mask = None
        self.pools = []

        self.ripples = []
        self.drops = []

        self._pool = None           # charco que pisa el jugador (o None)
        self._last_pool = None      # ultimo charco que piso (para salir)
        self._was_in = False
        self._cooldown = 0.0
        self._steps_seen = 0
        self._idle_t = 0.0

        self._load()

    # --------------------------------------------------------------
    # carga
    # --------------------------------------------------------------

    def _load(self):

        try:
            image = pygame.image.load(str(REGION_DIR / MASK_FILE))
        except (pygame.error, FileNotFoundError) as error:
            print(f"[agua] No se pudo cargar {MASK_FILE}: {error}")
            return

        self.clip = image
        self.mask = pygame.mask.from_surface(image, 127)

        for index, comp in enumerate(self.mask.connected_components()):

            if comp.count() < MIN_POOL_PIXELS:
                continue

            boxes = comp.get_bounding_rects()

            if not boxes:
                continue

            self.pools.append(_Pool(comp, boxes[0], seed=index + 1))

    # --------------------------------------------------------------
    # consultas
    # --------------------------------------------------------------

    def pool_at(self, x, y):
        """Charco que hay en el punto del mundo (x, y), o None."""

        if self.mask is None:
            return None

        x = int(x)
        y = int(y)

        w, h = self.mask.get_size()

        if x < 0 or y < 0 or x >= w or y >= h:
            return None

        if not self.mask.get_at((x, y)):
            return None

        for pool in self.pools:

            if pool.rect.collidepoint(x, y):
                return pool

        return None

    def is_water(self, x, y):

        return self.pool_at(x, y) is not None

    # --------------------------------------------------------------
    # efectos
    # --------------------------------------------------------------

    def _ripple(
        self, pool, x, y, r0=2.0, r1=9.0, life=0.7, alpha=1.0, width=1
    ):

        if len(self.ripples) >= MAX_RIPPLES:
            self.ripples.pop(0)

        self.ripples.append({
            "pool": pool, "x": x, "y": y, "t": 0.0, "life": life,
            "r0": r0, "r1": r1, "alpha": alpha, "width": width,
        })

    def _spawn_drops(self, x, y, count, power=1.0):

        for _ in range(count):

            if len(self.drops) >= MAX_DROPS:
                self.drops.pop(0)

            angle = random.uniform(0.0, 2.0 * math.pi)
            speed = random.uniform(6.0, 20.0) * power

            self.drops.append({
                "x": x + random.uniform(-3, 3),
                "y": y + random.uniform(-1, 1),
                "z": random.uniform(0.0, 3.0),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed * 0.45,
                "vz": random.uniform(26.0, 52.0) * power,
            })

    def _splash(self, pool, x, y, big):

        if big:
            self._ripple(pool, x, y, 2.0, 14.0, 0.85, 1.0, 2)
            self._ripple(pool, x, y, 1.0, 9.0, 0.65, 0.8, 1)
            self._spawn_drops(x, y, 12, 1.15)
        else:
            self._ripple(pool, x, y, 2.0, 9.0, 0.6, 0.8, 1)
            self._spawn_drops(x, y, 5, 0.8)

    def _age(self, dt):

        for ripple in self.ripples:
            ripple["t"] += dt

        self.ripples = [r for r in self.ripples if r["t"] < r["life"]]

        alive = []

        for drop in self.drops:

            drop["x"] += drop["vx"] * dt
            drop["y"] += drop["vy"] * dt
            drop["z"] += drop["vz"] * dt
            drop["vz"] -= DROP_GRAVITY * dt

            if drop["z"] > 0.0:
                alive.append(drop)
                continue

            # cayo: si aterriza en agua deja una ondita
            pool = self.pool_at(drop["x"], drop["y"])

            if pool is not None:
                self._ripple(pool, drop["x"], drop["y"], 1.0, 4.0, 0.4, 0.55)

        self.drops = alive

        if self._cooldown > 0.0:
            self._cooldown = max(0.0, self._cooldown - dt)

    # --------------------------------------------------------------
    # update
    # --------------------------------------------------------------

    def update(self, dt, game):

        self._age(dt)

        player = game.player

        if not self.pools or getattr(game, "current_map", "mapa1") != "mapa2":

            player.in_water = False
            self._pool = None
            self._last_pool = None
            self._was_in = False
            self._steps_seen = getattr(player, "step_count", 0)
            return

        if getattr(player, "grabbed", False):
            return

        fx = player.rect.centerx
        fy = player.rect.bottom

        pool = self.pool_at(fx, fy)
        inside = pool is not None

        player.in_water = inside
        self._pool = pool

        feet_y = fy + 2

        if inside and not self._was_in and self._cooldown <= 0.0:

            self._splash(pool, fx, feet_y, big=True)
            audio.play("splash", 1.0, jitter=0.08)
            self._cooldown = SPLASH_COOLDOWN

        elif not inside and self._was_in and self._cooldown <= 0.0:

            if self._last_pool is not None:
                self._splash(self._last_pool, fx, feet_y, big=False)
                audio.play("splash", 0.45, jitter=0.1)
                self._cooldown = SPLASH_COOLDOWN

        self._was_in = inside

        if inside:
            self._last_pool = pool

        steps = getattr(player, "step_count", 0)

        if steps != self._steps_seen:

            self._steps_seen = steps

            if inside:
                self._ripple(pool, fx, feet_y, 2.0, 9.0, 0.7, 0.9)
                self._spawn_drops(fx, feet_y, random.randint(1, 3), 0.7)

        if inside and not player.moving:

            self._idle_t += dt

            if self._idle_t >= IDLE_RIPPLE_EVERY:
                self._idle_t = 0.0
                self._ripple(pool, fx, feet_y, 3.0, 8.0, 0.9, 0.45)

        else:
            self._idle_t = 0.0

    # --------------------------------------------------------------
    # dibujo
    # --------------------------------------------------------------

    def draw(self, screen, camera):
        """Superficie del agua: animacion y ondas. Va pegada al piso
        (debajo de los personajes)."""

        if not self.pools:
            return

        now = pygame.time.get_ticks() / 1000.0
        index = int(now / FRAME_TIME) % FRAMES

        screen_rect = screen.get_rect()

        for pool in self.pools:

            dest = camera.apply(pool.rect)

            if dest.width <= 0 or dest.height <= 0:
                continue

            if not dest.colliderect(screen_rect):
                continue

            ripples = [r for r in self.ripples if r["pool"] is pool]

            if ripples:

                layer = pool.frame(index).copy()

                self._draw_ripples(layer, pool, ripples)

                layer.blit(
                    pool.shape, (0, 0), special_flags=pygame.BLEND_RGBA_MIN
                )

                surf = pygame.transform.scale(layer, dest.size)

            else:

                key = (index, dest.size)

                if pool.scaled_key != key:
                    pool.scaled = pygame.transform.scale(
                        pool.frame(index), dest.size
                    )
                    pool.scaled_key = key

                surf = pool.scaled

            screen.blit(surf, dest.topleft)

    def _draw_ripples(self, layer, pool, ripples):

        for ripple in ripples:

            p = ripple["t"] / ripple["life"]

            rx = ripple["r0"] + (ripple["r1"] - ripple["r0"]) * p
            ry = max(1.0, rx * 0.45)

            alpha = int(215 * ripple["alpha"] * (1.0 - p) ** 1.3)

            if alpha <= 6:
                continue

            cx = ripple["x"] - pool.rect.x
            cy = ripple["y"] - pool.rect.y

            for scale, a_mul in ((1.0, 1.0), (0.6, 0.55)):

                w = max(2, int(rx * 2 * scale))
                h = max(2, int(ry * 2 * scale))

                box = pygame.Rect(0, 0, w, h)
                box.center = (int(cx), int(cy))

                pygame.draw.ellipse(
                    layer,
                    RIPPLE_COLOR + (int(alpha * a_mul),),
                    box,
                    ripple["width"] if scale == 1.0 else 1,
                )

    def draw_front(self, screen, camera, player):
        """Lo que va ENCIMA del jugador: el velo de agua en las piernas y
        las gotas en el aire."""

        if not self.pools:
            return

        if self._pool is not None and getattr(player, "in_water", False):
            self._draw_wading(screen, camera, player)

        if not self.drops:
            return

        size = max(2, int(camera.zoom * 0.75))
        screen_rect = screen.get_rect()

        for drop in self.drops:

            pos = camera.apply(
                pygame.Rect(int(drop["x"]), int(drop["y"] - drop["z"]), 0, 0)
            ).topleft

            rect = pygame.Rect(pos[0], pos[1], size, size)

            if rect.colliderect(screen_rect):
                pygame.draw.rect(screen, DROP_COLOR, rect)

    def _draw_wading(self, screen, camera, player):
        """Velo de agua sobre los pies, con un aro que respira."""

        fx = player.rect.centerx
        fy = player.image_rect.bottom - 1

        now = pygame.time.get_ticks() / 1000.0

        w, h = 26, 12

        box = pygame.Rect(fx - w // 2, fy - 10, w, h)

        layer = pygame.Surface(box.size, pygame.SRCALPHA)

        # velo: el agua que le llega a los tobillos
        pygame.draw.ellipse(
            layer, (46, 98, 170, 96), pygame.Rect(2, 2, w - 4, h - 3)
        )

        # aro de la linea de flotacion (respira)
        grow = int(round(1.2 * math.sin(now * 5.0)))

        ring = pygame.Rect(1 - grow, 1, w - 2 + grow * 2, h - 2)

        pygame.draw.ellipse(layer, RIPPLE_COLOR + (170,), ring, 1)

        # nada de esto puede quedar fuera del agua
        clipper = pygame.Surface(box.size, pygame.SRCALPHA)

        clipper.blit(self.clip, (-box.x, -box.y))

        layer.blit(clipper, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        dest = camera.apply(box)

        screen.blit(pygame.transform.scale(layer, dest.size), dest.topleft)


_water = None


def get():
    """Instancia unica (carga la mascara la primera vez)."""

    global _water

    if _water is None:
        _water = Water()

    return _water