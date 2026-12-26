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
    "phosk": {
        "name": "Phosk",
        "greet": "enano_saludo",
        "char_height": 160,
        "type_speed": 40.0,
        "blips": ("enano_a", "enano_b", "enano_c"),
        "intro": [
            "Eh, tú. Espera un momento. No es común ver una luz nueva por aquí.",
            "Soy Phosk. ¿Cómo te llamas?",
            "{nombre}... Tu cara me suena. Juraría que ya te vi, hace mucho.",
            "Si te preguntas por qué hay tantos muros: nos protegen de los "
            "monstruos que vienen de fuera del bosque.",
            "Somos Céreos, cera viva. Casi inmortales, gracias a lo que "
            "descubrió nuestro rey: los Crisoles.",
            "Son esos cuencos de cera violeta. Allí es donde volvemos cuando "
            "caemos.",
            "Pero nadie vuelve solo. Otro Céreo tiene que invocarte junto al "
            "Crisol y decir el conjuro.",
            "IGNA VEL, CERU MASTAAR. Con esas palabras, un caído vuelve a "
            "arder.",
            "Solo hay una muerte sin regreso: la que te da uno de los "
            "nuestros. Recuérdalo.",
            "Toma, 40 monedas, por ser uno más. Y si caes, yo te invocaré.",
        ],
        "repeat": [
            "Si caes, yo te invoco. No lo olvides.",
            "Los muros aguantan. Mientras sigan en pie, dormimos tranquilos.",
            "IGNA VEL, CERU MASTAAR. No lo digas en vano.",
            "Sigo pensando de dónde me suena tu cara, {nombre}.",
        ],
        "theme": dict(
            text=(52, 34, 66), shadow=(240, 230, 246), hint=(112, 84, 136),
            name_bg=(104, 76, 130), name_edge=(46, 28, 62),
            name_text=(248, 240, 255), dot_on=(140, 100, 172),
            dot_on_edge=(52, 34, 66), dot_done=(190, 164, 212),
            dot_next=(164, 138, 188), arrow=(132, 94, 164),
            spark=(230, 200, 255), glow=(150, 100, 190),
            frame_border=(52, 32, 70), frame_fill=(214, 198, 228),
            frame_fill_alpha=215,
        ),
    },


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
            "Una luz encendida. Hacía tiempo que no veía una por aquí. "
            "Soy Emberbeard.",

            "Llevo más años aquí que piedras tiene esta cueva. Escucha "
            "con atención: no hay mucho más que saber.",
        ],
        "repeat": [
            "Sigo aquí. Siempre sigo aquí.",
            "Cuida tu luz. Es lo único que importa.",
            "Antes todo era más oscuro. No sé si ahora es mejor.",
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


# Lo que te dicen si intentas pegarles (el golpe se frena antes de salir).
# La primera linea es la primera vez; si insistes, pasa a la siguiente (la
# ultima se repite). Cada uno con su caracter.
NPC_GUARD_LINES = {

    "phosk": [
        "Baja eso. Entre nosotros, un golpe así no se deshace.",
        "Te lo dije: de uno de los nuestros no se vuelve.",
    ],

    # Ostragar: orgulloso y seco
    "guerrero": [
        "¿Qué intentas hacer, pequeñín? Guarda eso antes de hacerte daño.",
        "¿Otra vez? Bloqueo golpes desde antes de que tuvieras mecha.",
        "Inténtalo de nuevo y barres mi puesto una semana.",
    ],

    # Emberbeard: viejo, gracioso y quejoso
    "enano": [
        "¡Eh, eh! ¿Qué intentas hacer? ¡Soy de cera vieja, me abollo!",
        "¿Otra vez? Mis rodillas no esquivan, solo se quejan.",
        "Sigue así y tu próxima paga será un botón. Uno feo.",
    ],

    # Escupin: el vendedor, inocente y despistado
    "escupin": [
        "¡Ehhh! ¿Qué haces? ¿Eso es para mí? Jiji... no lo quiero.",
        "¡Otra vez! Si me rompes, ¿quién te escupe las cosas, eh?",
        "Me duele la cabeza de pensar por qué me quieres pegar. ¡Para!",
    ],

    # Farolero: habla como cavernicola, carinoso
    "farolero": [
        "¿Tú qué querer hacer? Yo ser amigo. Amigo no pegarse.",
        "¿Otra vez? Yo quererte mucho... pero eso doler aquí.",
        "Tú bajar eso. O yo ponerme triste, y farol ponerse triste.",
    ],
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