import math

import pygame

# ----------------------------------------------------------------------
# LUZ DE FUEGO: casi circular, pero no perfecta
#
# La luz de una antorcha o una lampara es fuego: su borde no es un circulo
# exacto y se mueve un poco. Cada luz usa una forma levemente irregular que
# va cambiando (con un pequeño latido del tamaño y un leve temblor).
#
# RENDIMIENTO: las formas NO se calculan en cada cuadro. Se preparan una sola
# vez DEFORM_FRAMES formas (un ciclo de llama que se repite sin cortes) y cada
# luz las va alternando; el escalado al tamaño de cada luz queda en cache.
#
#   DEFORM_ON        False = vuelve a los circulos perfectos de antes
#   DEFORM_STRENGTH  0.45 = casi redonda (normal); 1.0 = bastante irregular;
#                    0.2 = apenas se nota
#   DEFORM_FPS       cuantas veces por segundo cambia la forma
# ----------------------------------------------------------------------

DEFORM_ON = True
DEFORM_STRENGTH = 0.45
DEFORM_FPS = 10
DEFORM_FRAMES = 16

# luces mas chicas que esto (en pixeles de pantalla) quedan redondas; las
# gigantes (reflectores de jefe) tambien
DEFORM_MIN_RADIUS = 30
DEFORM_MAX_RADIUS = 420

# (cantidad de lobulos, amplitud, vueltas que da en un ciclo; el signo es el
# sentido). Un numero entero de vueltas hace que el ciclo cierre sin saltos.
DEFORM_HARMONICS = (
    (2, 0.050, 1),
    (3, 0.045, -1),
    (5, 0.030, 2),
    (7, 0.018, -2),
)

DEFORM_VERTS = 72          # vertices del contorno
DEFORM_BREATH = 0.025      # latido del tamaño (fraccion del radio)
DEFORM_JITTER = 0.012      # temblor del centro (fraccion del radio)

DEFORM_BASE_RADIUS = 128   # tamaño con el que se preparan las formas
DEFORM_RADIUS_STEP = 1.03  # los radios se agrupan de a 3% (cache)
DEFORM_CACHE_MB = 160      # tope de memoria de las luces escaladas


class PlayerLight:

    def __init__(self, screen_size, darkness_alpha=225):
        self.screen_size = tuple(screen_size)
        self.darkness_alpha = int(darkness_alpha)

        self._darkness = pygame.Surface(
            self.screen_size,
            pygame.SRCALPHA
        )


        self._cache = {}
        self._soft_cache = {}
        self._glow_cache = {}
        self._base = None

        # luces deformadas: formas base (una por cuadro del ciclo) y las
        # ya escaladas {(cuadro, clase de radio): superficie}
        self._def_base = {}
        self._def_cache = {}
        self._def_bytes = 0

        self._unit = [
            (
                math.cos(2 * math.pi * i / DEFORM_VERTS),
                math.sin(2 * math.pi * i / DEFORM_VERTS),
            )
            for i in range(DEFORM_VERTS)
        ]

    LIGHT_STEP = 4
    BASE_RADIUS = 256
    MAX_CACHE = 120

    def _get_light(self, radius):

        radius = max(
            self.LIGHT_STEP,
            int(round(radius / self.LIGHT_STEP)) * self.LIGHT_STEP
        )

        light = self._cache.get(radius)

        if light is None:

            if len(self._cache) >= self.MAX_CACHE:
                self._cache.clear()

            light = self._create_light_surface(radius)
            self._cache[radius] = light

        return light

    def _create_light_surface(self, radius):

        if self._base is None:
            self._base = self._draw_light(self.BASE_RADIUS)

        if radius == self.BASE_RADIUS:
            return self._base

        size = radius * 2 + 2

        return pygame.transform.smoothscale(self._base, (size, size))

    def _draw_light(self, radius):
        size = radius * 2 + 2

        light = pygame.Surface(
            (size, size),
            pygame.SRCALPHA
        )

        center = radius + 1

        for r in range(radius, -1, -1):

            t = r / radius
            x = max(0.0, min(1.0, (t - 0.15) / 0.85))
            strength = 1.0 - x * x * (3 - 2 * x)

            alpha = max(0, min(255, int(255 * strength)))

            pygame.draw.circle(
                light,
                (0, 0, 0, alpha),
                (center, center),
                r
            )

        return light

    # ------------------------------------------------------------------
    # luz de fuego casi circular
    # ------------------------------------------------------------------

    @staticmethod
    def _time():

        return pygame.time.get_ticks() / 1000.0

    def _deformable(self, radius):

        return DEFORM_ON and DEFORM_MIN_RADIUS <= radius <= DEFORM_MAX_RADIUS

    def _gmax(self):

        return 1.0 + DEFORM_STRENGTH * (
            sum(a for _, a, _ in DEFORM_HARMONICS) + DEFORM_BREATH + 0.01
        )

    def _base_frame(self, f):
        """Forma `f` del ciclo, dibujada una sola vez (radio base)."""

        spr = self._def_base.get(f)

        if spr is not None:
            return spr

        phase = 2.0 * math.pi * f / DEFORM_FRAMES
        S = DEFORM_STRENGTH

        factors = []

        for c, sn in self._unit:

            theta = math.atan2(sn, c)
            g = 1.0

            for k, amp, turns in DEFORM_HARMONICS:

                g += S * amp * math.sin(k * theta + k * 0.83 + turns * phase)

            factors.append(g)

        breath = 1.0 + S * DEFORM_BREATH * (
            0.65 * math.sin(phase + 0.7) + 0.35 * math.sin(3 * phase + 2.1)
        )

        R = DEFORM_BASE_RADIUS * breath

        q = 2
        size_l = int(math.ceil(DEFORM_BASE_RADIUS * self._gmax() * 2 / q)) + 3
        c0 = size_l / 2.0
        rl = R / q

        cx = c0 + DEFORM_JITTER * DEFORM_BASE_RADIUS * math.sin(phase + 1.9) / q
        cy = c0 + DEFORM_JITTER * DEFORM_BASE_RADIUS * math.sin(2 * phase + 2.7) / q

        surf_l = pygame.Surface((size_l, size_l), pygame.SRCALPHA)

        layers = 48

        for j in range(layers, 0, -1):

            u = j / layers

            x = max(0.0, min(1.0, (u - 0.15) / 0.85))
            strength = 1.0 - x * x * (3 - 2 * x)

            alpha = max(0, min(255, int(255 * strength)))

            rr = rl * u

            pts = [
                (cx + rr * g * ux, cy + rr * g * uy)
                for g, (ux, uy) in zip(factors, self._unit)
            ]

            pygame.draw.polygon(surf_l, (0, 0, 0, alpha), pts)

        full = size_l * q

        spr = pygame.transform.smoothscale(surf_l, (full, full))

        self._def_base[f] = spr

        return spr

    def _deformed_light(self, idx, radius, t):
        """Sprite de oscuridad a restar con forma de llama (casi circular).

        Barato: elige una forma ya preparada del ciclo y su version escalada
        al radio (en cache). Cada luz arranca en un punto distinto del ciclo
        para que no titilen todas juntas."""

        f = (int(t * DEFORM_FPS) + idx * 5) % DEFORM_FRAMES

        rc = int(round(
            math.log(max(1.0, radius) / 30.0) / math.log(DEFORM_RADIUS_STEP)
        ))

        key = (f, rc)

        spr = self._def_cache.get(key)

        if spr is not None:
            return spr

        base = self._base_frame(f)

        rq = 30.0 * (DEFORM_RADIUS_STEP ** rc)
        size = max(4, int(round(base.get_width() * rq / DEFORM_BASE_RADIUS)))

        spr = pygame.transform.smoothscale(base, (size, size))

        self._def_bytes += size * size * 4

        if self._def_bytes > DEFORM_CACHE_MB * 1024 * 1024:
            self._def_cache.clear()
            self._def_bytes = size * size * 4

        self._def_cache[key] = spr

        return spr

    def add_glow(self, screen, camera, wx, wy, radius, color, intensity, idx=None):
        # `idx` se acepta pero no se usa (el resplandor es suave y redondo)

        radius = int(radius)

        if radius < 8 or intensity <= 0.01:
            return

        step = max(8, int(round(radius / 8)) * 8)
        level = max(1, int(round(min(1.0, intensity) * 12)))

        key = (step, color, level)

        spr = self._glow_cache.get(key)

        if spr is None:

            if len(self._glow_cache) > 160:
                self._glow_cache.clear()

            size = step * 2
            spr = pygame.Surface((size, size))
            spr.fill((0, 0, 0))

            k = level / 12.0

            for r in range(step, 0, -2):

                t = 1.0 - r / step
                f = t * t * k * 0.55

                pygame.draw.circle(
                    spr,
                    (int(color[0] * f), int(color[1] * f), int(color[2] * f)),
                    (step, step), r
                )

            self._glow_cache[key] = spr

        sx = int(wx * camera.zoom - camera.x)
        sy = int(wy * camera.zoom - camera.y)

        screen.blit(
            spr, spr.get_rect(center=(sx, sy)),
            special_flags=pygame.BLEND_RGB_ADD
        )

    def _soft_rect(self, w, h, feather, strength):
        """Rectangulo iluminado con degradado suave y esquinas redondeadas.

        La zona central resta toda la oscuridad; el borde hace una transicion
        gradual hacia la oscuridad exterior, tambien en las cuatro esquinas.
        """
        w = max(1, int(w))
        h = max(1, int(h))
        feather = max(1, int(feather))
        strength = max(0.0, min(1.0, float(strength)))

        peak = int(self.darkness_alpha * strength)
        key = (w, h, feather, peak)

        cached = self._soft_cache.get(key)
        if cached is not None:
            return cached

        # Un degradado es de baja frecuencia: con bordes grandes se dibuja a
        # 1/q de tamano y se agranda suavizado. Cuesta ~q*q veces menos (con
        # el borde de 22 px del mundo a zoom 4 eran 88 capas enormes).
        q = 4 if feather >= 24 else 1

        full = (w + feather * 2, h + feather * 2)

        if q > 1:
            sw = max(1, int(round(w / q)))
            sh = max(1, int(round(h / q)))
            sf = max(1, int(round(feather / q)))
        else:
            sw, sh, sf = w, h, feather

        surf = pygame.Surface(
            (sw + sf * 2, sh + sf * 2),
            pygame.SRCALPHA
        )

        # Se dibuja desde el borde exterior hacia el interior. Cada capa
        # aumenta suavemente la opacidad que se resta de la oscuridad.
        for i in range(sf, -1, -1):
            t = 1.0 - (i / float(sf))
            smooth = t * t * (3.0 - 2.0 * t)
            alpha = max(0, min(255, int(peak * smooth)))

            rect = pygame.Rect(
                sf - i,
                sf - i,
                sw + i * 2,
                sh + i * 2
            )
            radius = min(max(1, sf // 2), rect.width // 2, rect.height // 2)

            pygame.draw.rect(
                surf,
                (0, 0, 0, alpha),
                rect,
                border_radius=radius
            )

        if q > 1:
            surf = pygame.transform.smoothscale(surf, full)

        if len(self._soft_cache) > 180:
            self._soft_cache.clear()

        self._soft_cache[key] = surf
        return surf

    def draw(self, screen, camera, sources, lit_rects=()):

        self._darkness.fill(
            (0, 0, 0, self.darkness_alpha)
        )

        for world_rect, strength, feather in lit_rects:

            f = max(1, int(feather * camera.zoom))

            w = int(world_rect.width * camera.zoom)
            h = int(world_rect.height * camera.zoom)

            surf = self._soft_rect(w, h, f, strength)

            self._darkness.blit(
                surf,
                (
                    int(world_rect.x * camera.zoom - camera.x) - f,
                    int(world_rect.y * camera.zoom - camera.y) - f
                ),
                special_flags=pygame.BLEND_RGBA_SUB
            )

        screen_w, screen_h = self.screen_size

        now = self._time()
        gmax = self._gmax() if DEFORM_ON else 1.0

        for idx, (wx, wy, radius) in enumerate(sources):

            sx = int(wx * camera.zoom - camera.x)
            sy = int(wy * camera.zoom - camera.y)

            radius = int(radius)

            # fuera de pantalla: ni se genera la luz
            reach = int(radius * gmax) + 2

            if (
                sx + reach < 0 or sx - reach > screen_w
                or sy + reach < 0 or sy - reach > screen_h
            ):
                continue

            if self._deformable(radius):
                light = self._deformed_light(idx, radius, now)
            else:
                light = self._get_light(radius)

            self._darkness.blit(
                light,
                light.get_rect(center=(sx, sy)),
                special_flags=pygame.BLEND_RGBA_SUB
            )

        screen.blit(
            self._darkness,
            (0, 0)
        )