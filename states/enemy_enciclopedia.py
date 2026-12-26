import json
import math
import random
from pathlib import Path

import pygame


from core.fonts import load_font
DATA_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "enemies.json"
)

UI_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "ui"
)

COMBAT_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "combate"
)


HUD_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "hud"
)

TITLE_TEXT = "Criaturas"
KIND_WORD = "criatura"

DEFAULT_DATA = {
    "pino": {
        "nombre": "Piña",
        "imagen": "enemigo.png",
        "descripcion": (
            "Enemigo de contacto que se mueve por la sala y rebota "
            "contra los obstaculos. Hace daño cuando choca con el jugador."
        ),
    },

    "tronco": {
        "nombre": "Tronco",
        "imagen": "tronco.png",
        "descripcion": (
            "Mantiene distancia del jugador y dispara tres proyectiles "
            "que rebotan por la sala."
        ),
    },

    "mosquito": {
        "nombre": "Mosquito",
        "imagen": "mosquito.png",
        "descripcion": (
            "Persigue al jugador y puede acercarse para atacar. "
            "Su aviso indica cuando esta por realizar una accion peligrosa."
        ),
    },

    "hongun": {
        "nombre": "Hongun",
        "imagen": "hongun.png",
        "descripcion": (
            "Camina por la sala y persigue al jugador cuando lo detecta. "
            "Puede cargar y liberar una explosion."
        ),
    },

    "guardian": {
        "nombre": "Guardián",
        "imagen": "guardian_icono.png",
        "descripcion": (
            "Es del tamaño del jugador. Actua de manera tranquila, pero si tu luz lo "
            "toca empieza a perseguirte hasta derrotarte. Ataca "
            "igual que el jugador y es bastante resistente"
        ),
    },

    "guardian_tirador": {
        "nombre": "Guardián Tirador",
        "imagen": "guardian_tirador_icono.png",
        "descripcion": (
            "Es del tamaño del jugador. Actua de manera tranquila, pero si tu luz lo "
            "toca se despierta. No se acerca a pegarte por lo que toma distancia, da vueltas "
            "a tu alrededor y te dispara bolas tan rapidas como las tuyas. Apunta "
            "adelantandose a donde vas a estar, asi que no corras en linea recta"
        ),
    },

    "destello": {
        "nombre": "Destello",
        "imagen": "destello.png",
        "descripcion": (
            "Pasea tranquilo y da un poco de luz con el cuerpo. Si te ve se frena "
            "y parpadea en blanco: ese es el aviso. Despues sale corriendo casi el "
            "doble de rapido que tú, te choca y explota: te saca vida, te empuja y "
            "deja la pantalla en blanco unos 5 segundos. Aguanta 2 golpes y si lo "
            "derrotas antes de que te alcance, no explota."
        ),
    },

    "trampa": {
        "nombre": "Piedrosil",
        "imagen": "trampa_activa.png",
        "descripcion": (
            "Trampa escondida de la Zona 2 (Stonun). Aparece en la sala al "
            "empezar cada oleada, en los lugares por donde mas se camina, y "
            "cuanto mas avanzas, mas hay. Si la pisas te atrapa y te deja "
            "quieto: tienes que apretar ESPACIO muchas veces para soltarte, "
            "y mientras tanto los enemigos siguen atacando. Una vez usada ya "
            "no vuelve a funcionar."
        ),
    },

    "pino_brava": {
        "nombre": "Piña Brava",
        "imagen": "pina_brava.png",
        "descripcion": (
            "Piña con tinte rojizo, un poco más grande y con 2 de vida más. "
            "Reemplaza a la mitad de las piñas comunes de la Zona 2 desde la "
            "oleada 6. Rebote certero: apunta mejor después de cada rebote. "
            "Cuesta abajo: gana velocidad con cada rebote (hasta +40%) y se "
            "frena al recibir un golpe. Se parte: al morir suelta 2 piñas."
        ),
    },

    "golem": {
        "nombre": "Golem",
        "imagen": "golem_icono.png",
        "descripcion": (
            "Enorme y muy lento. Pasea tranquilo, pero si te ve va directo hacia "
            "ti sin parar. Si te golpea una sola vez te agarra, te levanta y te "
            "aprieta: te saca todo el escudo y, si no tenias escudo, toda la vida "
            "de tu luz. Despues te suelta y queda cansado unos segundos. Tiene "
            "mucha vida: no te dejes alcanzar"
        ),
    },

    "grom": {
        "nombre": "Grom",
        "imagen": "orkun_slime_bajo.png",
        "descripcion": (
            "El bajo de los Gemelos de Orkun: es el peso. Embiste, aplasta "
            "y hace olas en el piso que hay que saltar. Solo se le puede "
            "pegar cuando está cansado o aturdido. Si su embestida atropella "
            "a Vex, los dos quedan aturdidos un buen rato."
        ),
    },

    "vex": {
        "nombre": "Vex",
        "imagen": "orkun_slime_alto.png",
        "descripcion": (
            "El alto de los Gemelos de Orkun: es el filo. Tira arcos que "
            "atraviesan paredes y usa una espada. Apunta a donde vas a "
            "estar, así que cambia de dirección cuando marca el tiro."
        ),
    },

    "slime": {
        "nombre": "Slime",
        "imagen": "slime.png",
        "descripcion": (
            "Inofensivo: no ataca. Aparece de a ratos en la sala central y "
            "en la de cofres, y cuando lo golpeas sale saltando para "
            "escapar. Si lo derrotas suelta monedas y 2 Slimsitos, que "
            "curan la luz al comerlos."
        
        ),
    },

    "slime2": {
        "nombre": "Slime Dorado",
        "imagen": "slime2.png",
        "descripcion": (
            "Variante rara del slime. No ataca, pero escapa mas rapido y "
            "tarda mas en cansarse. Si lo atrapas suelta 18 monedas y "
            "3 Slimsitos."
        
        ),
    },

    "slime4": {
        "nombre": "Slime Resorte",
        "imagen": "slime4.png",
        "descripcion": (
            "Mas grande y con bastante vida. Si lo golpeas no huye: se queda "
            "temblando un momento y despues sale disparado contra vos como un "
            "resorte. Cuando le queda poca vida sale corriendo. Si lo atrapas "
            "suelta 14 monedas, 2 gelea, de 1 a 4 gelea elastica y de 1 a 2 cristales rojos. Solo aparece en el mapa 2."
        ),
    },

    "slime5": {
        "nombre": "Slime Pimentón",
        "imagen": "slime5.png",
        "descripcion": (
            "El más grande y duro de los slimes, rojo de furia. Si lo "
            "golpeas se pone a echar humo, tiembla y se lanza contra vos con "
            "mucha mas fuerza, y su golpe pega el doble. Con poca vida huye. "
            "Si lo atrapas suelta 36 monedas, 6 gelea, de 1 a 4 gelea elastica y de 1 a 2 cristales rojos. Solo aparece en el mapa 2."
        ),
    },

    "slime3": {
        "nombre": "Slime Brillante",
        "imagen": "slime3.png",
        "descripcion": (
            "El slime mas raro. Brilla, aguanta un golpe mas y corre mas "
            "del doble de rapido que uno comun. Si lo atrapas, el premio "
            "es enorme: 30 monedas y 5 Slimsitos."
        
        ),
    },

    "arana": {
        "nombre": "Araña",
        "imagen": "arana_icono.png",
        "descripcion": (
            "Vive en el mapa 2 y nunca se te acerca: se aleja y te apunta "
            "con bloques de telaraña (calcula a donde vas). La telaraña te "
            "ralentiza mucho mientras estes dentro y desaparece con el "
            "tiempo. Si te atrapa, esa araña va hacia vos y te muerde, "
            "asi que no te dejes pegar."
        ),
    },

    "aurantula": {
        "nombre": "Aurantula",
        "imagen": "aurantula.png",
        "descripcion": (
            "Araña dorada, mucho mas grande y con mucha mas vida que la "
            "comun. Tira rafagas de 4 telarañas con una punteria terrible: "
            "anticipa a donde vas. Su mordida envenena: el veneno te gasta "
            "la luz poco a poco y SI te mata (los mordiscos suman tiempo; "
            "un item de vida lo saca). Cuando son 2 o 4 piensan en equipo: "
            "la mitad te atrapa con telarañas desde lejos y la otra mitad "
            "viene a morderte."
        ),
    },

    "tijereta": {
        "nombre": "Razorwig",
        "imagen": "tijereta_caminar.png",
        "descripcion": (
            "Salen de la caja del mago. Corren pegadas a las paredes de la "
            "sala central y saltan al llegar a las puertas. Lanzan sus dos "
            "cuernos, que se cruzan en el aire, y despues los regeneran. "
            "Los golpes no les hacen nada: caen con 2 bolas de fuego."
        ),
    },

    "grimstump": {
        "nombre": "Stump King",
        "imagen": "grimstump.png",
        "descripcion": "Mini jefe de la Zona 1. Sale antes de la oleada 5. Sus manos giran como escudo: golpea una de sus bolas contra sus manos para aturdirlo. Luego encadena palos, raíces y emboscadas: cada ataque avisa y deja un momento para pegarle. A media vida se vuelve más agresivo.",
    },

    "jefe_pina": {
        "nombre": "Piña Colosal",
        "imagen": "jefe_pina.png",
        "descripcion": (
            "Jefe de la Zona 1 (Orkun). Aparece en la oleada 11, despues de "
            "sobrevivir las 10 anteriores. Rueda por la sala, se agranda, se "
            "parte en 12 pedazos que rebotan por todos lados (hay que "
            "esquivarlos) y vuelve a juntarse. Invoca refuerzos y a la mitad "
            "de su vida se pone mucho mas rapido. Al derrotarlo te da la gema."
        ),
    },

    "ysmar": {
        "nombre": "Ysmar, el Céreo verde",
        "imagen": "ysmar_retrato.png",
        "descripcion": (
            "Mini jefe de misión, en la sala del reloj. Devuélvele los orbes "
            "verdes (los oscuros se esquivan): al tercero cae y ahí le puedes "
            "pegar. Cuidado con la cruz que gira y con los \"+\" que rebotan. "
            "Cuando abre el círculo, sal y vuelve a entrar."
        ),
    },

    "jefe_golem": {
        "nombre": "Golem Colosal",
        "imagen": "jefe_golem.png",
        "descripcion": (
            "Jefe de la Zona 2 (Stonun) y guardian de la gema verde oscuro. "
            "Aparece en la oleada 11, el final de la zona mas dificil. No "
            "para de atacar: embiste, tira rocas, hace ondas que se saltan, "
            "y en la fase 2 suma un rayo que mata de un golpe, un barrido de "
            "brazos y una explosion que te manda lejos. Invoca guardianes, "
            "tiradores, golems y destellos, y si le pegas muy seguido se "
            "escapa embistiendo a otro lado."
        ),
    },
}


class EnemyEncyclopedia:

    # De la mas facil a la mas dificil de encontrar (por avance en el juego):
    #   los slimes son lo primero que se ve (desde el inicio, sin entrar a
    #   ninguna zona; el dorado y el brillante dependen de la suerte),
    #   despues la zona 1 con su jefe, y al final la zona 2 con el suyo.
    ORDER = (
        "slime",             # comun (55% de las apariciones)
        "slime2",            # dorado (30%)
        "slime3",            # brillante, el mas raro (15%)
        "slime4",            # rebote: contraataca al golpearlo
        "slime5",            # enojado: contraataca fuerte, mas vida
        "pino",              # zona 1, oleada 1
        "tronco",            # zona 1, oleada 3
        "grimstump",         # zona 1, mini jefe (antes de la oleada 5)
        "mosquito",          # zona 1, oleada 6
        "tijereta",          # mision 10: la caja del mago
        "hongun",            # zona 1, oleada 8
        "grom",              # zona 1, gemelos (despues de la oleada 8)
        "vex",
        "jefe_pina",         # zona 1, oleada 11 (jefe)
        "ysmar",             # mision: El Cereo verde (sala central)
        "guardian",          # zona 2, oleada 1
        "trampa",            # zona 2, oleada 1 (al pisarla)
        "guardian_tirador",  # zona 2, oleada 3
        "destello",          # zona 2, oleada 5
        "pino_brava",        # zona 2, oleada 6
        "golem",             # zona 2, oleada 8
        "jefe_golem",        # zona 2, oleada 11 (jefe final)
        "arana",             # mapa 2 (despues del final)
        "aurantula",         # mapa 2, sala grande (en equipo de 4)
    )

    VISIBLE_ROWS = 8


    IMG_W = 1672
    IMG_H = 941

    SCREEN_BOX = (436, 170, 800, 500)

    ROW_X = 456
    ROW_Y = 260
    ROW_W = 260
    ROW_H = 46
    ROW_GAP = 4

    CARD_BOX = (740, 252, 480, 403)

    BACK_BOX = (456, 692, 170, 46)

    TEXT_COLOR = (235, 245, 250)
    TEXT_DARK = (10, 22, 28)
    TITLE_COLOR = (110, 220, 235)
    MUTED_COLOR = (195, 205, 218)
    LINE_COLOR = (96, 102, 120)
    SHADOW_COLOR = (14, 16, 22)

    REWARDS = {
        "pino": 100,
        "tronco": 200,
        "mosquito": 300,
        "tijereta": 600,
        "hongun": 500,
        "guardian": 700,
        "guardian_tirador": 800,
        "destello": 900,
        "pino_brava": 600,
        "golem": 1000,
        "trampa": 600,
        "slime": 100,
        "slime2": 100,
        "slime3": 100,
        "slime4": 150,
        "slime5": 300,
        "grimstump": 800,
        "jefe_pina": 1500,
        "jefe_golem": 2500,
        "ysmar": 900,
        "grom": 900,
        "vex": 900,
        "arana": 400,
        "aurantula": 700,
    }
    DEFAULT_REWARD = 10

    def __init__(self, screen, discovered=None, claimed=None, on_claim=None):

        self.screen = screen

        self.discovered = set(discovered or ())

        self.claimed = set(claimed or ())

        self.on_claim = on_claim

        self.t = 0.0

        self.pops = []

        self.particles = []

        self.pulse = 0.0

        self.flash = 0.0

        self.data = self._load_data()

        self.selected = 0

        # scroll = fila de arriba que queremos ver (entero)
        # scroll_f = la que se dibuja ahora (float, se acerca de a poco)
        self.scroll = 0
        self.scroll_f = 0.0

        self._drag = False
        self._drag_dy = 0

        self.images = {}

        self._load_all_images()

        self.resize()


    def _load_data(self):

        data = None

        try:

            with open(
                DATA_PATH,
                "r",
                encoding="utf-8"
            ) as f:

                data = json.load(f)

        except (
            OSError,
            json.JSONDecodeError,
            UnicodeDecodeError
        ):

            data = None

        if not isinstance(data, dict):

            data = DEFAULT_DATA

        merged = {}

        for key in self.ORDER:

            base = dict(
                DEFAULT_DATA[key]
            )

            if isinstance(
                data.get(key),
                dict
            ):

                base.update(
                    data[key]
                )

            merged[key] = base

        return merged


    def _load_all_images(self):

        for key in self.ORDER:

            filename = self.data[key].get(
                "imagen",
                ""
            )

            candidates = [filename, f"{key}.png"]

            image = None

            for name in candidates:

                if not name:
                    continue

                for folder in (COMBAT_DIR, HUD_DIR):

                    try:

                        image = pygame.image.load(
                            folder / name
                        ).convert_alpha()

                        break

                    except (
                        OSError,
                        pygame.error
                    ):

                        image = None

                if image is not None:
                    break

            # la tijereta es una tira de 6 cuadros: se usa el primero
            if key == "tijereta" and image is not None:

                size = image.get_height()
                image = image.subsurface((0, 0, size, size)).copy()

            self.images[key] = image

    @staticmethod
    def _load_ui(name, size=None, alpha=True):

        path = UI_DIR / name

        try:

            image = pygame.image.load(path)

            image = (
                image.convert_alpha()
                if alpha
                else image.convert()
            )

        except (OSError, pygame.error):

            return None

        if size is not None and image.get_size() != size:

            image = pygame.transform.smoothscale(
                image,
                size
            )

        return image


    def _box(self, box):

        x, y, w, h = box

        return pygame.Rect(
            round(x * self.sx),
            round(y * self.sy),
            max(1, round(w * self.sx)),
            max(1, round(h * self.sy)),
        )

    def resize(self):

        self.width, self.height = (
            self.screen.get_size()
        )

        self.sx = self.width / self.IMG_W
        self.sy = self.height / self.IMG_H

        self.title_font = pygame.font.Font(
            None,
            max(30, round(62 * self.sy))
        )

        self.name_font = pygame.font.Font(
            None,
            max(24, round(48 * self.sy))
        )

        self.body_font = pygame.font.Font(
            None,
            max(18, round(32 * self.sy))
        )

        self.small_font = pygame.font.Font(
            None,
            max(14, round(24 * self.sy))
        )

        self.back_font = pygame.font.Font(
            None,
            max(20, round(46 * self.sy * 0.62))
        )

        self._font_cache = {}

        self.screen_rect = self._box(self.SCREEN_BOX)
        self.card_rect = self._box(self.CARD_BOX)
        self.back_rect = self._box(self.BACK_BOX)

        rows_h = (
            min(len(self.ORDER), self.VISIBLE_ROWS)
            * (self.ROW_H + self.ROW_GAP)
            + self.ROW_GAP
        )

        self.list_rect = self._box(
            (
                self.ROW_X - self.ROW_GAP,
                self.ROW_Y - self.ROW_GAP,
                self.ROW_W + self.ROW_GAP * 2,
                rows_h,
            )
        )

        first = self._slot_rect(0)
        last = self._slot_rect(self.VISIBLE_ROWS - 1)

        self.bar_rect = pygame.Rect(
            first.right + round(8 * self.sx),
            first.top,
            max(6, round(10 * self.sx)),
            last.bottom - first.top,
        )

        self.clip_rect = pygame.Rect(
            first.left - round(4 * self.sx),
            first.top - round(2 * self.sy),
            first.width + round(8 * self.sx),
            last.bottom - first.top + round(4 * self.sy),
        )

        back_size = self.back_rect.size

        # Con alfa: si se descarta el canal alfa, el contorno casi
        # transparente del PNG aparece como un marco fantasma.
        self.bg_img = self._load_ui(
            "tablet_enemigos.png",
            (self.width, self.height),
        )

        self.row_img = self._load_ui(
            "fila_enemigo.png",
            self._slot_rect(0).size
        )

        self.row_sel_img = self._load_ui(
            "fila_enemigo_sel.png",
            self._slot_rect(0).size
        )

        self.back_img = self._load_ui(
            "btn_regresar.png",
            back_size
        )

        self.back_hover_img = self._load_ui(
            "btn_regresar_hover.png",
            back_size
        )

        self.dim = pygame.Surface(
            (self.width, self.height),
            pygame.SRCALPHA
        )

        self.dim.fill((8, 14, 22, 245))

        self.card_panel = pygame.Surface(
            self.card_rect.size,
            pygame.SRCALPHA
        )

        pygame.draw.rect(
            self.card_panel,
            (28, 30, 38, 150),
            self.card_panel.get_rect(),
            border_radius=16,
        )

        pygame.draw.rect(
            self.card_panel,
            (104, 110, 130, 255),
            self.card_panel.get_rect(),
            width=2,
            border_radius=16,
        )

        self.pedestal_rect = pygame.Rect(
            self.card_rect.left + round(24 * self.sx),
            self.card_rect.top + round(58 * self.sy),
            self.card_rect.width - round(48 * self.sx),
            round(136 * self.sy),
        )

        self.icons = {}

        icon_size = max(
            8,
            self._slot_rect(0).height - round(12 * self.sy)
        )

        for key, image in self.images.items():

            if image is None:
                continue

            scale = min(
                icon_size / image.get_width(),
                icon_size / image.get_height()
            )

            self.icons[key] = pygame.transform.scale(
                image,
                (
                    max(1, round(image.get_width() * scale)),
                    max(1, round(image.get_height() * scale)),
                )
            )

        self.icons_locked = {
            key: self._silhouette(icon)
            for key, icon in self.icons.items()
        }

        self.images_locked = {
            key: self._silhouette(image)
            for key, image in self.images.items()
            if image is not None
        }

        coin = None

        try:

            coin = pygame.image.load(
                HUD_DIR / "icon_moneda.png"
            ).convert_alpha()

        except (OSError, pygame.error):

            coin = None

        self.coin_16 = self._fit_icon(coin, round(16 * self.sy))
        self.coin_22 = self._fit_icon(coin, round(22 * self.sy))
        self.coin_30 = self._fit_icon(coin, round(30 * self.sy))

        try:
            skugga = pygame.image.load(
                HUD_DIR / "icon_sombra.png").convert_alpha()
        except (OSError, pygame.error):
            skugga = None

        self.skugga_22 = self._fit_icon(skugga, round(26 * self.sy))

        self.strip_h = round(42 * self.sy)

        btn_h = round(32 * self.sy)

        self.claim_rect = pygame.Rect(
            0, 0, round(360 * self.sx), btn_h
        )

        self.claim_rect.midbottom = (
            self.pedestal_rect.centerx,
            self.pedestal_rect.bottom - round(8 * self.sy),
        )

        self.glow_cyan = self._make_glow(
            self.pedestal_rect.height, (90, 210, 235)
        )

        self.glow_gold = self._make_glow(
            self.pedestal_rect.height, (255, 205, 70)
        )

        self.flash_surf = pygame.Surface(
            self.pedestal_rect.size, pygame.SRCALPHA
        )

        pygame.draw.rect(
            self.flash_surf,
            (255, 240, 170, 255),
            self.flash_surf.get_rect(),
            border_radius=14,
        )

    @staticmethod
    def _fit_icon(image, height):

        if image is None:
            return None

        height = max(6, height)

        scale = height / image.get_height()

        return pygame.transform.smoothscale(
            image,
            (
                max(1, round(image.get_width() * scale)),
                height,
            )
        )

    @staticmethod
    def _make_glow(size, color):

        size = max(8, int(size))

        surf = pygame.Surface((size, size), pygame.SRCALPHA)

        steps = 18

        for i in range(steps, 0, -1):

            k = i / steps

            alpha = int(70 * (1.0 - k) ** 1.6)

            pygame.draw.circle(
                surf,
                (*color, alpha),
                (size // 2, size // 2),
                max(1, int(size / 2 * k)),
            )

        return surf

    @staticmethod
    def _silhouette(image):

        mask = pygame.mask.from_surface(image)

        return mask.to_surface(
            setcolor=(14, 18, 24, 255),
            unsetcolor=(0, 0, 0, 0),
        )

    def _max_scroll(self):

        return max(0, len(self.ORDER) - self.VISIBLE_ROWS)

    def _set_scroll(self, value):

        self.scroll = max(0, min(self._max_scroll(), int(value)))

    def _thumb_rect(self):

        total = len(self.ORDER)

        if total <= self.VISIBLE_ROWS:
            return None

        bar = self.bar_rect

        height = max(
            round(28 * self.sy),
            round(bar.height * self.VISIBLE_ROWS / total)
        )

        span = bar.height - height

        ratio = self.scroll_f / self._max_scroll()

        ratio = max(0.0, min(1.0, ratio))

        return pygame.Rect(
            bar.left,
            bar.top + round(span * ratio),
            bar.width,
            height
        )

    def _scroll_from_mouse(self, mouse_y):

        thumb = self._thumb_rect()

        if thumb is None:
            return

        span = self.bar_rect.height - thumb.height

        if span <= 0:
            return

        top = mouse_y - self._drag_dy - self.bar_rect.top

        ratio = max(0.0, min(1.0, top / span))

        self._set_scroll(round(ratio * self._max_scroll()))

        self._clamp_selection()

    def _clamp_selection(self):

        low = self.scroll
        high = self.scroll + self.VISIBLE_ROWS - 1

        self.selected = max(low, min(high, self.selected))

    def _hover_select(self):

        index = self._row_at(pygame.mouse.get_pos())

        if index is not None:
            self.selected = index

        else:
            self._clamp_selection()

    def is_discovered(self, key):

        return key in self.discovered

    def reward_for(self, key):

        return int(self.REWARDS.get(key, self.DEFAULT_REWARD))

    def can_claim(self, key):

        return key in self.discovered and key not in self.claimed

    def pending_count(self):

        return sum(1 for k in self.ORDER if self.can_claim(k))

    def _sprite_rect(self):

        return self.pedestal_rect

    def _claim(self, key):

        if not self.can_claim(key):
            return False

        amount = self.reward_for(key)

        self.claimed.add(key)

        self.pops.append([f"+1 Skugga  +{amount}", 0.0])

        self._burst(amount)

        self.pulse = 1.0

        self.flash = 1.0

        if self.on_claim is not None:
            self.on_claim(key, amount)

        return True

    def _burst(self, amount):

        cx, cy = self.pedestal_rect.center

        cy -= round(self.strip_h * 0.4)

        count = min(26, 10 + amount // 60)

        for _ in range(count):

            angle = math.radians(random.uniform(-160, -20))

            speed = random.uniform(240, 560) * self.sy

            life = random.uniform(0.9, 1.5)

            self.particles.append({
                "x": cx + random.uniform(-14, 14) * self.sx,
                "y": cy + random.uniform(-8, 8) * self.sy,
                "vx": math.cos(angle) * speed * 0.9,
                "vy": math.sin(angle) * speed,
                "life": life,
                "max": life,
                "phase": random.uniform(0, math.tau),
                "spin": random.uniform(8, 16),
                "kind": "coin" if random.random() < 0.7 else "spark",
                "size": random.uniform(0.8, 1.3),
            })

    def _visible_range(self):

        first = max(0, int(self.scroll_f))

        return range(
            first,
            min(len(self.ORDER), first + self.VISIBLE_ROWS + 2)
        )

    def _enemy_rect(self, index):

        return self._slot_rect(index - self.scroll_f)

    def _slot_rect(self, slot):

        return self._box(
            (
                self.ROW_X,
                self.ROW_Y + slot * (self.ROW_H + self.ROW_GAP),
                self.ROW_W,
                self.ROW_H,
            )
        )


    @staticmethod
    def _wrap(font, text, max_width):

        lines = []

        current = ""

        for word in text.split():

            test = (
                f"{current} {word}"
            ).strip()

            if (
                current
                and font.size(test)[0]
                > max_width
            ):

                lines.append(
                    current
                )

                current = word

            else:

                current = test

        if current:

            lines.append(
                current
            )

        return lines


    def _font(self, size):

        font = self._font_cache.get(size)

        if font is None:

            font = load_font(size)

            self._font_cache[size] = font

        return font

    def _blit_text(self, font, text, color, shadow=True, **anchor):

        surf = font.render(text, True, color)

        rect = surf.get_rect(**anchor)

        if shadow:

            offset = max(1, round(2 * self.sy))

            back = font.render(text, True, self.SHADOW_COLOR)

            self.screen.blit(
                back,
                rect.move(offset, offset)
            )

        self.screen.blit(surf, rect)

        return rect

    def _fit_description(self, text, width, height):

        biggest = max(16, round(32 * self.sy))

        for size in range(biggest, 13, -1):

            font = self._font(size)

            lines = self._wrap(font, text, width)

            total = len(lines) * (font.get_linesize() + 2)

            if total <= height:

                return font, lines

        font = self._font(14)

        return font, self._wrap(font, text, width)


    def _select(self, index, wrap=True):

        total = len(self.ORDER)

        if wrap:
            self.selected = index % total
        else:
            self.selected = max(0, min(total - 1, index))

        if self.selected < self.scroll:
            self._set_scroll(self.selected)

        elif self.selected >= self.scroll + self.VISIBLE_ROWS:
            self._set_scroll(self.selected - self.VISIBLE_ROWS + 1)

    def _row_at(self, pos):

        if not self.clip_rect.collidepoint(pos):
            return None

        for index in self._visible_range():

            rect = self._enemy_rect(index)

            if rect.collidepoint(pos):

                # solo filas que se ven completas o casi
                if rect.centery < self.clip_rect.top:
                    continue

                if rect.centery > self.clip_rect.bottom:
                    continue

                return index

        return None


    def handle_event(self, event):

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                return "back"

            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):

                self._claim(self.ORDER[self.selected])

                return None            

            if event.key in (
                pygame.K_UP,
                pygame.K_w,
                pygame.K_LEFT,
                pygame.K_a,
            ):

                self._select(self.selected - 1)

            elif event.key in (
                pygame.K_DOWN,
                pygame.K_s,
                pygame.K_RIGHT,
                pygame.K_d,
            ):

                self._select(self.selected + 1)

            elif event.key == pygame.K_PAGEUP:

                self._select(
                    self.selected - self.VISIBLE_ROWS, wrap=False
                )

            elif event.key == pygame.K_PAGEDOWN:

                self._select(
                    self.selected + self.VISIBLE_ROWS, wrap=False
                )

            elif event.key == pygame.K_HOME:

                self._select(0, wrap=False)

            elif event.key == pygame.K_END:

                self._select(len(self.ORDER) - 1, wrap=False)

        elif event.type == pygame.MOUSEMOTION:

            if self._drag:

                self._scroll_from_mouse(event.pos[1])

            else:

                index = self._row_at(event.pos)

                if index is not None:

                    self.selected = index

        elif event.type == pygame.MOUSEWHEEL:

            # La rueda mueve la LISTA (no la seleccion) y se clava en
            # los bordes: no da la vuelta ni se pasa de largo.
            # En pygame 2 cada giro tambien manda un MOUSEBUTTONDOWN 4/5:
            # por eso esos botones se ignoran mas abajo (antes contaban doble).
            if event.y:

                step = -1 if event.y > 0 else 1

                self._set_scroll(self.scroll + step)

                self._hover_select()

        elif event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1:

                if self.back_rect.collidepoint(event.pos):
                    return "back"

                thumb = self._thumb_rect()

                if thumb is not None and self.bar_rect.inflate(
                    round(10 * self.sx), 0
                ).collidepoint(event.pos):

                    if thumb.collidepoint(event.pos):

                        self._drag_dy = event.pos[1] - thumb.top

                    else:

                        # click en el riel: salta y agarra la barra
                        self._drag_dy = thumb.height // 2

                    self._drag = True

                    self._scroll_from_mouse(event.pos[1])

                    return None

                if (
                    self.claim_rect.collidepoint(event.pos)
                    or self._sprite_rect().collidepoint(event.pos)
                ):

                    self._claim(self.ORDER[self.selected])

                    return None

                index = self._row_at(event.pos)

                if index is not None:

                    self.selected = index

        elif event.type == pygame.MOUSEBUTTONUP:

            if event.button == 1:

                self._drag = False

        return None


    def update(self, dt):

        self.t += dt

        for pop in self.pops:
            pop[1] += dt

        self.pops = [p for p in self.pops if p[1] < 1.4]

        gravity = 1500.0 * self.sy

        for part in self.particles:

            part["life"] -= dt
            part["vy"] += gravity * dt
            part["x"] += part["vx"] * dt
            part["y"] += part["vy"] * dt
            part["phase"] += part["spin"] * dt

        self.particles = [
            p for p in self.particles
            if p["life"] > 0 and p["y"] < self.height + 40
        ]

        self.pulse = max(0.0, self.pulse - dt * 3.2)

        self.flash = max(0.0, self.flash - dt * 2.6)

        diff = self.scroll - self.scroll_f

        if abs(diff) < 0.01:

            self.scroll_f = float(self.scroll)

        else:

            # se acerca rapido pero sin saltos (independiente de los FPS)
            self.scroll_f += diff * min(1.0, dt * 16.0)

        return None

    def _draw_fallback_frames(self):

        self.screen.blit(
            self.dim,
            (0, 0)
        )

        pygame.draw.rect(
            self.screen,
            (35, 70, 92),
            self.screen_rect,
            border_radius=18,
        )

        pygame.draw.rect(
            self.screen,
            (100, 185, 220),
            self.screen_rect,
            width=3,
            border_radius=18,
        )

        pygame.draw.rect(
            self.screen,
            (20, 36, 52),
            self.list_rect,
            border_radius=12,
        )

        pygame.draw.rect(
            self.screen,
            (82, 125, 150),
            self.list_rect,
            width=2,
            border_radius=12,
        )

    def _draw_header(self):

        self._blit_text(
            self.title_font,
            TITLE_TEXT,
            self.TEXT_COLOR,
            midtop=(
                self.screen_rect.centerx,
                round(180 * self.sy),
            ),
        )

        y = round(238 * self.sy)

        left = self._slot_rect(0).left
        right = self.card_rect.right

        pygame.draw.line(
            self.screen,
            self.LINE_COLOR,
            (left, y),
            (right, y),
            max(2, round(3 * self.sy)),
        )

        half = round(60 * self.sx)

        pygame.draw.line(
            self.screen,
            self.TITLE_COLOR,
            (self.screen_rect.centerx - half, y),
            (self.screen_rect.centerx + half, y),
            max(2, round(3 * self.sy)),
        )

        total = len(self.ORDER)

        count = sum(1 for k in self.ORDER if self.is_discovered(k))

        bar_w = round(190 * self.sx)

        bar_h = max(6, round(10 * self.sy))

        bar = pygame.Rect(
            right - bar_w,
            round(214 * self.sy),
            bar_w,
            bar_h,
        )

        label = self._font(max(14, round(22 * self.sy))).render(
            f"Descubiertas {count}/{total}", True, self.MUTED_COLOR
        )

        self.screen.blit(
            label,
            label.get_rect(bottomright=(bar.right, bar.top - round(3 * self.sy))),
        )

        pygame.draw.rect(
            self.screen, (20, 36, 52), bar, border_radius=bar_h // 2
        )

        if count:

            fill = bar.copy()

            fill.width = max(bar_h, round(bar.width * count / total))

            pygame.draw.rect(
                self.screen,
                (255, 205, 70) if count == total else self.TITLE_COLOR,
                fill,
                border_radius=bar_h // 2,
            )

        pygame.draw.rect(
            self.screen,
            (82, 125, 150),
            bar,
            width=1,
            border_radius=bar_h // 2,
        )

    def _draw_scroll_arrows(self):

        thumb = self._thumb_rect()

        if thumb is None:
            return

        bar = self.bar_rect

        pygame.draw.rect(
            self.screen,
            (20, 36, 52),
            bar,
            border_radius=bar.width // 2,
        )

        pygame.draw.rect(
            self.screen,
            (82, 125, 150),
            bar,
            width=1,
            border_radius=bar.width // 2,
        )

        pygame.draw.rect(
            self.screen,
            self.TITLE_COLOR if self._drag else (77, 170, 191),
            thumb,
            border_radius=bar.width // 2,
        )

    def _draw_check(self, center, size, color):

        cx, cy = center

        pts = [
            (cx - size, cy),
            (cx - size * 0.3, cy + size * 0.7),
            (cx + size, cy - size * 0.7),
        ]

        pygame.draw.lines(
            self.screen, color, False, pts, max(2, round(size * 0.35))
        )

    def _draw_list(self):

        self._draw_scroll_arrows()

        previous_clip = self.screen.get_clip()

        self.screen.set_clip(self.clip_rect)

        for index in self._visible_range():

            key = self.ORDER[index]

            rect = self._enemy_rect(index)

            selected = index == self.selected

            row = self.row_sel_img if selected else self.row_img

            if row is not None:

                self.screen.blit(row, rect)

            else:

                pygame.draw.rect(
                    self.screen,
                    (77, 170, 191) if selected else (49, 91, 112),
                    rect,
                    border_radius=9,
                )

            found = self.is_discovered(key)

            icon = (
                self.icons.get(key) if found
                else self.icons_locked.get(key)
            )

            text_left = rect.left + round(18 * self.sx)

            if icon is not None:

                self.screen.blit(
                    icon,
                    icon.get_rect(
                        midleft=(
                            rect.left + round(16 * self.sx),
                            rect.centery
                        )
                    )
                )

                text_left = rect.left + round(16 * self.sx) \
                    + icon.get_width() \
                    + round(10 * self.sx)

            dark = selected and self.row_sel_img is None

            name = self.data[key]["nombre"] if found else "???"

            max_w = rect.right - text_left - round(
                (62 if found else 34) * self.sx
            )

            name_font = self.name_font

            size = max(24, round(48 * self.sy))

            while (
                name_font.size(name)[0] > max_w
                and size > 12
            ):

                size -= 1

                name_font = self._font(size)

            self._blit_text(
                name_font,
                name,
                self.TEXT_DARK if dark else self.TEXT_COLOR,
                shadow=not dark,
                midleft=(text_left, rect.centery),
            )

            mark_x = rect.right - round(50 * self.sx)

            if self.can_claim(key):

                bob = math.sin(self.t * 6.0 + index) * 2.0 * self.sy

                coin = self.coin_22

                if coin is not None:

                    self.screen.blit(
                        coin,
                        coin.get_rect(center=(mark_x, rect.centery + bob)),
                    )

                else:

                    pygame.draw.circle(
                        self.screen,
                        (255, 205, 70),
                        (mark_x, round(rect.centery + bob)),
                        max(5, round(8 * self.sy)),
                    )

            elif found and key in self.claimed:

                self._draw_check(
                    (mark_x, rect.centery),
                    max(5, round(8 * self.sy)),
                    (110, 220, 140),
                )

            if selected:

                size = max(6, round(9 * self.sy))

                cx = rect.right - round(24 * self.sx)

                cy = rect.centery

                pygame.draw.polygon(
                    self.screen,
                    self.TITLE_COLOR,
                    [
                        (cx - size, cy - size),
                        (cx + size, cy),
                        (cx - size, cy + size),
                    ],
                )

        self.screen.set_clip(previous_clip)

    def _draw_card(self):

        key = self.ORDER[self.selected]

        enemy = self.data[key]

        found = self.is_discovered(key)

        card = self.card_rect

        pad = round(24 * self.sx)

        self.screen.blit(self.card_panel, card)

        self._blit_text(
            self.name_font,
            enemy["nombre"] if found else "???",
            self.TEXT_COLOR,
            midtop=(
                card.centerx,
                card.top + round(12 * self.sy)
            ),
        )

        pedestal = pygame.Surface(
            self.pedestal_rect.size,
            pygame.SRCALPHA
        )

        pygame.draw.rect(
            pedestal,
            (16, 18, 24, 150),
            pedestal.get_rect(),
            border_radius=14,
        )

        pygame.draw.rect(
            pedestal,
            (70, 76, 92, 255),
            pedestal.get_rect(),
            width=2,
            border_radius=14,
        )

        self.screen.blit(pedestal, self.pedestal_rect)

        image = (
            self.images.get(key) if found
            else self.images_locked.get(key)
        )

        claimable = self.can_claim(key)

        if found:

            glow = self.glow_gold if claimable else self.glow_cyan

            beat = 0.6 + 0.4 * math.sin(self.t * 3.0)

            glow.set_alpha(int(255 * beat))

            self.screen.blit(
                glow,
                glow.get_rect(
                    center=(
                        self.pedestal_rect.centerx,
                        self.pedestal_rect.centery
                        - round(self.strip_h * 0.4),
                    )
                ),
            )

        if image is not None:

            area = self.pedestal_rect.inflate(
                -round(20 * self.sx),
                -round(20 * self.sy)
            )

            area.height -= self.strip_h

            scale = min(
                area.width / image.get_width(),
                area.height / image.get_height(),
                2.8,
            )

            scale *= 1.0 + 0.22 * math.sin(self.pulse * math.pi)

            bob = (
                math.sin(self.t * 2.4) * 3.0 * self.sy
                if found else 0.0
            )

            sprite = pygame.transform.scale(
                image,
                (
                    max(1, round(image.get_width() * scale)),
                    max(1, round(image.get_height() * scale)),
                )
            )

            self.screen.blit(
                sprite,
                sprite.get_rect(
                    center=(area.centerx, area.centery + bob)
                )
            )

            if not found:

                mark = self._font(max(20, round(44 * self.sy))).render(
                    "?", True, (150, 160, 180)
                )

                self.screen.blit(
                    mark,
                    mark.get_rect(center=area.center)
                )

        self._draw_reward(key)

        desc_y = self.pedestal_rect.bottom + round(12 * self.sy)

        title_rect = self._blit_text(
            self.body_font,
            "Descripción",
            self.TITLE_COLOR,
            topleft=(card.left + pad, desc_y),
        )

        pygame.draw.line(
            self.screen,
            self.LINE_COLOR,
            (card.left + pad, title_rect.bottom + round(4 * self.sy)),
            (card.right - pad, title_rect.bottom + round(4 * self.sy)),
            2,
        )

        text_top = title_rect.bottom + round(12 * self.sy)

        available_h = card.bottom - round(16 * self.sy) - text_top

        font, lines = self._fit_description(
            (
                str(enemy.get("descripcion", ""))
                if found
                else f"Todavía no te encontraste con esta {KIND_WORD}. "
                     "Explora las salas y las oleadas para descubrirla."
            ),
            card.width - pad * 2,
            available_h,
        )

        y = text_top

        for line in lines:

            surf = font.render(line, True, self.TEXT_COLOR)

            self.screen.blit(surf, (card.left + pad, y))

            y += font.get_linesize() + 2

    def _draw_reward(self, key):

        rect = self.pedestal_rect

        found = self.is_discovered(key)

        amount = self.reward_for(key)

        if self.can_claim(key):

            beat = 0.5 + 0.5 * math.sin(self.t * 5.0)

            glow = pygame.Surface(rect.size, pygame.SRCALPHA)

            pygame.draw.rect(
                glow,
                (255, 205, 70, int(40 + 70 * beat)),
                glow.get_rect(),
                width=max(2, round(4 * self.sy)),
                border_radius=14,
            )

            self.screen.blit(glow, rect)

            hover = self.claim_rect.collidepoint(pygame.mouse.get_pos())

            grow = 14 if hover else 6 * beat

            btn = self.claim_rect.inflate(
                round(grow * self.sx), round(grow * 0.5 * self.sy)
            )

            radius = max(6, btn.height // 2)

            pygame.draw.rect(
                self.screen,
                (70, 40, 6),
                btn.move(0, max(2, round(3 * self.sy))),
                border_radius=radius,
            )

            pygame.draw.rect(
                self.screen,
                (255, 224, 120) if hover else (255, 196, 60),
                btn,
                border_radius=radius,
            )

            top = btn.copy()

            top.height = btn.height // 2

            pygame.draw.rect(
                self.screen,
                (255, 238, 170) if hover else (255, 216, 100),
                top,
                border_top_left_radius=radius,
                border_top_right_radius=radius,
            )

            pygame.draw.rect(
                self.screen,
                (130, 76, 10),
                btn,
                width=2,
                border_radius=radius,
            )

            font = self._font(max(18, round(28 * self.sy)))

            label = font.render(
                f"COBRAR  +{amount}  +1", True, (74, 40, 4)
            )

            coin = self.coin_22

            gap = round(8 * self.sx)

            group_w = label.get_width() + (
                coin.get_width() + gap if coin is not None else 0
            )

            skugga = self.skugga_22

            if skugga is not None:
                group_w += skugga.get_width() + gap

            x = btn.centerx - group_w // 2

            if coin is not None:

                self.screen.blit(
                    coin, coin.get_rect(midleft=(x, btn.centery))
                )

                x += coin.get_width() + gap

            self.screen.blit(
                label, label.get_rect(midleft=(x, btn.centery))
            )

            if skugga is not None:

                self.screen.blit(
                    skugga,
                    skugga.get_rect(
                        midleft=(x + label.get_width() + gap, btn.centery)
                    ),
                )

        elif found and key in self.claimed:

            font = self._font(max(12, round(22 * self.sy)))

            surf = font.render("Recompensa cobrada", True, self.MUTED_COLOR)

            size = max(5, round(7 * self.sy))

            total_w = size * 2 + round(8 * self.sx) + surf.get_width()

            left = rect.centerx - total_w // 2

            cy = rect.bottom - round(8 * self.sy) - surf.get_height() // 2

            self._draw_check(
                (left + size, cy), size, (110, 220, 140)
            )

            self.screen.blit(
                surf,
                surf.get_rect(
                    midleft=(left + size * 2 + round(8 * self.sx), cy)
                ),
            )

        elif not found:

            font = self._font(max(12, round(22 * self.sy)))

            surf = font.render(
                f"Descúbrela y gana 1 Skugga y +{amount}", True, self.MUTED_COLOR
            )

            coin = self.coin_16

            gap = round(6 * self.sx)

            total_w = surf.get_width() + (
                coin.get_width() + gap if coin is not None else 0
            )

            x = rect.centerx - total_w // 2

            cy = rect.bottom - round(8 * self.sy) - surf.get_height() // 2

            self.screen.blit(
                surf, surf.get_rect(midleft=(x, cy))
            )

            if coin is not None:

                self.screen.blit(
                    coin,
                    coin.get_rect(
                        midleft=(x + surf.get_width() + gap, cy)
                    ),
                )

        if self.flash > 0:

            self.flash_surf.set_alpha(int(150 * self.flash))

            self.screen.blit(self.flash_surf, rect)

        for text, age in self.pops:

            k = age / 1.4

            alpha = max(0, int(255 * (1.0 - k * k)))

            font = self._font(max(24, round(60 * self.sy)))

            surf = font.render(text, True, (255, 215, 80))

            shadow = font.render(text, True, (70, 40, 6))

            coin = self.coin_30

            gap = round(8 * self.sx)

            total_w = surf.get_width() + (
                coin.get_width() + gap if coin is not None else 0
            )

            rise = round(70 * self.sy * (1.0 - (1.0 - k) ** 2))

            x = rect.centerx - total_w // 2

            cy = rect.centery - rise - round(10 * self.sy)

            shadow.set_alpha(alpha)
            surf.set_alpha(alpha)

            off = max(2, round(3 * self.sy))

            self.screen.blit(
                shadow, shadow.get_rect(midleft=(x + off, cy + off))
            )

            self.screen.blit(surf, surf.get_rect(midleft=(x, cy)))

            if coin is not None:

                coin = coin.copy()

                coin.set_alpha(alpha)

                self.screen.blit(
                    coin,
                    coin.get_rect(
                        midleft=(x + surf.get_width() + gap, cy)
                    ),
                )

    def _draw_particles(self):

        for part in self.particles:

            fade = min(1.0, part["life"] / 0.35)

            alpha = int(255 * fade)

            x, y = round(part["x"]), round(part["y"])

            if part["kind"] == "coin" and self.coin_22 is not None:

                base = self.coin_22

                w = max(
                    2,
                    round(
                        base.get_width()
                        * part["size"]
                        * abs(math.cos(part["phase"]))
                    ),
                )

                h = max(2, round(base.get_height() * part["size"]))

                img = pygame.transform.scale(base, (w, h))

                img.set_alpha(alpha)

                self.screen.blit(img, img.get_rect(center=(x, y)))

            else:

                r = max(3, round(7 * part["size"] * self.sy))

                spark = pygame.Surface(
                    (r * 2 + 2, r * 2 + 2), pygame.SRCALPHA
                )

                c = r + 1

                pygame.draw.polygon(
                    spark,
                    (255, 235, 150, alpha),
                    [(c, c - r), (c + r // 2, c), (c, c + r), (c - r // 2, c)],
                )

                pygame.draw.polygon(
                    spark,
                    (255, 235, 150, alpha),
                    [(c - r, c), (c, c - r // 2), (c + r, c), (c, c + r // 2)],
                )

                self.screen.blit(spark, spark.get_rect(center=(x, y)))

    def _draw_hint(self):

        hint_x = self._slot_rect(0).left
        width = self._slot_rect(0).width

        top = (
            self._slot_rect(self.VISIBLE_ROWS - 1).bottom
            + round(4 * self.sy)
        )

        limit = self.back_rect.top - round(4 * self.sy)

        pending = self.pending_count()

        parts = []

        if pending:

            coins = sum(
                self.reward_for(k) for k in self.ORDER if self.can_claim(k)
            )

            parts.append(f"Por cobrar: {pending} ({coins} monedas)")

        parts.append("W/S: elegir   Enter: cobrar   ESC: volver")

        size = max(14, round(24 * self.sy))

        while True:

            font = self._font(max(10, size))

            lines = []

            for part in parts:
                lines.extend(self._wrap(font, part, width))

            line_h = font.get_linesize()

            total_h = len(lines) * line_h

            if top + total_h <= limit or size <= 10:
                break

            size -= 1

        y = min(top, limit - total_h)

        for i, line in enumerate(lines):

            color = (
                (255, 215, 90) if pending and i == 0
                else self.MUTED_COLOR
            )

            hint = font.render(line, True, color)

            self.screen.blit(hint, (hint_x, y))

            y += line_h

    def _draw_back_button(self):

        hover = self.back_rect.collidepoint(
            pygame.mouse.get_pos()
        )

        button = (
            self.back_hover_img
            if hover and self.back_hover_img is not None
            else self.back_img
        )

        if button is not None:

            self.screen.blit(button, self.back_rect)

        else:

            pygame.draw.rect(
                self.screen,
                (77, 170, 191) if hover else (49, 91, 112),
                self.back_rect,
                border_radius=9,
            )

        self._blit_text(
            self.back_font,
            "REGRESAR",
            (255, 255, 255) if hover else self.TEXT_COLOR,
            center=self.back_rect.center,
        )

    def draw(self):

        if self.bg_img is not None:

            self.screen.blit(self.bg_img, (0, 0))

        else:

            self._draw_fallback_frames()

        self._draw_header()

        self._draw_list()

        self._draw_card()

        self._draw_hint()

        self._draw_back_button()

        self._draw_particles()