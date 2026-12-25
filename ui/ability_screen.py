"""Pantallas de habilidad nueva (al estilo Hollow Knight).

Fondo negro, el personaje usando la habilidad, su nombre y que hace. Se
muestran UNA sola vez por partida: TERCER DESTELLO y FURIA al conseguir la
vela, BOLA DE FUEGO al conseguir la antorcha y DASH con la primera gema de
Orkun.

Si existe assets/maps/hud/habilidad_destello.png, habilidad_furia.png o
habilidad_fuego.png, se usa ese dibujo en lugar de la escena armada con los sprites del juego.
"""
import math

import pygame

from core.audio_manager import audio
from core.fonts import load_font
from core.music_manager import music
from player.charge import draw_wave
from player.dash import GREEN, GREEN_CORE, draw_spark, green_silhouette
from world.fireball import _load_base, _load_heavy_base
from world.lights import light_stats
from world.melee import COMBO_HITS, HEAVY_COLOR, HEAVY_CORE, HUD_DIR


FADE_TIME = 0.5
# transicion del juego al negro (y de vuelta): un circulo que se cierra
IRIS_TIME = 0.8
# tiempo minimo antes de poder pasar (para no saltearla con el click de pelea)
LOCK_TIME = 1.8

FURY_COLOR = (255, 110, 40)
FURY_CORE = (255, 225, 160)


def _pages(kind, mode_key):

    if kind == "dash":

        return [{
            "id": "dash",
            "nombre": "DASH",
            "color": GREEN,
            "core": GREEN_CORE,
            "lineas": [
                "La gema de Orkun te ha dado su poder.",
                f"Presiona {mode_key} para impulsarte hacia donde te mueves.",
            ],
        }]

    if kind == "carga":

        return [{
            "id": "carga",
            "nombre": "GOLPE DE STONUN",
            "color": GREEN,
            "core": GREEN_CORE,
            "lineas": [
                "Mantén el click un segundo y suéltalo, en modo golpe.",
                "Un tajo largo y ancho que empuja a quienes te atacan.",
            ],
        }]

    if kind == "antorcha":

        return [{
            "id": "fuego",
            "nombre": "BOLA DE FUEGO",
            "color": FURY_COLOR,
            "core": FURY_CORE,
            "lineas": [
                f"Presiona {mode_key} para cambiar entre golpe y disparo.",
                "Cada disparo gasta llama. El tercero seguido pega el doble.",
            ],
        }]

    vela = light_stats("vela")

    return [
        {
            "id": "destello",
            "nombre": "TERCER DESTELLO",
            "color": HEAVY_COLOR,
            "core": HEAVY_CORE,
            "lineas": [
                f"Encadena {COMBO_HITS} golpes seguidos, sin hacer pausas.",
                "El tercero estalla en azul y hace el doble de daño.",
            ],
        },
        {
            "id": "furia",
            "nombre": "FURIA",
            "color": FURY_COLOR,
            "core": FURY_CORE,
            "lineas": [
                f"Cada {vela['furia_cada']:g} segundos la llama se enfurece "
                f"durante {vela['furia_duracion']:g}.",
                "Mantén el click presionado para golpear mucho más rápido.",
            ],
        },
    ]


class AbilityScreen:

    def __init__(self, size, player, backdrop=None, kind="vela",
                 mode_key="G"):

        self.backdrop = backdrop
        self.intro = 0.0 if backdrop is not None else IRIS_TIME
        self.outro = None        # segundos cerrando, al final

        self.kind = kind

        self.width, self.height = size
        self.scale = self.height / 720
        self.player = player

        self.pages = _pages(kind, mode_key)
        self.index = 0
        self.t = 0.0
        self.leaving = None      # segundos desde que se pidio pasar
        self.done = False

        self.title_font = load_font(int(96 * self.scale))
        self.text_font = load_font(int(38 * self.scale))
        self.small_font = load_font(int(28 * self.scale))

        self.hero = self._hero_sprite()
        self.candle = self._load("icon_vela.png")
        self.torch = self._load("icon_antorcha.png")
        self.custom = {
            p["id"]: self._load(f"habilidad_{p['id']}.png")
            for p in self.pages
        }

        music.duck = 0.2
        audio.play("habilidad")

    def _load(self, name):

        path = HUD_DIR / name

        if not path.exists():
            return None

        return pygame.image.load(str(path)).convert_alpha()

    def _hero_sprite(self):
        """El personaje de perfil (con la skin elegida), sin luz en la mano.
        Las escenas se arman mirando a la derecha y despues se espejan, asi
        se ve mirando a la izquierda."""

        cycle = self.player.frames["right"]
        idle = min(self.player.IDLE_FRAME, len(cycle) - 1)

        # una sola caja para todos los cuadros: asi no tiembla al caminar
        box = cycle[idle].get_bounding_rect()

        for frame in cycle:
            box.union_ip(frame.get_bounding_rect())

        h = int(230 * self.scale)
        w = max(1, round(box.width * h / box.height))

        def fit(frame):
            return pygame.transform.smoothscale(frame.subsurface(box), (w, h))

        self.walk = [fit(f) for f in cycle]

        return fit(cycle[idle])

    # ---------- control ----------

    def handle_event(self, event):

        if self.intro < IRIS_TIME or self.outro is not None:
            return

        pressed = event.type == pygame.KEYDOWN or (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        )

        if pressed and self.leaving is None and self.t >= LOCK_TIME:
            self.leaving = 0.0
            audio.play("ui_confirm")

    def update(self, dt):

        if self.intro < IRIS_TIME:
            self.intro += dt
            return

        if self.outro is not None:

            self.outro += dt
            music.duck = min(1.0, 0.2 + 0.8 * self.outro / IRIS_TIME)

            if self.outro >= IRIS_TIME:
                music.duck = 1.0
                self.done = True

            return

        self.t += dt

        if self.leaving is None:
            return

        self.leaving += dt

        if self.leaving < FADE_TIME:
            return

        if self.index + 1 >= len(self.pages):

            if self.backdrop is None:
                music.duck = 1.0
                self.done = True
            else:
                self.outro = 0.0

            return

        self.index += 1
        self.t = 0.0
        self.leaving = None
        audio.play("habilidad")

    # ---------- dibujo ----------

    def _arc(self, layer, center, radius, a0, a1, color, core, alpha):
        """Estela en media luna: gruesa en la punta, fina en la cola."""

        cx, cy = center
        steps = 28

        for width, col, a in (
            (46, color, alpha // 4),
            (26, color, alpha),
            (9, core, alpha),
        ):
            outer, inner = [], []

            for i in range(steps + 1):
                k = i / steps
                ang = a0 + (a1 - a0) * k
                half = width * self.scale * math.sin(math.pi * k ** 1.6) / 2

                for side, pts in ((half, outer), (-half, inner)):
                    pts.append((
                        cx + math.cos(ang) * (radius + side),
                        cy + math.sin(ang) * (radius + side),
                    ))

            pygame.draw.polygon(layer, (*col, a), outer + inner[::-1])

    def _draw_candle(self, layer, center, radius, angle):

        if self.candle is None:
            return

        size = int(110 * self.scale)
        sprite = pygame.transform.smoothscale(self.candle, (size, size))
        # en el dibujo la vela apunta hacia arriba (-90 grados)
        sprite = pygame.transform.rotozoom(
            sprite, -90 - math.degrees(angle), 1.0
        )

        layer.blit(sprite, sprite.get_rect(center=(
            center[0] + math.cos(angle) * radius,
            center[1] + math.sin(angle) * radius,
        )))

    def _draw_scene(self, layer, page, center):

        custom = self.custom.get(page["id"])

        if custom is not None:
            h = int(340 * self.scale)
            w = max(1, round(custom.get_width() * h / custom.get_height()))
            img = pygame.transform.smoothscale(custom, (w, h))
            layer.blit(img, img.get_rect(center=center))
            return

        scene = {
            "dash": self._draw_dash,
            "fuego": self._draw_shooting,
            "carga": self._draw_charge,
        }.get(page["id"], self._draw_swing)

        side = pygame.Surface(layer.get_size(), pygame.SRCALPHA)
        scene(side, center) if scene != self._draw_swing else scene(
            side, page, center
        )
        layer.blit(pygame.transform.flip(side, True, False), (0, 0))

    def _draw_charge(self, layer, center):
        """Junta energia y suelta el tajo verde."""

        cx, cy = center
        s = self.scale
        t = self.t % 2.4
        pos = (cx - 110 * s, cy)

        if t < 1.3:
            k = t / 1.3

            for r in range(8, 0, -1):
                pygame.draw.circle(
                    layer, (*GREEN, int(14 * k)), pos, (60 + 70 * k) * s * r / 8
                )

            for i in range(22):
                p = (self.t * 1.5 + i * 0.618) % 1.0
                a = i * math.tau / 22 + self.t
                r = (190 - 160 * p) * s
                draw_spark(
                    layer, pos[0] + math.cos(a) * r, cy + math.sin(a) * r,
                    (4 + 8 * k) * s * p + 2, int(255 * p),
                )

        layer.blit(self.hero, self.hero.get_rect(center=pos))

        if t >= 1.3:
            draw_wave(layer, pos, 0.0, min(1.0, (t - 1.3) / 0.9), 205 * s)

    def _draw_swing(self, layer, page, center):

        cx, cy = center
        color, core = page["color"], page["core"]

        # resplandor detras del personaje
        pulse = 1.0 + 0.05 * math.sin(self.t * 4)
        max_r = int(190 * self.scale * pulse)

        for i in range(16, 0, -1):
            pygame.draw.circle(
                layer, (*color, 5), center, max_r * i // 16
            )

        hero_rect = self.hero.get_rect(center=center)
        radius = 165 * self.scale
        fury = page["id"] == "furia"

        layer.blit(self.hero, hero_rect)

        # el golpe se repite en bucle
        k = (self.t % (0.55 if fury else 1.3)) / (0.3 if fury else 0.45)
        swing = 1 - (1 - min(1.0, k)) ** 3

        if fury:
            # varios golpes a la vez, a los dos lados
            for base, direction in ((-0.2, 1), (math.pi + 0.2, -1)):
                for n in range(3):
                    a0 = base - direction * (1.2 - n * 0.25)
                    a1 = a0 + direction * (0.6 + 1.5 * swing)
                    self._arc(
                        layer, center, radius + n * 24 * self.scale,
                        a0, a1, color, core, 210 - n * 55,
                    )
                if direction > 0:
                    self._draw_candle(layer, center, radius, a1)

            # brasas que suben
            for i in range(18):
                p = (self.t * 0.6 + i * 0.137) % 1.0
                x = cx + math.sin(i * 2.4 + self.t) * 150 * self.scale
                y = cy + (120 - 260 * p) * self.scale
                pygame.draw.circle(
                    layer, (*core, int(220 * (1 - p))), (x, y),
                    max(1, int(4 * self.scale * (1 - p))),
                )

        else:
            a0 = -1.9
            a1 = a0 + 0.2 + 2.6 * swing
            self._arc(layer, center, radius, a0, a1, color, core, 235)
            self._draw_candle(layer, center, radius, a1)

    def _draw_dash(self, layer, center):
        """El personaje se impulsa dejando siluetas y destellos verdes."""

        cx, cy = center
        s = self.scale

        step = self.walk[int(self.t * 12) % len(self.walk)]

        k = min(1.0, (self.t % 1.6) / 0.5)
        k = 1 - (1 - k) ** 3
        start = cx - 260 * s
        x = start + 440 * s * k

        gem = self.hero.get_size()

        for i in range(1, 6):
            gx = x - i * 85 * s * (0.35 + 0.65 * (1 - k * 0.5))

            if gx < start:
                continue

            ghost = green_silhouette(step, gem)
            ghost.set_alpha(170 - i * 28)
            layer.blit(ghost, ghost.get_rect(center=(gx, cy)))

        for i in range(34):
            p = (self.t * 1.3 + i * 0.618) % 1.0
            sx = x - 40 * s - p * 330 * s
            sy = cy + math.sin(i * 2.7) * 110 * s + p * 14 * s

            if sx < start - 40 * s:
                continue

            draw_spark(
                layer, sx, sy, (15 - 10 * p) * s, int(255 * (1 - p)),
            )

        # lineas de velocidad mientras va rapido
        for i in range(9):
            y = cy + (i - 4) * 24 * s
            length = (60 + (i * 47) % 130) * s * (1 - k)

            if length > 4:
                pygame.draw.line(
                    layer, (*GREEN_CORE, 170), (x - 60 * s - length, y),
                    (x - 60 * s, y), max(1, int(3 * s)),
                )

        hero = step if k < 1.0 else self.hero
        layer.blit(hero, hero.get_rect(center=(x, cy)))

    def _draw_shooting(self, layer, center):
        """El personaje apunta con la antorcha y dispara tres bolas; la
        tercera es la grande y azul."""

        cx, cy = center
        s = self.scale

        hero_x = cx - 300 * s
        layer.blit(self.hero, self.hero.get_rect(center=(hero_x, cy)))

        hand = (hero_x + 115 * s, cy + 20 * s)

        if self.torch is not None:
            size = int(120 * s)
            torch = pygame.transform.smoothscale(self.torch, (size, size))
            # en el dibujo la antorcha apunta a -50 grados: se gira a la derecha
            torch = pygame.transform.rotozoom(torch, -50, 1.0)
            layer.blit(torch, torch.get_rect(center=hand))

        start = hand[0] + 60 * s
        cycle = 2.4

        for i, (base, color, size) in enumerate((
            (_load_base(), FURY_COLOR, 66),
            (_load_base(), FURY_COLOR, 66),
            (_load_heavy_base(), HEAVY_COLOR, 112),
        )):
            # posicion fija de cada una + avance suave en bucle
            p = (self.t / cycle + i / 3) % 1.0
            x = start + p * 520 * s
            px = int(size * s)
            fade = min(1.0, p * 6, (1.0 - p) * 6)

            ball = pygame.Surface((px * 3, px * 2), pygame.SRCALPHA)
            mid = (px * 2, px)

            # halo y estela
            for k in range(5, 0, -1):
                pygame.draw.circle(
                    ball, (*color, 26), mid, px * (k + 3) // 9
                )

            for k in range(1, 9):
                pygame.draw.circle(
                    ball, (*color, 130 - k * 14),
                    (mid[0] - k * px // 5, mid[1]),
                    max(1, px * (10 - k) // 34),
                )

            sprite = pygame.transform.smoothscale(base, (px, px))
            ball.blit(sprite, sprite.get_rect(center=mid))
            ball.set_alpha(int(255 * fade))

            layer.blit(ball, (x - mid[0], hand[1] - mid[1]))

    def _blit_center(self, screen, font, text, color, y, alpha):

        img = font.render(text, True, color)
        img.set_alpha(alpha)
        screen.blit(img, img.get_rect(center=(self.width // 2, int(y))))

    def _iris(self, screen, k):
        """El juego congelado, tapado por negro salvo un circulo en el
        medio. k = 0 abierto del todo, k = 1 todo negro."""

        screen.blit(self.backdrop, (0, 0))

        full = math.hypot(self.width, self.height) / 2
        k = k * k * (3 - 2 * k)

        shade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        shade.fill((0, 0, 0, int(255 * min(1.0, k * 1.3))))

        center = (self.width // 2, self.height // 2)
        radius = full * (1 - k)

        # borde suave
        for i in range(6, -1, -1):
            pygame.draw.circle(
                shade, (0, 0, 0, int(255 * min(1.0, k * 1.3) * i / 7)),
                center, max(0, int(radius + i * 9 * self.scale)),
            )

        screen.blit(shade, (0, 0))

    def _appear(self, delay, length=0.45):
        """0..1: cuanto entro un elemento que arranca en `delay`."""

        k = max(0.0, min(1.0, (self.t - delay) / length))

        return 1 - (1 - k) ** 3

    def draw(self, screen):

        if self.intro < IRIS_TIME:
            self._iris(screen, self.intro / IRIS_TIME)
            return

        if self.outro is not None:
            self._iris(screen, max(0.0, 1.0 - self.outro / IRIS_TIME))
            return

        screen.fill((0, 0, 0))

        page = self.pages[self.index]
        s = self.scale

        out = 1.0

        if self.leaving is not None:
            out = max(0.0, 1.0 - self.leaving / FADE_TIME)

        def alpha(k):
            return int(255 * k * out)

        # 1) el personaje aparece creciendo
        k = self._appear(0.0, 0.7)
        center = (self.width // 2, int(250 * s))

        layer = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self._draw_scene(layer, page, center)

        zoom = 0.7 + 0.3 * k

        if zoom < 0.999:
            layer = pygame.transform.smoothscale(layer, (
                int(self.width * zoom), int(self.height * zoom)
            ))

        layer.set_alpha(alpha(k))
        screen.blit(layer, (
            center[0] - center[0] * zoom, center[1] - center[1] * zoom
        ))

        # 2) "Nueva habilidad", 3) el nombre sube, 4) la linea se abre
        self._blit_center(
            screen, self.small_font, "Nueva habilidad",
            (150, 150, 160), 455 * s, alpha(self._appear(0.35)),
        )

        k = self._appear(0.55)
        self._blit_center(
            screen, self.title_font, page["nombre"],
            page["core"], (520 + 26 * (1 - k)) * s, alpha(k),
        )

        half = int(190 * s * self._appear(0.8, 0.6))

        if half > 0:
            line = pygame.Surface((half * 2, max(1, int(3 * s))))
            line.fill(page["color"])
            line.set_alpha(alpha(1.0))
            screen.blit(line, (self.width // 2 - half, int(568 * s)))

        # 5) la explicacion, renglon por renglon
        for i, text in enumerate(page["lineas"]):
            self._blit_center(
                screen, self.text_font, text, (225, 225, 230),
                (603 + i * 34) * s, alpha(self._appear(1.0 + i * 0.25)),
            )

        if page["id"] in ("fuego", "dash"):
            self._blit_center(
                screen, self.small_font,
                "Puedes cambiar la tecla en Ajustes, en Controles.",
                (130, 130, 142), 673 * s, alpha(self._appear(1.5)),
            )

        if self.t >= LOCK_TIME and self.leaving is None:
            blink = int(140 + 90 * math.sin(self.t * 3))
            self._blit_center(
                screen, self.small_font, "Presiona cualquier tecla",
                (170, 170, 180), 704 * s, blink,
            )