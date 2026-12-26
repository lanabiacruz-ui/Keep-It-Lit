"""Dialogos de los jefes: se presentan con el mismo panel que Cenizo y Escupin.

Usa ui/tutorial.py (Tutorial): el personaje aparece a la derecha y el globo
a su lado, pero cada jefe con SUS colores, SU voz y SU forma de hablar:

  GolemDialog   Verdigrim, el Golem (zona 2). Enorme, grave, imponente: verde
                piedra y oscuridad. Cada pagina cae como un golpe de roca
                (temblor, polvo verde y un "tum" grave).
  PinaDialog    Ananthra, la piña (zona 1). Habla en idioma piña: no se entiende
                nada ("budi bududu badududu"), solo da risa. Voz de chillido
                de goma, rapidita y saltarina.

La primera vez que pelas contra el jefe sale la presentacion completa
(GOLEM_PAGES / PINA_PAGES). Las demas veces, una sola frase al azar
(GOLEM_TAUNTS / PINA_TAUNTS) para no hacerte repetir todo.

Para cambiar los textos: editar las listas de abajo.
Los sonidos de voz se generan con tools/make_boss_voices.py.
"""

import math
import random

import pygame

from core.audio_manager import audio
from ui.tutorial import DEFAULT_THEME, FRAME_IMAGE, ROOT_DIR, Tutorial, ghost_frame


COMBAT_DIR = ROOT_DIR / "assets" / "maps" / "combate"


# ----------------------------------------------------------------- textos

GOLEM_NAME = "Verdigrim"

# Presentacion completa (la primera vez). En su sala el jugador lleva
# antorcha (no fosforo), asi que el golem habla de la antorcha.
GOLEM_PAGES = [
    "ALTO. Esta tierra es mía.",

    "Soy VERDIGRIM. Fui montaña antes de ser guardián. Los reinos se "
    "hicieron polvo... y yo sigo en pie.",

    "Cada antorcha que cruzó esa puerta terminó apagada bajo mi puño. "
    "Cada una. Sin excepción.",

    "Venciste a Ananthra. Qué orgullo tan pequeño. Ella era barro y semilla. "
    "Yo soy la ROCA que sostiene este mundo.",

    "Tu antorcha no es más que una chispa en mi eternidad. "
    "¡ARRODÍLLATE ANTE LA PIEDRA!",
]

# Las demas veces (una al azar)
GOLEM_TAUNTS = [
    "Volviste. La piedra no olvida.",
    "Otra antorcha que se apaga. Otra más para mi colección.",
    "Tu antorcha tiembla. Lo siento desde aquí.",
    "¿Tan pronto quieres apagarte, pequeña llama?",
    "Cada intento tuyo es otro grano de polvo bajo mi pie.",
    "Que tiemble la tierra. ¡Empecemos!",
]


PINA_NAME = "Ananthra"

# Idioma piña: no se entiende, es para reirse
PINA_PAGES = [
    "¡Budi bududu badududu budididdudu!",

    "¡Bududu! ¡Bidibidi budubadu... badu badu BUDIDIDU!",

    "Budididdudu bi bu bududu, ¿badu? ¡Badududu bididi!",

    "¡Bu bu bu BUDIBADUDU! ¡Bididdudu budu bududu, bidi, bidi!",

    "¡¡BADUDUDU BUDIDIDDUDU!!",
]

PINA_TAUNTS = [
    "¡Budi budu!",
    "¡Badududu bididi!",
    "¡Bududu budididdudu!",
    "¡Bidibidi badu badu!",
    "¡Budi bududu BADUDU!",
    "¡Bu bu bu bududududu!",
]


# ---------------------------------------------------------------- colores

# Golem: piedra oscura con grietas verdes
GOLEM_THEME = dict(
    DEFAULT_THEME,
    name=GOLEM_NAME,
    text=(206, 246, 222),
    shadow=(6, 22, 14),
    hint=(120, 206, 154),
    name_bg=(24, 96, 58),
    name_edge=(70, 235, 130),
    name_text=(214, 255, 228),
    dot_on=(70, 235, 130),
    dot_on_edge=(10, 60, 34),
    dot_done=(40, 130, 80),
    dot_next=(56, 84, 70),
    arrow=(70, 235, 130),
    spark=(120, 255, 175),
    glow=(40, 220, 110),
    frame_border=(70, 235, 130),
    frame_fill=(18, 28, 24),
    frame_fill_alpha=238,
)

# Piña: marron de piña con verde lima
PINA_THEME = dict(
    DEFAULT_THEME,
    name=PINA_NAME,
    text=(84, 42, 10),
    shadow=(255, 240, 200),
    hint=(130, 84, 28),
    name_bg=(150, 96, 40),
    name_edge=(70, 38, 10),
    name_text=(255, 248, 224),
    dot_on=(150, 220, 60),
    dot_on_edge=(70, 38, 10),
    dot_done=(214, 170, 100),
    dot_next=(180, 150, 110),
    arrow=(110, 190, 40),
    spark=(196, 244, 96),
    glow=(150, 230, 70),
    frame_border=(80, 44, 14),
    frame_fill=(246, 214, 150),
    frame_fill_alpha=218,
)


# ----------------------------------------------------------------- clases

class BossDialog(Tutorial):
    """Base: igual que Tutorial pero con la imagen y la voz de un jefe."""

    PORTRAITS = ()          # imagenes a probar, en orden (carpeta combate)
    PORTRAIT_FRAME = None   # si es una tira: (ancho, alto) del primer cuadro

    # alto del personaje en pantalla, como fraccion del alto de la pantalla
    CHAR_FRACTION = 0.40

    FRAME_WIDTH = 450

    def __init__(self, screen_size, pages=None, **kwargs):

        kwargs.setdefault(
            "char_height", int(screen_size[1] * self.CHAR_FRACTION)
        )
        kwargs.setdefault("frame_width", self.FRAME_WIDTH)

        super().__init__(
            screen_size, pages=pages or self.default_pages(), **kwargs
        )

    @classmethod
    def default_pages(cls):
        return []

    @classmethod
    def for_visit(cls, screen_size, first):
        """Presentacion completa la primera vez; despues, una sola frase."""

        raise NotImplementedError

    def _source_character(self):

        image = None

        for name in self.PORTRAITS:

            try:
                image = pygame.image.load(
                    str(COMBAT_DIR / name)
                ).convert_alpha()
                break
            except (pygame.error, FileNotFoundError):
                continue

        if image is None:
            return super()._source_character()

        if self.PORTRAIT_FRAME is not None:

            w, h = self.PORTRAIT_FRAME

            image = image.subsurface(
                pygame.Rect(0, 0, w, h).clip(image.get_rect())
            ).copy()

        area = image.get_bounding_rect()

        if area.width <= 0 or area.height <= 0:
            return image

        return image.subsurface(area).copy()

    def _scale_character(self, char, char_height):

        char_w = int(char.get_width() * char_height / char.get_height())

        # dibujo grande: se achica suavizado; pixel art: se agranda seco
        if char.get_height() > char_height:
            return pygame.transform.smoothscale(char, (char_w, char_height))

        return pygame.transform.scale(char, (char_w, char_height))


class GolemDialog(BossDialog):
    """Verdigrim, el Golem: enorme, lento y grave."""

    THEME = GOLEM_THEME

    PORTRAITS = ("jefe_golem.png",)

    # ocupa casi media pantalla de alto: se tiene que sentir GIGANTE
    CHAR_FRACTION = 0.58
    FRAME_WIDTH = 470

    # habla despacio, con peso; pausas largas entre frase y frase
    TYPE_SPEED = 24.0
    BLIP_EVERY = 2
    PAUSE_END = 0.62
    PAUSE_COMMA = 0.30
    PAUSE_DOTS = 0.34
    BLIPS = ("golem_a", "golem_b", "golem_c")

    HOP_TIME = 0.55

    @classmethod
    def default_pages(cls):
        return GOLEM_PAGES

    @classmethod
    def for_visit(cls, screen_size, first):

        pages = GOLEM_PAGES if first else [random.choice(GOLEM_TAUNTS)]

        return cls(screen_size, pages=pages)

    def _pop(self):
        """Cada pagina cae como un golpe de roca: tum + polvo verde."""

        super()._pop()

        audio.play("golem_thud")

        cx = self.char_rect.centerx
        base = self.char_rect.bottom - 6

        # polvo de piedra que sale a los costados, a ras del piso
        for _ in range(12):

            side = random.choice((-1, 1))

            self.sparks.append({
                "x": cx + side * random.uniform(30, self.char_rect.width * 0.42),
                "y": base - random.uniform(0, 14),
                "vx": side * random.uniform(30, 120),
                "vy": random.uniform(-70, -20),
                "life": random.uniform(0.5, 1.0),
                "age": 0.0,
                "size": random.randint(3, 6),
            })

    def draw(self, screen):

        super().draw(screen)

        if (
            not self.active
            or self.phase != "show"
            or self._typing_done()
        ):
            return

        # el ojo verde late mientras habla (luz aditiva, sin alpha)
        pulse = 0.5 + 0.5 * math.sin(self.age * 7.0)

        r = int(self.char_rect.width * (0.07 + 0.015 * pulse))

        eye = pygame.Surface((r * 2, r * 2))

        for k in range(r, 0, -2):

            glow = (1.0 - k / r) ** 1.5 * (0.35 + 0.35 * pulse)

            pygame.draw.circle(
                eye,
                (int(70 * glow), int(255 * glow), int(140 * glow)),
                (r, r), k,
            )

        screen.blit(
            eye,
            eye.get_rect(
                center=(
                    self.char_rect.centerx + int(self.char_rect.width * 0.11),
                    self.char_rect.top + int(self.char_rect.height * 0.30),
                )
            ),
            special_flags=pygame.BLEND_RGB_ADD,
        )


class PinaDialog(BossDialog):
    """Ananthra, la piña: habla idioma piña. Nadie entiende nada."""

    THEME = PINA_THEME

    PORTRAITS = ("jefe_pina.png",)

    CHAR_FRACTION = 0.42

    # rapidita y con un chillido por casi cada letra
    TYPE_SPEED = 42.0
    BLIP_EVERY = 2
    PAUSE_END = 0.28
    PAUSE_COMMA = 0.10
    PAUSE_DOTS = 0.10
    BLIPS = ("pina_a", "pina_b", "pina_c")

    HOP_TIME = 0.32

    @classmethod
    def default_pages(cls):
        return PINA_PAGES

    @classmethod
    def for_visit(cls, screen_size, first):

        pages = PINA_PAGES if first else [random.choice(PINA_TAUNTS)]

        return cls(screen_size, pages=pages)

    def _pop(self):
        """Saltito de goma: la piña rebota y larga confeti verde lima."""

        super()._pop()

        audio.play("pina_boing")

        cx = self.char_rect.centerx
        top = self.char_rect.top + 30

        for _ in range(10):

            self.sparks.append({
                "x": cx + random.uniform(-40, 40),
                "y": top + random.uniform(-10, 30),
                "vx": random.uniform(-110, 110),
                "vy": random.uniform(-150, -60),
                "life": random.uniform(0.5, 1.0),
                "age": 0.0,
                "size": random.randint(3, 5),
            })

    def draw(self, screen):

        # la piña se achata y se estira mientras habla (como goma)
        if self.active and self.phase == "show" and not self._typing_done():

            squash = math.sin(self.age * 18.0) * 0.045

            base = self.character

            w = int(base.get_width() * (1.0 + squash))
            h = int(base.get_height() * (1.0 - squash))

            stretched = pygame.transform.scale(base, (w, h))

            rect = stretched.get_rect(
                midbottom=(self.char_rect.centerx, self.char_rect.bottom)
            )

            saved, saved_rect = self.character, self.char_rect

            self.character = stretched
            self.char_rect = rect

            try:
                super().draw(screen)
            finally:
                self.character = saved
                self.char_rect = saved_rect

            return

        super().draw(screen)


# ------------------------------------------------- Stump King (mini jefe)

STUMP_PAGES = [
    "¿Quién pisa mis raíces?",
    "Soy el Stump King. Todo tronco caído de este bosque todavía me obedece.",
    "Nadie ha cruzado mis manos. Tu llama no será la primera.",
    "Puedes correr. Puedes golpear. Solo lo que es mío puede herir mi guardia.",
]

STUMP_TAUNTS = [
    "Has vuelto. La última vez no aprendiste nada.",
    "Mis raíces recuerdan tus pasos.",
    "Acércate, pequeña llama. Voy a apagarte.",
]

# Corteza oscura con ambar
STUMP_THEME = dict(
    DEFAULT_THEME,
    name="Stump King",
    text=(255, 232, 196),
    shadow=(30, 16, 8),
    hint=(220, 170, 110),
    name_bg=(96, 66, 44),
    name_edge=(255, 178, 60),
    name_text=(255, 240, 214),
    dot_on=(255, 178, 60),
    dot_on_edge=(60, 36, 20),
    dot_done=(150, 105, 66),
    dot_next=(90, 68, 52),
    arrow=(255, 178, 60),
    spark=(150, 190, 96),
    glow=(255, 160, 50),
    frame_border=(150, 105, 66),
    frame_fill=(34, 22, 14),
    frame_fill_alpha=238,
)


class StumpDialog(BossDialog):
    """Stump King: voz de anciano sabio y enojado."""

    THEME = STUMP_THEME
    PORTRAITS = ("grimstump.png",)
    CHAR_FRACTION = 0.44

    TYPE_SPEED = 28.0
    BLIP_EVERY = 4
    PAUSE_END = 0.45
    PAUSE_COMMA = 0.20
    PAUSE_DOTS = 0.30
    BLIPS = ("stump_a", "stump_b", "stump_c")

    @classmethod
    def default_pages(cls):
        return STUMP_PAGES

    @classmethod
    def for_visit(cls, screen_size, visits):
        """1ra vez: todo. 2da y 3ra: una frase. Despues: apenas dos palabras."""

        if visits <= 1:
            pages = STUMP_PAGES
        elif visits <= 3:
            pages = [STUMP_TAUNTS[visits - 2]]
        else:
            pages = ["Otra vez tú."]

        return cls(screen_size, pages=pages)


# ------------------------------------------- Gemelos de Orkun (mini jefe)
# Cada pagina es (quien habla, texto): "grom", "vex" o "dos"

DUO_PAGES = [
    ("vex", "Otra llama. Todas llegan igual: despacio, en silencio... "
            "creyendo que son la primera."),
    ("grom", "La anterior sigue dentro de mí. Cuando me quedo quieto, "
             "todavía brilla."),
    ("vex", "Antes éramos uno solo. Un hachazo nos partió en dos. "
            "Yo me quedé con el filo."),
    ("grom", "Yo, con el hambre."),
    ("dos", "Ninguno se quedó con la piedad."),
]

# las siguientes veces: un intercambio corto
DUO_TAUNTS = [
    [("vex", "Ya conocemos tus pasos. Retrocedes siempre hacia el mismo lado."),
     ("grom", "Allí te esperamos.")],
    [("vex", "Dicen que quien insiste, aprende."),
     ("grom", "Quien insiste, alimenta.")],
    [("grom", "Guardé un lugar para tu luz. Junto a las otras."),
     ("vex", "No lo hagas esperar.")],
]

DUO_CAST = {
    "grom": dict(
        DEFAULT_THEME, name="Grom", text=(226, 255, 206),
        shadow=(10, 30, 8), hint=(160, 214, 130), name_bg=(62, 112, 44),
        name_edge=(166, 236, 90), name_text=(238, 255, 224),
        dot_on=(166, 236, 90), dot_on_edge=(24, 56, 14),
        dot_done=(96, 150, 70), dot_next=(62, 88, 52), arrow=(166, 236, 90),
        spark=(150, 224, 96), glow=(100, 210, 60),
        frame_border=(120, 190, 76), frame_fill=(20, 34, 16),
        frame_fill_alpha=240,
    ),
    "vex": dict(
        DEFAULT_THEME, name="Vex", text=(214, 255, 250),
        shadow=(4, 26, 28), hint=(128, 210, 204), name_bg=(30, 98, 100),
        name_edge=(110, 236, 222), name_text=(226, 255, 252),
        dot_on=(110, 236, 222), dot_on_edge=(8, 52, 54),
        dot_done=(60, 140, 136), dot_next=(46, 82, 84), arrow=(110, 236, 222),
        spark=(130, 240, 226), glow=(50, 200, 190),
        frame_border=(78, 186, 178), frame_fill=(10, 30, 34),
        frame_fill_alpha=240,
    ),
    "dos": dict(
        DEFAULT_THEME, name="Grom y Vex", text=(255, 226, 210),
        shadow=(40, 6, 2), hint=(240, 150, 120), name_bg=(140, 40, 30),
        name_edge=(255, 112, 80), name_text=(255, 238, 228),
        dot_on=(255, 112, 80), dot_on_edge=(70, 14, 6),
        dot_done=(160, 76, 60), dot_next=(94, 52, 44), arrow=(255, 112, 80),
        spark=(190, 240, 110), glow=(255, 80, 50),
        frame_border=(220, 82, 58), frame_fill=(36, 12, 10),
        frame_fill_alpha=242,
    ),
}


class DuoDialog(BossDialog):
    """Grom y Vex se turnan: cada uno con su cara, sus colores y su voz."""

    THEME = DUO_CAST["grom"]

    CHAR_FRACTION = 0.46
    TYPE_SPEED = 30.0
    BLIP_EVERY = 3
    PAUSE_END = 0.45
    PAUSE_COMMA = 0.20
    PAUSE_DOTS = 0.30
    HOP_TIME = 0.3

    VOICES = {
        "grom": ("grom_a", "grom_b", "grom_c"),
        "vex": ("vex_a", "vex_b", "vex_c"),
        "dos": ("grom_a", "vex_a", "grom_b", "vex_b"),
    }

    def __init__(self, screen_size, pages, **kwargs):

        self.speakers = [who for who, _ in pages]
        self._cast = None
        super().__init__(screen_size, pages=[t for _, t in pages], **kwargs)

    @classmethod
    def for_visit(cls, screen_size, visits):

        if visits <= 1:
            return cls(screen_size, DUO_PAGES)

        return cls(screen_size, random.choice(DUO_TAUNTS))

    def _source_character(self):

        def load(name):
            img = pygame.image.load(
                str(COMBAT_DIR / f"orkun_slime_{name}.png")).convert_alpha()
            return img.subsurface(img.get_bounding_rect()).copy()

        low, tall = load("bajo"), load("alto")
        dagger = pygame.transform.rotate(load("daga"), 65)

        # los tres retratos en lienzos iguales: el globo no se mueve
        size = (290, 250)
        cast = {k: pygame.Surface(size, pygame.SRCALPHA) for k in DUO_CAST}

        def put(surf, img, height, x, bottom=250):
            w = int(img.get_width() * height / img.get_height())
            img = pygame.transform.smoothscale(img, (w, height))
            surf.blit(img, img.get_rect(midbottom=(x, bottom)))

        put(cast["grom"], low, 180, 145)
        put(cast["vex"], tall, 240, 135)
        put(cast["vex"], dagger, 110, 215, 190)
        put(cast["dos"], tall, 236, 195)
        put(cast["dos"], dagger, 96, 260, 180)
        put(cast["dos"], low, 140, 105)

        self._portraits = cast

        return cast["grom"]

    def _scale_character(self, char, char_height):

        width = int(char.get_width() * char_height / char.get_height())

        return pygame.transform.smoothscale(char, (width, char_height))

    def _pop(self):
        """Cambia de hablante: cara, colores, voz y un golpe de sonido."""

        who = self.speakers[self.index]

        if self._cast is None:

            height = self.char_rect.height

            # el globo sin pintar, para repintarlo con cada color
            plain = self._load_cropped(FRAME_IMAGE, None)

            if plain is None:
                plain = self._fallback_frame(428, 152)

            plain = pygame.transform.smoothscale(
                self._solidify(plain, (255, 255, 255)), self.frame.get_size())

            self._cast = {
                key: (
                    self._scale_character(self._portraits[key], height),
                    ghost_frame(
                        plain, theme["frame_border"], theme["frame_fill"],
                        theme["frame_fill_alpha"]),
                    self._make_glow(height, theme["glow"]),
                )
                for key, theme in DUO_CAST.items()
            }

        self.THEME = DUO_CAST[who]
        self.character, self.frame, self.glow = self._cast[who]
        self._char_orig = self.character
        self.mouth_open = []
        self.BLIPS = self.VOICES[who]

        super()._pop()

        audio.play("golem_thud" if who == "dos" else self.BLIPS[0])

    def _draw_sparks(self, screen, dx):
        """Gotas de baba en vez de chispas."""

        for s in self.sparks:

            k = s["age"] / s["life"]
            pygame.draw.circle(
                screen, self.THEME["spark"],
                (int(s["x"]) + dx, int(s["y"] + 120 * k * k)),
                max(1, int(s["size"] * (1 - k))))


YSMAR_PAGES = [
    "Así que fuiste tú. Entré a buscar mi Mecha y Umbralgar me dio algo "
    "mejor.",
    "Mis Razorwigs. Meses criándolas en la oscuridad. Eran los "
    "ingredientes de mi conjuro, y las aplastaste una por una.",
    "No pienso empezar de nuevo. Te usaré a ti como ingrediente. Tu cera "
    "servirá, y tu llama también.",
]


# cuando vuelves a enfrentarlo
YSMAR_TAUNTS = [
    "Has vuelto. Bien: la cera derretida por miedo no me sirve.",
    "Mi conjuro sigue incompleto. Acércate.",
    "Cada intento te ablanda un poco más. Así se trabaja mejor la cera.",
]


# los verdes de su capucha y su barra de vida
YSMAR_THEME = dict(
    DEFAULT_THEME, name="Ysmar", text=(220, 255, 224),
    shadow=(6, 26, 14), hint=(140, 214, 158), name_bg=(38, 94, 58),
    name_edge=(150, 235, 150), name_text=(232, 255, 234),
    dot_on=(150, 235, 150), dot_on_edge=(14, 54, 30),
    dot_done=(84, 150, 100), dot_next=(52, 86, 62), arrow=(150, 235, 150),
    spark=(170, 250, 180), glow=(80, 210, 120),
    frame_border=(96, 178, 116), frame_fill=(12, 32, 20),
    frame_fill_alpha=242,
)


class YsmarDialog(StumpDialog):
    """El Cereo verde, antes de la pelea."""

    THEME = YSMAR_THEME
    PORTRAITS = ("ysmar_retrato.png",)
    BLIPS = ("ysmar_a", "ysmar_b", "ysmar_c")

    @classmethod
    def default_pages(cls):
        return YSMAR_PAGES