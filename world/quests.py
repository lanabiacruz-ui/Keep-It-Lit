"""Misiones de Tumbaldo, el viejo enano de la sala central del mapa 1.

Tumbaldo da 15 misiones, una a la vez, en orden. Cuando la cumples, vuelves a
hablarle, te paga y te ofrece la siguiente. Todo el progreso se guarda en la
partida (clave "quests").

Para cambiar o agregar misiones: edita QUESTS (abajo). Cada una tiene:

  id          nombre interno (no lo repitas)
  titulo      lo que sale en el aviso de abajo
  tipo        "entregar": juntar `cantidad` de `item` y dárselos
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

# --- lo primero que dice la primera vez que le hablas (despues de esto
# --- te ofrece la primera mision en la misma charla)
INTRO = [
    "¡Ah, una cara nueva! Pasa, pasa. Soy Tumbaldo. O Tumbaro. Algo con "
    "\"Tum\", seguro. Mis rodillas lo saben mejor que yo.",

    "Llevo tantos años aquí que las piedras me piden consejo. Yo les "
    "respondo con mucha sabiduría. Y ellas con mucho silencio. Buena gente.",

    "Oye, tienes cara de buena persona. Y de tener las manos libres. ¿Me "
    "echarías una mano con unos encargos? Pago en monedas. Los hongos "
    "serían mejor, pero me los como.",
]

# --- cuando ya no quedan misiones: charla suelta, una por vez
FINAL_CHAT = [
    "¡Mi mejor ayudante! Cuando sea famoso te haré una estatua. "
    "Pequeña. Y de madera. Pero con cariño.",

    "Ya no me quedan encargos. Me quedan rodillas crujientes y muchas "
    "historias. ¿Quieres oír la de mi primer hongo? Es corta: me lo comí.",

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
            "amarillo: es mi tesoro. Y ya no tengo hambre.",
        ],
    },
]


class QuestBook:
    """Estado de las misiones de Tumbaldo (se guarda en la partida)."""

    def __init__(self, saved=None):

        saved = saved if isinstance(saved, dict) else {}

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
        }

    # ---- consulta

    @property
    def all_done(self):

        return self.index >= len(QUESTS)

    def current(self):

        if self.all_done:
            return None

        return QUESTS[self.index]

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

        quest = self.current()

        # ya hizo todas
        if quest is None:

            line = FINAL_CHAT[self._said % len(FINAL_CHAT)]
            self._said += 1

            return [line], None

        # primera vez que lo ve: se presenta y propone la primera
        if not self.met:

            def close_intro():
                self.met = True
                self._start(game)

            return INTRO + list(quest["oferta"]), close_intro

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

        gold = int(quest.get("monedas", 0))

        if gold > 0:
            game.add_coins(gold)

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
                "Misión lista: vuelve con Tumbaldo", (255, 214, 120)
            )