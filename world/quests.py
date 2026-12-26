"""Misiones de los NPCs de la sala central del mapa 1: Tumbaldo (el viejo
enano, 14 misiones) y Ostragar (el guardián, 10 misiones dificiles).

Tumbaldo da 14 misiones, una a la vez, en orden (por ahora estan las 11
primeras). Cuando la cumples, vuelves a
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
                           "slimes" slimes derrotados,
                           "chests_opened" cofres abiertos)
              "usar":     usar (click derecho) cada objeto de la lista
                          `usar`, una vez cada uno, desde que aceptas
              "visitar":  pisar cada zona de la lista `zonas` (ids de
                          world/zones.py: tienda, cofres, combate...)
              "equipar":  llevar equipada la luz `luz` (ej. "vela")
              "carta":    llevarle una carta a Ostragar y volver (el texto
                          de su respuesta es OSTRAGAR_CARTA_REPLY)
              "bolsa":    llenar una bolsa colocada con `cantidad` objetos
              y dejarla (se la lleva con lo que tiene adentro)
              "racha":    `cantidad` cofres seguidos sin fallar el minijuego
              (fallar o salir del minijuego corta la racha)
              "evento":   la completa el JUEGO por codigo (no hay contador):
                          el codigo llama a book.complete_event(game, id).
                          Lleva `evento` (el id) y `cantidad` 1.
  oferta      paginas que dice al proponerla
  recordatorio  frases (una al azar) si vuelves sin terminar; {tengo},
              {falta} y {total} se reemplazan por los numeros
  gracias     paginas que dice al pagarte
  monedas     premio en monedas (exactas en Tumbaldo)
  sombras     premio en Skuggas (por defecto 1)
  items       premio en objetos, ej. {"ganzua": 1}
  inversion   monedas que se pagan al aceptar (si no alcanzan, no la ofrece)
  tras        funcion: la mision no se ofrece hasta que sea True; si no,
              dice una frase de `espera`
  requiere    lo mismo pero con datos, para no escribir funciones:
              {"orkun_wave": 7}   haber ganado la oleada 7 de Orkun (zona 1)
              {"stonun_wave": 4}  idem en Stonun (zona 2)
              {"objetivo": 4}     haber cumplido los 4 primeros objetivos
              {"mision": "id"}    haber cumplido esa mision de este libro
              (se pueden juntar varias; todas tienen que cumplirse)
  al_aceptar  nombre de un metodo del juego que se llama al aceptarla
              (ej. "start_caja_mago")
  al_terminar nombre de un metodo del juego que se llama despues de cobrarla
              (ej. "cenizo_agradece")
  recordatorio_si  lista de (atributo_del_juego, [frases]): si ese atributo
              es True se usan esas frases en vez de `recordatorio`
  esconder    lista de {"pos": (x, y), "pista": "..."}: al aceptar, el `item`
              queda escondido en uno de esos lugares (al azar). `{pista}` se
              usa en `recordatorio`; `perdido` es la frase si el item se
              perdio y vuelve a su lugar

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

# La sombra gigante que se llevo la Mecha: el jefe final. No es Umbralgar.
FINAL_BOSS_NAME = "Vorum"

# --- lo que Tumbaldo cuenta UNA vez (en la primera charla, despues de
# --- presentarse, o en la proxima si la partida ya estaba empezada): la
# --- Mecha (el "gato"), el monstruo que se la llevo, el objetivo y el camino.
# --- Tono serio y en español neutro. Es corta a proposito para no aburrir.
# --- En este mundo no hay humanos: nadie dice "gato", todos dicen "Mecha".
# --- Los Céreos son humanoides de cera: su luz es la felicidad y la
# --- oscuridad es el mal. Tumbaldo NO sabe por que Vorum se la llevo.
# --- Todos los que murieron murieron luchando por su Mecha o por
# --- recuperarla. Tumbaldo es un habitante mas, NO la guia del juego: no le
# --- dice al jugador cual es su objetivo; cuenta lo que vio y lo que sabe
# --- (Vorum se fue por la puerta violeta, la puerta final) y cada uno
# --- decide si va por su Mecha.
LORE = [
    "Escucha con atención. Tu Mecha daba luz y alegría a todo este lugar. "
    "Los Céreos somos de cera: nuestra luz es la felicidad y la oscuridad "
    "es el mal. Un día se la llevó " + FINAL_BOSS_NAME + ", la sombra gigante.",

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
    "Una luz encendida. Hacía tiempo que no veía una por aquí. Soy "
    "Tumbaldo. Soy de cera, igual que Ostragar, Escupín y todos los "
    "demás: somos Céreos.",

    "Entendiste rápido que sin luz se muere. Yo no llevo ninguna: con "
    "los años aprendí a generar la mía con el aura. Ostragar, en cambio, "
    "sí tiene un foco.",
]

# --- cuando ya no quedan misiones: charla suelta, una por vez
FINAL_CHAT = [
    "Ya no me quedan encargos. Gracias por lo que hiciste. No es algo "
    "que diga a menudo.",

    "Quien lleva tanto tiempo aquí aprende a distinguir quién aguanta y "
    "quién no. Tú aguantas.",

    "Si bajas a la cueva grande, no confíes en lo que oigas en la "
    "oscuridad. Casi nunca es el viento.",

    "Cuida tu luz. Es lo único que nos mantiene en pie a todos.",

    "Antes este lugar tenía música. Ahora solo crujen las puertas. Que no "
    "se apague tu llama: es lo único que pido.",
]


# --- Las misiones de Tumbaldo son 14 en total. Por ahora estan las primeras 5
# --- (las demas se agregan al final de esta lista, en orden). Todas estan
# --- disponibles desde el inicio y los premios son exactos (sin multiplicador).
TUMBALDO_TOTAL = 14

# ATAJO DE PRUEBAS (F11 con los trucos activados): salta a esta mision de
# Tumbaldo sin haber hecho las anteriores ni cumplido su requisito.
DEBUG_JUMP_QUEST = 10

# --- ayudas de las misiones 6, 7 y 8 (tras / bolsa)

def _tras_ok(quest, game):
    """Si la mision tiene `tras`, solo se ofrece cuando esa condicion se cumple."""

    # atajo de pruebas: saltar a una mision se salta tambien su requisito
    if getattr(game, "quest_debug_skip", False):
        return True

    cond = quest.get("tras")

    if cond is not None and not cond(game):
        return False

    return _requiere_ok(quest.get("requiere"), game)


def _requiere_ok(req, game):
    """True si se cumple todo lo que pide el campo `requiere` de una mision
    (ver la lista en el encabezado). Una clave desconocida NO bloquea: asi
    una partida o una mision nueva nunca queda trabada por un typo."""

    if not req:
        return True

    for key, value in req.items():

        if key in ("orkun_wave", "stonun_wave"):

            tag = "ZONA 1" if key == "orkun_wave" else "ZONA 2"
            met = getattr(game, "_req_met", None)

            if met is not None and not met(tag, int(value)):
                return False

        elif key == "objetivo":

            if not _objetivo_hecho(game, int(value)):
                return False

        elif key == "mision":

            books = getattr(game, "quest_books", None) or {}

            hecha = any(
                value in [q["id"] for q in b.quests[:b.index]]
                for b in books.values()
            )

            if not hecha:
                return False

    return True


def _objetivo_hecho(game, n):
    """True cuando ya cumpliste los primeros `n` objetivos (O1, O2, ...) del
    cartel de objetivos. Si saltaste el tutorial, tambien cuenta."""

    obj = getattr(game, "objectives", None)

    if obj is None:
        return False

    return (
        bool(getattr(obj, "finished", False))
        or int(getattr(obj, "index", 0)) >= n
    )


def _bolsa_llena(game):
    """(bolsa, unidades): la bolsa colocada con mas cosas adentro."""

    manager = getattr(game, "placeables", None)

    best, best_units = None, 0

    for obj in getattr(manager, "objects", None) or []:

        if getattr(obj, "kind", None) != "bolsa":
            continue

        cont = getattr(obj, "container", None)

        if cont is None:
            continue

        units = int(cont.total())

        if units > best_units:
            best, best_units = obj, units

    return best, best_units


def _quitar_bolsa(game):
    """Se lleva del mapa la bolsa con mas cosas (y lo que tiene adentro)."""

    bolsa, _ = _bolsa_llena(game)

    if bolsa is None:
        return

    manager = game.placeables

    if bolsa in manager.objects:
        manager.objects.remove(bolsa)

    if getattr(manager, "open_obj", None) is bolsa:
        manager.open_obj = None

    if getattr(manager, "dragging", None) is bolsa:
        manager.dragging = None


# Lugares (mapa 1) donde puede quedar escondido el farol de Cenizo. Es un lugar
# al azar de esta lista cada vez que aceptas la mision. NUNCA dentro de las
# salas de combate (Orkun y Stonun). `pista` es lo que dice el viejo cuando
# vuelves sin el farol.
# Lo que dice Cenizo cuando aparece a agradecerte por su farol (misma voz y
# panel que en el tutorial).
CENIZO_FAROL_GRACIAS = [
    "¡Buuu! ¡Mi farol! Ya lo daba por perdido.",

    "Sin él me sentía medio apagado. Gracias por buscarlo, de verdad.",

    "Ahora vuelvo a flotar tranquilo. ¡Cuando necesites un consejo, "
    "aquí estaré!",
]


FAROL_LUGARES = [
    {
        "pos": (570, 204),
        "pista": "Cenizo cree que lo perdió en un rincón de la sala de cofres.",
    },
    {
        "pos": (1022, 166),
        "pista": "Cenizo cree que lo perdió en un rincón de la tienda.",
    },
    {
        "pos": (1486, 140),
        "pista": "Cenizo cree que lo perdió entre unos barriles, en el cuarto "
                 "de la derecha de la tienda.",
    },
    {
        "pos": (1672, 24),
        "pista": "Cenizo cree que lo perdió al final de un pasillo sin salida, "
                 "arriba a la derecha.",
    },
    {
        "pos": (852, 572),
        "pista": "Cenizo cree que lo perdió junto a una pared de la sala central.",
    },
    {
        "pos": (846, 926),
        "pista": "Cenizo cree que lo perdió en un rincón de tu cabaña.",
    },
    {
        "pos": (732, 136),
        "pista": "Cenizo cree que lo perdió en el pasillo que une la sala de "
                 "cofres con la tienda.",
    },
    {
        "pos": (944, 770),
        "pista": "Cenizo cree que lo perdió en el largo pasillo que baja a la "
                 "cabaña.",
    },
]


QUESTS = [

    {
        "id": "mercaderia",
        "titulo": "Prueba la mercadería",
        "tipo": "usar",
        "usar": ["madera", "cera", "aceite"],
        "cantidad": 3,
        "monedas": 150,
        "sombras": 2,
        "oferta": [
            "Necesito saber si lo que se vende aquí sirve. Usa una madera, "
            "una cera y un aceite, y cuéntame qué tal.",

            "Se usan con click derecho. Si algo sale mal, no es "
            "responsabilidad mía.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} cosas probadas: una madera, una cera "
            "y un aceite.",

            "Faltan {falta}. Hay que usarlas, no guardarlas.",
        ],
        "gracias": [
            "Bien. Con eso me basta. Aquí tienes tu paga.",

            "Y dos Skuggas. Te harán falta.",
        ],
    },

    {
        "id": "mapa_viejo",
        "titulo": "Mapa para el viejo",
        "tipo": "visitar",
        "zonas": ["tienda", "cofres", "combate"],
        "cantidad": 3,
        "monedas": 250,
        "items": {"mapa": 1},
        "sombras": 2,
        "oferta": [
            "Hay tres lugares que deberías conocer: la tienda, la sala de "
            "cofres y Orkun. Recórrelos.",

            "Cuando vuelvas te daré un mapa. No lo dibujé yo; lo encontré "
            "hace tiempo. Aun así sirve.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} lugares: la tienda, la sala de "
            "cofres y Orkun.",

            "Faltan {falta}. Camina. Este lugar no se entiende desde un "
            "rincón.",
        ],
        "gracias": [
            "Ya conoces el lugar. Aquí tienes el mapa.",

            "Mantén click derecho para verlo.",
        ],
    },

    {
        "id": "luz_verdad",
        "titulo": "Luz de verdad",
        "tipo": "equipar",
        "luz": "vela",
        "cantidad": 1,
        "monedas": 350,
        "items": {"cera": 2},
        "sombras": 2,
        "oferta": [
            "Ese fósforo es poco más que una chispa. Compra la vela en la "
            "tienda y llévala equipada.",

            "Aquí abajo, una luz de verdad es la diferencia entre ver y no "
            "ver.",
        ],
        "recordatorio": [
            "No veo la vela. Se compra en la tienda y se equipa al "
            "agarrarla.",

            "Con el fósforo no llegarás lejos.",
        ],
        "gracias": [
            "Ahora sí. Esa llama es otra cosa.",

            "Toma un par de ceras para tu vela, tus monedas y tus Skuggas. "
            "Te las ganaste.",
        ],
    },

    {
        "id": "carta_urgente",
        "titulo": "La carta urgente",
        "tipo": "carta",
        "cantidad": 1,
        "monedas": 450,
        "items": {"hongo_amarillo": 1},
        "sombras": 2,
        "oferta": [
            "Tengo una carta para Ostragar. Es importante, y yo ya no estoy "
            "para ir hasta allá.",

            "Llévasela y vuelve con su respuesta. Lo que diga la carta no "
            "es asunto tuyo.",
        ],
        "recordatorio": [
            "¿Le diste la carta a Ostragar? Está a pocos pasos.",

            "Necesito su respuesta. Ve.",
        ],
        "gracias": [
            "¿Eso dijo? Propio de él. Es un guardián, no sabe decir las "
            "cosas de otra forma.",

            "Aquí tienes tu premio: un hongo amarillo, monedas y dos "
            "Skuggas. Del hongo, mejor no preguntes.",
        ],
    },

    {
        "id": "slimes_compania",
        "titulo": "Slimes de compañía",
        "tipo": "contar",
        "stat": "slimes",
        "cantidad": 5,
        "monedas": 450,
        "items": {"resina": 2},
        "sombras": 2,
        "oferta": [
            "Los slimes se han multiplicado cerca de la entrada. Derrota a "
            "5 y te pago.",

            "Son pegajosos, rebotan y no dejan de aparecer. Ve con cuidado.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} slimes. Faltan {falta}. Cuidado: "
            "rebotan.",

            "Cada uno que cae es un problema menos.",
        ],
        "gracias": [
            "Por fin silencio. Era hora.",

            "Toma tus monedas, dos resinas y dos Skuggas.",
        ],
    },

    {
        "id": "inversion_tumbaldo",
        "titulo": "La inversión de Tumbaldo",
        "tipo": "contar",
        "stat": "oleadas_ganadas",
        "cantidad": 2,
        "inversion": 100,
        "monedas": 400,
        "sombras": 2,
        "tras": lambda g: _objetivo_hecho(g, 1),
        "espera": [
            "Todavía no. Aprende primero a moverte por aquí y vuelve después.",
        ],
        "oferta": [
            "Tengo una propuesta. Dame 100 monedas, gana 2 oleadas en una "
            "zona de combate y vuelve. Te devuelvo 400.",

            "Es una inversión, no un regalo. Si mueres en el intento, las "
            "monedas no vuelven.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} oleadas. Mis 100 monedas siguen "
            "esperando.",

            "Faltan {falta} oleadas. El dinero no se multiplica solo.",
        ],
        "gracias": [
            "Aquí están: 400, como acordamos. Cumplo mis tratos.",
        ],
    },

    {
        "id": "mudanza",
        "titulo": "Mudanza",
        "tipo": "bolsa",
        "cantidad": 30,
        "monedas": 600,
        "items": {"faro": 1},
        "sombras": 2,
        "tras": lambda g: _objetivo_hecho(g, 3),
        "espera": [
            "Todavía no tengo nada que mudar. Ocúpate primero de lo básico.",
        ],
        "oferta": [
            "Me mudo. Llena una bolsa con 30 objetos y déjamela. Lo que "
            "haya adentro se viene conmigo.",

            "Cuenta bien: 30 objetos entre todas sus casillas. No acepto "
            "cuentas a medias.",
        ],
        "recordatorio": [
            "La bolsa tiene {tengo} de {total} objetos. Así no puedo "
            "mudarme.",

            "Faltan {falta} objetos. Recuerda: lo que sueltas con Q va a la "
            "bolsa si estás a su lado.",
        ],
        "gracias": [
            "Perfecto. Ya tengo con qué empezar de nuevo. Te doy un faro, "
            "de los que alumbran de verdad.",

            "Toma tus 600 monedas y las dos Skuggas. La bolsa se queda "
            "conmigo, y lo de adentro también.",
        ],
    },

    {
        "id": "manos_cirujano",
        "titulo": "Manos de cirujano",
        "tipo": "racha",
        "stat": "chests_opened",
        "cantidad": 7,
        "monedas": 700,
        "items": {"ganzua": 3},
        "sombras": 2,
        "tras": lambda g: int(g.stats.get("chests_opened", 0)) >= 1,
        "espera": [
            "Antes abre un cofre. Después hablamos de manos firmes.",
        ],
        "oferta": [
            "Mi pulso ya no es el de antes. Abre 7 cofres seguidos sin "
            "fallar el minijuego y te doy 700 monedas y 3 ganzúas.",

            "Un fallo y se corta la racha. Así es este oficio.",
        ],
        "recordatorio": [
            "Llevas {tengo} de {total} cofres seguidos. Respira antes de "
            "cada golpe.",

            "Faltan {falta}. Si fallas, empiezas de cero.",
        ],
        "gracias": [
            "Pulso firme. Toma tus 700 monedas, tus 3 ganzúas y dos "
            "Skuggas.",
        ],
    },

    {
        "id": "farol_cenizo",
        "titulo": "El farol de Cenizo",
        "tipo": "entregar",
        "item": "farol_cenizo",
        "cantidad": 1,
        "esconder": FAROL_LUGARES,
        "al_terminar": "cenizo_agradece",
        "monedas": 800,
        "items": {"hongo_amarillo": 1},
        "sombras": 2,
        "tras": lambda g: _objetivo_hecho(g, 3),
        "espera": [
            "Cenizo todavía no ha notado que perdió algo. Vuelve más tarde.",
        ],
        "oferta": [
            "Cenizo vino a verme, inquieto. Perdió su farol y no recuerda "
            "dónde.",

            "No pisa Orkun ni Stonun: dice que allí su luz se apagaría "
            "sola. Tiene que estar en algún rincón del resto del lugar. "
            "Búscalo y tráemelo.",
        ],
        "recordatorio": [
            "¿Y el farol de Cenizo? Todavía nada. {pista}",

            "Sigue buscando. En Orkun y en Stonun no está, eso seguro. {pista}",
        ],
        "perdido": (
            "El farol se perdió otra vez, pero ya está de nuevo en su sitio. "
            "{pista}"
        ),
        "gracias": [
            "Es ese. El farol de Cenizo. Se alegrará, dentro de lo que un "
            "fantasma puede alegrarse.",

            "Toma tus 800 monedas, un hongo amarillo y dos Skuggas. El "
            "hongo es raro: no lo gastes sin pensar.",
        ],
    },

    {
        "id": "caja_mago",
        "titulo": "La caja del mago",
        "tipo": "evento",
        "evento": "caja_mago",
        "cantidad": 1,
        "requiere": {"orkun_wave": 7},
        "al_aceptar": "start_caja_mago",
        "monedas": 900,
        "items": {"pocion_ascua": 1},
        "sombras": 2,
        "espera": [
            "Esto requiere fuego de verdad. Vuelve cuando hayas ganado la "
            "oleada 7 de Orkun y tengas la antorcha.",
        ],
        "oferta": [
            "Me enviaron una caja con una nota: «no la abras». Llevo "
            "semanas mirándola. A veces creo que ella me mira a mí.",

            "No quiero ser yo quien la abra. Si algo sale mal, ya no habría "
            "quien diera las misiones. Por eso lo harás tú.",

            "Está en el nicho, a la derecha de mi casa. Lleva la antorcha: "
            "no sé qué hay dentro, pero si tiene patas, dispárale.",
        ],
        "recordatorio": [
            "La caja está en el nicho, a la derecha de mi casa. Ábrela. Yo "
            "me quedo aquí, a distancia.",

            "¿Aún no la abriste? Lo entiendo. Yo tampoco me atreví.",
        ],
        "recordatorio_si": [
            ("caja_mago_pelea", ["Dispárales con la antorcha."]),
        ],
        "gracias": [
            "¿Insectos con tijeras? Sabía que esa caja traía problemas.",

            "Dentro quedó un papel. No lo toqué. Ve a recogerlo, y no me "
            "cuentes lo que dice.",

            "Toma tus 900 monedas, una poción de ascua y dos Skuggas. "
            "Gracias. Lo digo en serio.",
        ],
    },

    {
        "id": "reloj_cera",
        "titulo": "El reloj de cera",
        "tipo": "evento",
        "evento": "reloj_cera",
        "cantidad": 1,
        "requiere": {"mision": "caja_mago"},
        "al_aceptar": "start_reloj_cera",
        "monedas": 1000,
        "sombras": 2,
        "oferta": [
            "Ese papel que trajiste me dejó pensando. Si habla del reloj de "
            "cera de la sala, hay que mirarlo: lleva mucho tiempo parado y "
            "mordido. Lo rodean cuatro velas de colores.",

            "Se arregla con memoria: el reloj enciende las velas en un "
            "orden y tú las enciendes igual, acercándote a cada una y "
            "usando la tecla de uso. Son tres rondas, cada una más larga.",

            "Si te equivocas, las velas echan humo y se repite el mismo "
            "orden. Sin castigo. Pero no te alejes del reloj, o empiezas de "
            "nuevo.",
        ],
        "recordatorio": [
            "El reloj está en el centro de la sala. Acércate y úsalo para "
            "empezar. Tres rondas, cuatro velas.",
        ],
        "gracias": [
            "Vuelve a sonar. Hacía mucho que no oía ese tic-tac. Y mira: "
            "el papel era un sello, y del reloj salieron unas hojas volando.",

            "Toma tus 1000 monedas y dos Skuggas. Las hojas no las toques "
            "todavía: déjame verlas con calma.",
        ],
    },
    {
        "id": "ysmar",
        "titulo": "El Céreo verde",
        "tipo": "evento",
        "evento": "ysmar",
        "cantidad": 1,
        "requiere": {"mision": "reloj_cera"},
        "al_aceptar": "start_ysmar",
        "monedas": 2400,
        "sombras": 2,
        "items": {"pocion_ira": 1, "hongo_amarillo": 1},
        # si no hay lugar, el objeto cae al piso (no se cambia por monedas)
        "al_piso": True,
        "oferta": [
            "Ysmar era un Céreo que entró a las cuevas a buscar su Mecha. "
            "Tardó tanto que todos lo dieron por derretido.",

            "Cuando volvió ya no era el mismo: estaba verde, frío, no "
            "reconocía a nadie y solo respondía a Umbralgar.",

            "Ha vuelto a la sala del reloj. No podrás alcanzarlo: "
            "devuélvele lo que te lance. Lleva una luz encendida.",
        ],
        "recordatorio": [
            "Ysmar espera junto al reloj, en la sala central. No vayas sin "
            "luz.",
        ],
        "gracias": [
            "¡Lo lograste! El reloj volvió a subir y todos pudimos salir. "
            "Gracias, de verdad.",

            "Así que Ysmar ya descansa. Era de los nuestros.",

            "Toma: 2.400 monedas, una poción de ira, un hongo amarillo y "
            "dos Skuggas. Te lo ganaste.",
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
                 lore=None, name="Tumbaldo", suspect=None,
                 coin_mult=None):

        self.quests = QUESTS if quests is None else quests
        self.intro = INTRO if intro is None else intro
        self.final = FINAL_CHAT if final is None else final
        self.lore = LORE if lore is None and quests is None else (lore or [])
        self.name = name

        # multiplicador de monedas: Tumbaldo paga exacto; Ostragar usa
        # QUEST_COIN_MULT
        if coin_mult is None:
            coin_mult = 1.0 if quests is None else QUEST_COIN_MULT

        self.coin_mult = float(coin_mult)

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

        # misiones "usar" (cuanto habias usado al aceptar) y "carta"
        self.use_base = dict(saved.get("use_base", {}) or {})
        self.letter_done = bool(saved.get("letter_done", False))

        # mision "evento": el juego ya la dio por cumplida
        self.event_done = bool(saved.get("event_done", False))

        # lugar elegido para el objeto escondido (indice de `esconder`)
        spot = saved.get("spot")
        self.spot = spot if isinstance(spot, int) else None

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
            "use_base": dict(self.use_base),
            "letter_done": self.letter_done,
            "event_done": self.event_done,
            "spot": self.spot,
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

        need = int(quest.get("cantidad", 1))

        if quest["tipo"] == "entregar":
            have = self._count_item(game, quest["item"])

        elif quest["tipo"] == "entregar_gel":
            have = int(getattr(game, "gel_coins", 0))

        elif quest["tipo"] == "usar":
            counts = getattr(game, "use_counts", {})

            have = sum(
                1 for it in quest["usar"]
                if int(counts.get(it, 0)) - int(self.use_base.get(it, 0)) >= 1
            )

        elif quest["tipo"] == "visitar":
            seen = getattr(game, "zones_seen", set())

            have = sum(1 for z in quest["zonas"] if z in seen)

        elif quest["tipo"] == "equipar":
            have = 1 if (
                getattr(game, "has_match", False)
                and getattr(game, "light_type", None) == quest["luz"]
            ) else 0

        elif quest["tipo"] == "bolsa":
            have = _bolsa_llena(game)[1]

        elif quest["tipo"] == "carta":
            have = 1 if self.letter_done else 0

        elif quest["tipo"] == "evento":
            have = 1 if self.event_done else 0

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

            if not _tras_ok(quest, game):
                return [random.choice(quest["espera"])], None

            inv = int(quest.get("inversion", 0))

            if inv > 0 and int(getattr(game, "coins", 0)) < inv:
                return [
                    f"Necesitas {inv} monedas para invertir. "
                    "Vuelve cuando las tengas."
                ], None

            return list(quest["oferta"]), lambda: self._start(game)

        # mision en curso
        have, need = self.progress(game)

        if have >= need:

            return list(quest["gracias"]), lambda: self._finish(game)

        # el objeto escondido se perdio (tacho, etc.): vuelve a su lugar para
        # que la mision no quede trabada
        lost = False

        if quest.get("esconder"):
            exists = getattr(game, "quest_item_exists", None)

            if exists is not None and not exists(quest["item"]):
                self._esconder(game, quest)
                lost = True

        pista = self._pista(quest)

        if lost:
            line = quest.get(
                "perdido",
                "Se perdió otra vez, pero ya está de nuevo en su sitio. {pista}",
            ).format(pista=pista)
        else:
            frases = quest["recordatorio"]

            for attr, lines in quest.get("recordatorio_si") or ():

                if getattr(game, attr, False):
                    frases = lines
                    break

            line = random.choice(frases).format(
                tengo=have, falta=need - have, total=need, pista=pista
            )

        return [line.strip()], None

    # ---- cambios de estado

    def _pista(self, quest):
        """Frase que dice (mas o menos) donde esta escondido el objeto."""

        spots = quest.get("esconder") or []

        if self.spot is None or not (0 <= self.spot < len(spots)):
            return ""

        return spots[self.spot].get("pista", "")

    def _esconder(self, game, quest):
        """Deja el objeto de la mision en uno de los lugares de `esconder`. El
        lugar elegido se guarda: la pista no cambia al volver a cargar."""

        spots = quest.get("esconder") or []
        hide = getattr(game, "hide_quest_item", None)

        if not spots or hide is None:
            return

        if self.spot is None or not (0 <= self.spot < len(spots)):
            self.spot = random.randrange(len(spots))

        x, y = spots[self.spot]["pos"]

        hide(quest["item"], x, y)

    def _start(self, game):

        quest = self.current()

        if quest is None or self.active:
            return

        self.active = True
        self._warned = False

        # la inversion: las monedas se pagan al aceptar y el premio las devuelve
        inv = int(quest.get("inversion", 0))

        if inv > 0:
            game.coins = max(0, int(game.coins) - inv)

        if quest["tipo"] in ("contar", "racha"):
            self.base = int(game.stats.get(quest["stat"], 0))

        elif quest["tipo"] == "usar":
            counts = getattr(game, "use_counts", {})
            self.use_base = {it: int(counts.get(it, 0)) for it in quest["usar"]}

        elif quest["tipo"] == "carta":
            self.letter_done = False

        elif quest["tipo"] == "evento":
            self.event_done = False

        game.show_message(f"Misión: {quest['titulo']}", (255, 214, 120))

        hook = quest.get("al_aceptar")

        if hook:
            fn = getattr(game, hook, None)

            if fn is not None:
                fn()

        if quest.get("esconder"):
            self.spot = None
            self._esconder(game, quest)

        if quest["tipo"] == "carta":
            game.show_message(
                "Recibiste una carta para Ostragar", (255, 230, 170)
            )

            give = getattr(game, "give_letter_item", None)

            if give is not None:
                give()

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

        elif quest["tipo"] == "bolsa":
            _quitar_bolsa(game)

        gold = int(round(int(quest.get("monedas", 0)) * self.coin_mult))

        if gold > 0:
            game.add_coins(gold)

        # ademas: Skuggas por mision (caen al piso como un item). Por defecto
        # 1; las misiones de Tumbaldo dan 2
        shadows = max(0, int(quest.get("sombras", 1)))

        for _ in range(shadows):
            game.give_shadow_item()

        extra = ""

        for item_id, count in (quest.get("items") or {}).items():

            given = self._give_item(game, item_id, int(count))

            if given < count and quest.get("al_piso"):
                for _ in range(count - given):
                    game.drop_reward_item(item_id)

            elif given < count:
                # sin lugar en el inventario: se compensa con monedas
                game.add_coins(8 * (count - given))
                extra = " (inventario lleno: parte en monedas)"

        self.index += 1
        self.active = False
        self.base = 0
        self.spot = None
        self.use_base = {}
        self.letter_done = False
        self.event_done = False
        self._warned = False

        sk = f" y +{shadows} Skuggas" if shadows > 1 else (
            " y +1 Skugga" if shadows == 1 else ""
        )

        game.show_message(
            f"Misión cumplida: {quest['titulo']} (+{gold} monedas{sk}){extra}",
            (150, 255, 160),
        )

        hook = quest.get("al_terminar")

        if hook:
            fn = getattr(game, hook, None)

            if fn is not None:
                fn()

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

    def complete_event(self, game, event_id):
        """El juego avisa que paso `event_id`. Si es lo que pide la mision
        en curso (tipo "evento"), queda cumplida. Devuelve True si cuenta."""

        quest = self.current()

        if (
            quest is None
            or not self.active
            or quest["tipo"] != "evento"
            or quest.get("evento") != event_id
            or self.event_done
        ):
            return False

        self.event_done = True
        self.check_ready(game)

        return True

    def jump_to(self, game, number):
        """ATAJO DE PRUEBAS: deja la mision `number` (1, 2, ...) lista para
        aceptar, sin haber hecho las anteriores. Cancela la que tengas."""

        number = max(1, min(len(self.quests), int(number)))

        self.index = number - 1
        self.active = False
        self.base = 0
        self.spot = None
        self.use_base = {}
        self.letter_done = False
        self.event_done = False
        self._warned = False
        self.met = True

        # se salta tambien el requisito (oleada, objetivo...)
        game.quest_debug_skip = True

    def racha_fallo(self, game):
        """Un cofre fallado (o salir del minijuego) corta la racha: se vuelve
        a contar desde cero."""

        quest = self.current()

        if quest is None or not self.active or quest["tipo"] != "racha":
            return

        self.base = int(game.stats.get(quest["stat"], 0))
        self._warned = False

    # ---- aviso cuando la mision queda lista

    def check_ready(self, game):
        """Se llama cuando cambia una estadistica: avisa una sola vez que ya
        se puede volver con Tumbaldo."""

        if self._warned or not self.active:
            return

        quest = self.current()

        if quest is None or quest["tipo"] in ("entregar", "entregar_gel"):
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

# Lo que recuerda de ti (una sola vez, justo despues de presentarse). Corto
# a proposito: son paginas breves para no aburrir. Dice "Mecha", no "gato".
OSTRAGAR_LORE = [
    "Espera... Ahora lo recuerdo. Tú eras el líder, antes de este pueblo.",

    "Lo supe por tu casa. Era mejor que las nuestras y tenía más tecnología.",

    "Y por tu Mecha. La cuidabas como nadie. Eso no se olvida.",

    "Pero eso fue antes. Aquí mando yo. Hazte útil.",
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

# Lo que responde cuando le llevas la carta de Tumbaldo (mision 4). Corto.
# Lo que dice la carta de Tumbaldo (item "carta", click derecho): un
# parrafo por elemento, se escribe sobre assets/maps/ui/carta.png
CARTA_TEXT = [
    "Querido Ostragar, guardián de la zona y de mi paciencia:",

    "Sé que no hablamos desde que la Mecha se fue. Antes éramos dos "
    "Céreos que se reían del frío. Ahora tú vigilas una puerta y yo "
    "cuento mis rodillas.",

    "Te escribo por dos cosas. La primera: llegó un mocoso con la luz "
    "encendida, y no es cualquier mocoso. Algo me dice que es de los que "
    "llegan lejos. Trátalo bien. O al menos trátalo.",

    "La segunda: mis rodillas crujen peor que nunca. Préstame tu foco "
    "una noche, solo para calentarlas. Te lo devuelvo, lo juro por mi "
    "cera.",

    "Y si ves a Umbralgar, dile que me debe una Mecha.",

    "Tu viejo amigo, Tumbaldo.",

    "P. D.: si leíste esto antes de entregarla, no se lo cuentes a nadie.",
]

# Lo que dice el papel del mago (item "papel_mago", click derecho): cae de la
# caja de la mision 10. El mago es un peon de Umbralgar, el Rey del Ojo (el
# villano del mapa 2). Se lee en ui/letter_view.py con assets/maps/ui/
# carta_mago.png (lacre verde oscuro, como su cofre). Es un SELLO: escondio su diario en el reloj de cera y
# el papel se rompe cuando el reloj vuelve a andar (mision 11). Explica por
# que despues aparece el mago (mision 13): la campana lo llama a buscar su
# caja y la luz que el papel midio.
PAPEL_MAGO_TEXT = [
    "Para quien abra mi caja:",

    "Si lees esto, soltaste a mis tijeretas y sigues de pie. Interesante. "
    "Te dije «no la abras» y la abriste: la curiosidad es lo único que "
    "nunca falla en los Céreos.",

    "Esta hoja no es una nota. Es un sello. Escondí mi diario dentro del "
    "reloj de cera de la sala y lo mordí para que nadie lo arregle.",

    "Mientras la lleves contigo, mi rey, Umbralgar, el Rey del Ojo, sabrá "
    "cuánta luz cargas. No me conviene que la pierdas.",

    "Si el reloj vuelve a marcar la hora, el sello se rompe y mis páginas "
    "se sueltan. Que nadie las junte. Que nadie las ordene. Que nadie "
    "toque mi campana.",

    "— El Mago del Rey del Ojo",

    "P. D.: si la tocas, volveré por mi caja. Y por tu luz.",
]


OSTRAGAR_CARTA_REPLY = [
    "¿Una carta del viejo? A ver... Ajá. Ajá. Pues no.",

    "Dile que no, sea lo que sea. Y que las rodillas se curan con "
    "reposo, no con cartas.",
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
        lore=OSTRAGAR_LORE,
        name="Ostragar",
        suspect=OSTRAGAR_SUSPECT,
    )