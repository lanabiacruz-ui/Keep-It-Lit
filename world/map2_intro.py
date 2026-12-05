"""Configuracion de la escena de entrada al mapa 2 (despues del comic final).

La logica esta en ui/map2_scene.py; aca solo van las coordenadas y los
textos. Orden de la escena:
  1. termina el comic final
  2. transicion MapReveal (la misma del comienzo del juego)
  3. al terminar, las arañas ya estan ahi, QUIETAS, y el monstruo del ojo
     (el del comic) se ve a lo lejos, poco visible en la oscuridad. Cenizo
     esta al lado del jugador
  4. dialogos: Cenizo (2) -> Monstruo -> Cenizo -> Monstruo (por el panel,
     con su cara en cada frase)
  5. el monstruo tira un rayo de su ojo y lastima a Cenizo
  6. Cenizo herido: "Estoy bien..." y empieza el combate con las arañas
     (el monstruo NO participa: se queda mirando)

Coordenadas = pixeles de assets/maps/region_01/mapa2.png, 2000 x 1600.

Dibujos del monstruo (PNG con fondo transparente, las 3 del mismo tamaño y
con el mismo contorno) en assets/maps/combate/:
    monstruo_ojo.png        base: se ve en el mapa y es la cara por defecto
    monstruo_ojo_burla.png  cara de "Asi que traes a un ayudante..."
    monstruo_ojo_ira.png    cara de "Pues no lo necesitaras mas."
Si falta una cara se usa la base; si falta la base se dibuja uno
provisorio. Mas caras: agregar nombres a MONSTER_1_FACES / MONSTER_2_FACES
(uno por pagina) y el archivo monstruo_ojo_<nombre>.png.
"""

# ------------------------------------------------------------ camara
# Mientras habla Cenizo (y despues del rayo) la camara encuadra al jugador y a
# Cenizo JUNTOS, un poco mas arriba del centro de la pantalla: el cuadro de
# dialogo ocupa la esquina de abajo a la derecha y si ellos quedaran ahi
# abajo se taparian. Asi se ven los dos enteros y, arriba, se asoma el
# monstruo. CAMERA_ANCHOR_TALK = a que altura de la pantalla queda el punto
# medio entre los dos (0 = arriba de todo, 1 = abajo de todo).
CAMERA_ANCHOR_TALK = 0.58

# Mientras habla el monstruo la camara se desplaza hacia el (CAMERA_MIX_MONSTER
# = 1.0: lo centra). En el rayo sigue al rayo desde el ojo hasta Cenizo (ver
# mas abajo). Valores de 0 (el jugador) a 1 (el monstruo).
CAMERA_MIX_MONSTER = 1.0
CAMERA_SMOOTH = 3.0          # velocidad del movimiento de camara en la escena (mas bajo = mas lento)

# El rayo: la camara arranca en el ojo mientras se carga, viaja junto con el
# rayo hasta Cenizo y se queda en el cuando le pega (y mientras sale
# despedido). Mas alto = la camara acompaña mas rapido.
CAMERA_SMOOTH_RAY = 6.0
RAY_TRAVEL_TIME = 0.35       # segundos que tarda el rayo en llegar del ojo a Cenizo

# Al terminar la intro la camara se abre para mostrar mas del lugar (zoom
# normal del juego: 4). Mas bajo = se ve mas mapa (3 = un tercio mas; 2.5 no
# es entero: usar 3 o 2).
MAP2_ZOOM = 3
ZOOM_FADE_OUT = 0.25         # oscurece antes del cambio (segundos)
ZOOM_FADE_IN = 0.45          # y vuelve a mostrarse ya con la vista amplia

# VERDE: donde aparece el personaje
PLAYER_POS = (120, 1356)

# ROJOS: arañas comunes (x, y)
SPIDER_POS = [
    (72, 1250), (234, 1254),
    (60, 1292), (234, 1298),
    (50, 1326), (252, 1350),
    (150, 1298), (150, 1334), (114, 1298),  # 3 arañas mas: en total 9
]

# NARANJAS: aurantulas (x, y). Vacio: al principio hay SOLO arañas comunes;
# las Aurantulas recien aparecen despues (la horda, mas abajo)
AURA_POS = []

# AZUL: monstruo del ojo (centro del dibujo en el mundo)
# (con MONSTER_HEIGHT = 260 el centro sube a y=1123: los pies quedan donde
# estaban, en y=1253, y crece hacia arriba en vez de pisar a las arañas.
# Si cambias el alto: y = 1253 - alto / 2)
MONSTER_POS = (150, 1123)
MONSTER_HEIGHT = 260         # alto en pixeles del mundo (era 176, antes 84: ahora imponente)
MONSTER_ALPHA = 255          # 0-255 (el dibujo ya viene con el cuerpo tenue)
# donde esta el ojo dentro del dibujo (0 a 1, desde arriba-izquierda)
EYE_FRAC = (0.452, 0.465)

# Donde esta el ojo en cada cara y que tan grande es su brillo en el panel
# (cara -> (x, y, radio)), todo como fraccion del dibujo. Las caras que no
# estan aca usan EYE_FRAC y el brillo grande de siempre. "desprecio" tiene
# el ojo finito y mas abajo: con el brillo grande se lo tapaba y no se veia.
EYE_PANEL_GLOW = {
    "desprecio": (0.466, 0.500, 0.075),
}
EYE_PANEL_GLOW_DEFAULT_R = 0.20

# COLISION: el monstruo es solido, no se lo puede atravesar. La caja esta en
# sus pies (la base del dibujo), quieta aunque el flote suba y baje.
MONSTER_HITBOX_W = 0.50      # ancho de la caja (fraccion del ancho del dibujo)
MONSTER_HITBOX_H = 40        # alto de la caja (pixeles del mundo)

# ------------------------------------------------------------ vida del monstruo
# Nombre que se ve en el cartel cuando habla.
MONSTER_NAME = "Oculumbra"

# Flota como si respirara en el aire. Las cantidades son fracciones del alto
# del monstruo (MONSTER_HEIGHT): 0.025 = sube y baja un 2,5% de su alto.
FLOAT_SPEED = 1.0        # 1 = normal, mas alto = mas agitado (furioso ya va 1,5x)
FLOAT_BOB = 0.025        # sube y baja
FLOAT_SWAY = 0.012       # se balancea de costado
FLOAT_LEAN = 0.010       # se inclina hacia donde mira

# Las dos manos de roca flotan por su cuenta. Cada una es un rectangulo del
# dibujo (x0, y0, x1, y1) en fracciones de 0 a 1: izquierda y derecha.
HAND_RECTS = (
    (0.00, 0.68, 0.27, 1.00),
    (0.60, 0.70, 1.00, 1.00),
)

# El ojo te mira: la pupila se mueve hacia el jugador. Solo en estas caras
# (en "burla" e "ira" la pupila va fija, como esta dibujada).
EYE_LOOK_FACES = ("base",)
EYE_LOOK_X = 0.066       # cuanto se corre la pupila de costado (fraccion del ancho)
EYE_LOOK_Y = 0.012       # y hacia arriba/abajo (fraccion del alto)
EYE_LOOK_SMOOTH = 5.0    # que tan rapido la pupila te sigue (mas alto = mas rapido)

# ------------------------------------------------------------ dialogos
# Cenizo NO vio el comic (el comic es la historia del juego, no de el).
# Ya conoce al jugador, habla por los codos y sabe un poco de las arañas,
# pero no sabe como se llama el monstruo ni que son las doradas.
# Cada linea es una pagina: mantenerlas cortas para que no se achique la letra.
CENIZO_1 = [
    "¡Buuu! ¡{nombre}! ¿Te asusté? ¡Te asusté! Perdón, no me pude aguantar.",

    "Qué oscuro, qué húmedo, qué FEO. Y está lleno de patitas. ¡Muchas patitas!",

    "Son [[arañas]]: sus telarañas te ralentizan y, si te atrapan, vienen a morderte. ¡Y muerden feo!",

    "Atácalas con tu luz y no te quedes quieto. Yo te animo desde lejos... con mucho respeto. Espera...",

    "¿Sientes eso? Algo GRANDE nos mira... Ay, no me gusta nada esto, {nombre}.",
]

MONSTER_1 = [
    "Así que traes a un ayudante... Se ve muy facil lo dependiente que eres..",
]
# cara del monstruo en cada pagina de arriba (archivo
# assets/maps/combate/monstruo_ojo_<cara>.png; si falta usa monstruo_ojo.png)
MONSTER_1_FACES = ["burla"]

CENIZO_2 = [
    "¿¡ESO HABLÓ!? ¿¡Dijo 'ayudante'!? Oh... creo que puede verme. Emmh...",

    "Nunca entré a esta cueva: dicen que es muy peligrosa. Creo que debemos irnos... ¿Un té? ¿Algo?",
]

MONSTER_2 = [
    "No necesitaras mas a tu fantasma burlon..",
]
MONSTER_2_FACES = ["ira"]

CENIZO_HURT = [
    "¡AAAH! Eso dolió un montón. ¡Estoy bien! Es solo un rasguñito... Estoy... bien...",

    "Salgamos de esta, {nombre}... Tú puedes... Yo resisto...",
]


# ------------------------------------------------------------ FINAL DEL COMBATE
# Cuando derrotas a TODAS las arañas del cuarto de entrada, el monstruo te
# habla (con una cara nueva), te deja con las Aurantulas y se va caminando
# mientras se desvanece. La logica esta en Map2Finale (ui/map2_scene.py).
FINALE_DELAY = 1.5           # segundos entre la ultima araña y el monstruo

# Lo que dice (una pagina por linea) y su cara en cada una. La cara
# "desprecio" es nueva: assets/maps/combate/monstruo_ojo_desprecio.png (si
# falta usa la base). Se pueden dibujar mas y agregarlas aca.
MONSTER_3 = [
    "Veo que te costó tanto...",

    "No perderé mi tiempo con alguien tan débil.",

    "Si esto ya te costó tanto... imagínate lo que se aproxima.",

    "Te dejo con tu verdadera muerte.",
]
MONSTER_3_FACES = ["desprecio", "desprecio", "desprecio", "burla"]

# Las Aurantulas que se acercan: salen de la oscuridad alrededor del jugador
# y van DIRECTO a morderlo (todas mordedoras, sin tiradoras).
FINALE_AURA_COUNT = 4          # (subilo para mas dificultad)
FINALE_AURA_RADIUS = (260, 380)      # a que distancia aparecen (si no entran, mas cerca)

# El monstruo se va caminando (se aleja del jugador, hacia arriba) mientras
# se desvanece. Velocidad en pixeles del mundo por segundo.
FINALE_WALK_SPEED = 38.0
FINALE_WALK_TIME = 5.0       # segundos hasta desaparecer del todo
FINALE_WALK_STEP = 0.55      # segundos por "paso" (el cuerpo sube y baja al caminar)
FINALE_WALK_HOP = 0.018      # que tanto salta en cada paso (fraccion de su alto)

# ------------------------------------------------------------ LA HORDA
# Cuando el monstruo se va, de la oscuridad del cuarto empiezan a aparecer
# Aurantulas (las ROJAS del dibujo: salen por la izquierda y por arriba) y se
# van acercando al jugador de a poco. NO hacen daño: son la amenaza. Al
# principio no hay nada y despues aparecen cada vez mas.
# La logica esta en world/spider.py (start_horde).
HORDE_COUNT = 18               # cuantas Aurantulas aparecen en total
HORDE_SPIDER_COUNT = 8         # y cuantas ARAÑAS comunes se mezclan con ellas (0 = ninguna)
HORDE_FIRST_DELAY = 1.8        # segundos sin nada antes de la primera
HORDE_SPAWN_TIME = 8.0         # en cuanto tiempo aparecen todas (cada vez mas juntas)
HORDE_APPEAR_FADE = 0.05       # (ya no se desvanecen: vienen de afuera de la camara y se ven enteras)
HORDE_SPEED = (14.0, 22.0)     # velocidad de avance una vez dentro de la camara (px/s): lento, inquietante
HORDE_RING = (40.0, 80.0)      # a que distancia del jugador se frenan (lo rodean sin pisarlo)

# Las Aurantulas NO nacen dentro de la sala: vienen de ARRIBA, desde afuera de
# la camara (no se ve de donde salen), entran atravesando la pared de arriba
# y recien cuando ya estan dentro de la vista pasan a chocar con las paredes.
HORDE_ENTER_SPEED = (46.0, 64.0)   # velocidad mientras entran (px/s del mundo), mas rapido para que te acorralen
HORDE_OFFSCREEN_MARGIN = (16, 70)  # a cuanto por ENCIMA del borde de arriba de la camara nacen (px del mundo)
HORDE_SPAWN_X_PAD = 12             # margen lateral dentro de lo que ve la camara
HORDE_SPAWN_MIN_DIST = 110     # no nacen encima del jugador

# Cenizo, al ver la horda (por el panel de dialogo, herido como despues del rayo)
CENIZO_FIN = [
    "¡¡AAAH!! ¡Mira cuántas! ¡Vienen TODAS y siguen saliendo!",

    "¡Este es nuestro fin! Y ni te conté de mi amigo el Farolero... Él sabría qué hacer.",
]
HORDE_CENIZO_DELAY = 3.2       # segundos de horda antes de que Cenizo hable


# ------------------------------------------------------------ EL RESCATE
# Cinematica: el Farolero (el VERDE del dibujo) viene caminando desde el
# cuarto de la derecha, entra, se queda quieto en el punto verde y, un
# momento antes de que las Aurantulas ataquen, suelta una onda de luz que
# ilumina todo el cuarto (el contorno AZUL) y las espanta a todas.
# La logica esta en ui/map2_rescue.py (Map2Rescue); aca solo se cambian
# textos, tiempos y coordenadas.
#
# Imagen opcional: assets/maps/combate/salvador.png (dibujo del tipo). Si no
# existe se usa un dibujo provisorio (encapuchado con un farol).
RESCUER_NAME = "El Farolero"       # nombre que se ve en el panel

RESCUER_ENTRY = (560, 1276)        # de donde sale (cuarto de la derecha, en la oscuridad)
RESCUER_STOP = (195, 1277)         # PUNTO VERDE: donde se frena a tirar la luz
RESCUER_WALK_SPEED = 80.0          # velocidad caminando (px del mundo por segundo)
RESCUER_RUN_SPEED = 230.0          # velocidad ANTES de romper la puerta: entra corriendo (px del mundo por segundo)
RESCUER_WALK_STEP = 0.5            # segundos por "paso" (el cuerpo sube y baja)
RESCUER_WALK_HOP = 0.02            # que tanto salta en cada paso (fraccion de su alto)

# CIRCULO AMARILLO: la luz que carga alrededor de el antes de explotar
RESCUE_CHARGE_RADIUS = 80
# el cuarto que se ilumina del todo (x, y, ancho, alto): el contorno AZUL
RESCUE_ROOM = (14, 1166, 304, 214)   # (ya no se usa para la luz: ver RESCUE_ROOM_BANDS)

# La luz permanente y la curacion usan estas BANDAS, que siguen el interior de
# la sala (medidas sobre mapa2.png, ~3 px adentro de las paredes) para que la
# luz NO se escape afuera. (x, y, ancho, alto); el borde se difumina RESCUE_ROOM_FEATHER px.
RESCUE_ROOM_BANDS = [
    (66, 1183, 233, 11),      # arriba (con el rincon de la esquina)
    (19, 1194, 281, 156),     # el cuerpo de la sala
    (42, 1350, 258, 14),      # abajo (con los escalones de la izquierda)
]
RESCUE_ROOM_FEATHER = 3

RESCUE_GAP = 1.8         # pausa despues de Cenizo antes de que se lo vea llegar
RESCUE_HOLD_MIN = 2.6    # se queda quieto cargando la luz, como minimo (deja que se vea el ritual: parado -> sentado -> llama)
RESCUE_HOLD_MAX = 5.0    # y como maximo (aunque las Aurantulas no lleguen)
RESCUE_TRIGGER_DIST = 95 # explota cuando la primera Aurantula esta a esta distancia del jugador

# El Farolero habla como cavernicola: pocas palabras, verbos en infinitivo,
# pero se entiende todo. Es bonachon, un poco torpe y le sobra cariño.
# Lo que dice ANTES de la luz (vacio = no dice nada, tira la onda directo)
RESCUER_1 = [
    "¡Tú no moverte! Yo ya llegar. Arañas, ustedes mirar aquí...",
]

# Lo que dice DESPUES, cuando ya no hay peligro (una pagina por linea)
RESCUER_2 = [
    "Uf... Yo llegar justo. Cenizo hablar tanto que yo tardar en entender el mensaje. Perdón.",

    "Arañas odiar luz. ¡Mucho! Yo prender, ellas correr. Fácil. Yo ser el Farolero.",

    "Antes yo prender todas las lámparas del mundo. Cada noche, una por una. Ahora quedar solo esta llama.",

    "La guardar aquí, en la cabeza. Sí, la cabeza abrir. No preguntar.",

    "Una noche el Oscuro soplar y todo apagarse. Yo estar lejos. Llegar tarde otra vez... Hoy no.",

    "Esta sala quedar con luz para siempre. Quien entrar aquí, sanar. Yo ayudarte a ti porque yo quererte mucho.",

    "Yo vender cosas. Escupín escupir, yo dar con la mano. Más educado. Más limpio.",

    "Lo que venir ser peor que arañas. Pero tú ya no ir solo. Yo estar aquí, con mi farol.",
]

RESCUE_BURST_TIME = 2.2      # la onda de luz se expande y llena el cuarto (las arañas huyen)
RESCUE_LEAVE_TIME = 2.0      # la onda se calma y queda un resplandor fijo (el tipo YA NO se desvanece: se queda)
RESCUE_HEIGHT = 1.25         # alto del tipo (multiplo del alto del jugador)
RESCUE_AURA_RADIUS = 170     # radio (mundo) maximo de la onda de luz (chico: que no se cuele afuera de las paredes)
RESCUE_CURE_POISON = True    # al final le saca el veneno al jugador (si tiene)

# Despues del rescate el Farolero ELIGE UN LUGAR Y SE QUEDA ahi para siempre
# (world/farolero en ui/map2_rescue.py: FaroleroNPC). El cuarto queda
# iluminado POR SIEMPRE y cura al jugador como la sala de la tienda. Ademas
# vende cosas: es un segundo vendedor, y con TODO desbloqueado.
FAROLERO_SPOT = (245, 1224)        # donde se queda: DETRAS de la mesita (camina hasta ahi pasando por FAROLERO_PATH)
FAROLERO_GLOW_RADIUS = 0           # luz propia fija (mundo): 0 = no ilumina; solo alumbra cuando abre la cabeza (el ritual)
FAROLERO_TALK_RECT = (-44, -4, 88, 62)    # (dx, dy, ancho, alto) respecto a el: la mesita y el frente (desde donde se le puede hablar)
FAROLERO_HITBOX = (22, 12)         # (ancho, alto) de su caja en los pies durante la escena del rescate: es solido
# Sentado detras de la mesita (despues del rescate) ocupa unos 62 px de ancho y
# su cuerpo se dibuja hasta ~60 px arriba de sus pies, asi que la caja solida
# cubre todo el ancho y llega hasta la pared de atras (no se puede pasar por
# detras ni por el costado). Se mide desde los pies (FAROLERO_SPOT).
FAROLERO_LAND_RECT = (-44, 32, 88, 26)    # (dx, dy, ancho, alto): donde caen las cosas que compras (sobre la alfombra, delante de la mesa)
FAROLERO_SEAT_HITBOX = (62, 36)    # (ancho, alto) de la caja solida del Farolero sentado
FAROLERO_SHOP_UNLOCKED = True      # True: vende TODO el catalogo sin bloqueos (mas cosas que Escupin)

# ------------------------------------------------------------ LA PUERTA
# Tapa el hueco de la pared derecha del cuarto (lo marcado en ROJO). Es una
# IMAGEN: assets/maps/combate/puerta_farolero.png (vertical; se ajusta al alto
# de DOOR_RECT). Si no existe se usa un dibujo provisorio de madera.
# Esta cerrada y es SOLIDA hasta que el Farolero entra: la rompe con efecto.
# (Si despues rompes la puerta de otra forma, usar RescueDoor.smash.)
DOOR_RECT = (303, 1250, 10, 53)    # (x, y, ancho, alto) en pixeles del mundo
DOOR_IMAGE = "puerta_farolero.png"
DOOR_BREAK_DIST = 8                # la rompe cuando llega a esta distancia de su borde derecho
DOOR_DEBRIS = 34                   # cantidad de astillas al romperse
DOOR_DEBRIS_LIFE = 1.3             # segundos que vuelan las astillas
DOOR_RUBBLE = 9                    # astillas que quedan en el piso para siempre

# ------------------------------------------------------------ LA TIENDITA
# El Farolero se apoya en una mesita y desde ahi te vende. La mesa y lo que
# la rodea tienen imagenes opcionales (si faltan se usa un dibujo provisorio):
#   assets/maps/combate/mesita_farolero.png   (se ajusta a TABLE_RECT)
TABLE_RECT = (213, 1224, 64, 22)   # (x, y, ancho, alto): la mesita (es solida)
TABLE_IMAGE = "mesita_farolero.png"
RUG_IMAGE = "alfombra_farolero.png"     # se ajusta a SHOP_RUG
SHELF_IMAGE = "estante_farolero.png"    # se ajusta a SHOP_SHELF
CRATE_IMAGE = "caja_farolero.png"       # se ajusta a cada caja de SHOP_CRATES
# Alfombra (suelo), estante en la pared de arriba y cajas. (x, y, ancho, alto)
SHOP_RUG = (203, 1246, 84, 40)
SHOP_SHELF = (219, 1181, 52, 14)
SHOP_CRATES = [(281, 1226, 16, 16), (284, 1214, 13, 12)]   # solidas
# Luces extra de la tienda: (x, y, radio) lamparas encendidas sobre la mesa
SHOP_LAMPS = [(224, 1226, 38), (266, 1226, 38)]
# camino del Farolero hasta su lugar (puntos intermedios; despues FAROLERO_SPOT)
FAROLERO_PATH = [(195, 1224)]


# ------------------------------------------------------------ ANIMACIONES DEL FAROLERO
# Las imagenes las genera tools/make_farolero_assets.py y quedan en
# assets/maps/combate/ (salvador.png, farolero_caminar.png, farolero_ritual.png
# y farolero_anim.json con las medidas). Si faltan, el Farolero se ve quieto.
FAROLERO_ANIM_JSON = "farolero_anim.json"
FAROLERO_SIT_FPS = 7.0          # cuadros/seg al sentarse detras de la mesita (16 cuadros)
FAROLERO_SIT_IDLE_FPS = 2.5     # cuadros/seg de la animacion de quedarse sentado
FAROLERO_WALK_FPS = 6.0       # cuadros de caminata por segundo
RITUAL_BUILD_FPS = 4.0        # cuadros/seg mientras se sienta y prende la llama (cuadros 0 a 7 de la hoja)
                              # el estallido (cuadros 8 a 15) dura RESCUE_BURST_TIME

# False: el cuarto del Farolero se ilumina igual que el mapa 1 (solo se recorta la
# oscuridad, sin tono naranja ni halos de color). True: vuelve el tono de fuego de abajo.
FAROLERO_WARM_TINT = False

# TONO DE FUEGO del cuarto (se ve durante el estallido y queda para siempre)
ROOM_FIRE_MULT = (255, 176, 112)   # tiñe el piso y las paredes de naranja (se multiplica)
ROOM_FIRE_ADD = (34, 12, 0)        # brillo naranja parejo que se suma
ROOM_FIRE_GLOW = (150, 62, 12)     # resplandor mas fuerte alrededor del Farolero
ROOM_FIRE_RADIUS = 150             # radio (mundo) de ese resplandor
ROOM_FIRE_FLASH = 1.2              # cuanto se pasa de brillo en el estallido (0 = nada)