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
        "sprite": "encapuchado",      # el guerrero usa los dibujos del encapuchado
        "char_height": 230,
        "type_speed": 46.0,
        "blips": ("guerrero_a", "guerrero_b", "guerrero_c"),
        # Ostragar: guardian arrogante y soberbio, trata al jugador con
        # desprecio. Umbralgar le paga por defender la zona. Sus misiones
        # (world/quests.py) son para distraerte. Lo que dice al hablarle sale
        # de ahi; "intro" y "repeat" quedan como respaldo por si algo falla.
        "intro": [
            "Alto. Soy Ostragar, guardián de esta zona. Aquí solo pasa "
            "quien tiene permiso. Tú no lo tienes.",

            "Hazme caso, pequeñín, y ríndete. Aquí nunca habrá una Mecha "
            "para ti.",
        ],
        "repeat": [
            "Sigo vigilando. Nadie pasa. Nadie.",
            "¿Todavía aquí? Ríndete, pequeñín.",
            "No me hagas repetirlo: no vas a cruzar.",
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
        "name": "Emberbeard",
        "greet": "enano_saludo",
        "char_height": 150,
        "type_speed": 38.0,
        "blips": ("enano_a", "enano_b", "enano_c"),
        # Emberbeard: viejo de buen corazon, sabio y de tono serio; aprendio solo
        # a generar su propia luz con el aura. Tiene las rodillas crujientes. Da misiones (world/quests.py):
        # lo que dice al hablarle sale de ahi; "intro" y "repeat" quedan como
        # respaldo por si algo falla.
        "intro": [
            "¡Ah, una cara nueva! Pasa, pasa. Soy Emberbeard. O Emberbird. "
            "Algo con \"Ember\", seguro.",

            "Llevo más años aquí que piedras tiene esta cueva, y mis "
            "rodillas lo saben. ¡Crujen más que la puerta del fondo!",
        ],
        "repeat": [
            "¡Mi mejor cliente! Bueno, el único. Pero el mejor.",
            "Hablaba de algo importante... ¿qué era?",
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

        sprite = NPC_DIALOGS[self.npc_key].get("sprite", self.npc_key)

        path = NPC_DIR / f"{sprite}_down.png"

        try:
            image = pygame.image.load(str(path)).convert_alpha()
        except (pygame.error, FileNotFoundError):
            return super()._source_character()

        area = image.get_bounding_rect()

        if area.width <= 0 or area.height <= 0:
            return image

        return image.subsurface(area).copy()