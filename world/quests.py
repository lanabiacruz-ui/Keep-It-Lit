"""Misiones de los NPCs de la sala central del mapa 1: Tumbaldo (el viejo
enano, 15 misiones) y Ostragar (el guardián, 10 misiones dificiles).

Tumbaldo da 15 misiones, una a la vez, en orden. Cuando la cumples, vuelves a
hablarle, te paga y te ofrece la siguiente. Todo el progreso se guarda en la
partida (clave "quests").

Para cambiar o agregar misiones: edita QUESTS (abajo). Cada una tiene:

  id          nombre interno (no lo repitas)
  titulo      lo que sale en el aviso de abajo
  tipo        "entregar": juntar `cantidad` de `item` y dárselos
              "entregar_gel": dar `cantidad` monedas de gelea (las de la
                          Máquina de gelea; no lleva `item`)
              "contar":   hacer algo `cantidad` veces desde que aceptas
                          (stat = "kills" enemigos derrotados,
                           "chests_opened" cofres abiertos)
  oferta      paginas que dice al proponerla
  recordatorio  frases (una al azar) si vuelves sin terminar; {tengo},
              {falta} y {total} se reemplazan por los numeros
  gracias     paginas que dice al pagarte
  monedas     premio en monedas
  items       premio en objetos, ej. {"ganzua": 1}

Los textos del juego van en español neutro (tuteo, nada de voseo).
Los dibujos y la voz de Tumbaldo salen de world/npcs.py y ui/npc_dialog.py.
"""

import random


NPC_KEY = "enano"

# Ostragar, el guerrero (otro libro de misiones, mas abajo)
OSTRAGAR_KEY = "guerrero"

# Nombre epico del mapa 2 (la cueva enorme). Lo cuentan los NPCs y sale como
# cartel al entrar (states/new_game.py).
MAP2_NAME = "Umbralgar"
MAP2_TITLE = "Umbralgar - El Abismo Eterno"

# --- lo que Tumbaldo cuenta UNA vez (en la primera charla, despues de
# --- presentarse, o en la proxima si la partida ya estaba empezada): la
# --- Mecha (el "gato"), el monstruo que se la llevo, el objetivo y el camino.
# --- Tono serio y en español neutro. Es corta a proposito para no aburrir.
# --- En este mundo no hay humanos: nadie dice "gato", todos dicen "Mecha".
# --- Los Céreos son humanoides de cera: su luz es la felicidad y la
# --- oscuridad es el mal. Tumbaldo NO sabe por que Umbralgar se la llevo.
# --- Todos los que murieron murieron luchando por su Mecha o por
# --- recuperarla. Tumbaldo es un habitante mas, NO la guia del juego: no le
# --- dice al jugador cual es su objetivo; cuenta lo que vio y lo que sabe
# --- (Umbralgar se fue por la puerta violeta, la puerta final) y cada uno
# --- decide si va por su Mecha.
LORE = [
    "Escucha con atención. Tu Mecha daba luz y alegría a todo este lugar. "
    "Los Céreos somos de cera: nuestra luz es la felicidad y la oscuridad "
    "es el mal. Un día se la llevó " + MAP2_NAME + ", el monstruo oscuro.",

    "No sé por qué lo hizo. Sin la Mecha perdimos la memoria y el lugar "
    "se embrujó: así nacieron los monstruos. Todos los que murieron, "
    "Cenizo entre ellos, murieron luchando por su Mecha o por recuperarla.",

    "Lo vi alejarse hacia las cuevas, rumbo a otros pueblos, por la puerta "
    "violeta del fondo. No sé qué hay detrás. Solo sé que esa puerta no "
    "se cruza con cualquier luz.",

    "Dicen que quien vence a los monstruos de Orkun, a la derecha, se hace "
    "digno de la antorcha. Yo nunca conseguí una. Cada quien decide si va "
    "por su Mecha. Mientras lo piensas, ¿me ayudas con unos encargos? Pago "
    "en monedas.",
]

# --- lo primero que dice la primera vez que le hablas (despues de esto
# --- viene LORE y la primera mision en la misma charla)
INTRO = [
    "¡OHHH! ¡Mira, alguien con la luz encendida por aquí! Pasa, pasa. Soy "
    "Tumbaldo, o Tumbaro, algo con \"Tum\". Soy de cera, como Ostragar, "
    "Escupin y todos aquí. Somos Céreos.",

    "Veo que entendiste rápido que sin luz morimos. Yo no llevo ninguna: "
    "con mucho tiempo aprendí a generar mi propia luz con el aura. "
    "Ostragar, en cambio, sí tiene un foco.",
]

# --- cuando ya no quedan misiones: charla suelta, una por vez
FINAL_CHAT = [
    "¡Mi mejor ayudante! Cuando sea famoso te haré una estatua. "
    "Pequeña. Y de madera. Pero con cariño.",

    "Ya no me quedan encargos. Me quedan rodillas crujientes y muchas "
    "historias. Cuando vuelvas, te cuento alguna.",

    "¿Sabes? Al principio pensé \"qué mocoso\". Ahora pienso \"qué mocoso "
    "tan útil\". Es un cumplido. De los míos.",

    "Si algún día te pierdes, busca el crujido más fuerte de la cueva. "
    "Ese soy yo. O la puerta del fondo. Casi siempre soy yo.",

    "Cuida tu luz, campeón. En mis tiempos todo era más oscuro. Y más "
    "barato. Y yo tenía rodillas. Qué tiempos.",
]


QUESTS = [

    {
        "id": "madera",
        "titulo": "Madera para las rodillas",
        "tipo": "entregar",
        "item": "madera",
        "cantidad": 3,
        "monedas": 20,
        "oferta": [
            "Mis rodillas crujen más que la puerta del fondo, y la única "
            "cura es el calor. Tráeme 3 maderas y haré una fogata de lujo.",

            "Hay madera tirada por todo el bosque. Es gratis y no muerde. "
            "Casi nunca.",
        ],
        "recordatorio": [
            "Madera, madera... Llevas {tengo} de {total}. Mis rodillas "
            "están tiritando. Bueno, crujiendo. ¡Es lo mismo!",

            "Aún te faltan {falta}. No tengo prisa. Bueno, sí: me "
            "congelo.",
        ],
        "gracias": [
            "¡Ahhh, qué calorcito! Mis rodillas te mandan un abrazo. Yo "
            "también, pero con menos ganas.",

            "Toma, por las molestias. Y no se lo cuentes a nadie: "
            "me da vergüenza ser generoso.",
        ],
    },

    {
        "id": "hongo_azul",
        "titulo": "Un hongo azul",
        "tipo": "entregar",
        "item": "hongo_azul",
        "cantidad": 1,
        "monedas": 40,
        "oferta": [
            "Ahora lo importante: los hongos. El azul es dulce como... "
            "como algo dulce. Se me olvidó qué.",

            "Tráeme uno. Lo venden en la tienda. O eso me dijo un tipo "
            "que también vendía puentes.",
        ],
        "recordatorio": [
            "¿Y mi hongo azul? Lo huelo desde aquí. Mentira, no huelo "
            "nada. Pero tráelo.",

            "Un hongo, uno solo. Soy un viejo de gustos simples y "
            "paladar exigente.",
        ],
        "gracias": [
            "¡Un hongo azul! Mmm... dulce. Ya me acordé: como la miel. "
            "O como mi juventud. Sí, dulce y un poco mentirosa.",

            "Eres de fiar, campeón. Aquí tienes tus monedas, bien "
            "ganadas. Y bien contadas. Dos veces.",
        ],
    },

    {
        "id": "gelea",
        "titulo": "Gelea para pegar cosas",
        "tipo": "entregar",
        "item": "gelea",
        "cantidad": 3,
        "monedas": 55,
        "oferta": [
            "Mi sobrino dice que la gelea de los slimes sirve para pegar "
            "cosas. Mi sobrino no existe, pero igual quiero 3.",

            "Los slimes las sueltan al caer. Pegajosa, fría y poco "
            "elegante. Como mi primer baile.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} gelatinas. Faltan {falta}. ¡Y "
            "no se las comas! Ya me pasó.",

            "Los slimes no se van a derrotar solos. Bueno, quizá sí, pero "
            "tardan.",
        ],
        "gracias": [
            "¡Perfecto! Con esto voy a pegar... eh... algo. Ya se me "
            "ocurrirá. Siempre se me ocurre tarde.",

            "Mira cómo brilla tu paga. Casi tanto como mi calva. "
            "Casi.",
        ],
    },

    {
        "id": "enemigos",
        "titulo": "Silencio para la siesta",
        "tipo": "contar",
        "stat": "kills",
        "cantidad": 10,
        "monedas": 70,
        "oferta": [
            "Los bichos de afuera no me dejan dormir la siesta. Ruidosos, "
            "feos y sin respeto por la edad.",

            "Derrota a 10 de ellos y te pago bien. ¡Y no me cuentes los "
            "detalles! Soy sensible.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} bichos. ¡Un poquito más de ruido "
            "ahí afuera y me da un soponcio!",

            "Faltan {falta}. Ve con cuidado: tu luz es lo único que "
            "tienes. Bueno, tú y tus manos.",
        ],
        "gracias": [
            "¡Silencio! ¡Por fin! Se oye una mosca. Bueno, creo que es "
            "una mosca. Por si acaso, no la mates.",

            "Eres más valiente que mi tocayo Tumbaro. Aunque él nunca "
            "existió. Toma tus monedas.",
        ],
    },

    {
        "id": "cofres",
        "titulo": "Secretos de cofre",
        "tipo": "contar",
        "stat": "chests_opened",
        "cantidad": 2,
        "monedas": 80,
        "items": {"ganzua": 1},
        "oferta": [
            "Los cofres guardan tesoros. Y yo guardo curiosidad. Abre 2 "
            "cofres y cuéntame qué había.",

            "Spoiler: seguro había hongos. Siempre hay hongos. Es el "
            "sentido de la vida.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} cofres. Yo, desde aquí, "
            "temblando de curiosidad.",

            "Faltan {falta}. Si el minijuego te cuesta, respira. Y si "
            "no, respira igual.",
        ],
        "gracias": [
            "¿Había hongos? ¿No? Bah. Los cofres de hoy en día no son lo "
            "que eran.",

            "Toma tu paga y una ganzúa, para abrir más cofres sin sudar. "
            "Es mi regalo. Y ya me siento sentimental.",
        ],
    },

    {
        "id": "cera",
        "titulo": "Cera para el bigote",
        "tipo": "entregar",
        "item": "cera",
        "cantidad": 2,
        "monedas": 60,
        "oferta": [
            "Mi bigote perdió el estilo. Antes era majestuoso, ahora "
            "parece un cepillo cansado. Necesito cera. Dos, por si acaso.",

            "La venden en la tienda, y los slimes... no, los slimes no. "
            "Pregúntale a la tienda.",
        ],
        "recordatorio": [
            "Cera: llevas {tengo} de {total}. Mi bigote espera. "
            "Con dignidad, pero espera.",

            "Faltan {falta}. Un bigote sin cera es como una cueva sin "
            "eco: triste y silenciosa.",
        ],
        "gracias": [
            "¡Mira esto! Majestuoso otra vez. Parezco un duque. Un duque "
            "de las cuevas, pero duque.",

            "Toma tu paga. Y ni una palabra sobre el bigote. Es "
            "natural. Totalmente natural.",
        ],
    },

    {
        "id": "aceite",
        "titulo": "Aceite para las bisagras",
        "tipo": "entregar",
        "item": "aceite",
        "cantidad": 2,
        "monedas": 70,
        "oferta": [
            "La puerta del fondo y mis rodillas compiten a ver quién "
            "cruje más. Voy perdiendo. Necesito aceite para los dos.",

            "Tráeme 2. Uno para la puerta y otro para mí. Bueno, "
            "los dos para mí.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} aceites. ¡Escúchame! Cric, cric. "
            "Suena a que faltan {falta}.",

            "Sin aceite no hay silencio. Y sin silencio no hay siesta. "
            "Esto es serio.",
        ],
        "gracias": [
            "¡Ni un crujido! ...Espera, ahí hay uno. No, era una "
            "rama. Qué susto.",

            "Gracias, campeón. Eres más útil que una bisagra nueva. Y "
            "más bonito.",
        ],
    },

    {
        "id": "compras",
        "titulo": "Clientes para Escupin",
        "tipo": "contar",
        "stat": "purchases",
        "cantidad": 3,
        "monedas": 80,
        "oferta": [
            "El vendedor de la tienda está tristísimo. Nadie le compra. "
            "Bueno, tú sí, pero poco.",

            "Haz 3 compras en la tienda. Aunque sea madera. Así Escupin "
            "come caliente. O lo que sea que come.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} compras. Ese pobre vendedor "
            "mira la puerta cada cinco minutos.",

            "Faltan {falta}. ¡Gasta, gasta! Las monedas no abrigan a "
            "nadie en el bolsillo.",
        ],
        "gracias": [
            "Escupin me mandó un abrazo. Con los ojos, que es lo que "
            "tiene. Está contentísimo.",

            "Aquí tienes tu paga. Y no la gastes toda en madera. Bueno, "
            "gástala toda en madera. Es buena madera.",
        ],
    },

    {
        "id": "usar_items",
        "titulo": "Probador de objetos",
        "tipo": "contar",
        "stat": "items_used",
        "cantidad": 5,
        "monedas": 80,
        "oferta": [
            "Yo no confío en nada que no haya visto funcionar. Ni en las "
            "escaleras. Ni en los hongos amarillos. ¡Sobre todo en esos!",

            "Usa 5 objetos y cuéntame cómo salió. Yo anoto. Con memoria. "
            "O sea, no anoto nada.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} objetos usados. Sigue probando "
            "cosas, eres mi cobaya... mi científico favorito.",

            "Faltan {falta}. ¡Usa, usa! Para eso se hicieron, "
            "dicen.",
        ],
        "gracias": [
            "Fascinante. No entendí nada, pero fascinante. Apunta: "
            "los objetos funcionan.",

            "Has demostrado que hay vida después de abrir el inventario. "
            "Toma tus monedas, científico.",
        ],
    },

    {
        "id": "enemigos_20",
        "titulo": "Limpieza a fondo",
        "tipo": "contar",
        "stat": "kills",
        "cantidad": 20,
        "monedas": 110,
        "oferta": [
            "Los bichos volvieron. Como la humedad y mi cuñado. Esta "
            "vez van 20, que me han contado.",

            "Derrota a 20 y te pago el doble de lo que debería. Mi "
            "contador dice que estoy loco. No tengo contador.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total}. Esos bichos no se van a "
            "derrotar solos. Bueno, tú tampoco, pero ayudas.",

            "Faltan {falta}. Respira, apunta, golpea. Y no te mueras, "
            "por favor. Me da pereza buscar otro ayudante.",
        ],
        "gracias": [
            "¡Silencio total! Se oyen mis rodillas y nada más. "
            "Qué paz. Qué ruido.",

            "Eres una leyenda en esta cueva. En mi cabeza. Que es "
            "bastante grande, en realidad.",
        ],
    },

    {
        "id": "resina",
        "titulo": "Resina de la buena",
        "tipo": "entregar",
        "item": "resina",
        "cantidad": 2,
        "monedas": 90,
        "oferta": [
            "Tengo un proyecto secreto. Es una silla. Una silla muy "
            "pegajosa. Para eso necesito resina.",

            "Tráeme 2. Y no preguntes. O pregunta, pero no te "
            "voy a responder. Me da pena el diseño.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} resinas. Falta poco para la "
            "silla. Y para mi futuro pegado a ella.",

            "Faltan {falta}. Esa silla no se pega sola. Todavía no "
            "inventan eso.",
        ],
        "gracias": [
            "¡Terminé la silla! Me senté y no me puedo parar. "
            "Tranquilo, es un chiste. Creo.",

            "Gracias, mi mejor ayudante. Toma tu paga, y mira, un "
            "poco de resina de mi parte. Es broma. Era pegajosa.",
        ],
    },

    {
        "id": "hongos_dos",
        "titulo": "Hongos para la cena",
        "tipo": "entregar",
        "item": "hongo_azul",
        "cantidad": 2,
        "monedas": 100,
        "oferta": [
            "Esta noche cena de gala. Invitados: yo, mis rodillas y tu "
            "silueta, si te animas. Menú: hongos.",

            "Tráeme 2 hongos azules. De postre habrá más hongos. "
            "Es un menú muy coherente.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} hongos. La mesa está puesta. "
            "Con una piedra. Pero está puesta.",

            "Faltan {falta}. Sin hongos no hay cena. Y sin cena no "
            "hay fiesta. Y sin fiesta... bueno, hay siesta.",
        ],
        "gracias": [
            "¡La cena de gala fue un éxito! Comí yo solo, pero fue "
            "un éxito colectivo.",

            "Toma tus monedas, invitado de honor. Ya te "
            "guardé la silla. La de resina, claro.",
        ],
    },

    {
        "id": "cofres_4",
        "titulo": "Cazador de tesoros",
        "tipo": "contar",
        "stat": "chests_opened",
        "cantidad": 4,
        "monedas": 120,
        "items": {"polvora": 1},
        "oferta": [
            "Un buen aventurero abre cofres como respira: sin pensar. "
            "Yo respiro con dificultad, pero tú no tienes excusa.",

            "Abre 4 cofres más. Si sale un hongo amarillo, no me lo "
            "cuentes. Me da envidia.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} cofres. Yo aquí, esperando, "
            "como una piedra con bigote.",

            "Faltan {falta}. Dicen que el minijuego se vuelve fácil "
            "cuando dejas de pensar. O al revés.",
        ],
        "gracias": [
            "¡4 cofres! Mi sobrino imaginario está orgulloso. Yo "
            "también, pero con más estilo.",

            "Toma tu paga y un poco de pólvora. No la prendas "
            "cerca de mi bigote. Fue un día largo.",
        ],
    },

    {
        "id": "gelea_5",
        "titulo": "Fiesta de gelatina",
        "tipo": "entregar",
        "item": "gelea",
        "cantidad": 5,
        "monedas": 130,
        "oferta": [
            "Se acerca mi cumpleaños. Cumplo muchos. Tantos que perdí "
            "la cuenta y la tarta. Haré una de gelea.",

            "Tráeme 5 geleas. Los slimes las sueltan al caer. Una "
            "tarta verde, ¿qué puede salir mal?",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} geleas. La tarta va a medio "
            "hacer. Como mis planes.",

            "Faltan {falta}. Si me falta gelea, la tarta será de "
            "madera. Y nadie quiere eso.",
        ],
        "gracias": [
            "¡La mejor tarta de mi vida! Un poco dura. Y verde. "
            "Y se movía. Pero la mejor.",

            "Gracias por venir a mi cumpleaños. No se lo digas "
            "a nadie, pero eres mi persona favorita aquí.",
        ],
    },

    {
        "id": "madera_final",
        "titulo": "La gran fogata",
        "tipo": "entregar",
        "item": "madera",
        "cantidad": 5,
        "monedas": 200,
        "items": {"hongo_amarillo": 1},
        "oferta": [
            "Último encargo, te lo prometo. Esta vez la prometo "
            "de verdad: quiero una fogata enorme para una gran fiesta.",

            "Soy yo, mis rodillas y quizá tú, si te quedas. Tráeme 5 "
            "maderas y ya eres invitado de honor.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} maderas. La fiesta empieza cuando "
            "traigas el resto. ¡Hay pastel! Bueno, hay hongos.",

            "Faltan {falta}. Mientras más madera, más grande la fiesta. "
            "Es matemática. De la mía.",
        ],
        "gracias": [
            "¡Qué fogatón! Mis rodillas bailan. Bueno, crujen con ritmo.",

            "Gracias, de verdad. Eres lo mejor que le ha pasado a esta "
            "cueva desde que se inventó la luz. Toma un hongo "
            "amarillo: es mi tesoro.",
        ],
    },
]


# Las misiones pagan mas monedas (1.5 = 50% mas). Cambia este numero.
QUEST_COIN_MULT = 1.5


class QuestBook:
    """Estado de las misiones de un NPC (se guarda en la partida).

    Sin argumentos es el libro de Tumbaldo; Ostragar usa make_ostragar_book.
    """

    def __init__(self, saved=None, quests=None, intro=None, final=None,
                 lore=None, name="Tumbaldo", suspect=None):

        self.quests = QUESTS if quests is None else quests
        self.intro = INTRO if intro is None else intro
        self.final = FINAL_CHAT if final is None else final
        self.lore = LORE if lore is None and quests is None else (lore or [])
        self.name = name

        # paginas de "sospecha" (solo Ostragar): se dicen una vez cuando
        # te ve con la antorcha
        self.suspect = suspect or []

        saved = saved if isinstance(saved, dict) else {}

        self.suspect_told = bool(saved.get("suspect", False))

        self.lore_told = bool(saved.get("lore", False))

        self.index = max(0, int(saved.get("index", 0)))
        self.active = bool(saved.get("active", False))
        self.base = int(saved.get("base", 0))
        self.met = bool(saved.get("met", False))

        self._warned = False        # ya avisamos "lista" en esta sesion
        self._said = 0

    # ---- guardado

    def save_data(self):

        return {
            "index": self.index,
            "active": self.active,
            "base": self.base,
            "met": self.met,
            "lore": self.lore_told,
            "suspect": self.suspect_told,
        }

    # ---- consulta

    @property
    def all_done(self):

        return self.index >= len(self.quests)

    def current(self):

        if self.all_done:
            return None

        return self.quests[self.index]

    @staticmethod
    def _count_item(game, item_id):

        total = 0

        for i in range(game.hud.SLOTS):

            if game.hud.items[i] == item_id:
                total += game.hud.counts[i]

        return total

    def progress(self, game):
        """(tengo, necesito) de la mision actual."""

        quest = self.current()

        if quest is None:
            return 0, 0

        need = int(quest["cantidad"])

        if quest["tipo"] == "entregar":
            have = self._count_item(game, quest["item"])

        elif quest["tipo"] == "entregar_gel":
            have = int(getattr(game, "gel_coins", 0))

        else:
            have = int(game.stats.get(quest["stat"], 0)) - self.base

        return max(0, min(need, have)), need

    def is_ready(self, game):

        if not self.active or self.current() is None:
            return False

        have, need = self.progress(game)

        return have >= need

    def marker(self, game):
        """Lo que se ve sobre la cabeza de Tumbaldo: "!" si tiene una mision
        nueva, "?" si ya cumpliste la actual, None si estas en medio."""

        if self.all_done:
            return None

        if not self.active:
            return "!"

        return "?" if self.is_ready(game) else None

    # ---- charla

    def talk(self, game):
        """Devuelve (paginas, al_cerrar). `al_cerrar` es una funcion (o None)
        que se llama cuando se cierra el panel de dialogo."""

        pages, on_close = self._talk(game)

        # lo que cuenta una sola vez (camino, nombre del mapa 2, el gato):
        # va despues de la presentacion, o al principio si ya lo conocias
        if self.lore and not self.lore_told:

            if not self.met and self.intro and pages[:len(self.intro)] == (
                list(self.intro)
            ):
                n = len(self.intro)
                pages = pages[:n] + list(self.lore) + pages[n:]
            else:
                pages = list(self.lore) + pages

            inner = on_close

            def close_lore():
                self.lore_told = True

                if inner is not None:
                    inner()

            on_close = close_lore

        # te ve con la antorcha: sospecha que rompes las reglas (pero no se
        # da cuenta de nada). Una sola vez, y no en la primera charla.
        if (
            self.suspect
            and not self.suspect_told
            and self.met
            and getattr(game, "light_type", None) == "antorcha"
        ):
            pages = list(self.suspect) + pages

            inner_s = on_close

            def close_suspect():
                self.suspect_told = True

                if inner_s is not None:
                    inner_s()

            on_close = close_suspect

        return pages, on_close

    def _talk(self, game):

        quest = self.current()

        # ya hizo todas
        if quest is None:

            line = self.final[self._said % len(self.final)]
            self._said += 1

            return [line], None

        # primera vez que lo ve: se presenta y propone la primera
        if not self.met:

            def close_intro():
                self.met = True
                self._start(game)

            return list(self.intro) + list(quest["oferta"]), close_intro

        # mision nueva
        if not self.active:

            return list(quest["oferta"]), lambda: self._start(game)

        # mision en curso
        have, need = self.progress(game)

        if have >= need:

            return list(quest["gracias"]), lambda: self._finish(game)

        line = random.choice(quest["recordatorio"]).format(
            tengo=have, falta=need - have, total=need
        )

        return [line], None

    # ---- cambios de estado

    def _start(self, game):

        quest = self.current()

        if quest is None or self.active:
            return

        self.active = True
        self._warned = False

        if quest["tipo"] == "contar":
            self.base = int(game.stats.get(quest["stat"], 0))

        game.show_message(f"Misión: {quest['titulo']}", (255, 214, 120))

    def _finish(self, game):

        quest = self.current()

        if quest is None or not self.active:
            return

        # por si en el medio gasto lo que juntaba
        if not self.is_ready(game):
            return

        if quest["tipo"] == "entregar":
            self._take_items(game, quest["item"], int(quest["cantidad"]))

        elif quest["tipo"] == "entregar_gel":
            game.gel_coins = max(
                0, int(game.gel_coins) - int(quest["cantidad"])
            )

        gold = int(round(int(quest.get("monedas", 0)) * QUEST_COIN_MULT))

        if gold > 0:
            game.add_coins(gold)

        # ademas: 1 sombra por mision (cae al piso como un item)
        game.give_shadow_item()

        extra = ""

        for item_id, count in (quest.get("items") or {}).items():

            given = self._give_item(game, item_id, int(count))

            if given < count:
                # sin lugar en el inventario: se compensa con monedas
                game.add_coins(8 * (count - given))
                extra = " (inventario lleno: parte en monedas)"

        self.index += 1
        self.active = False
        self.base = 0
        self._warned = False

        game.show_message(
            f"Misión cumplida: {quest['titulo']} (+{gold} monedas){extra}",
            (150, 255, 160),
        )

    @staticmethod
    def _take_items(game, item_id, amount):

        for i in range(game.hud.SLOTS):

            while amount > 0 and game.hud.items[i] == item_id:
                game._take_one(i)
                amount -= 1

            if amount <= 0:
                return

    @staticmethod
    def _give_item(game, item_id, amount):
        """Mete `amount` de `item_id` en la hotbar. Devuelve cuantos entraron."""

        given = 0

        for _ in range(amount):

            slot = game._free_slot_for(item_id)

            if slot is None:
                break

            if game.hud.items[slot] != item_id:
                game.hud.items[slot] = item_id
                game.hud.counts[slot] = 0

            game.hud.counts[slot] += 1
            given += 1

        return given

    # ---- aviso cuando la mision queda lista

    def check_ready(self, game):
        """Se llama cuando cambia una estadistica: avisa una sola vez que ya
        se puede volver con Tumbaldo."""

        if self._warned or not self.active:
            return

        quest = self.current()

        if quest is None or quest["tipo"] != "contar":
            return

        if self.is_ready(game):

            self._warned = True

            game.show_message(
                f"Misión lista: vuelve con {self.name}", (255, 214, 120)
            )

# =========================================================================
# OSTRAGAR, el guerrero (10 misiones dificiles, mas monedas que Tumbaldo).
# Las 3 ultimas piden MONEDAS DE GELEA (las que hace la Maquina de gelea).
# Pomposo, dramatico y, en el fondo, cobarde con las arañas.
# =========================================================================

OSTRAGAR_INTRO = [
    "Alto. Soy Ostragar, guardián de esta zona. Aquí solo pasa "
    "quien tiene permiso, y el permiso es una llave que entrega "
    "Crownspike. Tú no la tienes.",

    "Hazme caso, pequeñín, y ríndete. Aquí nunca habrá una Mecha "
    "para ti. Muy pocos han logrado pasar a las cuevas del otro "
    "lado. No lo intentes.",

    "Para cruzar necesitas la aceptación de los dos reyes de este "
    "pueblo. Y ellos obedecen a Umbralgar, porque es más fuerte. "
    "Pídeles permiso y jamás lo tendrás.",

    "Rebélate y no te lo permitiré: Umbralgar me paga para defender "
    "esto. Mientras tanto, si vas a quedarte, al menos hazte útil. "
    "Tengo encargos para ti. Te mantendrán ocupado.",
]

# Cuando te ve con la antorcha por primera vez (una sola vez): sospecha,
# pero no se da cuenta de nada.
OSTRAGAR_SUSPECT = [
    "Espera. Esa luz que llevas... es una antorcha. ¿De dónde la "
    "sacaste? Nadie que no haya vencido a los monstruos de Orkun "
    "debería tenerla.",

    "No importa. Será una casualidad. Tú no te atreverías a romper "
    "las reglas, ¿verdad? Claro que no. Sigue con tus encargos.",
]

OSTRAGAR_FINAL = [
    "Terminaste todos los encargos. Fuiste útil. Es lo único que se "
    "espera de alguien como tú.",

    "No quedan más encargos. Vuelve a donde perteneces: a mirar esa "
    "puerta desde lejos.",

    "Cada día me cuesta menos creer que te rendiste. Qué sensato de "
    "tu parte.",

    "Últimamente te noto distinto. Más fuerte. Es mi imaginación, "
    "siempre lo es. Sigue tu camino.",

    "Sigo vigilando esta zona. Nadie pasa. Nadie. ¿Oíste algo? No, "
    "nada.",
]


OSTRAGAR_QUESTS = [

    {
        "id": "o_kills_30",
        "titulo": "Bautismo de fuego",
        "tipo": "contar",
        "stat": "kills",
        "cantidad": 30,
        "monedas": 150,
        "oferta": [
            "Derrota a 30 enemigos. Treinta. Es lo mínimo que se le pide a "
            "quien quiere servir de algo.",

            "No esperes gloria: aquí la gloria es mía. Tú limítate a "
            "contar.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total}. Faltan {falta}. ¿Ya te cansaste? "
            "Era de esperar.",

            "Sigue, sigue. Faltan {falta}. Yo observo desde aquí. Es más "
            "difícil de lo que parece.",
        ],
        "gracias": [
            "Treinta. Aceptable. Para alguien como tú, incluso admirable. "
            "Toma tus monedas.",

            "No te lo tomes a pecho: sigues siendo un pequeñín. Pero un "
            "pequeñín útil.",
        ],
    },

    {
        "id": "o_bolas",
        "titulo": "La llama que ruge",
        "tipo": "contar",
        "stat": "fireballs",
        "cantidad": 12,
        "monedas": 180,
        "oferta": [
            "Lanza 12 bolas de fuego. Doce. Y no me apuntes a mí: no me "
            "gusta que me apunten los inferiores.",

            "El fuego asusta a las arañas. A mí no me asusta nada, claro.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} bolas de fuego. Faltan {falta}. "
            "Apunta mejor.",

            "El fuego no se lanza solo. Faltan {falta}. Y no, no te "
            "ayudaré.",
        ],
        "gracias": [
            "Pasable. Casi me impresiona. Casi. Toma tus monedas.",

            "Tu fuego es un juguete comparado con el mío. Pero ilumina. "
            "Sigue así.",
        ],
    },

    {
        "id": "o_cofres",
        "titulo": "Saqueador de tesoros",
        "tipo": "contar",
        "stat": "chests_opened",
        "cantidad": 6,
        "monedas": 220,
        "oferta": [
            "Abre 6 cofres. Seis. Yo no me rebajo a esas tareas, pero a ti "
            "te sientan bien.",

            "Que ninguno te muerda. Aunque sería entretenido.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} cofres. Faltan {falta}. Las manos "
            "pequeñas sirven para algo.",

            "Más cofres. Faltan {falta}. No te distraigas con el paisaje.",
        ],
        "gracias": [
            "Seis cofres. Bien. Quédate con tu botín: es todo lo que "
            "conseguirás por aquí.",

            "Toma tu paga. Y recuerda quién te la da.",
        ],
    },

    {
        "id": "o_polvora",
        "titulo": "Pólvora para el asalto",
        "tipo": "entregar",
        "item": "polvora",
        "cantidad": 3,
        "monedas": 260,
        "oferta": [
            "Tráeme 3 pólvoras. Es para una estrategia mía, que no "
            "entenderías.",

            "Y cuidado con el fuego. No quiero que explotes: todavía me "
            "eres útil.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} pólvoras. Faltan {falta}. Date "
            "prisa.",

            "Pólvora, pólvora... Faltan {falta}. No me hagas esperar.",
        ],
        "gracias": [
            "Excelente. Hasta un pequeñín puede cumplir una orden sencilla.",

            "Aquí tienes tus monedas. Gástalas en algo de provecho.",
        ],
    },

    {
        "id": "o_kills_60",
        "titulo": "Sesenta bajas",
        "tipo": "contar",
        "stat": "kills",
        "cantidad": 60,
        "monedas": 320,
        "oferta": [
            "Derrota a 60 enemigos. Sesenta. Un ejército entero. No creo "
            "que puedas.",

            "Pero inténtalo: así no pensarás en tonterías, como cruzar "
            "donde no debes.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total}. Faltan {falta}. Cada baja te hace "
            "más fuerte, pero no te hagas ideas.",

            "Faltan {falta}. Sigue ocupado. Es lo mejor para todos.",
        ],
        "gracias": [
            "¡Sesenta! Casi me sorprendes. Sigues siendo muy poca cosa, "
            "pero... sorprendes.",

            "Toma tu paga. Y no olvides cuál es tu lugar.",
        ],
    },

    {
        "id": "o_pocion_ira",
        "titulo": "Pociones de ira",
        "tipo": "entregar",
        "item": "pocion_ira",
        "cantidad": 2,
        "monedas": 380,
        "oferta": [
            "Tráeme 2 pociones de ira. Las necesito. No para beberlas, "
            "claro: un guardián como yo no las necesita.",

            "Ve a buscarlas. Y no tardes: me aburro con facilidad.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total}. Faltan {falta}. ¿Tanto cuesta?",

            "Pociones, pociones... Faltan {falta}. Mi paciencia tiene un "
            "límite.",
        ],
        "gracias": [
            "Bien. Las guardaré. Por precaución.",

            "Toma tu paga. Últimamente caminas distinto: más firme. Qué más "
            "da.",
        ],
    },

    {
        "id": "o_hongos",
        "titulo": "Provisiones del guerrero",
        "tipo": "entregar",
        "item": "hongo_amarillo",
        "cantidad": 3,
        "monedas": 340,
        "oferta": [
            "Tráeme 3 hongos amarillos. Dicen que dan valor. Yo no lo "
            "necesito, claro. Es para mi colección.",

            "Yo los guardo. En lugar seguro. Y a la vista.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} hongos amarillos. Faltan {falta}.",

            "Hongos, hongos... Faltan {falta}. No me hagas repetirlo.",
        ],
        "gracias": [
            "Bien. Mi colección te lo agradece.",

            "Cada encargo te vuelve más fuerte, y eso empieza a "
            "inquietarme. Pero no: tú no te atreverías.",
        ],
    },

    {
        "id": "o_gel_3",
        "titulo": "Gelitas I",
        "tipo": "entregar_gel",
        "cantidad": 3,
        "monedas": 500,
        "oferta": [
            "Tráeme 3 gelitas. Se hacen en la máquina de gelea con la "
            "gelatina de los slimes. Es un trabajo lento. Perfecto para ti.",

            "Son raras y valiosas. Yo, por supuesto, no tengo ninguna. Por "
            "eso las pido.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} gelitas. Faltan {falta}. La máquina "
            "trabaja sola mientras tú peleas.",

            "Gelitas, gelitas... Faltan {falta}. Recuerda: se hacen con la "
            "gelatina de los slimes.",
        ],
        "gracias": [
            "Tres gelitas. Brillan. Casi tanto como mi armadura. Casi.",

            "Toma tus monedas. Y esa mirada que traes... no me gusta. ¿Qué "
            "tramas? Nada, seguro. Eres demasiado pequeño.",
        ],
    },

    {
        "id": "o_gel_5",
        "titulo": "Gelitas II",
        "tipo": "entregar_gel",
        "cantidad": 5,
        "monedas": 750,
        "oferta": [
            "Ahora quiero 5 gelitas. Cinco. Más paciencia, más máquina. Es "
            "lo único que se te da bien.",

            "No me mires así. Solo te doy trabajo. Estar ocupado es lo "
            "mejor para ti.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} gelitas. Faltan {falta}. No las "
            "malgastes en el yunque.",

            "Faltan {falta}. Cuanto más trabajas, menos piensas. Es "
            "perfecto.",
        ],
        "gracias": [
            "Cinco gelitas. Buen trabajo, pequeñín.",

            "Aquí tienes tu paga. Cada vez te veo más fuerte. Cuidado con "
            "lo que haces: estoy atento.",
        ],
    },

    {
        "id": "o_gel_8",
        "titulo": "El tributo final",
        "tipo": "entregar_gel",
        "cantidad": 8,
        "monedas": 1200,
        "items": {"ganzua": 2},
        "oferta": [
            "La última: 8 gelitas. Ocho. El tributo final. Cúmplelo y no "
            "tendré más que pedirte.",

            "Nadie lo ha logrado. Tú tampoco lo harás, pero será "
            "entretenido. Y útil.",
        ],
        "recordatorio": [
            "Tienes {tengo} de {total} gelitas. Faltan {falta}. El tributo "
            "final no se cumple en un día.",

            "Faltan {falta}. Paciencia. Es lo único que te pido.",
        ],
        "gracias": [
            "Lo lograste. Increíble. Hasta yo lo reconozco. Toma tu premio.",

            "Ya no tengo más encargos. Descansa. Y recuerda: aquí no hay "
            "Mecha para ti.",
        ],
    },
]


def make_ostragar_book(saved=None):
    """Libro de misiones de Ostragar (se guarda como \"quests_ostragar\")."""

    return QuestBook(
        saved,
        quests=OSTRAGAR_QUESTS,
        intro=OSTRAGAR_INTRO,
        final=OSTRAGAR_FINAL,
        name="Ostragar",
        suspect=OSTRAGAR_SUSPECT,
    )