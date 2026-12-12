"""Dialogos de los 2 NPCs de la sala central: el guerrero y el viejo enano.

Usan el mismo panel que Cenizo y el vendedor (ui/tutorial.py): el personaje
aparece a la derecha y el globo a su lado, con los colores de cada uno.

Para cambiar nombres, textos, colores o voz: editá NPC_DIALOGS.
  intro  -> lo que dice la primera vez que le hablas
  repeat -> despues dice una de estas, por turno (una sola pagina)
"""

import pygame

from ui.tutorial import DEFAULT_THEME, ROOT_DIR, Tutorial


NPC_DIR = ROOT_DIR / "assets" / "maps" / "npcs"


NPC_DIALOGS = {

    "guerrero": {
        "name": "Ostragar",
        "greet": "guerrero_saludo",
        "char_height": 230,
        "type_speed": 46.0,
        "blips": ("guerrero_a", "guerrero_b", "guerrero_c"),
        # Ostragar: pomposo y dramatico, se presenta con titulos
        # inventados... y en el fondo le tiene panico a las arañas.
        "intro": [
            "¡Alto, viajero! Te habla Ostragar, Azote de Sombras, Escudo "
            "del Valle y Tercer Mejor Guerrero de toda esta sala.",

            "¿Que quien fue el primero y el segundo? Eh... no vienen al "
            "caso. ¡Lo importante es que yo no le temo a nada!",

            "Absolutamente a nada. Ni a las arañas. ...¿Oíste algo? No, "
            "no es nada. Sigue tu camino, yo cubro esta sala. Desde aquí. "
            "Sin moverme.",
        ],
        "repeat": [
            "¡Ostragar sigue en guardia! Y muy tranquilo. Muy, muy "
            "tranquilo.",
            "Si ves una aurantula, avísame con calma... y mucha "
            "distancia.",
            "Cuenta la leyenda que una vez casi di un paso adelante. "
            "Casi.",
            "¡Pórtate con honor! Y si algo te persigue, corre hacia mí. "
            "Yo... corro contigo.",
        ],
        "theme": dict(
            text=(28, 42, 78),
            shadow=(226, 234, 250),
            hint=(70, 92, 150),
            name_bg=(70, 86, 128),
            name_edge=(24, 32, 64),
            name_text=(236, 242, 255),
            dot_on=(84, 108, 176),
            dot_on_edge=(28, 38, 78),
            dot_done=(152, 170, 214),
            dot_next=(128, 144, 190),
            arrow=(80, 104, 176),
            spark=(214, 226, 255),
            glow=(96, 120, 190),
            frame_border=(30, 40, 84),
            frame_fill=(176, 192, 226),
            frame_fill_alpha=215,
        ),
    },

    "enano": {
        "name": "Tumbaldo",
        "greet": "enano_saludo",
        "char_height": 150,
        "type_speed": 38.0,
        "blips": ("enano_a", "enano_b", "enano_c"),
        # Tumbaldo: viejo gruñon y olvidadizo, obsesionado con los
        # hongos, que se queja de las rodillas y te dice "mocoso".
        "intro": [
            "Mmm... ¿y tú quién eres, mocoso? Tumbaldo me llamo. O Tumbaro. "
            "O Tumbado. Algo con \"Tum\", seguro.",

            "Llevo más años aquí que piedras tiene esta cueva, y mis "
            "rodillas lo saben. ¡Crujen más que la puerta del fondo!",

            "Lo único bueno de este lugar son los hongos. ¿Azul? Dulce. "
            "¿Amarillo? Ni lo huelas. ¿Rojo? ...a ese lo olvidé. Pero era "
            "importante.",
        ],
        "repeat": [
            "¿Aún por aquí, mocoso? Mis rodillas ya me avisaron que "
            "llegabas.",
            "¿Tienes hongos? Es una pregunta... no te estoy pidiendo "
            "nada. Aún.",
            "Hablaba de algo importante... ¿qué era? Bah. Seguro que "
            "eran los hongos.",
            "En mis tiempos todo era más oscuro. Y más barato.",
        ],
        "theme": dict(
            text=(76, 46, 20),
            shadow=(252, 238, 214),
            hint=(140, 96, 52),
            name_bg=(150, 98, 52),
            name_edge=(72, 42, 20),
            name_text=(255, 244, 224),
            dot_on=(190, 128, 62),
            dot_on_edge=(76, 46, 20),
            dot_done=(222, 184, 132),
            dot_next=(200, 160, 112),
            arrow=(184, 120, 56),
            spark=(255, 214, 150),
            glow=(214, 150, 70),
            frame_border=(84, 50, 24),
            frame_fill=(240, 214, 170),
            frame_fill_alpha=215,
        ),
    },
}


class NPCDialog(Tutorial):
    """Igual que Tutorial, pero con el guerrero o el enano en vez de Cenizo."""

    def __init__(self, screen_size, key, pages=None, **kwargs):

        data = NPC_DIALOGS[key]

        self.npc_key = key

        self.THEME = dict(DEFAULT_THEME, name=data["name"], **data["theme"])
        self.BLIPS = data["blips"]
        self.TYPE_SPEED = data["type_speed"]

        kwargs.setdefault("char_height", data["char_height"])

        super().__init__(
            screen_size,
            pages=pages or data["intro"],
            **kwargs
        )

    def _source_character(self):

        path = NPC_DIR / f"{self.npc_key}_down.png"

        try:
            image = pygame.image.load(str(path)).convert_alpha()
        except (pygame.error, FileNotFoundError):
            return super()._source_character()

        area = image.get_bounding_rect()

        if area.width <= 0 or area.height <= 0:
            return image

        return image.subsurface(area).copy()