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
  * AL SALTAR: al despegar sale un chorro chico; al caer en el agua hay un
    CHAPUZON (corona de gotas, chorro central, ondas grandes y su sonido).
  * PIERNAS SUMERGIDAS: el agua le tapa las piernas al personaje con una
    linea de agua ondulante (lo de abajo se ve azulado y translucido, con una
    espuma suave que sigue su silueta). Lo dibuja Player.draw con submerge().
  * Sin polvo mientras se pisa agua (Player.in_water).

SIN PIXELES: todo se dibuja en una resolucion mas fina que la del mundo (SS)
y se escala con suavizado (smoothscale), los bordes del charco quedan
difuminados y las gotas son circulos redondos. Nada se agranda "a bloques".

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

# resolucion de dibujo: pixeles por pixel del mundo (mas = mas suave y mas
# memoria). Despues se escala a pantalla con suavizado.
SS = 3

# --- animacion de la superficie ---
FRAMES = 8              # cuadros del ciclo (se repite sin cortes)
FRAME_TIME = 0.16       # segundos por cuadro

TINT = (60, 112, 186)           # el agua se vuelve un poco mas azul
WAVE_COLOR = (170, 210, 245)    # lineas de luz que se desplazan
GLINT_COLOR = (225, 244, 255)   # destellos

# --- efectos del jugador ---
RIPPLE_COLOR = (215, 236, 255)
DROP_COLOR = (205, 232, 255)
FOAM_COLOR = (230, 244, 255)    # espuma en la linea de agua
UNDER_TINT = (125, 175, 235, 150)   # como se ve lo que esta bajo el agua
SUBMERGE_DEPTH = 0.17           # que parte del cuerpo tapa el agua (0 a 1)
DROP_GRAVITY = 190.0            # pixeles del mundo / s^2
IDLE_RIPPLE_EVERY = 1.1         # segundos entre ondas con el jugador quieto
SPLASH_COOLDOWN = 0.35          # evita salpicar 10 veces en el borde
MAX_RIPPLES = 50
MAX_DROPS = 140


def _blank(size, color):
    """Superficie con alpha, rellena con `color` (RGB) totalmente
    transparente. Asi el suavizado no mezcla con negro y no deja halos."""

    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(tuple(color) + (0,))

    return surf


class _Pool:
    """Un charco: su forma, su caja y sus cuadros de animacion."""

    def __init__(self, mask, rect, seed):

        self.rect = pygame.Rect(rect)

        w, h = self.rect.size

        # forma del charco: blanco con alpha 255 donde hay agua
        full = mask.to_surface(
            setcolor=(255, 255, 255, 255),
            unsetcolor=(255, 255, 255, 0),
        )

        shape = full.subsurface(self.rect).copy()

        # en resolucion fina y suavizada: el borde del charco queda difuso
        self.shape = pygame.transform.smoothscale(shape, (w * SS, h * SS))

        rng = random.Random(seed)

        # destellos: (x, y, largo, desfase)
        self.glints = [
            (
                rng.uniform(0, w),
                rng.uniform(0, h),
                rng.uniform(3.0, 9.0),
                rng.random(),
            )
            for _ in range(max(12, (w * h) // 110))
        ]

        # lineas de ondas: (y base, desfase, sentido)
        self.waves = []

        for i, y in enumerate(range(5, h, 10)):
            self.waves.append(
                (
                    y + rng.uniform(-2, 2),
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

        surf = pygame.Surface((w * SS, h * SS), pygame.SRCALPHA)

        # el agua "respira": el tinte sube y baja suave
        pulse = 0.5 + 0.5 * math.sin(phase)
        surf.fill(TINT + (int(30 + 16 * pulse),))

        # ondas anchas que se desplazan
        for y0, off, sign in self.waves:

            points = []

            for x in range(0, w + 4, 2):

                y = y0 + 1.6 * math.sin(x * 0.085 + sign * phase + off)

                points.append((x * SS, y * SS))

            pygame.draw.lines(
                surf, WAVE_COLOR + (58,), False, points, max(2, SS)
            )

        # destellos que titilan
        for gx, gy, glen, off in self.glints:

            k = math.sin(2.0 * math.pi * (t + off))

            if k < 0.5:
                continue

            alpha = int(215 * (k - 0.5) / 0.5)

            # crecen y se achican: nacen y mueren suave
            length = glen * (0.6 + 0.4 * k)

            pygame.draw.line(
                surf,
                GLINT_COLOR + (alpha,),
                (gx * SS, gy * SS),
                ((gx + length) * SS, gy * SS),
                max(2, SS - 1),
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

        self._drop_sprites = {}     # radio -> circulo suave ya dibujado

        self._pool = None           # charco que pisa el jugador (o None)
        self._last_pool = None      # ultimo charco que piso (para salir)
        self._was_in = False
        self._was_air = False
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
                "sz": random.uniform(0.8, 1.2),
            })

    def _splash(self, pool, x, y, big):

        if big:
            self._ripple(pool, x, y, 2.0, 14.0, 0.85, 1.0, 2)
            self._ripple(pool, x, y, 1.0, 9.0, 0.65, 0.8, 1)
            self._spawn_drops(x, y, 12, 1.15)
        else:
            self._ripple(pool, x, y, 2.0, 9.0, 0.6, 0.8, 1)
            self._spawn_drops(x, y, 5, 0.8)

    def _plunge(self, pool, x, y, landing):
        """Chapuzon de salto: corona de gotas hacia afuera, chorro central
        que sube alto y ondas grandes. `landing` = cayo de un salto; si no,
        es el despegue (version mas chica)."""

        if landing:
            crown, column = 20, 7
            col_speed = (68.0, 98.0)
            crown_speed = (15.0, 26.0)
            crown_up = (36.0, 62.0)

            self._ripple(pool, x, y, 2.0, 24.0, 1.05, 1.0, 2)
            self._ripple(pool, x, y, 1.0, 16.0, 0.85, 0.85, 2)
            self._ripple(pool, x, y, 1.0, 9.0, 0.65, 0.7, 1)

        else:
            crown, column = 10, 3
            col_speed = (52.0, 76.0)
            crown_speed = (10.0, 18.0)
            crown_up = (28.0, 48.0)

            self._ripple(pool, x, y, 2.0, 13.0, 0.75, 0.9, 2)
            self._ripple(pool, x, y, 1.0, 8.0, 0.55, 0.7, 1)

        # corona: un anillo de gotas que sale hacia todos lados
        for i in range(crown):

            if len(self.drops) >= MAX_DROPS:
                self.drops.pop(0)

            angle = (i / crown) * 2.0 * math.pi + random.uniform(-0.2, 0.2)
            speed = random.uniform(*crown_speed)

            self.drops.append({
                "x": x + math.cos(angle) * 2.0,
                "y": y + math.sin(angle) * 1.0,
                "z": random.uniform(0.0, 2.0),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed * 0.45,
                "vz": random.uniform(*crown_up),
                "sz": random.uniform(0.9, 1.3),
            })

        # chorro central: gotas gordas que suben mas que las demas
        for _ in range(column):

            if len(self.drops) >= MAX_DROPS:
                self.drops.pop(0)

            self.drops.append({
                "x": x + random.uniform(-1.5, 1.5),
                "y": y + random.uniform(-0.5, 0.5),
                "z": random.uniform(0.0, 2.0),
                "vx": random.uniform(-4.0, 4.0),
                "vy": random.uniform(-2.0, 2.0),
                "vz": random.uniform(*col_speed),
                "sz": random.uniform(1.2, 1.7),
            })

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

                self._ripple(
                    pool, drop["x"], drop["y"],
                    1.0, 3.0 + 2.0 * drop["sz"], 0.4, 0.55,
                )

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
            self._was_air = False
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

        air = getattr(player, "jump_t", 0.0) > 0.0

        takeoff = air and not self._was_air and inside
        landing = self._was_air and not air and inside

        self._was_air = air

        if landing:

            self._plunge(pool, fx, feet_y, landing=True)
            audio.play("chapuzon", 1.0, jitter=0.06)
            self._cooldown = SPLASH_COOLDOWN

        elif takeoff:

            self._plunge(pool, fx, feet_y, landing=False)
            audio.play("splash", 0.7, jitter=0.08)
            self._cooldown = SPLASH_COOLDOWN

        elif inside and not self._was_in and self._cooldown <= 0.0:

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

            if inside and not air:
                self._ripple(pool, fx, feet_y, 2.0, 10.0, 0.8, 0.7)
                self._ripple(pool, fx, feet_y, 1.0, 6.0, 0.55, 0.5)
                self._spawn_drops(fx, feet_y, random.randint(1, 3), 0.7)

        if inside and not air and not player.moving:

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

                surf = pygame.transform.smoothscale(layer, dest.size)

            else:

                key = (index, dest.size)

                if pool.scaled_key != key:
                    pool.scaled = pygame.transform.smoothscale(
                        pool.frame(index), dest.size
                    )
                    pool.scaled_key = key

                surf = pool.scaled

            screen.blit(surf, dest.topleft)

    def _draw_ripples(self, layer, pool, ripples):
        """Dibuja las ondas en la resolucion fina (SS) del charco."""

        for ripple in ripples:

            p = ripple["t"] / ripple["life"]

            rx = ripple["r0"] + (ripple["r1"] - ripple["r0"]) * p
            ry = max(1.0, rx * 0.45)

            alpha = int(215 * ripple["alpha"] * (1.0 - p) ** 1.3)

            if alpha <= 6:
                continue

            cx = (ripple["x"] - pool.rect.x) * SS
            cy = (ripple["y"] - pool.rect.y) * SS

            for scale, a_mul, width in (
                (1.0, 1.0, ripple["width"]),
                (0.6, 0.55, 1),
            ):

                w = max(4, int(rx * 2 * scale * SS))
                h = max(4, int(ry * 2 * scale * SS))

                box = pygame.Rect(0, 0, w, h)
                box.center = (int(cx), int(cy))

                pygame.draw.ellipse(
                    layer,
                    RIPPLE_COLOR + (int(alpha * a_mul),),
                    box,
                    max(2, int(width * SS)),
                )

    def _drop_sprite(self, radius):
        """Circulo suave (con borde difuminado) del radio pedido."""

        sprite = self._drop_sprites.get(radius)

        if sprite is not None:
            return sprite

        k = 4                       # se dibuja 4 veces mas grande y se achica
        size = radius * 2 + 2

        big = _blank((size * k, size * k), DROP_COLOR)

        c = size * k // 2

        pygame.draw.circle(big, DROP_COLOR + (225,), (c, c), radius * k)

        # brillito arriba a la izquierda
        pygame.draw.circle(
            big,
            (255, 255, 255, 235),
            (c - radius * k // 3, c - radius * k // 3),
            max(1, radius * k // 3),
        )

        sprite = pygame.transform.smoothscale(big, (size, size))

        self._drop_sprites[radius] = sprite

        return sprite

    def draw_front(self, screen, camera, player):
        """Lo que va ENCIMA del jugador: las gotas en el aire."""

        if not self.pools:
            return

        if not self.drops:
            return

        base = max(2.0, camera.zoom * 0.5)
        screen_rect = screen.get_rect()

        for drop in self.drops:

            radius = max(2, int(round(base * drop["sz"])))

            sprite = self._drop_sprite(radius)

            pos = camera.apply(
                pygame.Rect(int(drop["x"]), int(drop["y"] - drop["z"]), 0, 0)
            ).topleft

            rect = sprite.get_rect(center=pos)

            if rect.colliderect(screen_rect):
                screen.blit(sprite, rect)

    def submerge(self, sprite, zoom):
        """Devuelve una copia del sprite con las piernas bajo el agua.

        Lo de arriba de la linea de agua queda igual; lo de abajo se vuelve
        azulado y translucido, y sobre la linea (ondulante) corre una espuma
        suave que solo se ve sobre el cuerpo. Todo con bordes suavizados.
        """

        box = sprite.get_bounding_rect()

        if box.height < 8 or box.width < 4:
            return sprite

        now = pygame.time.get_ticks() / 1000.0

        w, h = sprite.get_size()

        depth = max(4, int(box.height * SUBMERGE_DEPTH))

        # la linea de agua sube y baja apenas (el agua "respira")
        base = box.bottom - depth + 0.35 * zoom * math.sin(now * 2.3)

        amp = max(1.0, zoom * 0.55)
        step = max(2, int(zoom))

        edge = []

        for x in range(box.left - step * 2, box.right + step * 3, step):

            y = (
                base
                + amp * math.sin(x * 2.0 * math.pi / (zoom * 7.0) + now * 4.2)
                + amp * 0.5
                * math.sin(x * 2.0 * math.pi / (zoom * 3.3) - now * 6.1)
            )

            edge.append((x, y))

        top = max(0, int(base - amp * 2.0 - 3))
        strip = pygame.Rect(0, top, w, h - top)

        if strip.height <= 2:
            return sprite

        k = 2   # las mascaras se dibujan al doble y se achican: borde suave

        def pts(extra=()):
            return [
                (x * k, (y - top) * k) for x, y in list(edge) + list(extra)
            ]

        bottom = [
            (edge[-1][0], h + 2),
            (edge[0][0], h + 2),
        ]

        size = (w * k, strip.height * k)

        # zona sumergida (alpha 255) y zona seca (alpha 255)
        wet = _blank(size, (255, 255, 255))
        pygame.draw.polygon(wet, (255, 255, 255, 255), pts(bottom))

        dry = pygame.Surface(size, pygame.SRCALPHA)
        dry.fill((255, 255, 255, 255))
        pygame.draw.polygon(dry, (255, 255, 255, 0), pts(bottom))

        wet = pygame.transform.smoothscale(wet, strip.size)
        dry = pygame.transform.smoothscale(dry, strip.size)

        out = sprite.copy()

        # 1) lo sumergido se borra del sprite...
        out.subsurface(strip).blit(
            dry, (0, 0), special_flags=pygame.BLEND_RGBA_MIN
        )

        # 2) ...y vuelve azulado y translucido
        under = sprite.subsurface(strip).copy()

        under.fill(UNDER_TINT, special_flags=pygame.BLEND_RGBA_MULT)
        under.blit(wet, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        out.blit(under, strip.topleft)

        # 3) espuma suave sobre la linea de agua, solo sobre el cuerpo
        foam = _blank(size, FOAM_COLOR)

        pygame.draw.lines(
            foam,
            FOAM_COLOR + (170,),
            False,
            pts(),
            max(2, int(zoom * 0.5)) * k,
        )

        pygame.draw.lines(
            foam,
            FOAM_COLOR + (70,),
            False,
            [(x, y + amp * k * 1.4) for x, y in pts()],
            max(2, int(zoom * 0.7)) * k,
        )

        foam = pygame.transform.smoothscale(foam, strip.size)

        body = sprite.subsurface(strip).copy()
        body.fill((255, 255, 255, 255), special_flags=pygame.BLEND_RGB_MAX)

        foam.blit(body, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        out.blit(foam, strip.topleft)

        return out


_water = None


def get():
    """Instancia unica (carga la mascara la primera vez)."""

    global _water

    if _water is None:
        _water = Water()

    return _water