"""Textos del tutorial: objetivos, charlas de Cenizo, consejos y festejos.

Cada entrada corresponde (en orden) a un objetivo de
NewGame._build_objectives. Campos:

  text   cartel del objetivo (texto plano, sin [[ ]])
  tuto   paginas que dice Cenizo al empezar el paso (con [[TECLA]])
  hint   consejo que da Cenizo si el jugador se traba
  cheer  festejo al completar el paso (si falta, elige uno al azar)

Se pueden usar {countdown}, {antorcha_wave} y {creatures}.
Si se agregan o sacan objetivos en new_game.py hay que actualizar esta
lista: si el largo no coincide, no se aplica nada.
"""

from ui.tutorial import ASK_MARK

TEXTS = [

    # 0
    {
        "text": "Está oscuro: busca el fósforo en el piso (sigue la flecha) y agárralo con E. Si en {countdown} segundos no tienes luz, pierdes.",
        "tuto": [
            "¡Buuu! Soy [[Cenizo]], un fantasma. Ya fallé en esto, pero de consejos sé un montón.",
            ASK_MARK + "Antes de seguir: ¿cómo te llamas?",
            "¡{nombre}! Buen nombre. Los fantasmas no olvidamos.",
            "Una noche todo se apagó. Ahora la oscuridad se come a quien se queda sin llama.",
            "Tu luz es tu VIDA y tu ARMA: la barra naranja de abajo. Se gasta con el tiempo y con cada golpe.",
            "Ahora no tienes ni una chispa. Ve al fósforo con [[W]] [[A]] [[S]] [[D]] y agárralo con [[E]]. ¡Tienes {countdown} segundos!",
        ],
        "hint": "Sigue la flecha naranja hasta el fósforo y presiona [[E]]. ¡Rápido!",
        "cheer": "¡Fuego! Tu primera lucecita. Sniff... crecen tan rápido.",
    },

    # 1
    {
        "text": "Practica moverte con las cuatro teclas: W, A, S y D.",
        "tuto": [
            "¡Ya tienes luz! Prueba [[W]] [[A]] [[S]] [[D]], una por una. La lista se tilda sola.",
        ],
        "hint": "Prueba las teclas que faltan por tildar.",
        "cheer": "¡Caminas como un campeón! Y con piernas, qué lujo.",
    },

    # 2
    {
        "text": "Prueba atacar con click izquierdo. Cada golpe gasta un poco de luz.",
        "tuto": [
            "Atacar: [[CLICK IZQ.]]. Cada golpe gasta luz, así que no le pegues al aire. Salvo ahora: es práctica.",
        ],
        "hint": "Haz click izquierdo en cualquier lado. Es solo una prueba.",
        "cheer": "¡Pum! Pegas fuerte, {nombre}. Menos mal que soy intocable.",
    },

    # 3
    {
        "text": "Agarra un objeto del piso con E (madera o aceite): sirven para que tu luz no se apague.",
        "tuto": [
            "Hay objetos por el mapa. Acércate a uno y presiona [[E]] para guardarlo. Sigue la flecha.",
        ],
        "hint": "Camina hasta el objeto de la flecha y presiona [[E]].",
        "cheer": "¡Botín, {nombre}! Ya eres oficialmente un acumulador.",
    },

    # 4
    {
        "text": "Mantén click izquierdo sobre un casillero para ver qué hace el objeto, úsalo (F o click derecho) y suelta otro con Q.",
        "tuto": [
            "Tus casilleros: [[1]] al [[4]] para objetos, [[5]] y [[6]] para pociones, [[7]] para tu luz. También sirve la [[RUEDA]].",
            "¿No sabes qué hace un objeto? Mantén [[CLICK IZQ.]] sobre su casillero y verás su nombre y su efecto.",
            "Para usarlo: [[F]] o [[CLICK DER.]]. Para tirarlo: [[Q]]. Lo tirado se esfuma en 5 minutos, pero antes puedes recogerlo con [[E]].",
            "Usa tus objetos ANTES de quedarte a oscuras. Si no, ni podrás leer mis carteles, y me ofendo.",
        ],
        "hint": "Mantén click izquierdo sobre un casillero con un objeto para ver qué hace. Después elige uno y presiona [[F]], y con otro presiona [[Q]].",
        "cheer": "¡Sabes cuidar tus recursos! Ni una chispa desperdiciada.",
    },

    # 5
    {
        "text": "Prueba los botones de ayuda: ESC (pausa) y TAB (ocultar el objetivo).",
        "tuto": [
            "[[ESC]] abre la pausa (ahí está la enciclopedia de criaturas) y [[TAB]] esconde o muestra el objetivo. Prueba las dos.",
        ],
        "hint": "Presiona [[ESC]] y vuelve a apretarlo para seguir. Después prueba [[TAB]].",
        "cheer": "¡Entrenamiento básico listo! Ahora, a salir de aquí.",
    },

    # 6
    {
        "text": "Haz un baile: abre la rueda de bailes con B y elige Six Seven.",
        "tuto": [
            "Tengo una orden oficial de fantasma: ¡hazme un Six Seven!",
            "Presiona [[B]], apunta a Six Seven y haz click. Ahí también hay un Dab y un Saludo.",
        ],
        "hint": "Presiona [[B]], elige Six Seven en la rueda y haz click.",
        "cheer": "¡SIX SEVEN! Eres el mejor bailarín de la mazmorra.",
    },

    # 7
    {
        "text": "Sal de la cabaña: golpea la puerta con click izquierdo hasta romperla. Cada golpe gasta luz.",
        "tuto": [
            "Para salir, rompe la puerta: golpéala con [[CLICK IZQ.]] hasta que ceda. ¡Sigue la flecha!",
        ],
        "hint": "Acércate a la puerta que marca la flecha y haz click izquierdo varias veces.",
        "cheer": "¡CRASH! Puerta fuera de servicio. Perdón, vecino.",
    },

    # 8
    {
        "text": "Sigue el camino al norte hasta la sala central.",
        "tuto": [
            "Sigue el camino al norte. La flecha te lleva a la sala central, tu futura base.",
        ],
        "hint": "Ve siempre hacia el norte (arriba). La flecha te va marcando el camino.",
        "cheer": "¡El centro del mapa! Yo floté, pero cuenta igual.",
    },

    # 9
    {
        "text": "Junta 10 monedas: hay tiradas por el mapa, en los cofres y las sueltan los slimes (mátalos a golpes).",
        "tuto": [
            "Las monedas compran cosas. Están en el piso, en los cofres y las sueltan los slimes. Se juntan solas: dorada 1, azul 5, roja 10. ¡Junta 10!",
            "Los slimes no atacan: pégales y sueltan monedas y una gelea que cura. Sí, se come.",
        ],
        "hint": "Sigue la flecha hasta las monedas del piso, o busca un slime y golpéalo.",
        "cheer": "¡Tienes dinero! Ahora, a la tienda.",
    },

    # 10
    {
        "text": "Ve a la tienda (al norte de la sala central) y presiona F cerca del vendedor para hablarle.",
        "tuto": [
            "La tienda está al norte de la sala central. Acércate al vendedor y presiona [[F]]. Para cerrarla: [[E]] o [[ESC]].",
            "Ahí gastas monedas en luces, objetos y construcciones. Algunos productos se desbloquean al pasar oleadas.",
        ],
        "hint": "La tienda queda al norte de la sala central. Cerca del vendedor, presiona [[F]].",
        "cheer": "¡Bienvenido! Se aceptan monedas, no quejas.",
    },

    # 11
    {
        "text": "Con la tienda abierta, haz click con la RUEDA del mouse sobre un producto para ver qué hace.",
        "tuto": [
            "Apunta a un producto y haz click con la [[RUEDA]] del mouse (el botón del medio). Te dice qué hace y, en las luces, cuánta luz da y cuánto dura.",
            "Otro click cierra el cartel. ¡Mira antes de comprar!",
        ],
        "hint": "Con la tienda abierta, apunta a un producto y aprieta la rueda del mouse como si fuera un botón.",
        "cheer": "¡Informadísimo! Ya puedes dar una charla sobre madera.",
    },

    # 12
    {
        "text": "Cómprale algo al vendedor: elige un objeto, la cantidad y presiona Comprar.",
        "tuto": [
            "Click en un producto lo suma al carrito, click derecho saca uno y x15 suma 15 de golpe.",
            "Cuando estés listo, presiona Comprar. Te conviene un objeto (madera, cera...).",
        ],
        "hint": "Haz click en un producto para ponerlo en el carrito y después presiona el botón Comprar.",
        "cheer": "¡Primera compra! Se siente bien, ¿no?",
    },

    # 13
    {
        "text": "El vendedor escupe lo que compras: agárralo del piso con E.",
        "tuto": [
            "El vendedor escupe lo que compras al piso. Sí, lo escupe. Acércate y presiona [[E]].",
        ],
        "hint": "Mira el piso cerca del vendedor y presiona [[E]] sobre lo que escupió.",
        "cheer": "¡Ñam! Ya es tuyo. Que aproveche.",
    },

    # 14
    {
        "text": "Vuelve a abrir la tienda (F) y presiona TAB para ir a la pestaña Inventario.",
        "tuto": [
            "Con [[TAB]] cambias entre Tienda e Inventario. En Inventario ordenas tus casilleros y tu luz a tu gusto.",
        ],
        "hint": "Abre la tienda con [[F]] y presiona [[TAB]] para cambiar de pestaña.",
        "cheer": "¡Ya eres todo un comerciante!",
    },

    # 15
    {
        "text": "Ve a la sala de cofres (arriba a la izquierda). Acércate a un cofre y presiona F, después ESPACIO en la zona marcada para abrirlo.",
        "tuto": [
            "Los cofres están en la sala de arriba a la izquierda. Presiona [[F]] cerca de uno y luego [[ESPACIO]] cuando el marcador esté en la zona marcada. ¡Es timing!",
            "Cada cofre se abre 10 veces y después descansa 3 minutos. Dan monedas y objetos.",
        ],
        "hint": "Sigue la flecha a la sala de cofres. Cerca de uno, presiona [[F]] y después [[ESPACIO]] en el momento justo.",
        "cheer": "¡Cofre abierto! ¡Yo esperaba un fantasma amigo!",
    },

    # 16
    {
        "text": "Consigue una vela, una luz mejor que el fósforo: solo se consigue en la tienda y cuesta 55 monedas. Suelta el fósforo antes (casillero de luz y Q).",
        "tuto": [
            "La vela ilumina más y dura más que el fósforo. Solo se vende en la tienda: 55 monedas.",
            "Solo llevas una luz: suelta el fósforo (casillero de luz y [[Q]]) y agarra la vela con [[E]].",
        ],
        "hint": "Necesitas 55 monedas. Compra la vela, suelta el fósforo con [[Q]] y agarra la vela con [[E]].",
        "cheer": "¡Una vela! Qué elegante, pareces de cumpleaños.",
    },

    # 17
    {
        "text": "Golpea con tu vela una puerta gris de la sala central para romperla.",
        "tuto": [
            "La puerta gris de la derecha lleva a Orkun, la primera zona de combate. Solo cede con vela o antorcha: el fósforo ni le hace cosquillas.",
        ],
        "hint": "Con la vela equipada, haz click izquierdo sobre la puerta gris que marca la flecha.",
        "cheer": "¡Puerta rota! Se viene la acción. Yo miro desde aquí, con palomitas.",
    },

    # 18
    {
        "text": "Entra a una zona de combate y elige cómo jugar: con escape o sin escape (premio doble).",
        "tuto": [
            "Las zonas de combate tienen oleadas de enemigos. Al entrar eliges cómo jugar.",
            "CON ESCAPE: la salida queda abierta. Ideal para aprender.",
            "SIN ESCAPE: la salida se cierra hasta terminar la oleada, pero ganas el doble de monedas. Si tu luz se apaga, pierdes.",
        ],
        "hint": "Sigue la flecha hasta la zona de combate y elige una opción. Para empezar, te sugiero 'con escape'.",
        "cheer": "¡A pelear! Cuida que tu luz no baje de la mitad.",
    },

    # 19
    {
        "text": "Derrota a todos los enemigos de la oleada golpeándolos con tu luz y junta las monedas del premio.",
        "tuto": [
            "Golpea a los enemigos hasta eliminarlos. Al terminar la oleada hay un premio en monedas, y cada oleada paga más que la anterior. ¡Júntalas!",
            "Cada oleada es más difícil y trae enemigos nuevos. Míralos en la enciclopedia ([[ESC]]).",
            "Si completas todas las de una zona, ganas una gema para la puerta final del mapa.",
        ],
        "hint": "Golpea a los enemigos con [[CLICK IZQ.]] hasta eliminarlos a todos y después junta las monedas del premio.",
        "cheer": "¡Oleada superada! Hasta a mí me dio escalofrío, y eso que estoy muerto.",
    },

    # 20
    {
        "text": "Arma una base: compra una fogata en la tienda, elígela en tu casillero y haz click en el mapa para ponerla.",
        "tuto": [
            "En Construcción (en la tienda) hay cosas para armar tu base. Empieza por la FOGATA: ilumina mucho y te devuelve luz si estás cerca. Échale madera con [[F]].",
            "Para ponerla, elígela en tu casillero y haz click en el mapa. Con el MARTILLO (en Objetos) la desarmas.",
        ],
        "hint": "Compra una fogata en la sección Construcción de la tienda, elígela en tu casillero y haz click en el mapa.",
        "cheer": "¡Tu primera base! Falta la alfombra de bienvenida.",
    },

    # 21
    {
        "text": "Completa Orkun (zona 1, derecha): 10 oleadas, un jefe y una gema verde clara te esperan.",
        "tuto": [
            "¡Último tramo, {nombre}! En Orkun te esperan 10 oleadas y un jefe que suelta una llave dorada para la Zona 2.",
            "A los jefes se los esquiva saltando con [[ESPACIO]]. Mira sus movimientos antes de atacar.",
        ],
        "hint": "Orkun es la zona de la derecha. Completa sus 10 oleadas y vence al jefe.",
        "cheer": "¡Orkun es tuyo, {nombre}! Y con gema verde. Brillas más que yo.",
    },

    # 22
    {
        "text": "Ahora sí, Stonun (zona 2, izquierda, la del Guardián): 10 oleadas y una gema verde oscuro.",
        "tuto": [
            "Stonun (a la izquierda) es MUCHO más difícil. Ve con Orkun terminada, una buena luz y objetos en tus casilleros.",
            "Ahí manda el Guardián y al final te espera el Golem Colosal. Salta sus ondas con [[ESPACIO]].",
        ],
        "hint": "Stonun es la zona de la izquierda. La llave dorada del jefe de Orkun abre su puerta de oro.",
        "cheer": "¡Stonun conquistada, {nombre}! Eres imparable.",
    },

    # 23
    {
        "text": "Completa la enciclopedia: descubre las {creatures} criaturas del juego (la abres desde la pausa con ESC).",
        "tuto": [
            "Repaso: [[B]] bailes, [[G]] cambia el golpe, [[TAB]] esconde el objetivo, [[RUEDA]] cambia de casillero, [[Q]] suelta ([[SHIFT]] + [[Q]] toda la casilla), [[F]] usa o abre la tienda, [[ESC]] pausa.",
            "Si cambias teclas en Ajustes, la guía de ahí te las recuerda.",
            "El resto es cosa tuya. Yo sigo flotando por aquí.",
        ],
        "hint": "Abre la pausa con [[ESC]] y mira la enciclopedia. Las criaturas se descubren peleando contra ellas.",
        "cheer": "¡Enciclopedia completa! Eres una leyenda, {nombre}. Escribo tu nombre en la pared. Con ceniza.",
    },
]


def apply_texts(objectives, **ctx):
    """Pisa los textos de la lista de objetivos con los de TEXTS."""

    ctx.setdefault("nombre", "{nombre}")

    if len(objectives) != len(TEXTS):

        print(
            "[tutorial] tutorial_texts.py tiene "
            f"{len(TEXTS)} pasos y el juego {len(objectives)}: "
            "no se aplican los textos nuevos"
        )

        return objectives

    for obj, texts in zip(objectives, TEXTS):

        obj["text"] = texts["text"].format(**ctx)

        if "tuto" in texts:
            obj["tuto"] = [p.format(**ctx) for p in texts["tuto"]]

        if "hint" in texts:
            obj["hint"] = texts["hint"].format(**ctx)

        if "cheer" in texts:
            obj["cheer"] = texts["cheer"].format(**ctx)

    return objectives