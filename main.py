import sys
import ctypes
import pygame

# Modo "todo desbloqueado" / reinicio (data/modo_juego.json): tiene que
# correr ANTES de cargar logros, skins y ajustes
from core.modo_juego import aplicar_modo
aplicar_modo()

from core.fonts import load_font
# Windows: darle al juego su propio ID para que la barra de tareas
# no lo agrupe con Python y muestre el ícono del juego.
if sys.platform == "win32":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("keepitlit.juego.1")
    except Exception:
        pass

from states.main_menu import MainMenu
from states.menu_carga import MenuCarga
from states.mode_select import ModeSelect
from states.password_menu import PasswordMenu
from states.continue_game import ContinueGame
from states.loading import Loading
from states.comic import Comic
from states.new_game import NewGame
from states.startup import Startup
from states.settings import Settings, load_settings
from states.achievements import AchievementsMenu
from states.skins_menu import SkinsMenu
from ui.slide_transition import SlideTransition
from ui.map_reveal import MapReveal
from ui.zoom_transition import ZoomTransition
from ui.cursor import TorchCursor

from core.Save_manager import create_new_save, load_save
from core.audio_manager import audio
from core.ui_sounds import ui_sound
from core.accessibility import show_fps
from core.music_manager import music
from core.sound_events import watcher

pygame.init()
audio.preload()

ANCHO = 1280
ALTO = 720

# Ícono de la ventana y de la barra de tareas
import os
_BASE = os.path.dirname(os.path.abspath(__file__))
_ICONOS = [
    os.path.join(_BASE, "assets", "logo.png"),                       # tu logo
    os.path.join(_BASE, "assets", "maps", "hud", "icon_vela.png"),   # respaldo
]


def poner_icono():
    for ruta in _ICONOS:
        try:
            pygame.display.set_icon(pygame.image.load(ruta))
            print("Icono cargado:", ruta)
            return
        except (pygame.error, FileNotFoundError) as e:
            print("No se pudo cargar el icono:", ruta, "->", e)


poner_icono()  # antes de set_mode

_flags = pygame.SCALED

if load_settings().get("fullscreen"):
    _flags |= pygame.FULLSCREEN

try:
    screen = pygame.display.set_mode((ANCHO, ALTO), _flags)
except pygame.error:
    screen = pygame.display.set_mode((ANCHO, ALTO))

poner_icono()  # otra vez, ya con la ventana creada

# cursor propio: antorcha (se oculta el del sistema)
pygame.mouse.set_visible(False)
torch_cursor = TorchCursor()

pygame.display.set_caption(
    "Keep It Lit"
)

clock = pygame.time.Clock()
fps_font = load_font(28)
STARTUP_SOUND_HOLD = 5.4

startup = Startup(screen, duration=STARTUP_SOUND_HOLD)
menu = MainMenu(screen)
settings_menu = None
achievements_menu = None
skins_menu = None
name_menu = None
password_menu = None
mode_menu = None
continue_menu = None
loading = None
comic = None
ending_comic = None
game = None

player_name = ""
current_mode = "normal"
current_password = ""

current_save_path = None
pending_save_data = None
is_continue = False

transition = None

SLIDE_ON_RESPAWN = True


current_state = "startup"


running = True

music.stinger("intro", hold=STARTUP_SOUND_HOLD)


MENU_STATES = (
    "menu",
    "settings",
    "achievements",
    "skins",
    "name_input",
    "password_set",
    "mode_select",
    "continue",
    "loading",
)


UI_SOUND_STATES = (
    "settings",
    "achievements",
    "skins",
    "name_input",
    "password_set",
    "mode_select",
    "continue",
)


def desired_music():

    if current_state == "startup":

        return None

    # el comic final suena solo con sus efectos
    if current_state == "ending":

        return None

    if current_state in MENU_STATES:

        return "menu"

    if (
        current_state == "gameplay"
        and game is not None
        and game.state == "playing"
    ):

        # escena del monstruo del ojo (entrada al mapa 2): cancion epica
        if (
            getattr(game, "map2_scene", None) is not None
            or getattr(game, "map2_finale", None) is not None
        ):

            return "ojo_epico"

        # las tijeretas de la caja del mago: musica de las zonas de combate
        # desde que sale la primera hasta que mueren todas
        if (
            getattr(game, "current_map", "mapa1") == "mapa1"
            and game.tijeretas.in_combat
        ):
            return "combate"

        # contra Ysmar: la musica de combate de la zona de Orkun, desde que
        # aparece hasta que cae
        if (
            getattr(game, "current_map", "mapa1") == "mapa1"
            and game.ysmar.fighting
        ):
            return "combate"

        # la musica tranquila suena al estar en la ZONA de la tienda
        # (no depende de tener abierto el menu de compra)
        zone = getattr(game, "zone_tracker", None)
        zone = getattr(zone, "current", None)

        if (
            zone is not None
            and zone.id == "tienda"
            and getattr(game, "current_map", "mapa1") == "mapa1"
        ):
            return "tienda"

        # durante la entrada y la derrota del jefe suena solo la escena
        if any(
            getattr(a, "cinematic", None) is not None and a.cinematic.active
            for a in game.arenas
        ):
            return None

        for a in game.arenas:

            if a.state == a.WAVE:

                return "jefe" if a._is_boss_wave() else "combate"

    return "ambiente"


def handle_menu_action(action):

    global name_menu, continue_menu, settings_menu, achievements_menu
    global skins_menu
    global current_state, running

    if action == "new_game":

        name_menu = MenuCarga(screen)

        current_state = "name_input"

    elif action == "continue_game":

        continue_menu = ContinueGame(screen)

        current_state = "continue"

    elif action == "settings":

        settings_menu = Settings(screen)

        current_state = "settings"

    elif action == "achievements":

        achievements_menu = AchievementsMenu(screen)

        current_state = "achievements"

    elif action == "skins":

        skins_menu = SkinsMenu(screen)

        current_state = "skins"

    elif action == "quit":

        running = False


while running:

    dt = min(clock.tick(60) / 1000, 0.05)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:

            if (
                current_state == "gameplay"
                and game is not None
                and game.state == "playing"
            ):

                game.save_progress()

            elif (
                current_state == "gameplay"
                and game is not None
                and game.state in ("dying", "lost")
            ):

                game.apply_loss()

            running = False

        # la intro se puede saltar con cualquier tecla o click
        if current_state == "startup" and event.type in (
            pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN
        ):

            startup.skip()

            music.cancel_stingers()

        if current_state in UI_SOUND_STATES:

            # en las pantallas donde se escribe, WASD no es navegacion
            ui_sound(
                event,
                letters=current_state not in ("name_input", "password_set"),
            )

        if current_state == "menu":

            menu.handle_event(event)

        elif current_state == "settings":

            if settings_menu.handle_event(event) == "back":

                current_state = "menu"

        elif current_state == "achievements":

            if achievements_menu.handle_event(event) == "back":

                current_state = "menu"

        elif current_state == "skins":

            if skins_menu.handle_event(event) == "back":

                current_state = "menu"

        elif current_state == "name_input":

            result = name_menu.handle_event(
                event
            )

            if result == "back":


                current_state = "menu"

            elif result is not None:

                player_name = result[1]

                # sin contraseña: del nombre se pasa directo al modo
                mode_menu = ModeSelect(screen)

                current_state = "mode_select"

        elif current_state == "password_set":

            result = password_menu.handle_event(
                event
            )

            if result == "back":

                pygame.key.start_text_input()

                current_state = "name_input"

            elif result is not None:

                current_password = result[1]

                password_menu.finish()

                mode_menu = ModeSelect(screen)

                current_state = "mode_select"

        elif current_state == "mode_select":

            result = mode_menu.handle_event(
                event
            )

            if result == "back":

                pygame.key.start_text_input()

                current_state = "name_input"

            elif result is not None:

                current_mode = result[1]

                save_path = create_new_save(
                    player_name,
                    current_mode,
                    current_password
                )

                current_password = ""

                if save_path is None:

                    name_menu.message = (
                        "No hay espacio. Borra una partida primero."
                    )

                    pygame.key.start_text_input()

                    current_state = "name_input"

                else:

                    current_save_path = save_path
                    pending_save_data = None
                    is_continue = False

                    loading = Loading(screen)

                    current_state = "loading"

        elif current_state == "continue":

            result = continue_menu.handle_event(
                event
            )

            if result == "back":

                current_state = "menu"

            elif result is not None:

                _, save_path, save_data = result

                player_name = save_data.get(
                    "player_name",
                    "Jugador"
                )

                current_save_path = save_path
                pending_save_data = save_data
                is_continue = True

                loading = Loading(screen)

                current_state = "loading"

        elif current_state == "comic":

            if transition is not None:
                continue

            if comic.handle_event(event) == "done":


                game = NewGame(
                    screen,
                    player_name,
                    save_path=current_save_path,
                    mode=current_mode
                )

                game._intro_pending = True

                # el comic termina en negro: la luz nace sobre el
                # personaje y revela el mapa
                transition = MapReveal(game, torch_cursor.clean_copy(screen))

                current_state = "gameplay"

        elif current_state == "ending":

            if ending_comic.handle_event(event) == "done":

                # sigue jugando adentro del mapa 2 (ya entro: lo puso
                # game.finish_game). Misma transicion que al comienzo;
                # al terminar, las arañas ya estan ahi y habla Cenizo
                game.begin_map2_intro()

                transition = MapReveal(game, torch_cursor.clean_copy(screen))

                current_state = "gameplay"

        elif current_state == "gameplay":

            if transition is not None:
                continue

            result = game.handle_event(
                event
            )

            if result == "menu":

                current_state = "menu"

                menu.play_intro()


    if current_state == "startup":

        if startup.update(dt) == "done":

            current_state = "menu"

            menu.play_intro()

    elif current_state == "menu":

        action = menu.poll()

        if action is not None:

            handle_menu_action(action)

    elif current_state == "loading":

        if loading.update(dt) == "done":

            if is_continue:

                game = NewGame(
                    screen,
                    player_name,
                    save_path=current_save_path,
                    save_data=pending_save_data
                )

                transition = ZoomTransition(torch_cursor.clean_copy(screen))

                current_state = "gameplay"

            else:

                comic = Comic(screen)

                transition = ZoomTransition(torch_cursor.clean_copy(screen))

                current_state = "comic"
    elif current_state == "ending":

        ending_comic.update(dt)

    elif current_state == "settings":

        settings_menu.update(dt)

    elif current_state == "comic":

        if transition is not None:

            if transition.update(dt) == "done":
                transition = None

        else:

            comic.update(dt)

    elif current_state == "gameplay":

        if transition is not None:

            if transition.update(dt) == "done":
                transition = None

            result = None

        else:

            result = game.update(dt)

        if result == "menu":

            current_state = "menu"

            menu.play_intro()

        elif result == "ending":

            # cruzo al mapa 2 por primera vez: comic final y despues sigue
            # jugando en el mapa 2
            ending_comic = Comic(screen, ending=True)

            current_state = "ending"

        elif result == "respawn":

            data = (
                load_save(current_save_path)
                if current_save_path else None
            )

            if data is None:

                current_state = "menu"

            else:

                game = NewGame(
                    screen,
                    player_name,
                    save_path=current_save_path,
                    save_data=data
                )

                if SLIDE_ON_RESPAWN:
                    transition = SlideTransition(torch_cursor.clean_copy(screen))


    music.play(desired_music())
    music.update(dt)

    watcher.update(
        game if current_state == "gameplay" else None,
        dt,
        transition is None
    )

    screen.fill((0, 0, 0))

    if current_state == "startup":

        startup.draw()

    elif current_state == "menu":

        menu.draw()

    elif current_state == "settings":

        settings_menu.draw()

        menu.draw_live("mapaajustes")

    elif current_state == "achievements":

        achievements_menu.draw()

        menu.draw_live("mapaajustes")

    elif current_state == "skins":

        skins_menu.draw()

        menu.draw_live("mapaajustes")

    elif current_state == "name_input":

        name_menu.draw()

        menu.draw_live("mapacarga")

    elif current_state == "password_set":

        password_menu.draw()

        menu.draw_live("mapacarga")

    elif current_state == "mode_select":

        mode_menu.draw()

        menu.draw_live("mapamodo")

    elif current_state == "continue":

        continue_menu.draw()

        menu.draw_live(
            "mapapartidas",
            dim=140 if continue_menu.pending_delete is not None else 0
        )

    elif current_state == "loading":

        loading.draw()

        menu.draw_live("mapaloading")

    elif current_state == "comic":

        comic.draw()

        if transition is not None:
            transition.draw(screen)

    elif current_state == "ending":

        ending_comic.draw()

    elif current_state == "gameplay":

        game.draw()

        if transition is not None:
            transition.draw(screen)


    if show_fps():
        fps_text = fps_font.render(f"{clock.get_fps():.0f} FPS", True, (255, 255, 255))
        fps_shadow = fps_font.render(f"{clock.get_fps():.0f} FPS", True, (0, 0, 0))
        screen.blit(fps_shadow, (13, 11))
        screen.blit(fps_text, (11, 9))

    torch_cursor.draw(screen)

    pygame.display.flip()


pygame.quit()