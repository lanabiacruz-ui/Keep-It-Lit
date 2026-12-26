import math
import time
import random
import re
from pathlib import Path

import pygame

from core.fonts import load_font
from core.accessibility import flash_safe, flash_level, tutorial_hints
from core.audio_manager import audio
from core.controls import controls, SLOT_ACTIONS
from core.trucos import trucos_activados
from core.achievements import achievements
from core.anti_spam import ClickGuard
from core.input_buffer import InputBuffer
from core.Save_manager import (
    save_progress, delete_save, normalize_mode, MODE_HARDCORE
)
from world.map_loader import WorldMap
from world.collision import CollisionMap
from world.camera import Camera
from world.spawn import get_spawn_point
from player.player import Player
from player.held_item import HeldItemRenderer
from world.lighting import PlayerLight
from world.fx import FxManager
from world.use_anim import UseAnimManager
from world.items import (
    LightItem,
    WorldItem,
    get_gem_icon,
    get_green_gem_icon,
    load_icon,
    load_item_defs,
    load_spawn_zones,
    make_spawn_items,
    set_expiry,
    set_item_solids,
    set_item_walkable,
    item_blocked,
    nearest_free_spot,
    tick_expiry,
    is_vanishing,
    GROUND_LIFETIME
)
from world.melee import Melee, TrainingDummy, AIM_DEADZONE, OUTER_RADIUS
from world.fireball import Fireball, FireBurst
from world.lights import LIGHTS, light_stats
from world.doors import DoorManager, Door, DOOR_LAYOUT
from world.chests import ChestManager, Chest, format_time
from world.arena import (
    Arena, RIGHT_ARENA, LEFT_ARENA, BOSS_TYPES, Golem, Hongun
)
from world import yunque
from world import map2_props
from world import water
from world.final_door import (
    MapSwitcher, enter_map, draw_placed_gems, MAP1_RETURN
)
from world.crusher import CrusherBlocks
from world.zones import ZoneTracker, ZONES, APPROACH_ZONES
from world.slime import SlimeManager
from world.elastic import (
    ElasticShot, RADIUS as ELASTIC_RADIUS, HIT_COOLDOWN as ELASTIC_COOLDOWN,
    ENEMY_DAMAGE as ELASTIC_ENEMY_DAMAGE, ARENA_DAMAGE as ELASTIC_ARENA_DAMAGE,
)
from world.spider import SpiderManager
from world.tijeretas import TijeretaManager, RAZORWIG_NAME
from world.ysmar_scene import YsmarScene
from world import crisol
from world.ysmar import Ysmar, CENTER as YSMAR_CENTER, TRIGGER_R as YSMAR_TRIGGER
from ui.boss_dialog import YsmarDialog, YSMAR_TAUNTS
from world.boss_cinematic import BossCinematic
from world.reloj_cera import RelojCera
from ui.debug_quest_menu import DebugQuestMenu
from world.shop import (
    Shopkeeper, load_catalog, price_table, gel_price_table, SHOP_UNLOCK_WAVES,
    SHOP_UNLOCK_ZONES, SHOP_UNLOCK_REQS, CENTER_TAG
)
from world.placeables import PlaceableManager, hold_delay
from world.dungeon_map import DungeonMapView
from ui.hud import Hud
from ui.inventory_panel import InventoryPanel
from ui.effects_bar import EffectsBar
from ui.aim_arrow import AimArrow
from ui.emote_wheel import EmoteWheel
from ui.chest_minigame import ChestMinigame
from core import skins as skin_lib
from world.sombra import Sombra
from world import sombra as sombra_mod

from ui.shop_ui import ShopUI
from ui.shop_plan import (
    KIND_ITEM,
    KIND_LIGHT,
    KIND_POTION,
    plan_delivery,
    sanitize_draft,
)
from ui.tutorial import Tutorial
from core.music_manager import music
from ui.ability_screen import AbilityScreen
from player.charge import ChargeAttack, DAMAGE_MULT
from ui.map2_scene import Map2Scene, Map2Finale, EyeMonster
from ui.map2_rescue import (
    Map2Rescue, FaroleroNPC, RescueDoor, ShopDecor, RescuerDialog
)
from ui.cenizo_follower import CenizoFollower
from ui.tutorial_texts import apply_texts
from core import player_name as hero_name
from ui.shop_dialog import (
    SHOPKEEPER_PAGES,
    SHOPKEEPER_REACTIONS,
    SHOPKEEPER_RED_PAGES,
    ShopkeeperDialog,
)
from ui.guide import Guide
from ui.Zone_banner import ZoneBanner
from ui.achievement_toast import AchievementToast
from ui.shop_unlock_toast import ShopUnlockToast
from ui.npc_dialog import NPCDialog, NPC_DIALOGS
from ui.npc_dialog import NPC_GUARD_LINES
from ui import flames
from world.npcs import make_npcs, NPC_SPOTS
from world.techo import HomeRoof
from world.quests import (
    QuestBook, NPC_KEY as QUEST_NPC, OSTRAGAR_KEY, MAP2_TITLE,
    make_ostragar_book, OSTRAGAR_CARTA_REPLY, CENIZO_FAROL_GRACIAS,
)
from ui.objectives import Objectives
from ui.quest_banner import QuestBanner
from states.pause_menu import PauseMenu
from states.enemy_enciclopedia import EnemyEncyclopedia
from states.settings import Settings
from states.skins_menu import SkinsMenu
from states.achievements import AchievementsMenu


MATCH_POS = (897, 998)


# dano del truco instakill (F6)
INSTAKILL_DAMAGE = 10 ** 9


class StartBox(LightItem):

    # Antes 46: era menor que la distancia a la que te frenaba la mesa por
    # algunos lados, asi que no llegabas a agarrarlo. Generoso a proposito:
    # es lo primero que hace el jugador y tiene la cuenta regresiva corriendo.
    INTERACT_DISTANCE = 64

    def __init__(self, x, y):

        super().__init__("fosforo", x, y)

        self.initial = True

    def draw(self, screen, camera):

        return None

    @property
    def light_radius(self):

        t = pygame.time.get_ticks() / 1000.0

        pulse = 0.5 + 0.5 * math.sin(t * 2.4)

        flick = 0.5 + 0.5 * math.sin(t * 9.0 + 1.3) * math.sin(t * 3.1)

        return 82 + 12 * pulse + 4 * flick

MATCH_DURATION = 30.0

# veneno (Aurantula): como el de Minecraft, pero este SI mata. Cada pulso te
# gasta vida (luz); cada mordida suma segundos (hasta POISON_MAX).
POISON_TICK = 0.8
POISON_DAMAGE = 0.028
POISON_MAX = 18.0
POISON_CURED_BY_HEAL = True       # items que curan vida (y la tienda) sacan el veneno

# El primer fosforo (el de la mesa de la cabaña) dura bastante mas que los
# demas, asi el jugador no pierde en los primeros segundos y puede aprender
# el tutorial tranquilo. 0.30 => ~100 s quieto en vez de 30 s. Tambien le
# cuesta menos pegar y romper la puerta. Se pierde la ventaja cuando ese
# fosforo se apaga, se suelta o se cambia por otra luz.
FIRST_MATCH_BURN_MULT = 0.30

SHOP_RECHARGE_TIME = 4.0

SHOP_LIGHT_FADE = 24.0

TORSO_HEIGHT = 0.5

MAX_STACK = 15

MESSAGE_TIME = 2.2

NO_LIGHT_COUNTDOWN = 10.0

# version 2: se agregaron pasos de practica al principio del tutorial
# version 3: se agregaron pasos de tienda (info, recoger, inventario) y de
# construccion
# version 4: se saco el paso de la antorcha (se consigue recien en la
# oleada 7, no es un objetivo para ese momento del tutorial)
# version 5: se saco el paso de elegir casillas (teclas 1 a 7): ahora
# Cenizo solo lo menciona en el paso de "ver, usar y soltar"
OBJECTIVE_VERSION = 5

# numero que tenia el paso de las casillas hasta la version 4
V4_CASILLAS = 4

# numero que tenia el paso de la antorcha hasta la version 3
V3_ANTORCHA = 21

OLD_OBJECTIVE_MAP = {
    0: 0, 1: 3, 2: 5, 3: 7, 4: 8, 5: 9, 6: 10, 7: 11, 8: 12,
    9: 13, 10: 14, 11: 15, 12: 16, 13: 17, 14: 18, 15: 19, 16: 20,
}

# de la numeracion de la version 2 a la 3
V2_TO_V3 = {
    11: 12, 12: 15, 13: 16, 14: 17, 15: 18, 16: 19, 17: 20,
    18: 22, 19: 23, 20: 24,
}


def v2_to_v3(index):

    index = int(index)

    if index >= 10 ** 6:
        return index

    return V2_TO_V3.get(index, index)


def v3_to_v4(index):

    index = int(index)

    if index >= 10 ** 6:
        return index

    return index - 1 if index > V3_ANTORCHA else index


def v4_to_v5(index):

    index = int(index)

    if index >= 10 ** 6:
        return index

    return index - 1 if index > V4_CASILLAS else index


FLICKER_THRESHOLD = 0.25

FIRE_DAMAGE = 2
FIRE_COST = 0.02

# pociones
POTION_GHOST_ALPHA = 105      # opacidad del jugador invisible (0-255)
POTION_ASCUA_LIFE = 0.60      # vida con la que el ascua reenciende la luz
FIRE_COOLDOWN = 0.45
FIRE_FURY_SPEED = 2.0
FIRE_MUZZLE = 8.0

FIRE_COMBO_SIZE = 3
FIRE_HEAVY_MULT = 2
FIRE_HEAVY_COST_MULT = 2.0
FIRE_HEAVY_COOLDOWN = 0.75
FIRE_COMBO_WINDOW = 1.0

# Un click un poco antes de que el golpe/disparo este listo no se pierde: queda
# guardado este tiempo (seg) y sale apenas se puede (ver core/input_buffer.py)
ATTACK_BUFFER = 0.22

FLASH_EXPAND = 0.18
FLASH_HOLD = 1.5
FLASH_FADE = 2.5
FLASH_TOTAL = FLASH_HOLD + FLASH_FADE
FLASH_SAFE_COLOR = (112, 114, 124)

DARKNESS_ALPHA = 225

DOOR_GLOW_RADIUS = 55

GANZUA_DISTANCE = 48

COIN_PICKUP_DISTANCE = 14

POLVORA_TICK = 0.5

DEBUG_COINS = 100000
DROPS_AUTOSAVE_EVERY = 30.0   # segundos entre autoguardados del piso
DEBUG_GEL_COINS = 10000

COIN_VALUES = {
    "moneda": 1,
    "moneda_5": 5,
    "moneda_10": 10,
}

COIN_GAIN_TIME = 2.0

# Skuggas (sombras) con las que empezas (cada derrota gasta una; las misiones dan mas)
SHADOWS_START = 10
COIN_GAIN_FADE = 0.5


MAGNET_RADIUS = 130
MAGNET_SPEED_FAR = 55.0
MAGNET_SPEED_NEAR = 150.0

MAGNET_PICKUP_DISTANCE = 10

# segundos que tarda el objeto en "despertar" antes de salir volando
MAGNET_WAKE = 0.35

# largo de la estela (posiciones guardadas)
MAGNET_TRAIL = 7

MAGNET_NEEDS_ITEM = True

# lo que sale de la sombra rota: primero "despierta" flotando y despues lo
# atrae el jugador como un iman (acelerando, con espiral)
SHADOW_LOOT_WAKE = 0.3
SHADOW_LOOT_SPEED0 = 140.0
SHADOW_LOOT_SPEED1 = 1150.0
SHADOW_LOOT_CATCH = 10
SHADOW_LOOT_MAX = 3.5     # si no llega en este tiempo, sale volando

REPEL_RING_COLOR = (120, 235, 130)

FADE_DURATION = 2.4

INTRO_TIME = 2.2

LOST_SCREEN_TIME = 3.0

# secuencia de muerte (el personaje se vuelve negro y se hunde en el piso)
DEATH_BLACK_TIME = 0.8        # tarda en ponerse negro
DEATH_SINK_DELAY = 0.45       # espera antes de empezar a hundirse
DEATH_SINK_TIME = 1.7         # tarda en hundirse del todo
DEATH_HOLD_TIME = 0.9         # queda el pozo vacio y los enemigos mirando
DEATH_SEQ_TIME = DEATH_SINK_DELAY + DEATH_SINK_TIME + DEATH_HOLD_TIME

DELETE_SAVE_ON_LOSS = True

NORMAL_KEEP_COINS = True

GEMS_MARGIN = (110, 100)
OBJECTIVES_TOP = 118   # y normal del objetivo (igual a ui.objectives.TOP)

ITEM_EFFECTS = {
    "madera": {"vida": 0.20},
    "cera": {"consumo": 0.5, "duracion": 20.0},
    "aceite": {"velocidad": 1.5, "duracion": 12.0},
    "resina": {"regen": 0.9, "regen_tiempo": 8.0},
    "polvora": {"polvora_dps": 10.0, "duracion": 8.0},
    "hongo_azul": {"escudo": 0.25},
}

SLOT_KEYS = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_4: 3,
}



_KEY_RULES = [
    (r"\bW A S D\b", "[[W]] [[A]] [[S]] [[D]]"),
    (r"(?i)\bclick izquierdo\b", "[[CLICK IZQ.]]"),
    (r"(?i)\bclick derecho\b", "[[CLICK DER.]]"),
    (r"\bRUEDA\b", "[[RUEDA]]"),
    (r"\b(ESC|TAB|ESPACIO)\b", r"[[\1]]"),
    (r"\b(teclas?) (\d) (al?) (\d)\b", r"\1 [[\2]] \3 [[\4]]"),
    (r"\b(teclas?) (\d) y (\d)\b", r"\1 [[\2]] y [[\3]]"),
    (r"\b(tecla) (\d)\b", r"\1 [[\2]]"),
    (r"(?<![\w\[/])([EFQGOK])(?![\w\]])", r"[[\1]]"),
]


def mark_keys(pages):
    """Resalta las teclas de las paginas del tutorial como botones
    amarillos (el tutorial dibuja lo que va entre [[ ]])."""

    out = []

    for page in pages:

        if "[[" not in page:

            for pattern, repl in _KEY_RULES:
                page = re.sub(pattern, repl, page)

        out.append(page)

    return out


def is_skin_item(item_id):

    return item_id.startswith(skin_lib.SHOP_PREFIX)


# quien te mato: clase (o clave) -> nombre que se muestra en la esquina
KILLER_NAMES = {
    "Spider": "Araña",
    "Tijereta": RAZORWIG_NAME,
    "Aurantula": "Aurantula",
    "PinaBoss": "Piña Colosal",
    "TreeMiniBoss": "Stump King",
    "SlimeDuo": "The Gloom Twins",
    "GolemBoss": "Golem Colosal",
    "PinaBrava": "Piña Brava",
    "MiniPina": "Piña",
    "Enemy": "Piña",
    "Tronco": "Tronco",
    "Shot": "Tronco",
    "Mosquito": "Mosquito",
    "Hongun": "Hongun",
    "hongun": "Hongun",
    "Guardian": "Guardián",
    "GuardianShooter": "Guardián Tirador",
    "GuardianBolt": "Guardián Tirador",
    "Destello": "Destello",
    "Golem": "Golem",
    "trampa": "una trampa",
    "pinchos": "unos pinchos",
}


def killer_name(source):
    """Nombre de lo que te mato (source puede ser un objeto o una clave)."""

    if source is None:
        return None

    if isinstance(source, str):
        return KILLER_NAMES.get(source, source)

    for cls in type(source).__mro__:

        name = KILLER_NAMES.get(cls.__name__)

        if name is not None:
            return name

    return None


# resplandor de la luz del viejo: color (R, G, B) e intensidad (0 a 1)
ELDER_GLOW_COLOR = (255, 110, 20)
ELDER_GLOW_INTENSITY = 0.42
ELDER_TINT = (255, 206, 158)   # tono con el que tiñe lo que alumbra


class NewGame:

    # skuggas congeladas (ver world/sombra.py): una por cada muerte, se
    # acumulan hasta que se acaben las Skugga. Son listas por instancia
    # (se crean en __init__)
    shadows = None
    shadow_remains = None   # lista de skuggas rotas: sus restos se hunden

    def __init__(
        self,
        screen,
        player_name="Jugador",
        save_path=None,
        save_data=None,
        mode=None
    ):

        self.screen = screen
        self.player_name = player_name
        self.save_path = save_path
        self.save_data = save_data or {}

        self.mode = normalize_mode(self.save_data.get("mode", mode))
        self._loss_applied = False
        self._defeat_counted = False
        self.width, self.height = screen.get_size()
        self.achievement_toast = AchievementToast((self.width, self.height))
        self.shop_unlock_toast = ShopUnlockToast((self.width, self.height))

        # items de la tienda ya conseguidos (se guarda en la partida). Es
        # None en partidas viejas: la primera vez se llena sin avisar
        saved_unlocks = self.save_data.get("shop_unlocked")
        self._shop_unlocked = (
            set(saved_unlocks) if isinstance(saved_unlocks, list) else None
        )

        # prueba (F6): los golpes y bolas de fuego hacen 1000 de dano a los
        # enemigos y jefes
        self.debug_dano = False

        self.world_map = WorldMap()
        self.collision_map = CollisionMap()

        self.doors = DoorManager(
            self.save_data.get("broken_doors", []),
            self.save_data.get("final_door_slots"),
            damage=self.save_data.get("door_damage"),
        )

        if self.doors.final_door is not None:
            self.doors.final_door.game = self
        self.collision_map.doors = self.doors

        self.chests = ChestManager(self.save_data.get("chests", {}))

        self.discovered_enemies = set(
            self.save_data.get("enemies_seen", [])
        )

        # Recompensas de la enciclopedia que ya se cobraron (se guardan
        # para que no se puedan cobrar dos veces al reabrir la partida).
        self.claimed_enemies = set(
            self.save_data.get("enemies_claimed", [])
        )
        self.collision_map.obstacles.extend(self.chests.blocking_rects)

        self.arena = Arena((self.width, self.height), RIGHT_ARENA)
        self.arena_left = Arena((self.width, self.height), LEFT_ARENA)
        self._arenas_list = [self.arena, self.arena_left]

        self.crushers = CrusherBlocks(self.collision_map)

        for arena in self.arenas:
            arena.wave = max(
                1, int(self.save_data.get(arena.cfg.save_wave, 1))
            )

        # Stump King ya vencido (o partida que ya paso de la oleada 5)
        self.arena.mini_done = bool(
            self.save_data.get("stump_done", False)
            or self.arena.wave > 5
            or self.save_data.get("arena_completed", False))

        self.arena.duo_done = bool(
            self.save_data.get("duo_done", False)
            or self.arena.wave > 9
            or self.save_data.get("arena_completed", False))

        # gemelos ya vencidos: que igual aparezcan sus fichas
        if self.arena.duo_done:
            self.discovered_enemies.update(("grom", "vex"))

        self.minigame = None
        self.minigame_chest = None

        self.shopkeeper = Shopkeeper()

        # guerrero y viejo enano de la sala central del mapa 1 (world/npcs.py)
        self.npcs = make_npcs()

        # los items que rebotan contra los NPCs no pueden irse contra paredes
        set_item_walkable(lambda rect: self.collision_map.can_move(rect))

        # misiones de Tumbaldo, el viejo enano (world/quests.py)
        # (clave "quests_v2": las misiones de Emberbeard cambiaron por completo)
        self.quests = QuestBook(self.save_data.get("quests_v2"))

        # misiones de Ostragar, el guerrero (10, dificiles)
        self.quests_ostragar = make_ostragar_book(
            self.save_data.get("quests_ostragar")
        )

        # libro de misiones de cada NPC (clave del NPC -> libro)
        self.quest_books = {
            QUEST_NPC: self.quests,
            OSTRAGAR_KEY: self.quests_ostragar,
        }

        self.catalog = load_catalog()
        self.shop_prices = price_table(self.catalog)
        self.shop_gel_prices = gel_price_table(self.catalog)
        self.shop = None

        self.shop_cart = {}

        # inventario personalizado de la tienda (se guarda en la partida)
        self.shop_inventory = [
            entry if isinstance(entry, (list, tuple)) else None
            for entry in self.save_data.get("shop_inventory", [])
        ]

        spawn_x, spawn_y = get_spawn_point(
            self.collision_map,
            "cabana"
        )

        self.player = Player(spawn_x, spawn_y)

        spawn_center = self.player.rect.center

        saved_pos = None

        if "x" in self.save_data and "y" in self.save_data:

            try:
                saved_pos = (
                    int(self.save_data["x"]),
                    int(self.save_data["y"]),
                )
            except (TypeError, ValueError):
                saved_pos = None

            if saved_pos is not None:

                self.player.rect.center = saved_pos

                self.player.image_rect.midbottom = (
                    self.player.rect.centerx,
                    self.player.rect.bottom + 3,
                )

        if self.save_data.get("current_map") != "mapa2":
            self._unstick_player(spawn_center)

        self.camera = Camera(
            self.width,
            self.height,
            self.collision_map.world_width,
            self.collision_map.world_height,
        )

        self.current_map = "mapa1"
        self.map_switch = MapSwitcher()

        # zoom normal del juego; en el mapa 2, al terminar la intro, se abre
        # la vista (ver _update_map_zoom y world/map2_intro.py)
        self.base_zoom = self.camera.zoom
        self._zoom_fx = None
        self._zoom_fade_surf = None

        self.camera.update(self.player)

        self.light = PlayerLight(
            (self.width, self.height),
            darkness_alpha=DARKNESS_ALPHA
        )

        self.fx = FxManager()
        self.use_anims = UseAnimManager()
        self.held_item = HeldItemRenderer()
        self._intro_pending = False

        # escena del monstruo del ojo (mapa 2, despues del comic final)
        self.map2_scene = None
        self._eye_monster = None

        # final del combate de entrada: el monstruo habla, salen las
        # Aurantulas y se va (ver Map2Finale). Se hace una sola vez.
        self.map2_finale = None
        self.map2_finale_done = bool(self.save_data.get("map2_finale", False))
        self._finale_wait = 0.0

        # rescate: cuando vienen muchas Aurantulas aparece un tipo, ilumina la
        # sala y las espanta (ver ui/map2_rescue.py). Una sola vez por partida.
        self.map2_rescue = None
        self.map2_rescue_done = bool(self.save_data.get("map2_rescue", False))

        # punto de control de la pelea (si se murio o se salio en medio)
        self.map2_fight_cp = self.save_data.get("map2_fight_cp") or None

        # un punto de control viejo que quedo en el archivo no vale si ya
        # pasaste el rescate o si la partida esta fuera del mapa 2
        if self.map2_fight_cp and (
            self.map2_rescue_done
            or self.save_data.get("current_map") != "mapa2"
        ):
            self.map2_fight_cp = None
        self._fight_restart_pending = bool(
            self.map2_fight_cp
            and not self.map2_rescue_done
            and self.save_data.get("current_map") == "mapa2"
        )

        # despues del rescate el Farolero se queda en su lugar: ilumina y cura
        # su cuarto para siempre y vende cosas (ver FaroleroNPC)
        self.farolero = FaroleroNPC(self) if self.map2_rescue_done else None

        # la puerta de la pared derecha (cerrada hasta que entra el Farolero)
        # y la tiendita (mesita, alfombra, estante) que aparece cuando se queda
        self.map2_door = RescueDoor(broken=self.map2_rescue_done)
        self.shop_decor = ShopDecor(shown=self.map2_rescue_done)
        self._shop_vendor = "escupin"    # quien atiende la tienda abierta

        # Cenizo flotando al lado del jugador (tutorial y escena del mapa 2)
        self.cenizo = CenizoFollower()

        # el techo de tu casa: aparece apenas sales por la puerta
        # (imagen en assets/maps/region_01/techo_cabana.png, ver world/techo.py)
        self.roof = HomeRoof()

        # cuantas veces le intentaste pegar a cada NPC (sube la dureza de
        # lo que te dicen; ver NPC_GUARD_LINES en ui/npc_dialog.py)
        self._npc_provoked = {}
        self._cenizo_hold = False      # Cenizo se queda mientras habla (ver cenizo_agradece)
        self.intro_t = None

        # transicion comic -> mapa: la interfaz aparece con fundido
        self.cine_ui_alpha = 1.0
        self.cine_player_boost = 0.0
        self._cine_base = None
        self._cine_top = None

        self.hud = Hud((self.width, self.height))

        self.pause_menu = PauseMenu(self.screen)
        self.pause_settings = None
        self.enemy_encyclopedia = None
        self.pause_skins = None
        self.pause_achievements = None
        self.pause_view = None
        self.debug_quest_menu = None

        # pantalla grande de inventario (tecla Recoger sin nada cerca)
        self.inventory_panel = None

        self.effects_bar = EffectsBar((self.width, self.height))
        self.effects_bar.set_alert_image(self.arena.mosquito_art.warning)

        self.tutorial = None

        self.zone_tracker = ZoneTracker()
        self._approach_current = None
        self.zone_banner = ZoneBanner((self.width, self.height))

        # cartel de mision en curso (arriba a la derecha, bajo el objetivo)
        self.quest_banner = QuestBanner((self.width, self.height))

        self.items_picked = 0

        # golpes que recibio el jugador (para el logro "Intocable")
        self.hits_taken = 0

        saved_stats = self.save_data.get("stats", {})

        self.stats = {
            "items_used": 0,
            "chests_opened": 0,
            "purchases": 0,
            "fireballs": 0,
            "kills": 0,
            "slimes": 0,
        }

        if isinstance(saved_stats, dict):

            for key in self.stats:
                self.stats[key] = int(saved_stats.get(key, 0))

        self.zones_seen = set(self.save_data.get("zones_seen", []))

        # cuantas veces usaste cada objeto (misiones de "usar")
        _uc = self.save_data.get("use_counts", {})
        self.use_counts = (
            {str(k): int(v) for k, v in _uc.items()}
            if isinstance(_uc, dict) else {}
        )

        hero_name.set_name(self.save_data.get("hero_name", ""))
        self.phosk_met = bool(self.save_data.get("phosk_met"))

        objective_list = self._build_objectives()

        self._objective_saved = self.save_data.get("objective_index")

        # Las partidas viejas contaban los objetivos sin los pasos nuevos
        # del tutorial: se pasa el numero viejo al que le corresponde ahora.
        saved_version = self.save_data.get("objective_version", 1)

        if (
            self._objective_saved is not None
            and saved_version < 2
            and "tuto_seen" not in self.save_data
        ):

            old = int(self._objective_saved)

            self._objective_saved = (
                OLD_OBJECTIVE_MAP.get(old, 10 ** 6)
                if old <= max(OLD_OBJECTIVE_MAP)
                else 10 ** 6
            )

        # version 2 -> 3: se corren los numeros por los pasos nuevos
        if saved_version < 3:

            if self._objective_saved is not None:
                self._objective_saved = v2_to_v3(self._objective_saved)

        # version 3 -> 4: ya no existe el paso de la antorcha
        if saved_version < 4:

            if self._objective_saved is not None:
                self._objective_saved = v3_to_v4(self._objective_saved)

        # version 4 -> 5: ya no existe el paso de las casillas
        if saved_version < 5:

            if self._objective_saved is not None:
                self._objective_saved = v4_to_v5(self._objective_saved)

        if not self.save_data:
            start = 0
        elif self._objective_saved is not None:
            start = int(self._objective_saved)
        else:
            start = None

        if start is not None and start < len(objective_list):

            self.objectives = Objectives(
                (self.width, self.height),
                objective_list,
                start,
                minimized=bool(
                    self.save_data.get("objectives_minimized", False)
                ),
            )

        else:

            self.objectives = None

        # guia: flechas, lista de botones a probar y explicaciones
        # que frenan el juego al empezar cada paso
        self.guide = Guide()
        self.tuto_flags = set()
        self._tuto_last = None

        saved_seen = self.save_data.get("tuto_seen")

        if saved_seen is not None:
            self.tuto_seen = {int(i) for i in saved_seen}

            if saved_version < 3:
                self.tuto_seen = {v2_to_v3(i) for i in self.tuto_seen}

            if saved_version < 4:
                self.tuto_seen = {
                    v3_to_v4(i) for i in self.tuto_seen
                    if i != V3_ANTORCHA
                }

            if saved_version < 5:
                self.tuto_seen = {
                    v4_to_v5(i) for i in self.tuto_seen
                    if i != V4_CASILLAS
                }
        elif self.save_data:
            self.tuto_seen = set(range(min(start or 0, 200) + 1))
        else:
            self.tuto_seen = set()

        if not self.save_data and objective_list:

            self.tuto_seen.add(0)

            if tutorial_hints():

                self.tutorial = Tutorial(
                    (self.width, self.height),
                    pages=mark_keys(objective_list[0]["tuto"]),
                    can_skip=True
                )

        self.coins = int(self.save_data.get("coins", 0))

        # moneda de gelea (la fabrica la maquina, la gasta el yunque)
        self.gel_coins = int(self.save_data.get("gel_coins", 0))

        self.gems = int(self.save_data.get("gems", 0))

        # la entrada epica del jefe se muestra completa solo la primera vez
        self.boss_intro_seen = bool(
            self.save_data.get("boss_intro_seen", False)
        )

        self.boss2_intro_seen = bool(
            self.save_data.get("boss2_intro_seen", False)
        )

        # la charla con el vendedor rojo se ve completa solo la primera vez
        self.shop_intro_seen = bool(
            self.save_data.get("shop_intro_seen", False)
        )

        # Escupin se sorprende una sola vez si te ve con una skin roja
        self.shop_red_seen = bool(
            self.save_data.get("shop_red_seen", False)
        )

        # otras reacciones de Escupin (una vez cada una) y visitas
        self.shop_said = set(self.save_data.get("shop_said", []))
        self.shop_visits = int(self.save_data.get("shop_visits", 0))

        self.gems_green = int(self.save_data.get("gems_green", 0))

        # pantallas de habilidad nueva (vela, antorcha y dash), una sola vez
        self.vela_skills_seen = bool(
            self.save_data.get("vela_skills_seen", False)
        )
        self.torch_skills_seen = bool(
            self.save_data.get("torch_skills_seen", False)
        )
        # el dash lo da la primera gema de Orkun
        self.dash_unlocked = bool(
            self.save_data.get("dash_unlocked", False)
        )
        # el golpe cargado lo da la gema de Stonun
        self.charge_unlocked = bool(
            self.save_data.get("charge_unlocked", False)
        )
        self.charge = ChargeAttack()
        music.duck = 1.0
        self.ability_screen = None
        self._ability_wait = None
        self._ability_kind = None

        self.sombras = int(self.save_data.get("sombras", SHADOWS_START))
        self.stump_visits = int(self.save_data.get("stump_visits", 0))
        self.duo_visits = int(self.save_data.get("duo_charlas", 0))

        # mochila: UN casillero extra que solo se ve y se usa dentro de la
        # pantalla de inventario (ui/inventory_panel.py). [item_id, cantidad]
        # o None. Lo que guarda se conserva al perder (no entra en la sombra).
        self.backpack = self._load_backpack(self.save_data.get("mochila"))

        # usos ya gastados de la ganzua que se esta usando (dura varios usos)
        self.ganzua_uses = int(self.save_data.get("ganzua_uses", 0))


        self.has_match = bool(self.save_data.get("has_match", False))

        # True mientras el jugador usa el primer fosforo (ver
        # FIRST_MATCH_BURN_MULT). Solo cuenta si todavia es un fosforo.
        self.first_match = bool(
            self.save_data.get("first_match", False)
        ) and self.has_match

        self.vida = max(
            0.0,
            min(1.0, float(self.save_data.get("vida", 1.0)))
        )

        self.escudo = max(
            0.0,
            min(1.0, float(self.save_data.get("escudo", 0.0)))
        )

        self.light_type = self.save_data.get("light", "fosforo")

        if self.light_type not in LIGHTS:
            self.light_type = "fosforo"

        self.base_burn = 1.0

        self.melee = Melee()

        self.attack_mode = "golpe"
        self.fireballs = []
        self.fire_bursts = []
        self.fire_cooldown = 0.0
        self.fire_combo = 0
        self.fire_combo_timer = 0.0
        self._fire_hold = False
        self.attack_buffer = InputBuffer(ATTACK_BUFFER)
        self.click_guard = ClickGuard()
        self.aim_arrow = AimArrow()

        self.flash_t = 0.0
        self.flash_pos = (0.0, 0.0)
        self._flash_surf = None
        self._flash_surf_color = None

        for arena in self.arenas:

            arena.completed = bool(
                self.save_data.get(arena.cfg.save_done, False)
            )

            arena.restore_completed(self)

        self.fury_timer = 0.0
        self.fury_left = 0.0

        self.light_drops = []

        if self.has_match:
            self.equip_match(self.light_type)
        else:
            start_match = StartBox(*MATCH_POS)
            self.light_drops.append(start_match)


        self.item_defs = load_item_defs()

        saved_inv = self.save_data.get("inventory", [])

        for i in range(self.hud.TOTAL_SLOTS):

            if i >= len(saved_inv):
                break

            entry = saved_inv[i]

            if entry is None:
                continue

            if isinstance(entry, (list, tuple)) and len(entry) == 2:
                item_id, count = entry[0], int(entry[1])
            else:
                item_id, count = entry, 1

            if item_id in COIN_VALUES and count > 0:

                self.coins += COIN_VALUES[item_id] * count
                continue

            if item_id in LIGHTS and count > 0:

                for _ in range(count):

                    px, py = self.player.rect.center

                    self.light_drops.append(
                        LightItem(
                            item_id,
                            px + random.randint(-12, 12),
                            py
                        )
                    )

                continue

            if item_id in self.item_defs and count > 0:

                dest = i

                # las pociones solo van a sus marcos y nada mas cae ahi
                if self._is_potion(item_id) != self.hud.is_potion_slot(i):

                    dest = self._free_slot_for(item_id)

                    if dest is None:
                        continue

                self.hud.items[dest] = item_id
                self.hud.counts[dest] = min(
                    count,
                    self._max_stack(item_id)
                )

        self.collected = set(
            self.save_data.get("collected", [])
        )

        self.item_seed = self.save_data.get(
            "item_seed",
            random.randint(0, 10 ** 9)
        )

        self.world_items = make_spawn_items(
            load_spawn_zones(),
            self.item_defs,
            self.collision_map,
            self.item_seed,
            self.collected
        )

        # items que se soltaron al morir: quedan guardados en el mapa
        self._death_dropped = False
        self._force_home = False
        self.finished = bool(self.save_data.get("finished", False))
        self.pending_drops = {}

        for entry in self.save_data.get("death_drops", []):

            if isinstance(entry, dict):
                self.pending_drops.setdefault(
                    entry.get("map", "mapa1"), []
                ).append(entry)

        # tu sombra congelada (lo que llevabas cuando moriste)
        self.shadows = []
        self.shadow_remains = []

        for data in self.save_data.get("sombras_mundo") or []:
            sh = Sombra.from_save(data)
            if sh is not None:
                self.shadows.append(sh)

        # partidas viejas: guardaban una sola sombra
        if not self.shadows:
            sh = Sombra.from_save(self.save_data.get("sombra"))
            if sh is not None:
                self.shadows.append(sh)

        drop_items, drop_lights = self.materialize_drops("mapa1")

        self.world_items.extend(drop_items)
        self.light_drops.extend(drop_lights)

        if self.save_data.get("current_map") == "mapa2":

            enter_map(self, "mapa2", saved_pos)

        print(
            f"[items] {len(self.item_defs)} tipos de item, "
            f"{len(self.world_items)} objetos en el mapa"
        )

        self.placeables = PlaceableManager(
            self.save_data.get("placeables", [])
        )

        # mejoras de la antorcha (yunque): duran toda la partida
        self.anvil = yunque.AnvilState(self.save_data.get("yunque"))

        self.debug_items = False

        # F2: oculta/muestra la flecha de punteria que sale al lado del
        # jugador (ui/aim_arrow.py)
        self.hide_aim_arrow = False
        self._font_cache = {}

        self.speed_timer = 0.0
        self.burn_factor = 1.0
        self.burn_timer = 0.0

        self.speed_total = 1.0
        self.burn_total = 1.0
        self.polvora_total = 1.0
        self.regen_total = 1.0

        self.polvora_timer = 0.0
        self.polvora_dps = 0.0
        self._polvora_acc = 0.0

        self.regen_left = 0.0
        self.regen_rate = 0.0

        # veneno de la Aurantula
        self.poison_timer = 0.0
        self.poison_total = 1.0
        self.poison_tick = 0.0
        self.poison_source = None

        self.repel_timer = 0.0
        self.repel_total = 1.0

        # escudo amarillo (hongo amarillo): invulnerable mientras dura
        self.yshield_timer = 0.0
        self.yshield_total = 1.0
        self.yshield_flash = 0.0

        self.magnet_timer = 0.0
        self.magnet_total = 1.0

        self.magnet_mode = False
        self._magnet_imgs = None

        self.dungeon_map = DungeonMapView()
        self._map_hold = False

        self.sphere_timer = 0.0
        self.sphere_total = 1.0
        self.sphere_mult = 1.0

        # pociones
        self.oil_mult = 1.0

        self.ascua_timer = 0.0
        self.ascua_total = 1.0
        self.ascua_life = POTION_ASCUA_LIFE

        self.invis_timer = 0.0
        self.invis_total = 1.0

        self.pspeed_timer = 0.0
        self.pspeed_total = 1.0
        self.pspeed_mult = 1.0
        self.pspeed_burn = 1.0

        self.ira_timer = 0.0
        self.ira_total = 1.0
        self.ira_mult = 1.5

        self.coin_gain = 0
        self.coin_gain_timer = 0.0

        self._light_radius_px = self._light_radius()


        self.melee.set_light(self.light_type)

        self.dummies = []

        self.slimes = SlimeManager()

        # gelatinas elasticas en vuelo (las tira el jugador)
        self.elastic_shots = []

        # arañas: solo existen en el mapa 2 (no van en ninguna oleada)
        self.spiders = SpiderManager()
        self.spiders.peace = bool(getattr(self, "map2_rescue_done", False))
        self.web_slow = 1.0

        # mision 10 "La caja del mago": caja, Razorwigs y papel
        # (world/tijeretas.py). `caja_mago_pelea` la lee Tumbaldo.
        self.caja_mago_pelea = False
        self.tijeretas = TijeretaManager(self.save_data.get("caja_mago"))

        # mision "El Cereo verde" (world/ysmar.py)
        self.ysmar = Ysmar()
        self.ysmar_scene = YsmarScene()
        self.ysmar_clear = False
        self.ysmar_met = bool(self.save_data.get("ysmar_met", False))
        self.ysmar_cine = BossCinematic()
        self.ysmar_cine.glow_color = (60, 220, 110)
        self._ysmar_prev = None

        # mision 11 "El reloj de cera": reloj + 4 velas en la sala central
        # (world/reloj_cera.py). Aparece al cobrar la mision 10 y se puede
        # usar al aceptar la 11.
        self.reloj = RelojCera(self.save_data.get("reloj_cera"))
        self.reloj.attach(self.collision_map, self.show_message)
        self.reloj.on_solved = self._reloj_resuelto

        self.last_heal = 0.0

        self.debug_combat = False

        self.message = ""
        self.message_color = None
        self.message_timer = 0.0

        self.no_light_timer = None
        self.flames_lost = 0           # golpes de jefe en esta pelea

        self.selected_slot = "equipped"

        # arrastre de items entre casilleros (click izquierdo mantenido)
        self._slot_drag = None

        # tecla de soltar mantenida: suelta de a 1, cada 2 items mas rapido
        self._drop_hold = None

        self.emote_wheel = EmoteWheel(self.screen)
        self.state = "playing"

        self.fade_alpha = 0
        self.lost_timer = 0

        # muerte: reloj de la secuencia, quien te mato y cuantos faltaban
        self._death_t = None
        self._killer = None
        self._death_cause = None
        self._death_left = None

        self._flicker_time = 0.0

        self._gem_icon = None
        self._gem_green_icon = None
        self._sombra_icon = None

        ui_dir = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "maps"
            / "ui"
        )

        def _lost_img(name):
            return pygame.transform.smoothscale(
                pygame.image.load(str(ui_dir / name)).convert(),
                (self.width, self.height)
            )

        self.pantalla_perdiste = _lost_img("pantalla_perdiste.png")
        self.pantalla_perdiste_normal = _lost_img("pantalla_perdiste2.png")

        self.fade_overlay = pygame.Surface(
            (self.width, self.height)
        )

        self.fade_overlay.fill((0, 0, 0))


    def _unstick_player(self, fallback_center, max_radius=120):

        rect = self.player.rect

        if self.collision_map.can_move(rect):
            return

        origin = rect.center

        for radius in range(1, max_radius + 1):

            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):

                    if max(abs(dx), abs(dy)) != radius:
                        continue

                    test = rect.copy()
                    test.center = (origin[0] + dx, origin[1] + dy)

                    if self.collision_map.can_move(test):

                        rect.center = test.center

                        self.player.image_rect.midbottom = (
                            rect.centerx,
                            rect.bottom + 3,
                        )

                        return

        self.player.rect.center = fallback_center

        self.player.image_rect.midbottom = (
            self.player.rect.centerx,
            self.player.rect.bottom + 3,
        )

    def _font(self, size):

        font = self._font_cache.get(size)

        if font is None:
            font = load_font(size)
            self._font_cache[size] = font

        return font


    def take_damage(self, amount, common=False, source=None):

        if amount <= 0:
            return

        # sin luz ya estas en la cuenta regresiva: nada te hace daño ni suena
        if not self.has_match:
            return

        # yunque "Resistencia": menos daño de enemigos comunes
        if common:
            amount *= yunque.damage_mult(self)

        # escudo amarillo: el golpe no hace nada
        if self.yshield_timer > 0:

            self.yshield_flash = 0.3

            self.fx.yshield_block(
                *self.player.rect.center,
                random.uniform(0, math.tau)
            )

            return

        audio.play("hurt")

        self.hits_taken += 1

        self.fx.player_hurt(*self.player.rect.center)

        absorbed = min(self.escudo, amount)

        self.escudo -= absorbed
        self.vida -= amount - absorbed

        if self.escudo < 1e-6:
            self.escudo = 0.0

        # el golpe que apaga la luz es el que te mata
        if self.vida <= 0:
            self._killer = killer_name(source)

        # los jefes ademas te quitan un fueguito (ui/flames.py)
        if type(source).__name__ in flames.FLAME_SOURCES:
            self._lose_flame(source)

    def _lose_flame(self, source):

        self.player.invuln_timer = max(
            self.player.invuln_timer, flames.FLAME_INVULN
        )

        if flames.lose(self) > 0:
            return

        # sin fueguitos: mueres de una, aunque te quede luz
        self._killer = killer_name(source)
        self.no_light_timer = 0.0
        self.state = "dying"
        self.fade_alpha = 0
        self.flash_t = 0.0


    def _first_match_mult(self):
        """Cuanto gasta el primer fosforo respecto de uno normal."""

        if self.first_match and self.light_type == "fosforo":
            return FIRST_MATCH_BURN_MULT

        return 1.0

    def equip_match(self, kind=None, life=None):

        left = getattr(self, "no_light_timer", None)

        if left is not None and 0 < left < 2.0:
            achievements.unlock("ultimo_segundo")

        if kind in LIGHTS:
            self.light_type = kind

        if life is not None:
            self.vida = max(
                0.0,
                min(1.0, float(life))
            )

        self.base_burn = light_stats(
            self.light_type
        )["consumo"]

        self.has_match = True

        if (
            (self.light_type == "vela" and not self.vela_skills_seen)
            or (self.light_type == "antorcha" and not self.torch_skills_seen)
        ):
            # un instante para que se vea que la agarraste
            self._ability_wait = 0.6
            self._ability_kind = self.light_type

        # consejo en el momento justo: recien consiguio la antorcha
        if (
            self.light_type == "antorcha"
            and self.stats.get("fireballs", 0) == 0
        ):
            self.show_message(
                f"Antorcha: presiona {controls.label('attack_mode')} para "
                "cambiar entre golpe y bola de fuego"
            )

        self.hud.equip(
            self.light_type
        )

        self.player.set_torch(
            True,
            self.light_type
        )

        self.melee.set_light(
            self.light_type
        )

        self.attack_mode = "golpe"
        self.fire_combo = 0

        self._reset_fury()

    def _reset_fury(self):

        self.fury_left = 0.0

        self.fury_timer = light_stats(
            self.light_type
        ).get(
            "furia_cada",
            0
        )

        self.melee.set_fury(1.0)

    def _update_fury(self, dt):

        if not self.has_match:

            if self.fury_left > 0 or self.melee.fury:
                self._reset_fury()

            return

        stats = light_stats(
            self.light_type
        )

        every = stats.get(
            "furia_cada",
            0
        )

        length = stats.get(
            "furia_duracion",
            0
        )

        if every <= 0 or length <= 0:
            return

        if self.fury_left > 0:

            self.fury_left -= dt

            if self.fury_left <= 0:

                self.fury_left = 0.0
                self.fury_timer = every

                self.melee.set_fury(
                    1.0
                )

        else:

            self.fury_timer -= dt

            if self.fury_timer <= 0:

                self.fury_left = length

                self.melee.set_fury(
                    stats.get(
                        "furia_velocidad",
                        1.0
                    )
                )

    def _light_radius(self):

        radius = light_stats(
            self.light_type
        )["radio"]

        # yunque "Llama amplia" (solo antorcha)
        radius = yunque.light_radius(self, radius)

        if self.sphere_timer > 0:
            radius *= self.sphere_mult

        return radius

    def _nearest_light_drop(self):

        near = [
            d
            for d in self.light_drops
            if d.is_near(self.player)
        ]

        if not near:
            return None

        px, py = self.player.rect.center

        return min(
            near,
            key=lambda d:
                pygame.Vector2(
                    d.rect.center
                ).distance_to(
                    (px, py)
                )
        )

    def _drop_match(self):

        self.first_match = False

        x, y = self.player.rect.center

        # igual que los items (_toss_item): sale de la mano en arco, gira,
        # hace sombra, rebota si choca con un NPC y al caer da saltitos
        lx, ly = self._drop_landing(16)

        light = set_expiry(
            LightItem(
                self.light_type,
                lx,
                ly,
                life=self.vida
            )
        )

        light.start_fly(
            (x, y - 4), (lx, ly),
            height=13.0, duration=0.40, toss=True,
        )

        self.light_drops.append(light)

        audio.play("drop", 0.6)

        self.has_match = False

        self.hud.equip(None)

        self.player.set_torch(False)

    def _trash_light(self):
        """Tira la luz equipada al tacho: desaparece, no queda en el piso."""

        self.first_match = False

        self.has_match = False

        self.hud.equip(None)

        self.player.set_torch(False)

    # ---- veneno ----------------------------------------------------------
    def apply_poison(self, duration, source=None):
        """Envenena: cada POISON_TICK segundos te saca POISON_DAMAGE de vida.
        Las mordidas suman tiempo. El escudo amarillo lo bloquea."""

        if not self.has_match or self.yshield_timer > 0:
            return

        first = self.poison_timer <= 0

        self.poison_timer = min(POISON_MAX, self.poison_timer + duration)
        self.poison_total = max(
            self.poison_total if not first else 0.0, self.poison_timer
        )

        self.poison_source = source if source is not None else "Aurantula"

        if first:

            self.poison_tick = 0.0

            audio.play("poison_start")

            self.show_message(
                "¡Veneno! Te drena la luz: curate con un item de vida"
            )

    def cure_poison(self):

        self.poison_timer = 0.0
        self.poison_total = 1.0
        self.poison_tick = 0.0

    def _update_poison(self, dt):

        if self.poison_timer <= 0:
            return

        if not self.has_match:

            self.cure_poison()

            return

        if self.cinematic_lock():
            return

        self.poison_timer = max(0.0, self.poison_timer - dt)

        self.poison_tick += dt

        while self.poison_tick >= POISON_TICK:

            self.poison_tick -= POISON_TICK

            self.vida -= POISON_DAMAGE

            self.fx.potion_burst(*self.player.rect.center, (90, 190, 70))

            audio.play("poison_tick", jitter=0.1)

            # el veneno SI mata: el pulso que apaga la luz es el que te mata
            if self.vida <= 0:

                self._killer = killer_name(self.poison_source)

                break

        if self.poison_timer <= 0:
            self.cure_poison()

    def _burn_out(self):

        # Poción de ascua: la luz se reenciende sola y la poción se gasta
        if self.ascua_timer > 0 and self.has_match:

            self.ascua_timer = 0.0
            self.vida = max(0.01, float(self.ascua_life))
            self._killer = None

            self.cure_poison()

            self.regen_left = 0.0

            self._potion_fx((255, 110, 60))

            self.show_message("¡Ascua! Tu luz se reencendió")

            return

        audio.play("light_out")

        self.cure_poison()

        self.first_match = False

        self.vida = 0.0

        self.base_burn = 1.0

        self.regen_left = 0.0

        self.has_match = False

        self.hud.equip(None)

        self.player.set_torch(False)

        self._reset_fury()


    TUTO_KEYS = {
        pygame.K_w: "w",
        pygame.K_a: "a",
        pygame.K_s: "s",
        pygame.K_d: "d",
        pygame.K_1: "slotkey",
        pygame.K_2: "slotkey",
        pygame.K_3: "slotkey",
        pygame.K_4: "slotkey",
        pygame.K_7: "k5",
        pygame.K_ESCAPE: "esc",
        pygame.K_TAB: "tab",
    }

    def _record_tuto_input(self, event):

        if self.state != "playing" or self.objectives is None:
            return

        if event.type == pygame.KEYDOWN:

            action = controls.action_for(event.key)

            if action in ("up", "down", "left", "right"):
                name = {
                    "up": "w",
                    "down": "s",
                    "left": "a",
                    "right": "d",
                }[action]

            elif action in ("potion1", "potion2"):
                name = "potkey"

            elif action in SLOT_ACTIONS:
                name = "slotkey"

            elif action == "equipped":
                name = "k5"

            elif event.key in (
                pygame.K_ESCAPE,
                pygame.K_TAB
            ):
                name = self.TUTO_KEYS.get(event.key)

            else:
                name = None

            if name:
                self.tuto_flags.add(name)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            self.tuto_flags.add("click_l")

        elif event.type == pygame.MOUSEWHEEL and event.y != 0:

            self.tuto_flags.add("wheel")

    def _skip_tutorial(self):

        self.tutorial = None
        self.objectives = None
        self._objective_saved = 10 ** 6
        self.tuto_flags = set()

        self.tuto_seen = set(range(200))

        self.show_message("Tutorial sacado")

        self._save()

    def _quest_banner_top(self):
        """Altura del cartel de mision: justo debajo del de objetivo (o su
        botoncito si esta minimizado). Sin objetivo, arriba del todo."""

        obj = self.objectives

        top = OBJECTIVES_TOP

        if obj is None or obj.finished or not obj.started:
            return top

        try:
            panel_h = obj.panels[obj.index][0].get_height()
        except (IndexError, AttributeError):
            return top

        # abierto: el panel y la linea de "K: sacar tutorial" de abajo
        open_bottom = obj.top + panel_h + 30

        # minimizado: solo el botoncito
        pill_bottom = obj.top + 32 + 10

        ease = 1 - (1 - obj.min_t) ** 3

        return round(open_bottom + (pill_bottom - open_bottom) * ease)

    def _tick_objectives(self, dt):
        """Avanza los objetivos y abre el tutorial del paso nuevo.

        Tambien se llama con el menu de zona abierto (con escape / sin
        escape): si no, el objetivo "entrar a una zona de combate" no
        arranca a tiempo y su explicacion nunca se muestra.
        """

        if self.objectives is None:
            return

        self.objectives.update(
            dt,
            self
        )

        if self.objectives.skip_requested:

            self._skip_tutorial()

        else:

            self._tuto_step_check()

            self.guide.update(dt)

        if self.objectives is not None and self.objectives.finished:

            self._objective_saved = 10 ** 6

            self.objectives = None

    def _tuto_step_check(self):

        obj = self.objectives

        if obj is None or not obj.started:
            return

        idx = obj.index

        if idx != self._tuto_last:

            self._tuto_last = idx
            self.tuto_flags = set()

        if idx >= len(obj.objectives) or idx in self.tuto_seen:
            return

        pages = obj.objectives[idx].get("tuto")

        # sin paginas o con las ayudas apagadas: nada que mostrar
        if not pages or not tutorial_hints():

            self.tuto_seen.add(idx)

            return

        # hay otro dialogo abierto (ej. el vendedor): se espera y se
        # reintenta en el proximo cuadro. Antes el paso se marcaba como
        # visto igual y la explicacion se perdia para siempre.
        if self.tutorial is not None:
            return

        self.tuto_seen.add(idx)

        self.tutorial = Tutorial(
            (self.width, self.height), pages=mark_keys(pages),
            can_skip=True
        )

    def _draw_guidance(self):

        obj = self.objectives

        if (
            obj is None or obj.finished or not obj.started
            or obj.index >= len(obj.objectives)
            or self.tutorial is not None
            or self.shop is not None
            or self.minigame is not None
            or self.pause_view is not None
        ):
            return

        step = obj.objectives[obj.index]

        if obj.phase == "done":
            return

        checks = step.get("checks")

        if checks is not None:
            # si se ve el contador de segundos y "Rendirse" (arriba al
            # centro), la lista baja para no taparlos
            top = 128 if self.no_light_timer is not None else 14

            self.guide.draw_checklist(self.screen, checks(self), top=top)

        target_fn = step.get("target")

        if (
            target_fn is None
            or getattr(self, "current_map", "mapa1") != "mapa1"
        ):
            return

        target = target_fn(self)

        if target is not None:

            self.guide.draw_arrow(
                self.screen, self.camera, self.player.rect, target
            )

    def count_stat(self, name, amount=1):

        self.stats[name] = self.stats.get(name, 0) + amount

        # misiones de Tumbaldo: avisa cuando una queda lista
        for book in getattr(self, "quest_books", {}).values():
            book.check_ready(self)

    def _build_objectives(self):

        def in_combat(g):

            return any(
                a.state in (a.WAVE, a.CLEAR, a.COLLECT)
                or a.wave >= 2
                or a.completed
                for a in g.arenas
            )

        def flag(name):

            return lambda g: name in g.tuto_flags

        def checks_done(checks):

            return lambda g: all(ok for _, ok in checks(g))

        def zone_center(zone_id):

            for zone in ZONES:
                if zone.id == zone_id:
                    return zone.rect.center

            return None

        def door_point(door_id):

            for entry in DOOR_LAYOUT:
                if entry[0] == door_id:
                    return (entry[3], entry[4])

            return None

        def nearest(g, points):

            points = [p for p in points if p is not None]

            if not points:
                return None

            px, py = g.player.rect.center

            return min(
                points,
                key=lambda p: (p[0] - px) ** 2 + (p[1] - py) ** 2
            )

        def item_points(g, coins):

            return [
                it.rect.center
                for it in g.world_items
                if str(getattr(it, "item_id", "")).startswith("moneda")
                == coins
                and getattr(it, "fly", None) is None
            ]

        def light_point(g):

            return nearest(
                g, [d.rect.center for d in g.light_drops]
            ) or MATCH_POS

        def hotbar_empty(g):

            return all(i is None for i in g.hud.items)

        def move_checks(g):

            return [
                ("W  (arriba)", "w" in g.tuto_flags),
                ("A  (izquierda)", "a" in g.tuto_flags),
                ("S  (abajo)", "s" in g.tuto_flags),
                ("D  (derecha)", "d" in g.tuto_flags),
            ]

        def attack_checks(g):

            return [
                ("Click izquierdo", "click_l" in g.tuto_flags),
            ]

        def use_checks(g):

            return [
                ("Mantén click izq. sobre un casillero (ver qué hace)",
                 "inspected" in g.tuto_flags),
                ("Usar un objeto (F o click derecho)",
                 "used" in g.tuto_flags),
                ("Soltar un objeto (Q)", "dropped" in g.tuto_flags),
            ]

        def help_checks(g):

            return [
                ("ESC: pausa (vuelve con ESC)", "esc" in g.tuto_flags),
                ("TAB: ocultar el objetivo", "tab" in g.tuto_flags),
            ]

        def dance_checks(g):

            return [
                ("Abrir la rueda de bailes (B)", "emote_open" in g.tuto_flags),
                ("Hacer el Six Seven", "six_seven" in g.tuto_flags),
            ]

        objectives = [

            {
                "text": (
                    "Está oscuro: busca la cajita que brilla sobre la mesa (la "
                    "flecha te la indica) y presiona E para sacar el fósforo. Si en "
                    f"{int(NO_LIGHT_COUNTDOWN)} segundos no tienes luz, pierdes."
                ),
                "tuto": [
                    "¡Bienvenido a Keep It Lit! Tu luz es tu vida: la barra naranja de abajo. Se gasta con el tiempo y, si se apaga, pierdes.",
                    "Está oscuro. Una flecha naranja te guiará. Muévete con W A S D hasta la cajita que brilla sobre la mesa y presiona E para sacar el fósforo. Tienes 10 segundos sin luz antes de perder.",
                ],
                "target": light_point,
                "done": lambda g: g.has_match,
            },
            {
                "text": "Prueba a moverte con las cuatro teclas: W, A, S y D.",
                "tuto": [
                    "¡Ya tienes luz! Ahora vamos a practicar. MOVERTE: prueba las cuatro teclas W A S D, una por una. La lista de arriba se marca sola.",
                ],
                "checks": move_checks,
                "done": checks_done(move_checks),
            },
            {
                "text": (
                    "Prueba a atacar con click izquierdo. "
                    "Cada golpe gasta un poco de luz."
                ),
                "tuto": [
                    "ATACAR: click izquierdo. Cada golpe gasta un poco de luz, así que no ataques de más. Pruébalo.",
                ],
                "checks": attack_checks,
                "done": checks_done(attack_checks),
            },
            {
                "text": (
                    "Agarra un objeto del piso con E (madera o "
                    "aceite): sirven para que tu luz no se apague."
                ),
                "tuto": [
                    "AGARRAR: acércate a un objeto del piso (madera o aceite) y presiona E. Sirven para recuperar luz. Sigue la flecha.",
                ],
                "target": lambda g: nearest(g, item_points(g, False)),
                "done": lambda g: g.items_picked > 0,
            },
            {
                "text": (
                    "Mantén click izquierdo sobre un casillero para ver qué "
                    "hace el objeto, úsalo (F o click derecho) y suelta otro con Q."
                ),
                "tuto": [
                    "VER: mantén apretado el click izquierdo sobre una casilla y aparece un cartel con lo que hace ese objeto. USAR: elígelo y presiona F o click derecho. SOLTAR: Q tira el objeto elegido. Prueba las tres.",
                    "Consejo: usa tus objetos ANTES de quedarte sin luz.",
                ],
                "target": lambda g: (
                    nearest(g, item_points(g, False))
                    if hotbar_empty(g) else None
                ),
                "checks": use_checks,
                "done": checks_done(use_checks),
            },
            {
                "text": (
                    "Prueba los botones de ayuda: ESC (pausa) y TAB "
                    "(ocultar el objetivo)."
                ),
                "tuto": [
                    "AYUDA: ESC abre la pausa (ahí está la enciclopedia de criaturas) y TAB esconde o muestra el objetivo. Prueba las dos.",
                ],
                "checks": help_checks,
                "done": checks_done(help_checks),
            },
            {
                "text": (
                    "Haz un baile: abre la rueda de bailes con B y "
                    "elige Six Seven."
                ),
                "tuto": [
                    "BAILE: presiona B para abrir la rueda de bailes y elige Six Seven.",
                ],
                "checks": dance_checks,
                "done": checks_done(dance_checks),
            },
            {
                "text": (
                    "Sal de la cabaña: golpea la puerta con click "
                    "izquierdo hasta romperla. Cada golpe "
                    "gasta luz."
                ),
                "tuto": [
                    "PUERTAS: golpea la puerta con tu luz (click izquierdo) hasta romperla. Cada golpe gasta luz, y cada tipo de puerta pide una luz distinta. Sigue la flecha.",
                ],
                "target": lambda g: door_point("cabana"),
                "done": lambda g: "cabana" in g.doors.broken_ids,
            },
            {
                "text": "Sigue el camino al norte hasta la sala central.",
                "tuto": [
                    "Sigue el camino hacia el norte. La flecha te lleva hasta la sala central, que conecta todo el mapa.",
                ],
                "target": lambda g: zone_center("central"),
                "done": lambda g: "central" in g.zones_seen,
            },
            {
                "text": (
                    "Junta 10 monedas: hay tiradas por el mapa, en los "
                    "cofres y las sueltan los slimes (mátalos a golpes)."
                ),
                "tuto": [
                    "MONEDAS: sirven para comprar luces y objetos en la tienda. Se juntan solas al acercarte. Hay tiradas por el mapa y en los cofres. Junta 10 siguiendo la flecha.",
                    "SLIMES: son criaturas tranquilas que se mueven por la sala central y la de cofres. No te atacan: golpéalos con tu luz hasta matarlos. Sueltan 10 monedas y una gelea que te cura al comerla.",
                ],
                "target": lambda g: nearest(g, item_points(g, True)),
                "done": lambda g: g.coins >= 10 or g.stats["purchases"] > 0,
            },
            {
                "text": (
                    "Ve a la tienda (al norte de la sala central) y "
                    "presiona F cerca del vendedor para hablarle."
                ),
                "tuto": [
                    "TIENDA: está al norte de la sala central. Acércate al vendedor hasta que aparezca la tecla F y presiónala para abrir la tienda. Se cierra con E o ESC.",
                    "Ahí gastas las monedas en luces, objetos y construcciones. Cada producto muestra su precio. Algunos están bloqueados hasta llegar a cierta oleada en las salas de combate.",
                ],
                "target": lambda g: g.shopkeeper.TALK_RECT.center,
                "done": flag("shop_opened"),
            },
            {
                "text": (
                    "Con la tienda abierta, haz click con la RUEDA del "
                    "mouse sobre un producto para ver qué hace."
                ),
                "tuto": [
                    "INFO: apunta a un producto y haz click con la rueda del mouse (el botón del medio). Te explica qué hace y, en las luces, cuánto duran y cuánto daño hacen. Otro click la cierra.",
                ],
                "target": lambda g: (
                    g.shopkeeper.TALK_RECT.center
                    if g.shop is None else None
                ),
                "done": flag("shop_info"),
            },
            {
                "text": (
                    "Cómprale algo al vendedor: elige un objeto, la "
                    "cantidad y presiona Comprar."
                ),
                "tuto": [
                    "COMPRAR: click en un producto lo suma al carrito, click derecho saca uno y el botón x15 suma 15 de golpe. Abajo ves el total y el ícono de papelera vacía el carrito.",
                    "Cuando estés listo, presiona Comprar. Si no te alcanzan las monedas no cobra nada: saca algo del carrito o junta más. Conviene comprar un objeto (madera, cera...).",
                ],
                "done": lambda g: g.stats["purchases"] >= 1,
            },
            {
                "text": (
                    "El vendedor escupe lo que compras: agárralo del piso "
                    "con E."
                ),
                "tuto": [
                    "LO COMPRADO: el vendedor lo escupe al piso, cerca de él. Acércate y presiona E para agarrarlo.",
                ],
                "target": lambda g: (
                    nearest(
                        g,
                        item_points(g, False)
                        + [d.rect.center for d in g.light_drops]
                    )
                ),
                "done": flag("picked"),
            },
            {
                "text": (
                    "Vuelve a abrir la tienda (F) y presiona TAB para ir a la "
                    "pestaña Inventario."
                ),
                "tuto": [
                    "INVENTARIO DE LA TIENDA: con TAB cambias entre Tienda e Inventario. En Inventario armas tus casillas y tu luz como quieras y compras todo junto con 'Comprar inventario'. Pruébalo con TAB.",
                ],
                "target": lambda g: (
                    g.shopkeeper.TALK_RECT.center
                    if g.shop is None else None
                ),
                "done": flag("shop_inv"),
            },
            {
                "text": (
                    "Ve a la sala de cofres (arriba a la izquierda). "
                    "Acércate a un cofre y presiona F, después ESPACIO en la "
                    "zona marcada para abrirlo."
                ),
                "tuto": [
                    "COFRES: están en la sala de arriba a la izquierda. Acércate y presiona F (cuenta como un golpe) y después ESPACIO cuando el marcador esté en la zona marcada.",
                    "Cada cofre se abre 10 veces seguidas y después descansa 3 minutos. Dan monedas, madera, cera, aceite... y con suerte una GANZÚA, que abre un cofre sin minijuego y dura 3 usos.",
                ],
                "target": lambda g: zone_center("cofres"),
                "done": lambda g: g.stats["chests_opened"] >= 1,
            },
            {
                "text": (
                    "Consigue una vela, una luz mejor que el fósforo: "
                    "solo se consigue en la tienda y cuesta 55 monedas. "
                    "Suelta el fósforo antes (casilla de luz y Q)."
                ),
                "tuto": [
                    "LUCES: la vela ilumina más y dura más que el fósforo. Solo se consigue en la tienda (los cofres no la dan) y cuesta 55 monedas.",
                    "CAMBIAR DE LUZ: solo puedes tener una luz equipada. Si agarras otra con el fósforo en la mano, no se cambia: tienes que soltar el fósforo primero. Elige la casilla de la luz (la que está aparte) y presiona Q. Después agarra la vela con E y se equipa sola.",
                ],
                "target": lambda g: (
                    nearest(g, [d.rect.center for d in g.light_drops])
                    or g.shopkeeper.TALK_RECT.center
                ),
                "done": lambda g: (
                    g.has_match and g.light_type in ("vela", "antorcha")
                ),
            },
            {
                "text": (
                    "Golpea con tu vela una puerta gris de la sala "
                    "central para romperla."
                ),
                "tuto": [
                    "PUERTA: la puerta gris de la sala central (a la derecha) lleva a Orkun, la primera zona de combate. Se rompe solo con vela o antorcha. Sigue la flecha.",
                ],
                "target": lambda g: door_point("sala_der"),
                "done": lambda g: "sala_der" in g.doors.broken_ids,
            },
            {
                "text": (
                    "Entra a una zona de combate y elige cómo "
                    "jugar: con escape o sin escape (premio doble)."
                ),
                "tuto": [
                    "ZONAS DE COMBATE: tienen oleadas de enemigos. Antes de entrar te avisa el nombre de la zona y al entrar eliges cómo jugar.",
                    "JUGAR CON ESCAPE: la salida queda abierta, así que si te complicas puedes irte caminando y volver después. El premio es el normal. Ideal para aprender.",
                    "JUGAR SIN ESCAPE (X2 PREMIO): la salida se cierra hasta que termines la oleada. No puedes huir, pero ganas el doble de monedas. Si tu luz se apaga, pierdes.",
                ],
                "target": lambda g: zone_center("combate"),
                "done": lambda g: (
                    g.arena.state in (
                        g.arena.WAVE, g.arena.CLEAR, g.arena.COLLECT
                    )
                    or g.arena.wave >= 2
                    or g.arena.completed
                ),
            },
            {
                "text": (
                    "Derrota a todos los enemigos de la oleada golpeándolos "
                    "con tu luz y junta las monedas del premio."
                ),
                "tuto": [
                    "COMBATE: golpea a los enemigos con tu luz hasta eliminarlos a todos. Cuando termine la oleada aparece el premio: junta las monedas. Cada golpe gasta un poco de luz, así que no golpees al aire.",
                    "CUIDADO: cada oleada es más difícil que la anterior. Usa tus objetos (madera, cera, aceite) a tiempo para que tu luz dure más. Entre oleadas puedes irte o seguir.",
                    "PREMIOS: al terminar cada oleada ganas monedas. Al completar todas las oleadas de una zona ganas una gema, que sirve para abrir la puerta final del mapa.",
                ],
                "done": lambda g: any(
                    a.wave >= 2 or a.completed for a in g.arenas
                ),
            },
            {
                "text": (
                    "Arma una base: compra una fogata en la tienda, "
                    "elígela en tu casilla y haz click en el mapa para "
                    "ponerla."
                ),
                "tuto": [
                    "CONSTRUIR: la sección Construcción de la tienda vende bolsa, cofre, basurero, yunque, máquina, fogata y candil (el martillo está en Objetos). La bolsa y el candil salen al piso y los mueves con click izquierdo mantenido. El cofre, el basurero, el yunque, la máquina y la fogata los eliges en tu casilla y haces click en el mapa: quedan fijos hasta que los sueltes con el martillo. La bolsa y el cofre guardan lo que sueltes o agarres con el inventario lleno, y lo de adentro nunca vence.",
                    "La FOGATA ilumina mucho y te devuelve luz mientras estés cerca: dale madera con F o click derecho. El CANDIL es más pequeño y consume cera, pero mientras está encendido los mosquitos no entran en su luz. El BASURERO borra objetos: elige uno y haz click sobre él (Ctrl+click borra toda la casilla).",
                    "MARTILLO: con el martillo elegido, haz click izquierdo sobre un cofre, una fogata, un basurero, un yunque o una máquina (lo que tengan adentro cae al piso): quedan sueltos en el piso (no pasan al inventario). Arrástralos con click izquierdo mantenido y al soltarlos quedan fijos de nuevo.",
                ],
                "target": lambda g: (
                    None
                    if any(
                        o.kind in ("fogata", "faro")
                        for o in g.placeables.objects
                    )
                    else g.shopkeeper.TALK_RECT.center
                ),
                "done": lambda g: any(
                    o.kind in ("fogata", "faro")
                    for o in g.placeables.objects
                ),
            },
            {
                "text": (
                    "Completa Orkun (zona 1, derecha): 10 oleadas, un "
                    "jefe y una gema verde clara te esperan."
                ),
                "target": lambda g: zone_center("combate"),
                "done": lambda g: g.arena.completed,
            },
            {
                "text": (
                    "Ahora sí, Stonun (zona 2, izquierda, la del "
                    "Guardián): 10 oleadas y una gema verde oscuro."
                ),
                "done": lambda g: g.arena_left.completed,
            },
            {
                "text": (
                    "Completa la enciclopedia: descubre las "
                    f"{len(EnemyEncyclopedia.ORDER)} criaturas del juego "
                    "(la abres desde la pausa con ESC)."
                ),
                "done": lambda g: len(
                    set(g.discovered_enemies) & set(EnemyEncyclopedia.ORDER)
                ) >= len(EnemyEncyclopedia.ORDER),
            },
        ]

        # Pisa los textos con los de ui/tutorial_texts.py (dialogos de Cenizo)
        return apply_texts(
            objectives,
            countdown=int(NO_LIGHT_COUNTDOWN),
            antorcha_wave=SHOP_UNLOCK_WAVES["antorcha"],
            creatures=len(EnemyEncyclopedia.ORDER),
        )

    def _check_achievements(self):

        if self.arena.completed:
            achievements.unlock("zona_1")

        if self.arena_left.completed:
            achievements.unlock("zona_2")

        if getattr(self, "current_map", "mapa1") == "mapa2":
            achievements.unlock("region_1")

        if self.mode == MODE_HARDCORE and (
            self.arena.completed or self.arena_left.completed
        ):
            achievements.unlock("sin_red")

        if not achievements.is_unlocked("coctel"):

            effects = set(self._active_effects()) - {"mosquito", "furia"}

            if len(effects) >= 3:
                achievements.unlock("coctel")

    def show_message(self, text, color=None):
        """Texto de abajo. color=None es blanco; (255, 70, 60) es rojo."""

        self.message = text
        self.message_color = color
        self.message_timer = MESSAGE_TIME

    def _max_stack(self, item_id):

        return int(
            self.item_defs.get(item_id, {}).get(
                "max_pila",
                MAX_STACK
            )
        )

    def _item_name(self, item_id):

        return self.item_defs.get(item_id, {}).get(
            "nombre",
            str(item_id).replace("_", " ")
        )

    def _nearest_item(self):

        near = [
            it
            for it in self.world_items
            if it.is_near(self.player)
        ]

        if not near:
            return None

        px, py = self.player.rect.center

        return min(
            near,
            key=lambda it:
                pygame.Vector2(
                    it.rect.center
                ).distance_to(
                    (px, py)
                )
        )

    def _nearest_pickup(self):

        px, py = self.player.rect.center
        me = pygame.Vector2(px, py)

        best = (None, None)
        best_dist = None

        if not self.has_match:

            light = self._nearest_light_drop()

            if light is not None:

                best = ("light", light)
                best_dist = pygame.Vector2(light.rect.center).distance_to(me)

        item = self._nearest_item()

        if item is not None:

            d = pygame.Vector2(item.rect.center).distance_to(me)

            if best_dist is None or d < best_dist:
                best = ("item", item)

        return best

    def pick_up_item(self, item):

        item_id = item.item_id

        if getattr(item, "_mag_t", 0) > 0:

            # llego por el iman: absorbe con destello y onda
            self.fx.magnet_absorb(
                item.rect.centerx, item.rect.centery,
                self.fx.item_color(item)
            )

        if item_id in COIN_VALUES:

            value = getattr(item, "value", None)

            if value is None:
                value = COIN_VALUES[item_id]

            self.add_coins(int(value))

            self.fx.coin(item.rect.centerx, item.rect.centery, int(value))

        elif item_id == "gema":

            self.gems += int(getattr(item, "value", 1))

            audio.play("gem")

        elif item_id == "gema_verde":

            self.gems_green += int(getattr(item, "value", 1))

            audio.play("gem")

        elif item_id == "sombra":

            self.sombras += int(getattr(item, "value", 1))

            audio.play("gem")

            self.show_message(
                f"+{int(getattr(item, 'value', 1))} Skugga (tienes {self.sombras})", (170, 210, 255)
            )

        else:

            slot = self._free_slot_for(item_id)

            if slot is None:

                # inventario lleno: si hay una bolsa o un cofre al lado,
                # va adentro
                box = self.placeables.deposit(self, item_id)

                if box is None:

                    self.show_message(
                        "Marcos de pociones llenos"
                        if self._is_potion(item_id) else "Inventario lleno"
                    )
                    return

                self.items_picked += 1

                self.tuto_flags.add("picked")

                audio.play("pickup")

                self.show_message(
                    f"{self._item_name(item_id)} guardado en "
                    f"{'la bolsa' if box.kind == 'bolsa' else 'el cofre'}"
                )

            else:

                if self.hud.items[slot] is None:

                    self.hud.items[slot] = item_id
                    self.hud.counts[slot] = 1

                else:

                    self.hud.counts[slot] += 1

                self.items_picked += 1

                self.tuto_flags.add("picked")

                audio.play("pickup")

                self.show_message(
                    f"Agarraste {self._item_name(item_id)}"
                )

        for attr in ("key", "uid", "spawn_id", "id"):

            value = getattr(item, attr, None)

            if value is not None:

                self.collected.add(value)
                break

        if item in self.world_items:
            self.world_items.remove(item)

    def give_letter_item(self):
        """Emberbeard te tira la carta: cae al piso cerca tuyo (no se
        esfuma) y la agarras como cualquier item."""

        px, py = self.player.rect.center

        it = WorldItem("carta", px, py)

        it.start_fly(
            (px, py),
            self._death_landing(px, py),
            delay=0.2,
            height=random.uniform(24, 40),
            duration=0.6,
        )

        self.world_items.append(it)

        self.show_message("Emberbeard te tiró la carta", (255, 230, 170))

    def hide_quest_item(self, item_id, x, y):
        """Deja un item de mision en el piso, en un punto del mapa 1 (lo usan
        las misiones con `esconder`, ver world/quests.py)."""

        it = WorldItem(item_id, x, y)

        # que no quede encima de tus candiles, cofres, bolsas, etc. ni dentro
        # de una pared: se corre al lugar libre mas cercano
        size = it.rect.w

        fx, fy = nearest_free_spot(
            x, y, lambda px, py: self._quest_spot_free(px, py, size)
        )

        it.rect.center = (fx, fy)

        self.world_items.append(it)

        return it

    def _quest_spot_free(self, x, y, size):
        """True si un item de mision de `size` puede quedar en (x, y): sin
        pared, sin NPCs y sin ningun objeto colocado encima (candil, bolsa,
        cofre, fogata, tacho, yunque, maquina, ruleta)."""

        if item_blocked(x, y, size) is not None:
            return False

        probe = pygame.Rect(0, 0, int(size), int(size))
        probe.center = (int(x), int(y))

        if not self.collision_map.can_move(probe):
            return False

        for obj in getattr(self.placeables, "objects", []):

            if probe.colliderect(obj.rect.inflate(2, 2)):
                return False

        return True

    def cenizo_agradece(self):
        """Gancho `al_terminar` de la mision del farol (world/quests.py):
        cuando el viejo te lo recibe, Cenizo aparece junto a ti y te
        agradece. Se queda mientras habla y despues se desvanece solo."""

        c = self.cenizo

        c.appear(pygame.Vector2(self.player.image_rect.center) + (62, -14))

        self._cenizo_hold = True

        dialog = Tutorial(
            (self.width, self.height),
            pages=list(CENIZO_FAROL_GRACIAS),
        )

        def done():
            self._cenizo_hold = False

        dialog.on_close = done

        self.tutorial = dialog

    def quest_item_exists(self, item_id):
        """True si el item de una mision sigue en alguna parte: en tus
        casillas, en el piso, en lo que soltaste al morir o dentro de una
        bolsa o cofre. Si no, la mision lo vuelve a dejar en su lugar."""

        if any(i == item_id for i in self.hud.items):
            return True

        if any(getattr(it, "item_id", None) == item_id
               for it in self.world_items):
            return True

        for entries in self.pending_drops.values():
            if any(e.get("id") == item_id for e in entries):
                return True

        for st in getattr(self, "_map_states", {}).values():
            if any(getattr(it, "item_id", None) == item_id
                   for it in st.get("items", [])):
                return True

        for obj in getattr(self.placeables, "objects", []):
            cont = getattr(obj, "container", None)

            if cont is not None and any(
                s and s[0] == item_id for s in cont.slots
            ):
                return True

        return False

    def _has_letter_item(self):
        """True si llevas la carta; si no, te avisa."""

        if any(i == "carta" for i in self.hud.items):
            return True

        self.show_message(
            "No traes la carta de Emberbeard: búscala en el piso",
            (255, 200, 140),
        )

        return False

    def _take_letter_item(self):

        for slot, i in enumerate(self.hud.items):

            if i == "carta":
                self._take_one(slot)
                return

    def give_shadow_item(self):
        """Recompensa de mision: una sombra cae al piso cerca tuyo y se
        suma al contador cuando la agarras."""

        px, py = self.player.rect.center

        it = WorldItem("sombra", px, py)

        it.start_fly(
            (px, py),
            self._death_landing(px, py),
            delay=0.2,
            height=random.uniform(24, 40),
            duration=0.6,
        )

        self.world_items.append(it)

    def drop_reward_item(self, item_id):
        """Premio que no entro en la hotbar: cae al piso cerca tuyo."""

        px, py = self.player.rect.center
        it = WorldItem(item_id, px, py)
        it.start_fly((px, py), self._death_landing(px, py),
                     delay=0.2, height=32, duration=0.6)
        self.world_items.append(it)

    def add_gold_key(self, amount=1):
        """Entrega la llave dorada como item; si no hay lugar, cae al piso."""

        for _ in range(max(1, int(amount))):

            slot = self._free_slot_for("llave_oro")

            if slot is None:

                x, y = self.player.rect.center

                self.world_items.append(WorldItem("llave_oro", x, y))

                self.show_message(
                    "Inventario lleno: la llave dorada quedó en el piso"
                )

                continue

            if self.hud.items[slot] is None:

                self.hud.items[slot] = "llave_oro"
                self.hud.counts[slot] = 1

            else:

                self.hud.counts[slot] += 1

            audio.play("pickup")

    def _take_gold_key(self):
        """Gasta una llave dorada de la hotbar (la que sea, no hace falta
        tenerla elegida)."""

        for slot, item_id in enumerate(self.hud.items):

            if item_id == "llave_oro":

                self._take_one(slot)

                return True

        return False

    def add_coins(self, amount):

        amount = int(amount)

        if amount <= 0:
            return

        self.coins += amount

        if self.coins >= 500:
            achievements.unlock("dragon_monedas")

        audio.play("coin_big" if amount >= 5 else "coin")

        if self.coin_gain_timer <= 0:
            self.coin_gain = 0

        self.coin_gain += amount
        self.coin_gain_timer = COIN_GAIN_TIME

    def _is_potion(self, item_id):

        return self.item_defs.get(item_id, {}).get("tipo") == "pocion"

    def _free_slot_for(self, item_id, prefer=None):

        return self._slot_for(
            item_id, self.hud.items, self.hud.counts, prefer
        )

    def _slot_for(self, item_id, items, counts, prefer=None):

        """Casillero donde entra un item dentro de `items`/`counts` (sin
        tocarlos). `prefer`: casillero preferido (el de la sombra); si ahi
        entra, va ahi. Si no, cualquier casillero con lugar o con pila
        libre. None si no entra nada."""

        # las pociones solo entran en los 2 marcos de pociones (sin apilar)
        if self._is_potion(item_id):

            if (
                prefer is not None
                and self.hud.SLOTS <= prefer < self.hud.TOTAL_SLOTS
                and items[prefer] is None
            ):
                return prefer

            for i in range(self.hud.SLOTS, self.hud.TOTAL_SLOTS):

                if items[i] is None:
                    return i

            return None

        limit = self._max_stack(item_id)

        if (
            prefer is not None
            and 0 <= prefer < self.hud.SLOTS
            and (
                items[prefer] is None
                or (items[prefer] == item_id and counts[prefer] < limit)
            )
        ):
            return prefer

        for i in range(self.hud.SLOTS):

            if items[i] == item_id and counts[i] < limit:
                return i

        for i in range(self.hud.SLOTS):

            if items[i] is None:
                return i

        return None

    # tamano con el que un item suelto choca con paredes, puertas y mesas
    DROP_BOX = 12

    def _drop_landing(self, reach):
        """Donde cae lo que soltas: hacia donde apunta la flecha de
        punteria (el mouse) y se frena contra la primera pared, puerta,
        mesa o NPC que encuentra, asi nunca queda adentro de algo ni en un
        lugar al que no se pueda ir (queda en el piso, pegado a eso).

        Si sueltas varias cosas juntas se abren un poquito en abanico para
        que no caigan todas en el mismo punto."""

        px, py = self.player.rect.center

        # mismo calculo que la flecha y la bola de fuego
        ax, ay = self._attack_pivot()
        mx, my = self._mouse_world()

        if math.hypot(mx - ax, my - ay) < AIM_DEADZONE:
            angle = self.melee.aim
        else:
            angle = math.atan2(my - ay, mx - ax)

        angle += random.uniform(-0.17, 0.17)

        want = random.uniform(0.8, 1.0) * reach

        probe = pygame.Rect(0, 0, self.DROP_BOX, self.DROP_BOX)

        dx, dy = math.cos(angle), math.sin(angle)

        last = (px, py)
        d = 2.0

        while d <= want:

            x, y = px + dx * d, py + dy * d

            probe.center = (int(x), int(y))

            if not self.collision_map.can_move(probe):
                break

            # los NPCs tambien frenan lo que soltas
            if item_blocked(x, y, self.DROP_BOX) is not None:
                break

            last = (x, y)
            d += 2.0

        return last

    def _toss_item(self, item_id, lx, ly):
        """Suelta un item con fisica: sale de la mano del jugador en arco,
        gira, hace sombra, rebota si choca con un NPC y al caer da saltitos."""

        item = set_expiry(WorldItem(item_id, lx, ly))

        px, py = self.player.rect.center

        item.start_fly(
            (px, py - 4), (lx, ly),
            height=13.0, duration=0.40, toss=True,
        )

        self.world_items.append(item)

        audio.play("drop", 0.6)

    def drop_item(self, slot):

        item_id = self.hud.items[slot]

        if item_id is None:
            return

        x, y = self.player.rect.center

        # al lado de una bolsa: lo que soltas va adentro (el cofre NO lo
        # agarra: lo soltado queda en el piso)
        box = self.placeables.deposit(self, item_id, exclude=("cofre",))

        if box is not None:

            audio.play("pickup")

            self.show_message(
                f"{self._item_name(item_id)} guardado en "
                f"{'la bolsa' if box.kind == 'bolsa' else 'el cofre'}"
            )

        else:

            lx, ly = self._drop_landing(16)

            self._toss_item(item_id, lx, ly)

        self._take_one(slot)

        self.tuto_flags.add("dropped")

        if self._magnet_active():

            self.show_message(
                "Apaga el imán (O) para soltar items"
            )

    def drop_stack(self, slot):
        """Suelta TODAS las unidades del casillero elegido (y solo ese).

        Es como apretar Q una vez por cada unidad: si hay una bolsa al
        lado se guardan ahi, si no caen al piso.
        """

        item_id = self.hud.items[slot]

        if item_id is None:
            return

        amount = max(1, int(self.hud.counts[slot]))

        for _ in range(amount):

            # primero a la bolsa de al lado (el cofre no); si no, al piso
            if self.placeables.deposit(
                self, item_id, exclude=("cofre",)
            ) is None:

                lx, ly = self._drop_landing(26)

                self._toss_item(item_id, lx, ly)

        self.hud.items[slot] = None
        self.hud.counts[slot] = 0

        self.tuto_flags.add("dropped")

        if amount > 1:

            self.show_message(
                f"Soltaste {amount} {self._item_name(item_id)}"
            )

        if self._magnet_active():

            self.show_message(
                "Apaga el imán (O) para soltar items"
            )

    def drop_all_items(self):
        """Suelta TODO el inventario (los 4 casilleros, con todas sus unidades).

        La luz equipada se queda con vos.
        """

        x, y = self.player.rect.center

        dropped = 0

        for slot in range(self.hud.TOTAL_SLOTS):

            item_id = self.hud.items[slot]

            if item_id is None:
                continue

            for _ in range(max(1, int(self.hud.counts[slot]))):

                # primero a la bolsa de al lado (el cofre no); si no, al piso
                if self.placeables.deposit(
                    self, item_id, exclude=("cofre",)
                ) is None:

                    lx, ly = self._drop_landing(26)

                    self._toss_item(item_id, lx, ly)

                dropped += 1

            self.hud.items[slot] = None
            self.hud.counts[slot] = 0

        if dropped:

            self.tuto_flags.add("dropped")

            if self._magnet_active():

                self.show_message(
                    "Apaga el imán (O) para soltar items"
                )

        else:

            self.show_message("No tienes nada para soltar")

    def move_slot(self, src, dst):
        """Mueve lo que hay en el casillero src al casillero dst.

        - casillero vacio: se mueve todo el stack
        - mismo item: se juntan (hasta el maximo del stack)
        - items distintos: se intercambian

        Las pociones solo van en los marcos de pociones y los demas items
        solo en los casilleros normales.
        """

        hud = self.hud

        if (
            not isinstance(src, int)
            or not isinstance(dst, int)
            or src == dst
        ):
            return False

        a = hud.items[src]
        b = hud.items[dst]

        if a is None:
            return False

        if self._is_potion(a) != hud.is_potion_slot(dst):

            self.show_message(
                "Las pociones solo van en los marcos de pociones"
                if self._is_potion(a)
                else "Ese marco es solo para pociones"
            )

            return False

        if b is None:

            hud.items[dst] = a
            hud.counts[dst] = hud.counts[src]

            hud.items[src] = None
            hud.counts[src] = 0

        elif b == a and not self._is_potion(a):

            room = self._max_stack(a) - hud.counts[dst]

            if room <= 0:

                self.show_message("Ese casillero ya está lleno")

                return False

            moved = min(room, hud.counts[src])

            hud.counts[dst] += moved
            hud.counts[src] -= moved

            if hud.counts[src] <= 0:
                hud.items[src] = None
                hud.counts[src] = 0

        else:

            if self._is_potion(b) != hud.is_potion_slot(src):

                self.show_message(
                    "Las pociones solo van en los marcos de pociones"
                    if self._is_potion(b)
                    else "Ese marco es solo para pociones"
                )

                return False

            hud.items[src], hud.items[dst] = b, a
            hud.counts[src], hud.counts[dst] = (
                hud.counts[dst], hud.counts[src]
            )

        self.selected_slot = dst

        audio.play("pickup")

        return True

    def _update_drop_hold(self, dt):
        """Tecla de soltar mantenida: despues de la primera pausa suelta de
        a 1 item y cada 2 items soltados va mas rapido."""

        h = self._drop_hold

        if h is None:
            return

        mods = pygame.key.get_mods()

        if (
            self.state != "playing"
            or self.pause_view is not None
            or self.tutorial is not None
            or self.placeables.open_obj is not None
            or self.selected_slot == "equipped"
            or mods & (pygame.KMOD_CTRL | pygame.KMOD_SHIFT)
            or not controls.pressed("drop", pygame.key.get_pressed())
            or self.hud.items[self.selected_slot] is None
        ):
            self._drop_hold = None
            return

        h["t"] += dt

        if h["t"] < hold_delay(h["n"]):
            return

        h["t"] = 0.0

        self.drop_item(self.selected_slot)

        h["n"] += 1

    def _dragged_item(self):
        """(item, cantidad) si se esta arrastrando un item (ya se movio el
        mouse), o None. Si se solto el click, cancela el arrastre."""

        drag = self._slot_drag

        if drag is None:
            return None

        if not pygame.mouse.get_pressed()[0]:
            self._slot_drag = None
            return None

        item_id = self.hud.items[drag["from"]]

        if item_id is None:
            self._slot_drag = None
            return None

        mx, my = pygame.mouse.get_pos()

        if math.hypot(mx - drag["start"][0], my - drag["start"][1]) < 6:
            return None

        return item_id, int(self.hud.counts[drag["from"]])

    def _draw_dragged_item(self, drag_item):

        if drag_item is None:
            return

        item_id, count = drag_item

        icon = self.hud._slot_icon(item_id)

        if icon is None:
            return

        mx, my = pygame.mouse.get_pos()

        ghost = icon.copy()
        ghost.set_alpha(210)

        self.screen.blit(ghost, ghost.get_rect(center=(mx, my)))

        if count > 1:

            font = load_font(22)
            txt = font.render(str(count), True, (255, 255, 255))
            shadow = font.render(str(count), True, (20, 20, 24))

            pos = (mx + icon.get_width() // 2 - txt.get_width(),
                   my + icon.get_height() // 2 - txt.get_height())

            self.screen.blit(shadow, (pos[0] + 1, pos[1] + 1))
            self.screen.blit(txt, pos)

    def _take_one(self, slot):

        self.hud.counts[slot] -= 1

        if self.hud.counts[slot] <= 0:

            self.hud.items[slot] = None
            self.hud.counts[slot] = 0

    def use_item(self, slot):

        item_id = self.hud.items[slot]

        if item_id is None:
            return

        if item_id == "mapa":

            self.show_message(
                "Mantén click derecho para ver el mapa"
            )
            return

        if item_id == "carta":

            # click derecho: leer la carta (es lore). Es una imagen
            # (assets/maps/ui/carta.png) con el texto escrito encima.
            if self.tutorial is None:

                from ui.letter_view import LetterView
                from world.quests import CARTA_TEXT

                self.tutorial = LetterView(
                    (self.width, self.height), list(CARTA_TEXT)
                )

            return

        if item_id == "papel_mago":

            # click derecho: leer el papel del mago (lore de la mision 10)
            if self.tutorial is None:

                from ui.letter_view import LetterView
                from world.quests import PAPEL_MAGO_TEXT

                self.tutorial = LetterView(
                    (self.width, self.height), list(PAPEL_MAGO_TEXT),
                    paper="carta_mago.png", ink=(28, 42, 30),
                )

            return

        if item_id == "llave_oro":

            self.show_message(
                "Golpea la puerta de oro con tu luz para abrirla"
            )
            return

        if self._m1_here() and self.placeables.try_use(self, slot):
            self.held_item.kick()
            return

        item = self.item_defs.get(item_id, {})

        if item.get("tipo") == "luz":

            self.show_message(
                "Las luces se equipan solas al agarrarlas (suelta antes la que tienes)"
            )
            return

        fed_obj = self.placeables.feed_target(self, item_id)

        vida_antes = self.vida

        efectos = item.get("efectos")

        if efectos:

            can_effect = not (
                item.get("requiere_fosforo") and not self.has_match
            )

            if not can_effect and fed_obj is None:

                self.show_message(
                    "Necesitas una luz encendida"
                )
                return

            used = False

            if can_effect:

                for efecto in efectos:

                    if self._apply_item_effect(efecto):
                        used = True

            if not used and fed_obj is None:
                return

        else:

            legacy = (
                item.get("efecto")
                or ITEM_EFFECTS.get(item_id)
            )

            if not legacy and fed_obj is None:

                self.show_message("Eso no se puede usar")
                return

            if legacy:
                self._apply_effect(legacy)

        if item_id == "ganzua":

            # la ganzua no se gasta de una: dura varios usos
            usos = max(1, int(item.get("usos", 3)))

            self.ganzua_uses += 1

            if self.ganzua_uses < usos:

                self.count_stat("items_used")

                self.tuto_flags.add("used")

                self.use_anims.play(item_id)
                self.held_item.kick()

                self.show_message(
                    f"Ganzúa: te quedan {usos - self.ganzua_uses} usos"
                )

                return

            self.ganzua_uses = 0

        self._take_one(slot)

        self.use_counts[item_id] = self.use_counts.get(item_id, 0) + 1

        self.count_stat("items_used")

        self.tuto_flags.add("used")

        self.use_anims.play(item_id)
        self.held_item.kick()

        if fed_obj is not None:

            self.placeables.feed(self, fed_obj, item_id)

            curado = round((self.vida - vida_antes) * 100)

            texto = (
                f"{self._item_name(fed_obj.kind)}: "
                f"{int(fed_obj.fuel)} s de luz"
            )

            if curado > 0:
                texto += f"  (+{curado}% de luz)"

            self.show_message(texto)

        elif item_id == "iman":

            self.show_message(
                f"Usaste Imán: presiona {controls.label('magnet')} para activarlo o desactivarlo"
            )

        elif item_id == "gelea":

            self.show_message(
                f"Comiste una gelea: curaste {round(self.last_heal * 100)}%"
            )

        elif item_id == "pocion_ascua":

            self.show_message(
                "Ascua armada: si tu luz se apaga, se reenciende sola "
                f"({round(self.ascua_total / 60)} min)"
            )

        else:

            self.show_message(
                f"Usaste {self._item_name(item_id)}"
            )

    def _apply_item_effect(self, e):

        tipo = e.get("tipo")

        if POISON_CURED_BY_HEAL and tipo in (
            "vida_sumar", "vida_azar", "vida_gradual"
        ):
            self.cure_poison()

        if tipo == "vida_sumar":

            self.vida = min(
                1.0,
                self.vida + float(e.get("valor", 0.0))
            )

        elif tipo == "vida_azar":

            opciones = e.get("opciones") or [0.15, 0.45, 0.88]
            pesos = e.get("pesos") or [1] * len(opciones)

            valor = float(
                random.choices(opciones, weights=pesos, k=1)[0]
            )

            self.vida = min(1.0, self.vida + valor)
            self.last_heal = valor

        elif tipo == "lanzar_elastica":

            self._launch_elastic()

        elif tipo == "vida_fijar":

            self.vida = max(
                0.0,
                min(1.0, float(e.get("valor", self.vida)))
            )

        elif tipo == "vida_gradual":

            seconds = max(0.1, float(e.get("duracion", 10.0)))

            self.regen_left += float(e.get("valor", 0.0))
            self.regen_total = max(self.regen_left, 0.001)
            self.regen_rate = self.regen_left / seconds

        elif tipo == "velocidad":

            self.oil_mult = float(e.get("multiplicador", 1.0))
            self.speed_total = float(e.get("duracion", 10.0))
            self.speed_timer = self.speed_total
            self._refresh_speed()

        elif tipo == "pocion_ascua":

            if self.ascua_timer > 0:

                self.show_message("Ya tienes el ascua armada")
                return False

            self.ascua_total = float(e.get("duracion", 180.0))
            self.ascua_timer = self.ascua_total
            self.ascua_life = float(e.get("vida", POTION_ASCUA_LIFE))

            self._potion_fx((255, 90, 60))

            self.show_message("Ascua armada: tu luz se reenciende sola")

        elif tipo == "pocion_invisibilidad":

            if self.invis_timer > 0:

                self.show_message("Ya estás invisible")
                return False

            self.invis_total = float(e.get("duracion", 20.0))
            self.invis_timer = self.invis_total

            self._potion_fx((170, 120, 240))

        elif tipo == "pocion_velocidad":

            if self.pspeed_timer > 0:

                self.show_message("Ya tienes la velocidad activa")
                return False

            self.pspeed_mult = float(e.get("multiplicador", 1.6))
            self.pspeed_burn = float(e.get("consumo", 1.25))
            self.pspeed_total = float(e.get("duracion", 10.0))
            self.pspeed_timer = self.pspeed_total

            self._refresh_speed()

            self._potion_fx((90, 205, 245))

        elif tipo == "pocion_ira":

            if self.ira_timer > 0:

                self.show_message("Ya estás con la ira activa")
                return False

            self.ira_mult = float(e.get("dano", 1.5))
            self.ira_total = float(e.get("duracion", 15.0))
            self.ira_timer = self.ira_total

            self._potion_fx((255, 150, 50))

        elif tipo == "consumo_lento":

            self.burn_factor = float(e.get("factor", 1.0))
            self.burn_total = float(e.get("duracion", 10.0))
            self.burn_timer = self.burn_total

        elif tipo == "luz_dano":

            self.polvora_dps = float(e.get("dano_por_segundo", 1.0))
            self.polvora_total = float(e.get("duracion", 8.0))
            self.polvora_timer = self.polvora_total
            self._polvora_acc = 0.0

        elif tipo == "repelente":

            self.repel_total = float(e.get("duracion", 105.0))
            self.repel_timer = self.repel_total

        elif tipo == "iman":

            self.magnet_total = float(e.get("duracion", 420.0))
            self.magnet_timer = self.magnet_total
            self.magnet_mode = True

        elif tipo == "luz_radio":

            self.sphere_mult = float(e.get("multiplicador", 1.25))
            self.sphere_total = float(e.get("duracion", 120.0))
            self.sphere_timer = self.sphere_total

        elif tipo == "escudo_amarillo":

            if self.yshield_timer > 0:

                self.show_message("Ya tienes el escudo amarillo activo")
                return False

            self.yshield_total = float(e.get("duracion", 8.0))
            self.yshield_timer = self.yshield_total
            self.yshield_flash = 0.3

            self.fx.yshield_burst(*self.player.rect.center)

        elif tipo == "escudo_sumar":

            self.escudo = min(
                1.0,
                self.escudo + float(e.get("valor", 0.0))
            )

        elif tipo == "abrir_cofre":

            chest = self.chests.nearest_ready(
                self.player.rect.center,
                GANZUA_DISTANCE
            ) if self._m1_here() else None

            if chest is None:

                self.show_message(
                    "No hay un cofre listo cerca"
                )
                return False

            self.minigame_chest = chest

            self._finish_chest(True)

        else:

            return False

        return True

    def _apply_effect(self, e):

        if "vida" in e:

            self.vida = min(1.0, self.vida + e["vida"])

        if "regen" in e:

            seconds = max(0.1, e.get("regen_tiempo", 10.0))

            self.regen_left += e["regen"]
            self.regen_total = max(self.regen_left, 0.001)
            self.regen_rate = self.regen_left / seconds

        if "velocidad" in e:

            self.oil_mult = float(e["velocidad"])
            self.speed_total = e.get("duracion", 10.0)
            self.speed_timer = self.speed_total
            self._refresh_speed()

        if "consumo" in e:

            self.burn_factor = e["consumo"]
            self.burn_total = e.get("duracion", 10.0)
            self.burn_timer = self.burn_total

        if "polvora_dps" in e:

            self.polvora_dps = e["polvora_dps"]
            self.polvora_total = e.get("duracion", 8.0)
            self.polvora_timer = self.polvora_total
            self._polvora_acc = 0.0

        if "escudo" in e:

            self.escudo = min(1.0, self.escudo + e["escudo"])

    def _potion_fx(self, color):

        self.fx.potion_burst(*self.player.rect.center, color)

        audio.play("pickup")

    @property
    def invisible(self):

        return self.invis_timer > 0

    def _refresh_speed(self):
        """Velocidad real = la MAYOR entre el aceite y la pocion (no se pisan)."""

        mult = 1.0

        if self.speed_timer > 0:
            mult = max(mult, self.oil_mult)

        if self.pspeed_timer > 0:
            mult = max(mult, self.pspeed_mult)

        # telaraña de la araña: ralentiza mientras estes dentro
        mult *= getattr(self, "web_slow", 1.0)

        # charco verde del jefe piña
        mult *= getattr(self, "goo_slow", 1.0)

        self.player.movement.speed_mult = mult

    def _break_invis(self):
        """Atacar (golpe o bola de fuego) rompe la invisibilidad."""

        if self.invis_timer <= 0:
            return

        self.invis_timer = 0.0

        self.fx.potion_burst(*self.player.rect.center, (170, 120, 240))

        self.show_message("¡Se rompió la invisibilidad!")

    def _clear_potion_effects(self):

        self.ascua_timer = 0.0
        self.invis_timer = 0.0
        self.pspeed_timer = 0.0
        self.ira_timer = 0.0

        self._refresh_speed()

    def _update_potions(self, dt):

        if self.ascua_timer > 0:
            self.ascua_timer = max(0.0, self.ascua_timer - dt)

        if self.invis_timer > 0:

            self.invis_timer = max(0.0, self.invis_timer - dt)

            if self.invis_timer <= 0:
                self.fx.potion_burst(
                    *self.player.rect.center, (170, 120, 240)
                )

        if self.pspeed_timer > 0:

            self.pspeed_timer = max(0.0, self.pspeed_timer - dt)

            if self.pspeed_timer <= 0:
                self._refresh_speed()

        if self.ira_timer > 0:
            self.ira_timer = max(0.0, self.ira_timer - dt)

        self.player.ghost_alpha = (
            POTION_GHOST_ALPHA if self.invis_timer > 0 else 255
        )

    def _draw_yellow_shield(self):

        if self.yshield_timer <= 0:
            return

        zoom = self.camera.zoom

        cx = self.player.rect.centerx * zoom - self.camera.x
        cy = self.player.rect.centery * zoom - self.camera.y

        self.fx.draw_yshield(
            self.screen, cx, cy, max(12, int(15 * zoom)),
            pygame.time.get_ticks() / 1000.0,
            self.yshield_timer,
            self.yshield_total - self.yshield_timer,
            min(1.0, self.yshield_flash / 0.3)
        )

    def _active_effects(self):

        active = {}

        if self.speed_timer > 0:
            active["aceite"] = self.speed_timer / self.speed_total

        if self.burn_timer > 0:
            active["cera"] = self.burn_timer / self.burn_total

        if self.polvora_timer > 0:
            active["polvora"] = self.polvora_timer / self.polvora_total

        if self.regen_left > 0:
            active["resina"] = min(1.0, self.regen_left / self.regen_total)

        if self.fury_left > 0:

            fury_len = light_stats(
                self.light_type
            ).get("furia_duracion", 0)

            if fury_len > 0:
                active["furia"] = min(1.0, self.fury_left / fury_len)

        if self.repel_timer > 0:
            active["repelente"] = self.repel_timer / self.repel_total

        if self.yshield_timer > 0:
            active["escudo_amarillo"] = (
                self.yshield_timer / self.yshield_total
            )

        if self.magnet_timer > 0:
            active["iman"] = self.magnet_timer / self.magnet_total

        if self.sphere_timer > 0:
            active["esfera"] = self.sphere_timer / self.sphere_total

        if self.ascua_timer > 0:
            active["pocion_ascua"] = self.ascua_timer / self.ascua_total

        if self.invis_timer > 0:
            active["pocion_invisibilidad"] = (
                self.invis_timer / self.invis_total
            )

        if self.pspeed_timer > 0:
            active["pocion_velocidad"] = (
                self.pspeed_timer / self.pspeed_total
            )

        if self.ira_timer > 0:
            active["pocion_ira"] = self.ira_timer / self.ira_total

        if self.poison_timer > 0:
            active["veneno"] = min(1.0, self.poison_timer / self.poison_total)

        if self.has_match and any(
            getattr(a, "mosquito_alert", False) for a in self.arenas
        ):
            active["mosquito"] = 1.0

        return active

    def _menu_arena(self):

        for arena in self.arenas:

            if arena.menu_open:
                return arena

        return None

    def _launch_elastic(self):

        p = self.player

        x, y = p.rect.center

        # se apunta con el mouse (como las bolas de fuego); si el mouse esta
        # justo encima del jugador, sale hacia donde mira
        mx, my = self._mouse_world()

        vx, vy = mx - x, my - y

        if vx * vx + vy * vy < 1.0:
            vx, vy = p.FACING_VEC[p.direction]

        self.elastic_shots.append(ElasticShot(x, y, (vx, vy)))

        audio.play("shot")

    def _elastic_hit(self, shot):
        """Se llama en CADA cuadro: le pega a todo enemigo que la gelea toca
        (slimes, arañas y enemigos de las salas). Cada enemigo tiene su
        propio cooldown, asi no se lo golpea 60 veces por segundo pero
        tampoco se le escapa ninguno entre un chequeo y otro."""

        cx, cy = round(shot.pos.x), round(shot.pos.y)

        cd = shot.hit_cd

        def touching(e):

            size = max(e.rect.width, e.rect.height) / 2

            return math.hypot(
                e.rect.centerx - cx, e.rect.centery - cy
            ) <= ELASTIC_RADIUS + size

        for arena in self.arenas:

            for enemy in arena.targets():

                if id(enemy) in cd or not touching(enemy):
                    continue

                enemy.hp -= (
                    INSTAKILL_DAMAGE if self.debug_dano
                    else ELASTIC_ARENA_DAMAGE
                )
                enemy.flash = max(enemy.flash, 0.15)

                cd[id(enemy)] = ELASTIC_COOLDOWN

        for slime in self.slimes.targets():

            if id(slime) in cd or not touching(slime):
                continue

            slime.take_damage(
                INSTAKILL_DAMAGE if self.debug_dano else ELASTIC_ENEMY_DAMAGE
            )

            cd[id(slime)] = ELASTIC_COOLDOWN

        for spider in self.spiders.targets():

            if id(spider) in cd or not touching(spider):
                continue

            spider.take_damage(
                INSTAKILL_DAMAGE if self.debug_dano else ELASTIC_ENEMY_DAMAGE
            )

            cd[id(spider)] = ELASTIC_COOLDOWN

    def _update_elastic(self, dt):

        alive = []

        for shot in self.elastic_shots:

            shot.update(dt, self.collision_map)

            if shot.done:
                continue

            self._elastic_hit(shot)

            alive.append(shot)

        self.elastic_shots = alive

    def _polvora_hit(self, damage):

        if self.debug_dano:
            damage = INSTAKILL_DAMAGE

        center = self.player.rect.center
        radius = self._light_radius_px / max(1, self.camera.zoom)

        for arena in self.arenas:

            arena.hurt_in_radius(center, radius, damage)

        # los slimes no viven en las arenas: los maneja SlimeManager
        cx, cy = center

        for slime in self.slimes.targets():

            size = max(slime.rect.width, slime.rect.height) / 2

            dist = math.hypot(
                slime.rect.centerx - cx,
                slime.rect.centery - cy
            )

            if dist <= radius + size:
                slime.take_damage(damage)

        for spider in self.spiders.targets():

            size = max(spider.rect.width, spider.rect.height) / 2

            dist = math.hypot(
                spider.rect.centerx - cx,
                spider.rect.centery - cy
            )

            if dist <= radius + size:
                spider.take_damage(damage)


    def _mouse_world(self):

        mx, my = pygame.mouse.get_pos()

        return (
            (self.camera.x + mx) / self.camera.zoom,
            (self.camera.y + my) / self.camera.zoom
        )

    def _attack_pivot(self):

        rect = self.player.image_rect

        zoom = max(1, self.camera.zoom)

        return (
            rect.centerx,
            rect.bottom - rect.height * TORSO_HEIGHT / zoom
        )

    def _spawn_dummy(self):

        px, py = self.player.rect.center

        for _ in range(20):

            angle = random.random() * math.tau
            distance = random.randint(100, 180)

            x = px + math.cos(angle) * distance
            y = py + math.sin(angle) * distance

            rect = pygame.Rect(
                0,
                0,
                40,
                40
            )

            rect.center = (
                int(x),
                int(y)
            )

            if self.collision_map.can_move(rect):
                self.dummies.append(
                    TrainingDummy(
                        int(x),
                        int(y)
                    )
                )
                return

    def _update_dummies(self, dt):

        for dummy in self.dummies:

            dummy.update(
                dt
            )

    def _update_map2_finale(self, dt):
        """Cuando ya no queda ninguna de las arañas del cuarto de entrada
        empieza el final (Map2Finale). Una sola vez por partida."""

        finale = self.map2_finale

        if finale is not None:

            finale.update(dt)

            if finale.done:

                self.map2_finale = None
                self.map2_finale_done = True

                self._save()

            return

        if (
            self.map2_finale_done
            or self.map2_scene is not None
            or self.tutorial is not None
            or self.state != "playing"
            or getattr(self, "current_map", "mapa1") != "mapa2"
            or not self.spiders.group_cleared()
        ):

            self._finale_wait = 0.0

            return

        from world import map2_intro

        self._finale_wait += dt

        if self._finale_wait >= map2_intro.FINALE_DELAY:

            self._finale_wait = 0.0

            self.map2_finale = Map2Finale(self)
            self.map2_finale.start()

    def _update_map2_rescue(self, dt):
        """Cuando sale la horda de Aurantulas del final empieza el rescate
        (Map2Rescue): Cenizo se asusta, llega el Farolero y las espanta con
        una onda de luz. Una sola vez por partida."""

        rescue = self.map2_rescue

        # saliste del mapa 2 en medio de la escena: se cancela
        if rescue is not None and getattr(self, "current_map", "mapa1") != "mapa2":

            old = getattr(rescue, "_old_smooth", None)

            if old is not None:
                self.camera.smoothing = old

            self.map2_rescue = None

            return

        if rescue is not None:

            rescue.update(dt)

            if rescue.done:

                self.map2_rescue = None
                self.map2_rescue_done = True

                self.farolero = FaroleroNPC(self)

                self._save()

            return

        if (
            self.map2_rescue_done
            or self.map2_finale is not None
            or self.map2_scene is not None
            or self.tutorial is not None
            or self.state != "playing"
            or getattr(self, "current_map", "mapa1") != "mapa2"
        ):
            return

        # hay horda en camino: arranca el rescate (Cenizo, el Farolero...)
        if self.spiders.horde_t is None or not self.spiders.horde:
            return

        self.map2_rescue = Map2Rescue(self)
        self.map2_rescue.start()

    def _update_map_zoom(self, dt):
        """Mapa 2: al terminar la intro la camara se abre (mas zoom afuera)
        para ver mas del lugar y las arañas. Se hace con un fundido corto
        (oscurece, cambia el zoom y se aclara). En otro mapa vuelve al zoom
        normal enseguida."""

        from world import map2_intro

        cam = self.camera

        in_map2 = getattr(self, "current_map", "mapa1") == "mapa2"

        want = self.base_zoom

        # contra Ysmar la camara se aleja para ver todo el circulo
        if self.ysmar.fighting:
            want = 3

        if in_map2 and self.map2_scene is None:
            want = map2_intro.MAP2_ZOOM

        fx = self._zoom_fx

        if fx is None:

            if cam.zoom == want:
                return

            if not in_map2 or self.state != "playing":

                cam.set_zoom(want)
                cam.update(self.player)

                return

            self._zoom_fx = {"phase": "out", "t": 0.0}

            return

        # se salio del mapa 2 en medio del fundido
        if not in_map2:

            cam.set_zoom(want)
            cam.update(self.player)

            self._zoom_fx = None

            return

        fx["t"] += dt

        if fx["phase"] == "out":

            if fx["t"] >= map2_intro.ZOOM_FADE_OUT:

                cam.set_zoom(want)
                cam.update(self.player, focus=self._cinematic_focus())

                fx["phase"] = "in"
                fx["t"] = 0.0

        elif fx["t"] >= map2_intro.ZOOM_FADE_IN:

            self._zoom_fx = None

    def _draw_zoom_fade(self):
        """El fundido negro del cambio de zoom."""

        fx = self._zoom_fx

        if fx is None:
            return

        from world import map2_intro

        if fx["phase"] == "out":
            k = fx["t"] / max(0.01, map2_intro.ZOOM_FADE_OUT)
        else:
            k = 1.0 - fx["t"] / max(0.01, map2_intro.ZOOM_FADE_IN)

        k = max(0.0, min(1.0, k))

        if k <= 0.0:
            return

        size = self.screen.get_size()

        surf = self._zoom_fade_surf

        if surf is None or surf.get_size() != size:

            surf = pygame.Surface(size)
            surf.fill((0, 0, 0))

            self._zoom_fade_surf = surf

        surf.set_alpha(int(255 * k))

        self.screen.blit(surf, (0, 0))

    def _cinematic_focus(self):

        if self.ysmar.fighting:
            return (*YSMAR_CENTER, 1.0, 0.5)

        # escena del mapa 2: la camara mira entre el jugador y el monstruo
        scene = getattr(self, "map2_scene", None)

        if scene is not None:

            focus = scene.camera_focus()

            if focus is not None:
                return focus

        # final del combate: la camara se desplaza hacia el monstruo
        finale = getattr(self, "map2_finale", None)

        if finale is not None:

            focus = finale.camera_focus()

            if focus is not None:
                return focus

        # rescate: la camara se desplaza hacia el tipo que aparece
        rescue = getattr(self, "map2_rescue", None)

        if rescue is not None:

            focus = rescue.camera_focus()

            if focus is not None:
                return focus

        # vista epica: mientras entra el jefe la camara lo mira a el
        for arena in self.arenas:

            cinematic = getattr(arena, "cinematic", None)

            if cinematic is None or not cinematic.active:
                continue

            focus = cinematic.camera_focus()

            if focus is not None:
                return focus

        return None

    def cinematic_lock(self):

        # mientras entra o cae el jefe, el jugador mira (no se mueve ni pega)
        return self.ysmar_cine.active or any(
            getattr(a, "cinematic", None) is not None and a.cinematic.active
            for a in self.arenas
        )

    # ---- los NPC se cubren si intentas pegarles (no atacan)

    def _npc_guard_candidates(self):
        """(clave, objeto, rect del cuerpo en el mundo) de cada NPC con el
        que el jugador podria chocar al pegar en este mapa."""

        found = []

        if self._m1_here():

            for npc in self.npcs:

                r = npc.body_rect(self.camera.zoom)

                if r.width > 0:
                    found.append((npc.key, npc, r))

            sk = self.shopkeeper

            r = pygame.Rect(0, 0, 26, 24)
            r.midbottom = sk.ANCHOR

            found.append(("escupin", sk, r))

        elif (
            self.farolero is not None
            and getattr(self.farolero, "visible", False)
        ):

            hit = self.farolero.hitbox()

            r = hit.inflate(8, 16)
            r.bottom = hit.bottom + 2

            found.append(("farolero", self.farolero, r))

        return found

    def _npc_guard_target(self, ranged=False):
        """El NPC al que llegaria el golpe (o la bola de fuego, con
        `ranged`) que vas a dar, o None."""

        if self.tutorial is not None or self.state != "playing":
            return None

        px, py = self._attack_pivot()
        aim = self.melee.aim

        if ranged:

            mx, my = self._mouse_world()

            if math.hypot(mx - px, my - py) >= AIM_DEADZONE:
                aim = math.atan2(my - py, mx - px)

            return self._npc_in_fire_line(px, py, aim)

        reach = OUTER_RADIUS * 1.35 + 8

        for cand in self._npc_guard_candidates():

            rect = cand[2]

            nx = min(max(px, rect.left), rect.right)
            ny = min(max(py, rect.top), rect.bottom)

            if math.hypot(nx - px, ny - py) > reach:
                continue

            dx = rect.centerx - px
            dy = rect.centery - py
            dist = math.hypot(dx, dy)

            size = max(rect.width, rect.height) / 2
            margin = size / max(dist, 1.0) + 0.3

            diff = abs(
                (math.atan2(dy, dx) - aim + math.pi) % math.tau - math.pi
            )

            if dist < size or diff <= self.melee.half_arc + margin:
                return cand

        return None

    def _npc_in_fire_line(self, px, py, aim, length=260):
        """El primer NPC que cruzaria una bola de fuego (sin paredes en el
        medio), o None."""

        end = (px + math.cos(aim) * length, py + math.sin(aim) * length)

        ground = max(0.0, self.player.rect.centery - py)

        for cand in self._npc_guard_candidates():

            hit = cand[2].inflate(8, 8).clipline((px, py), end)

            if not hit:
                continue

            hx, hy = hit[0]
            steps = int(math.hypot(hx - px, hy - py) // 8)

            clear = all(
                self.collision_map.point_is_walkable(
                    px + (hx - px) * i / (steps + 1),
                    py + (hy - py) * i / (steps + 1) + ground,
                )
                for i in range(1, steps + 1)
            )

            # el vendedor esta detras del mostrador: ahi no se mira la pared
            if clear or cand[0] == "escupin":
                return cand

        return None

    def _draw_npc_guard(self):
        """El escudo que aparece delante del NPC que se esta cubriendo."""

        guard = getattr(self, "_npc_guard_fx", None)

        if guard is None:
            return

        rect, ang, start = guard

        t = time.monotonic() - start

        if t > 1.6:
            self._npc_guard_fx = None
            return

        dest = self.camera.apply(rect)

        r = int(max(dest.width, dest.height) * 0.62) + 6
        r += int(6 * max(0.0, 1.0 - t / 0.18))     # golpecito al aparecer

        alpha = int(230 * min(1.0, (1.6 - t) / 0.4))

        surf = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)

        mid = r + 4

        # arco del lado del jugador (ang apunta del jugador al NPC)
        back = ang + math.pi

        points = [
            (mid + math.cos(back + a / 10.0) * r,
             mid + math.sin(back + a / 10.0) * r)
            for a in range(-10, 11)
        ]

        pygame.draw.lines(surf, (120, 170, 255, alpha // 2), False, points, 9)
        pygame.draw.lines(surf, (225, 240, 255, alpha), False, points, 4)

        screen_pos = surf.get_rect(center=dest.center)

        self.screen.blit(surf, screen_pos)

    def _npc_defends(self, cand):
        """El golpe se frena: el personaje se cubre y te pregunta que
        intentas (frase segun su caracter; si insistes, mas dura)."""

        key, obj, rect = cand

        n = self._npc_provoked.get(key, 0)
        self._npc_provoked[key] = n + 1

        lines = NPC_GUARD_LINES[key]
        line = lines[min(n, len(lines) - 1)]

        px, py = self.player.rect.center

        if hasattr(obj, "defend"):
            obj.defend((px, py))

        # que no siga disparando/pegando solo mientras te habla
        self._fire_hold = False

        # chispas azules de la guardia, entre los dos
        ang = math.atan2(rect.centery - py, rect.centerx - px)

        self.fx.hit(
            px + (rect.centerx - px) * 0.7,
            py + (rect.centery - py) * 0.7,
            angle=ang + math.pi,
            color=(210, 225, 255),
        )

        audio.play("shield_up")

        self._npc_guard_fx = (rect.copy(), ang, time.monotonic())

        size = (self.width, self.height)

        if key in ("guerrero", "enano"):
            dialog = NPCDialog(size, key, pages=[line])

        elif key == "escupin":
            dialog = ShopkeeperDialog(size, pages=[line])
            dialog.no_shop = True

        else:
            dialog = RescuerDialog(size, pages=[line])

        self.tutorial = dialog

    def _attack(self, buffered=False):
        """`buffered=True` solo cuando viene de un click: si el golpe todavia
        no esta listo, el click se guarda un instante (ver ATTACK_BUFFER)."""

        if self.state != "playing":
            return

        if self.cinematic_lock():
            return

        if not self.has_match:
            self.show_message("Necesitas una luz")
            return

        if self.player.grabbed:
            return

        if self._fire_available() and self.attack_mode == "fuego":

            # a los NPC tampoco se les dispara
            guard = (
                self._npc_guard_target(ranged=True)
                if self.fire_cooldown <= 0 else None
            )

            if guard is not None:

                self.attack_buffer.clear()
                self._npc_defends(guard)

                return

            if not self._shoot_fireball() and buffered:
                self.attack_buffer.arm()

            return

        if not self.melee.can_attack():

            if buffered:
                self.attack_buffer.arm()

            return

        # no se les puede pegar a los NPC: el golpe se frena antes de salir,
        # el personaje se cubre y te pregunta que intentas
        guard = self._npc_guard_target()

        if guard is not None:

            self.attack_buffer.clear()
            self._npc_defends(guard)

            return

        if not self.melee.start():
            return

        self.attack_buffer.clear()

        audio.play("swing")

        self._break_invis()

        if not self.melee.fury and self.ira_timer <= 0:

            self.vida -= light_stats(
                self.light_type
            )["golpe_costo"] * self._first_match_mult()

    CHEST_REACH = 14    # px alrededor del cofre en los que F funciona

    def start_caja_mago(self):
        """Al aceptar la mision 10 (gancho `al_aceptar` de world/quests.py):
        la caja aparece cerrada en el nicho."""

        self.tijeretas.start(self)

    def start_ysmar(self):
        """Al aceptar la mision: Ysmar espera junto al reloj."""

        self.show_message("Ysmar espera en la sala del reloj")

    def _update_ysmar(self, dt):
        """Empieza, mueve y termina la pelea contra el Cereo verde."""

        boss = self.ysmar
        book = getattr(self, "quests", None)
        quest = book.current() if book is not None else None

        wanted = (
            quest is not None and book.active and not book.event_done
            and quest.get("id") == "ysmar" and self._m1_here()
        )

        center = pygame.Vector2(self.player.rect.center)
        last, self._ysmar_prev = self._ysmar_prev, pygame.Vector2(center)

        cine = self.ysmar_cine

        # si ya lo habias vencido antes, su ficha aparece igual
        if book is not None and any(
                q["id"] == "ysmar" for q in book.quests[:book.index]):
            self.discover_enemy("ysmar")

        if not wanted:
            if boss.state != "idle":
                boss.reset()
                cine.cancel()
            return

        if boss.state == "idle":

            # ya lo viste: te espera en el medio hasta que aprietes F
            if self.ysmar_met:
                boss.wait()

            elif (self.has_match
                    and center.distance_to(YSMAR_CENTER) <= YSMAR_TRIGGER):
                self._present_ysmar(True)

        if boss.present:
            boss.push_out(self.player.rect)

        if boss.fighting and boss.state not in ("intro", "ready"):
            self.discover_enemy("ysmar")

        if boss.state == "waiting":
            boss.near = center.distance_to(YSMAR_CENTER) <= YSMAR_TRIGGER
            return

        if not boss.present:
            return

        if cine.active:
            cine.update(dt, self, boss)

            # termino de aparecer: el titulo
            if cine.active and boss.state == "ready" and cine.title is None \
                    and cine.closing is None:
                self._ysmar_title()

            if cine.dialog_pending and self.tutorial is None:
                self._ysmar_talk(cine.take_dialog())

        elif boss.state == "ready":
            boss.begin_fight()

        edge = None

        if boss.state not in ("intro", "ready"):
            edge = boss.keep_inside(self.player)

        center = pygame.Vector2(self.player.rect.center)

        velocity = pygame.Vector2()

        if last is not None and dt > 0:
            velocity = (center - last) / dt

            # un teletransporte no es correr
            if velocity.length() > 130:
                velocity.scale_to_length(130)

        hit = boss.update(dt, center, self.player.rect, velocity)

        # querer salir del circulo tambien cuesta una flame
        if hit is None and boss.fighting:
            hit = edge

        if hit is not None and self.player.hurt(hit):
            self.take_damage(0.10, source=boss)

        while boss.events:
            boss.events.pop()
            self.fx.shake(9.0, 0.6)
            self.fx.flash(0.35, (120, 255, 160), 0.3)

        if boss.dead:
            self._drop_ysmar_skuggas(boss.pos)
            book.complete_event(self, "ysmar")
            self.show_message("Ysmar descansa")

    def _present_ysmar(self, first):
        """Modo cine: aparece en el medio, titulo y despues habla."""

        cine = self.ysmar_cine
        cine.start_intro(self, first, self.ysmar)
        cine.label = self.ysmar.title[0]     # sin repetir "El Cereo verde"
        self.ysmar.start(cine.intro_time(first), walk=first)

    def _ysmar_title(self):

        cine = self.ysmar_cine
        x, y = self.ysmar.pos

        cine.title = (*self.ysmar.title, (150, 245, 160))
        cine.title_t = 0.0

        self.fx.shake(10.0, 0.8)
        self.fx.flash(0.5, (120, 255, 160), 0.3)
        self.fx._ring(x, y, 8, 200, 1.4, (120, 255, 160), 6)
        audio.play("boss_roar")

    def _ysmar_talk(self, first):

        size = (self.width, self.height)

        if not first:
            self.tutorial = YsmarDialog(
                size, pages=[random.choice(YSMAR_TAUNTS)])
            return

        def ostragar():
            # Ostragar contesta en su panel, con su cara (una sola vez)
            self.ysmar_met = True
            self.tutorial = NPCDialog(
                size, OSTRAGAR_KEY,
                pages=["No me voy a meter en tus asuntos, niño."])

        self.tutorial = YsmarDialog(size)
        self.tutorial.on_close = ostragar

    def _drop_ysmar_skuggas(self, pos):
        """Las 3 Skugga saltan de donde cayo (las monedas las da Tumbaldo)."""

        for n in range(3):
            shadow = WorldItem("sombra", pos.x, pos.y)
            shadow.value = 1
            shadow.start_fly(
                (pos.x, pos.y), self._death_landing(pos.x, pos.y),
                delay=n * 0.15, height=30, duration=0.6)
            self.world_items.append(shadow)

    def start_reloj_cera(self):
        """Al aceptar la mision 11 (gancho `al_aceptar`): el reloj de cera
        ya se puede reparar con las velas."""

        self.reloj.activar()

    def _reloj_resuelto(self):
        """El puzzle del reloj se completo: la mision 11 queda cumplida."""

        book = getattr(self, "quests", None)

        if book is not None:
            book.complete_event(self, "reloj_cera")

        # el papel del mago era un sello: al volver a andar el reloj se
        # rompe y sus hojas salen volando (las 4 paginas de la mision 12)
        for slot, it in enumerate(self.hud.items):

            if it == "papel_mago":

                self.hud.items[slot] = None
                self.hud.counts[slot] = 0

                self.show_message(
                    "El sello del papel se rompió: ¡las hojas salen volando!",
                    (255, 230, 170),
                )
                break

    def _sync_reloj(self):
        """Cada cuadro: aparece al cobrar la mision 10, se activa si la 11
        esta en curso y solo existe en el mapa 1."""

        book = self.quests

        if any(q["id"] == "caja_mago" for q in book.quests[:book.index]):
            self.reloj.aparecer()

        current = book.current()

        if book.active and current is not None and current["id"] == "reloj_cera":
            self.reloj.activar()

        self.reloj.set_here(self._m1_here())

    def _chest_in_reach(self):

        # los cofres ya no se abren a golpes: se abren con F estando cerca
        # (asi se puede pelear con slimes al lado de un cofre sin abrirlo)
        best = None
        best_dist = None

        for chest in self.chests.chests:

            if chest.busy:
                continue

            zone = chest.block.inflate(
                self.CHEST_REACH * 2, self.CHEST_REACH * 2
            )

            if not zone.colliderect(self.player.rect):
                continue

            dist = pygame.Vector2(chest.rect.center).distance_to(
                self.player.rect.center
            )

            if best is None or dist < best_dist:
                best, best_dist = chest, dist

        return best

    def _use_chest(self, chest):

        # F cuenta como un golpe al cofre: destello + sacudida + sonido
        audio.play("door_hit")

        chest.take_damage(1)

        if chest.ready:
            self._open_chest(chest)
        else:
            self.show_message(f"Faltan {format_time(chest.cooldown)}")

    def _shadows_here(self):
        """Todas las skuggas que esperan en el mapa actual."""

        cur = getattr(self, "current_map", "mapa1")

        return [sh for sh in self.shadows if sh.map == cur]

    def _shadow_here(self):

        return bool(self._shadows_here())

    def _hit_shadow(self, shadow):

        audio.play("door_hit")

        if self.debug_dano:
            while not shadow.take_damage():
                pass
            self._release_shadow(shadow)
            return

        if not shadow.take_damage():

            # cada golpe tira particulas negras: un par al principio y mas
            # cuanto mas rota esta
            cx, cy = shadow.rect.center

            self.fx.shadow_dust(cx, cy, shadow.hits)

            left = shadow.remaining

            self.show_message(
                f"Skugga: faltan {left} golpe{'s' if left != 1 else ''}"
            )

            return

        self._release_shadow(shadow)

    def _shadow_icons(self, shadow):

        icons = []

        for item_id, _ in shadow.items():

            icon = load_icon(item_id)

            if icon is not None:
                icons.append(icon)

        return icons

    def _plan_shadow_loot(self, shadow):

        """Reparte lo que guardaba la sombra en tu inventario, de a uno, sin
        tocarlo todavia. Devuelve (entran, sobran): entran es una lista de
        (item_id, casillero) y sobran los item_id que no tienen lugar.

        Cada cosa intenta volver a su casillero original; si esta ocupado
        con otra cosa, busca cualquier otro lugar. Un casillero ocupado no
        frena al resto: se llena todo lo que se pueda."""

        items = list(self.hud.items)
        counts = list(self.hud.counts)

        entran = []
        sobran = []

        for i, slot in enumerate(shadow.slots):

            if not slot:
                continue

            item_id, count = slot[0], int(slot[1])

            for _ in range(count):

                target = self._slot_for(item_id, items, counts, prefer=i)

                if target is None:
                    sobran.append(item_id)
                    continue

                if items[target] is None:
                    items[target] = item_id
                    counts[target] = 1
                else:
                    counts[target] += 1

                entran.append((item_id, target))

        return entran, sobran

    def _burst_spot(self, cx, cy):

        """Donde cae lo que sale de la sombra al explotar: cerca, para que
        despues el iman lo levante."""

        for _ in range(12):

            angle = random.uniform(0, math.tau)
            dist = random.uniform(16, 34)

            x = cx + math.cos(angle) * dist
            y = cy + math.sin(angle) * dist

            if self.collision_map.point_is_walkable(int(x), int(y)):
                return (x, y)

        return (cx, cy)

    def _release_shadow(self, shadow):
        """Se rompio: explota con particulas negras y los restos se hunden
        en el piso. Lo que guardaba sale disparado y el iman lo trae hacia
        vos. Lo que entra en tu inventario se guarda solo; lo que no entra
        sale volando con fisicas."""

        audio.play("door_break")

        cx, cy = shadow.rect.center

        self.fx.hit(cx, cy, heavy=True, light=self.light_type)
        self.fx.shadow_blast(cx, cy)

        entran, sobran = self._plan_shadow_loot(shadow)

        for item_id, slot in entran:

            it = WorldItem(item_id, cx, cy)
            it.death_drop = True

            # sale de la sombra en un arco y despues lo atrae el iman
            it._sh_target = slot
            it._sh_t = 0.0
            it._sh_x = None
            it._sh_trail = []
            it._sh_ang = 0.0
            it._sh_spin = random.choice((-1.0, 1.0))

            it.start_fly(
                (cx, cy),
                self._burst_spot(cx, cy),
                delay=random.uniform(0.0, 0.14),
                height=random.uniform(22, 38),
                duration=random.uniform(0.32, 0.46),
                fancy=True,
            )

            self.world_items.append(it)

        for item_id in sobran:

            it = WorldItem(item_id, cx, cy)
            it.death_drop = True

            # no entra: sale volando con fisicas (rebota y da saltitos)
            it.start_fly(
                (cx, cy),
                self._death_landing(cx, cy),
                delay=random.uniform(0.0, 0.35),
                height=random.uniform(24, 44),
                duration=random.uniform(0.5, 0.8),
                toss=True,
            )

            self.world_items.append(it)

        if entran and sobran:
            self.show_message(
                f"Recuperaste {len(entran)}, {len(sobran)} salieron volando"
            )

        elif sobran:
            self.show_message("¡Inventario lleno! Tus cosas salieron volando")

        else:
            self.show_message("¡Recuperaste tus cosas!")

        # los restos se quedan hundiendose en el piso un rato
        shadow.start_sink()
        self.shadow_remains.append(shadow)

        if shadow in self.shadows:
            self.shadows.remove(shadow)

        self._save()

    def _shadow_loot_update(self, item, dt):

        """Item que salio de la sombra: flota un ratito y despues vuela hacia
        el jugador como si lo atrajera un iman, con espiral y estela."""

        if getattr(item, "_sh_x", None) is None:
            item._sh_x, item._sh_y = (float(v) for v in item.rect.center)

        t = item._sh_t + dt
        item._sh_t = t

        item._sh_ang = (item._sh_ang + item._sh_spin * 540.0 * dt) % 360.0

        px, py = self.player.rect.center
        py -= 8   # apunta al pecho, no a los pies

        x, y = item._sh_x, item._sh_y

        dx, dy = px - x, py - y
        dist = math.hypot(dx, dy)

        if dist <= SHADOW_LOOT_CATCH:
            self._shadow_loot_absorb(item)
            return

        if t > SHADOW_LOOT_MAX:
            # no llego (una pared en el medio): sale volando
            self._shadow_loot_scatter(item)
            return

        if t < SHADOW_LOOT_WAKE:

            # despierta: se levanta y gira en el lugar
            k = t / SHADOW_LOOT_WAKE

            item._lift = 14.0 * math.sin(k * math.pi / 2)
            item.rect.center = (round(x), round(y))

            return

        # acelera cada vez mas: arranca suave y termina como un disparo
        u = min(1.0, (t - SHADOW_LOOT_WAKE) / 0.9)

        speed = (
            SHADOW_LOOT_SPEED0
            + (SHADOW_LOOT_SPEED1 - SHADOW_LOOT_SPEED0) * (u ** 1.6)
        )

        nx, ny = dx / dist, dy / dist

        # espiral: un empuje de costado que se apaga al acercarse
        swirl = (
            item._sh_spin * 0.6
            * (1.0 - min(1.0, dist / 160.0))
            * min(1.0, (t - SHADOW_LOOT_WAKE) / 0.3)
        )

        mx = nx - ny * swirl
        my = ny + nx * swirl

        norm = max(0.01, math.hypot(mx, my))

        step = min(speed * dt, dist)

        tx = x + mx / norm * step
        ty = y + my / norm * step

        walk = self.collision_map.point_is_walkable

        if walk(tx, ty):
            x, y = tx, ty
        elif walk(tx, y):
            x = tx
        elif walk(x, ty):
            y = ty

        item._sh_x, item._sh_y = x, y

        # vuela alto cuando esta lejos y baja al llegar
        item._lift = 3.0 + 11.0 * min(1.0, dist / 140.0)

        trail = item._sh_trail
        trail.append((x, y - item._lift))

        if len(trail) > MAGNET_TRAIL + 2:
            del trail[0]

        item.rect.center = (round(x), round(y))

    def _shadow_loot_absorb(self, item):

        """Llego al jugador: se guarda en su inventario. Si ya no hay lugar
        (se lleno mientras venia), sale volando con fisicas."""

        slot = self._free_slot_for(item.item_id, prefer=item._sh_target)

        if slot is None:
            self._shadow_loot_scatter(item)
            return

        if self.hud.items[slot] is None:
            self.hud.items[slot] = item.item_id
            self.hud.counts[slot] = 1
        else:
            self.hud.counts[slot] += 1

        self.fx.magnet_absorb(
            item.rect.centerx, item.rect.centery,
            self.fx.item_color(item)
        )

        audio.play("pickup")

        item._sh_t = None
        item._sh_trail = None

        if item in self.world_items:
            self.world_items.remove(item)

        # cuando llego el ultimo, se guarda el inventario
        if not any(
            getattr(i, "_sh_t", None) is not None for i in self.world_items
        ):
            self._save()

    def _shadow_loot_scatter(self, item):

        """No hay lugar para lo que venia volando: sale disparado con
        fisicas desde donde esta."""

        ix, iy = item.rect.center

        item._sh_t = None
        item._sh_x = None
        item._sh_trail = None
        item._lift = 0.0

        item.start_fly(
            (ix, iy),
            self._death_landing(ix, iy),
            delay=0.0,
            height=random.uniform(22, 36),
            duration=random.uniform(0.5, 0.75),
            toss=True,
        )

    def _melee_hits(self, pivot):

        if not self.melee.swinging and not self.melee.final_pass:
            return

        targets = [t for a in self.arenas for t in a.targets()]
        targets += list(self.doors.doors)

        targets += [d for d in self.dummies if not d.dead] if self._m1_here() else []
        targets += self.slimes.targets()
        targets += self.spiders.targets()
        targets += self.ysmar.targets()

        targets.extend(self._shadows_here())

        for target in self.melee.new_hits(targets, pivot):

            if self.melee.heavy:
                self.melee.add_impact(target.rect.center)

            self._hit_target(
                target,
                self.melee.damage,
                free=self.melee.fury
            )

    def _update_charge(self, dt, pivot):

        charge = self.charge
        charge.update(dt, self.player.movement, self.collision_map)

        if not charge.holding:
            return

        # disparando, mantener el click ya hace otra cosa
        if (
            self.state != "playing"
            or not self.has_match
            or self.player.grabbed
            or self.player.trapped
            or self.tutorial is not None
            or self.inventory_panel is not None
            or self._slot_drag is not None
            or self.cinematic_lock()
            or (self._fire_available() and self.attack_mode == "fuego")
        ):
            charge.cancel()
            return

        if pygame.mouse.get_pressed()[0]:

            if charge.hold(dt):
                audio.play("shield_up")

            return

        if charge.ready:
            self._release_charge(pivot)
        else:
            charge.cancel()

    def _release_charge(self, pivot):

        charge = self.charge
        aim = self.melee.aim

        if self._npc_guard_target() is not None:
            charge.cancel()
            return

        targets = [t for a in self.arenas for t in a.targets()]
        targets += [d for d in self.dummies if not d.dead] if self._m1_here() else []
        targets += self.slimes.targets()
        targets += self.spiders.targets()
        targets += self.ysmar.targets()
        targets.extend(self._shadows_here())

        self.melee.cancel()
        charge.release(pivot, aim)
        self._break_invis()

        audio.play("swing")
        audio.play("hit_heavy")

        if self.ira_timer <= 0:
            self.vida -= light_stats(
                self.light_type
            )["golpe_costo"] * self._first_match_mult()

        damage = self.melee.damage * DAMAGE_MULT

        for target in targets:

            # cofres y puertas no se empujan ni se rompen con esto
            if isinstance(target, Chest):
                continue

            zone = charge.zone(target, pivot, aim)

            if zone is None:
                continue

            if zone == "tajo":
                self.melee.add_impact(target.rect.center)
                self._hit_target(target, damage, free=True)

            # los jefes y los pesados reciben el golpe pero no se mueven
            if not (
                isinstance(target, (Golem, Hongun, TrainingDummy) + BOSS_TYPES)
                or getattr(target, "is_boss", False)
            ):
                charge.push(target, pivot)

    def _update_fx(self, dt):

        for sh in self.shadows:
            sh.update(dt)

        for rem in self.shadow_remains:

            rem.update(dt)

            if random.random() < dt * 9:
                self.fx.shadow_wisp(*rem.rect.center)

        self.shadow_remains = [
            r for r in self.shadow_remains if not r.sink_done
        ]

        self.fx.update(dt)
        self.use_anims.update(dt)
        self.held_item.update(dt)

        if self.intro_t is not None:

            self.intro_t += dt

            if self.intro_t >= INTRO_TIME:
                self.intro_t = None

        if self.melee.swinging:

            ang = self.melee.current_angle
            pvx, pvy = self._attack_pivot()
            reach = 24 * (1.35 if self.melee.heavy else 1.0)

            self.fx.swing_sparks(
                pvx + math.cos(ang) * reach,
                pvy + math.sin(ang) * reach,
                ang, self.melee.heavy, self.melee.fury, self.light_type
            )

        if self.yshield_timer > 0:

            self.fx.emit_aura(
                "yshield", *self.player.rect.center, 15,
                (255, 225, 90), dt, rate=16
            )

        if not self.has_match or self._light_radius_px < 8:
            return

        z = max(1, self.camera.zoom)
        px, py = self.player.rect.center
        r = self._light_radius_px / z

        if self.polvora_timer > 0:
            self.fx.emit_aura(
                "polvora", px, py, r, (255, 150, 50), dt, rate=26
            )

        if self.repel_timer > 0:
            self.fx.emit_aura(
                "repel", px, py, r, REPEL_RING_COLOR, dt, rate=14
            )

        if self._magnet_active():
            self.fx.emit_aura(
                "iman", px, py, self._magnet_radius(), (120, 190, 255), dt,
                rate=10, inward=True
            )

        if self.fury_active_fx():
            self.fx.emit_aura(
                "furia", px, py, 6, (255, 70, 50), dt, rate=30
            )

    def fury_active_fx(self):

        return bool(getattr(self.melee, "fury", 0) and self.melee.fury)

    GLOW_COLORS = {
        "fosforo": (255, 175, 80),
        "vela": (255, 190, 95),
        "antorcha": (255, 120, 45),
    }

    def _tint_elder_light(self, wx, wy, radius):
        """Filtro naranja redondo y difuminado sobre la luz del viejo."""

        r = max(8, int(round(radius / 4.0)) * 4)

        cache = getattr(self, "_elder_tint_cache", None)

        if cache is None:
            cache = self._elder_tint_cache = {}

        surf = cache.get(r)

        if surf is None:

            surf = pygame.Surface((r * 2, r * 2))
            surf.fill((255, 255, 255))

            for i in range(r, 0, -1):

                # 0 en el borde, 1 desde la mitad hacia adentro
                k = min(1.0, (1.0 - i / r) * 2.0)

                color = tuple(
                    int(255 + (c - 255) * k) for c in ELDER_TINT
                )

                pygame.draw.circle(surf, color, (r, r), i)

            cache[r] = surf

        center = (
            int(wx * self.camera.zoom - self.camera.x),
            int(wy * self.camera.zoom - self.camera.y),
        )

        self.screen.blit(
            surf, surf.get_rect(center=center),
            special_flags=pygame.BLEND_RGB_MULT
        )

    def _draw_warm_glows(self, sources):

        t = pygame.time.get_ticks() / 1000.0

        shadow_ids = {id(s) for s in getattr(self, "_shadow_src", ())}

        guard_ids = {id(s) for s in getattr(self, "_guard_src", ())}

        elder_ids = {id(s) for s in getattr(self, "_elder_src", ())}

        for i, src in enumerate(sources):

            if id(src) in elder_ids:

                # Emberbeard: naranja suave, sin llamar mucho la atencion.
                # Primero tiñe lo que alumbra (quita verde y azul, asi el
                # pasto no lo vuelve amarillo) y despues suma un resplandor
                wx, wy, radius = src

                self._tint_elder_light(wx, wy, radius)

                self.light.add_glow(
                    self.screen, self.camera, wx, wy, radius,
                    ELDER_GLOW_COLOR,
                    ELDER_GLOW_INTENSITY + 0.03 * math.sin(t * 2.0),
                )
                continue

            if id(src) in guard_ids:

                # Ostragar: dorado casi blanco, intenso y con un latido lento
                wx, wy, radius = src
                beat = 0.05 * math.sin(t * 2.2)

                self.light.add_glow(
                    self.screen, self.camera, wx, wy,
                    radius, (255, 196, 96), 0.5 + beat
                )
                self.light.add_glow(
                    self.screen, self.camera, wx, wy,
                    radius * 0.45, (255, 226, 160), 0.35 + beat
                )
                continue

            if id(src) in shadow_ids:
                continue

            wx, wy, radius = src

            if radius < 12:
                continue

            is_player = (
                self.has_match
                and int(wx) == int(self.player.rect.centerx)
                and int(wy) == int(self.player.rect.centery)
            )

            if is_player:

                color = self.GLOW_COLORS.get(self.light_type, (255, 180, 85))

                k = 0.5 + 0.08 * math.sin(t * 40 + 1.3) \
                    + 0.06 * math.sin(t * 23)

                self.light.add_glow(
                    self.screen, self.camera, wx, wy,
                    radius * 1.05, color, k
                )

            else:

                # el reflector del jefe es enorme: sin resplandor (cada
                # tamano nuevo seria un sprite gigante y trabaria la intro)
                if radius > 400:
                    continue

                self.light.add_glow(
                    self.screen, self.camera, wx, wy,
                    radius, (255, 170, 90),
                    0.28 + 0.05 * math.sin(t * 31 + i)
                )

        # resplandor celeste fantasmal de las sombras
        for wx, wy, radius in getattr(self, "_shadow_src", ()):

            self.light.add_glow(
                self.screen, self.camera, wx, wy, radius * 1.1,
                sombra_mod.GLOW_COLOR,
                sombra_mod.GLOW_INTENSITY + 0.03 * math.sin(t * 2.5),
            )

    def _anvil_push(self, target):
        """Yunque "Golpe repelente": empuja al enemigo (solo antorcha).

        No cambia el daño. Golem, Hongun y jefes no se mueven.
        """

        speed = yunque.push_speed(self)

        if speed <= 0:
            return

        if isinstance(target, (Golem, Hongun) + BOSS_TYPES):
            return

        vel = getattr(target, "vel", None)
        pos = getattr(target, "pos", None)

        if vel is None or pos is None:
            return

        away = pygame.Vector2(pos) - pygame.Vector2(self.player.rect.center)

        if away.length_squared() < 0.01:
            return

        target.vel = vel + away.normalize() * speed

        # mientras esta aturdido no corrige la velocidad: el empuje se nota
        if hasattr(target, "stun"):
            target.stun = max(target.stun, 0.30)

    def _hit_target(self, target, damage, free=False, fire_heavy=None):

        light = light_stats(self.light_type)

        # Ira: +50% de dano y los golpes no gastan luz. "base_damage" se usa
        # para decidir si el golpe se pinta como fuerte (no cambia con la ira).
        base_damage = damage

        if self.ira_timer > 0:

            damage = damage * self.ira_mult
            free = True

        tx, ty = target.rect.center
        px, py = self.player.rect.center

        is_fire = fire_heavy is not None

        if is_fire:
            hit_heavy = bool(fire_heavy)
        else:
            # En furia solo el 3er golpe del combo es "fuerte" (azul); la
            # antorcha hace 2 de dano base y no tiene que pintar todo azul.
            hit_heavy = bool(
                self.melee.heavy
                or (base_damage >= 2 and not self.melee.fury)
            )

        self.fx.hit(
            tx, ty,
            angle=math.atan2(ty - py, tx - px),
            heavy=hit_heavy,
            fury=bool(self.melee.fury) and not hit_heavy,
            light=self.light_type,
            fire=is_fire,
        )

        if isinstance(target, Door):

            if getattr(target, "is_gold", False) and not target.broken:

                if self._take_gold_key():

                    target.broken = True

                    audio.play("door_break")

                    self.show_message("¡Abriste la puerta de oro!")

                else:

                    target.resist()
                    audio.play("door_resist")

                    self.show_message(
                        "Necesitas la llave dorada del jefe de la Zona 1"
                    )

            elif not target.breakable:

                target.resist()
                audio.play("door_resist")

                if getattr(target, "is_final", False):
                    self.show_message(
                        "Esta puerta se abre poniendo las 2 gemas en los altares (F)"
                    )
                else:
                    self.show_message(
                        "Esta puerta no es posible de romper"
                    )

            elif target.kind not in light["rompe"]:

                target.resist()
                audio.play("door_resist")

                if target.kind == "azul":
                    self.show_message(
                        "Solo la antorcha puede romper esta puerta"
                    )
                else:
                    self.show_message(
                        "Tu luz no puede romper esta puerta"
                    )

            else:

                was_broken = target.broken

                cost = target.take_damage(damage)

                if target.broken and not was_broken:
                    achievements.add_counter("doors")

                audio.play(
                    "door_break" if target.broken else "door_hit"
                )

                if not free:
                    self.vida -= cost * self._first_match_mult()

        elif isinstance(target, Chest):

            audio.play("door_hit")

            target.take_damage(damage)

            if target.ready:

                self._open_chest(target)

            else:

                self.show_message(
                    f"Faltan {format_time(target.cooldown)}"
                )

        elif isinstance(target, Sombra):

            self._hit_shadow(target)

        else:

            audio.play(
                "hit_heavy" if self.melee.heavy or base_damage >= 2 else "hit"
            )

            if self.debug_dano:
                damage = INSTAKILL_DAMAGE

            target.take_damage(damage)

            self._anvil_push(target)


    def flashbang(self, x, y):

        self.flash_t = FLASH_TOTAL
        self.flash_pos = (x, y)

        audio.play("flashbang")

    def _update_flash(self, dt):

        if self.flash_t > 0:
            self.flash_t = max(0.0, self.flash_t - dt)

    def _draw_flashbang(self):

        if self.flash_t <= 0 or self.state != "playing":
            return

        w, h = self.screen.get_size()

        # Con "Flashes" apagado el destello es GRIS en vez de blanco, pero
        # tapa la pantalla exactamente igual (misma expansion, mismo tiempo
        # en opaco y mismo desvanecido). Asi nadie ve mas que el resto:
        # solo cambia el color, no cuanto se ve del juego.
        color = FLASH_SAFE_COLOR if flash_safe() else (255, 255, 255)

        elapsed = FLASH_TOTAL - self.flash_t

        if elapsed < FLASH_EXPAND:

            k = elapsed / FLASH_EXPAND
            k = 1.0 - (1.0 - k) ** 3

            cx = int(self.flash_pos[0] * self.camera.zoom - self.camera.x)
            cy = int(self.flash_pos[1] * self.camera.zoom - self.camera.y)

            radius = int((0.05 + 0.95 * k) * math.hypot(w, h))

            pygame.draw.circle(
                self.screen, color, (cx, cy), max(1, radius)
            )

            return

        if (
            self._flash_surf is None
            or self._flash_surf.get_size() != (w, h)
            or self._flash_surf_color != color
        ):

            self._flash_surf = pygame.Surface((w, h))
            self._flash_surf.fill(color)
            self._flash_surf_color = color

        if self.flash_t > FLASH_FADE:
            alpha = 255
        else:
            alpha = int(255 * self.flash_t / FLASH_FADE)

        self._flash_surf.set_alpha(alpha)

        self.screen.blit(self._flash_surf, (0, 0))


    def _fire_available(self):

        return self.has_match and self.light_type == "antorcha"

    def _hud_attack_mode(self):

        return self.attack_mode if self._fire_available() else None

    def _toggle_attack_mode(self):

        if self.state != "playing":
            return

        if not self._fire_available():

            self.show_message(
                "Solo la antorcha lanza bolas de fuego"
            )

            return

        if self.attack_mode == "golpe":

            self.attack_mode = "fuego"
            self.fire_combo = 0

            self.show_message("Bola de fuego")

        else:

            self.attack_mode = "golpe"
            self.fire_combo = 0

            self.show_message("Golpe comun")

    def _shoot_fireball(self):

        if self.fire_cooldown > 0:
            return False

        px, py = self._attack_pivot()
        mx, my = self._mouse_world()

        # mouse casi encima del personaje: el angulo seria inestable, se usa el
        # ultimo apuntado
        if math.hypot(mx - px, my - py) < AIM_DEADZONE:
            angle = self.melee.aim
        else:
            angle = math.atan2(my - py, mx - px)

        # la bola sale a la altura del torso; las paredes estan en el piso
        ground = max(0.0, self.player.rect.centery - py)

        x = px + math.cos(angle) * FIRE_MUZZLE
        y = py + math.sin(angle) * FIRE_MUZZLE

        if not self.collision_map.point_is_walkable(x, y + ground):
            x, y = px, py

        self.fire_combo += 1

        heavy = self.fire_combo >= FIRE_COMBO_SIZE

        damage = FIRE_DAMAGE * (FIRE_HEAVY_MULT if heavy else 1)

        self.fireballs.append(
            Fireball(x, y, angle, damage, heavy=heavy, ground=ground)
        )

        self.attack_buffer.clear()

        audio.play("fireball")

        self.fx.muzzle(x, y, angle, heavy)

        fury = self.melee.fury

        base_cooldown = FIRE_HEAVY_COOLDOWN if heavy else FIRE_COOLDOWN

        self.fire_cooldown = base_cooldown / (
            FIRE_FURY_SPEED if fury else 1.0
        )

        if heavy:

            self.fire_combo = 0
            self.fire_combo_timer = 0.0

        else:

            self.fire_combo_timer = FIRE_COMBO_WINDOW

        self.count_stat("fireballs")
        achievements.add_counter("fireballs")

        self._break_invis()

        if not fury and self.ira_timer <= 0:

            self.vida -= FIRE_COST * (
                FIRE_HEAVY_COST_MULT if heavy else 1.0
            )

        return True

    def _update_attack_buffer(self, dt):
        """Ejecuta el click guardado en cuanto el golpe/disparo esta listo."""

        if not self.attack_buffer.armed:
            return

        # si dejo de poderse pegar (menu, escena, sin luz...) el click se tira
        if (
            self.state != "playing"
            or self.player.grabbed
            or not self.has_match
            or self.shop is not None
            or self.pause_view is not None
            or self.inventory_panel is not None
            or self.tutorial is not None
            or self.cinematic_lock()
        ):
            self.attack_buffer.clear()
            return

        if self._fire_available() and self.attack_mode == "fuego":
            ready = self.fire_cooldown <= 0
        else:
            ready = self.melee.can_attack()

        if self.attack_buffer.tick(dt, ready):
            self._attack()

    def _update_fireballs(self, dt):

        self.fire_cooldown = max(0.0, self.fire_cooldown - dt)

        if self.fire_combo > 0:

            self.fire_combo_timer -= dt

            if self.fire_combo_timer <= 0:
                self.fire_combo = 0

        if self._fire_hold:

            if not pygame.mouse.get_pressed()[0]:

                self._fire_hold = False

            elif (
                self.state == "playing"
                and not self.player.grabbed
                and self._fire_available()
                and self.attack_mode == "fuego"
            ):

                # (_attack frena el disparo si apuntas a un NPC)
                self._attack()

        for burst in self.fire_bursts:
            burst.update(dt)

        self.fire_bursts = [
            b for b in self.fire_bursts if not b.done
        ]

        if not self.fireballs:
            return

        targets = [t for a in self.arenas for t in a.targets()]
        targets += list(self.doors.doors)
        targets += [d for d in self.dummies if not d.dead] if self._m1_here() else []
        targets += self.slimes.targets()
        targets += self.spiders.targets()
        targets += self.tijeretas.targets()
        targets += self.ysmar.targets()

        walkable = self.collision_map.point_is_walkable

        for ball in self.fireballs:

            hit = ball.update(dt, targets, walkable)

            if hit is not None:

                self._hit_target(
                    hit, ball.damage, free=True, fire_heavy=ball.heavy
                )

            if not ball.dead:

                self.fx.fire_trail(
                    ball.x, ball.y, ball.angle, ball.heavy, self.melee.fury
                )

            if ball.dead:

                if hit is None:
                    self.fx.fire_burst(ball.x, ball.y, ball.heavy)

                self.fire_bursts.append(
                    FireBurst(ball.x, ball.y, ball.heavy)
                )

        self.fireballs = [
            b for b in self.fireballs if not b.dead
        ]


    def _open_chest(self, chest):

        if not chest.ready:

            self.show_message(
                f"Faltan {format_time(chest.cooldown)}"
            )
            return

        chest.busy = True

        self.minigame_chest = chest

        self.minigame = ChestMinigame(
            self.screen.get_size()
        )

    def _finish_chest(self, success):

        chest = self.minigame_chest

        # fallar (o salir) del minijuego corta la racha de la mision de cofres
        if not success:
            for book in getattr(self, "quest_books", {}).values():
                book.racha_fallo(self)

        if chest is not None:

            chest.busy = False

            if success:

                self.chests.consume_use(chest)

                self.count_stat("chests_opened")
                achievements.add_counter("chests")

                self.world_items.extend(
                    self.chests.spawn_drops(
                        chest,
                        self.collision_map,
                        self.item_defs
                    )
                )

                chest.show_open()

                audio.play("chest_open")

                # explosion dorada al abrir (fx.chest_burst existia pero
                # nadie la llamaba)
                self.fx.chest_burst(*chest.rect.center)

        self.minigame = None
        self.minigame_chest = None


    def best_wave(self):

        # se usa la lista real: en el mapa 2 `self.arenas` esta vacia y la
        # tienda igual necesita saber hasta que oleada llegaste
        return max(
            (a.wave for a in self._arenas_list),
            default=1,
        )

    def zone_wave(self, zone_tag):

        """Mejor oleada de la sala de esa zona (ej. "ZONA 2")."""

        for arena in self._arenas_list:
            if arena.cfg.zone_tag == zone_tag:
                return arena.wave

        return self.best_wave()

    def _req_met(self, tag, wave):

        """True si ya cumpliste ese requisito: llegar al Centro o TERMINAR
        la oleada N de esa zona."""

        if tag == CENTER_TAG:
            return "central" in self.zones_seen

        for arena in self._arenas_list:

            if arena.cfg.zone_tag == tag:

                return arena.wave > wave

        return False

    def _shop_unlocked_now(self):

        """Ids de la tienda que ya se pueden comprar (lo ya conseguido
        mas lo que se cumple en este momento)."""

        done = set(self._shop_unlocked or ())

        for item_id, reqs in SHOP_UNLOCK_REQS.items():

            if item_id not in done and any(
                self._req_met(tag, wave) for tag, wave in reqs
            ):
                done.add(item_id)

        return done

    def _check_shop_unlocks(self):

        """Muestra el cartel cuando conseguis un objeto nuevo de la tienda
        (el mapa al llegar al centro, el resto al terminar cada oleada)."""

        now = self._shop_unlocked_now()

        if self._shop_unlocked is None:
            # partida vieja: lo que ya tenias no cuenta como nuevo
            self._shop_unlocked = now
            return

        # en orden de la lista (de menor a mayor oleada)
        new = [
            i for i in SHOP_UNLOCK_REQS
            if i in now and i not in self._shop_unlocked
        ]

        if new:

            self.shop_unlock_toast.push(
                [(i, self._item_name(i)) for i in new]
            )

            self._shop_unlocked = now

            self._save()

    def _farolero_sells_all(self):
        """El Farolero vende todo el catalogo sin bloqueos."""

        from world import map2_intro as _cfg

        return (
            getattr(self, "_shop_vendor", "escupin") == "farolero"
            and getattr(_cfg, "FAROLERO_SHOP_UNLOCKED", True)
        )

    def shop_locks(self):

        if self._farolero_sells_all():
            return {}

        unlocked = self._shop_unlocked_now()

        return {
            item_id: reqs[0][1]
            for item_id, reqs in SHOP_UNLOCK_REQS.items()
            if item_id not in unlocked
        }

    def shop_lock_zones(self):

        """{item: (nombre de la zona, oleada actual en esa zona, etiqueta)}"""

        if self._farolero_sells_all():
            return {}

        unlocked = self._shop_unlocked_now()

        out = {}

        for item_id, reqs in SHOP_UNLOCK_REQS.items():

            if item_id in unlocked:
                continue

            tag = reqs[0][0]

            if tag == CENTER_TAG:
                out[item_id] = ("el Centro", 0, "Centro")
                continue

            for arena in self._arenas_list:
                if arena.cfg.zone_tag == tag:
                    out[item_id] = (
                        f"{tag} ({arena.cfg.zone_name})",
                        arena.wave,
                        tag.replace("ONA ", ""),
                    )

        return out

    def _wearing_red_skin(self):
        """True si la skin elegida es roja (ej. Pirotecnico)."""

        try:
            skin = skin_lib.get(skin_lib.get_skin())
        except Exception:
            return False

        color = skin.get("color") if skin else None

        if not color:
            return False

        r, g, b = color[:3]

        return r >= 170 and g <= 90 and b <= 90

    def _shop_reaction(self):
        """Id de la reaccion que toca ahora (o None). Cada una se dice
        una sola vez."""

        said = self.shop_said

        try:
            skin = skin_lib.get_skin()
        except Exception:
            skin = None

        checks = (
            ("elegante", skin in ("pago_1", "pago_3")),
            ("rico", self.coins >= 300),
            ("sin_monedas", self.coins == 0 and self.shop_visits >= 3),
            ("gemas", self.gems + self.gems_green >= 5),
            ("visitas", self.shop_visits >= 10),
        )

        for key, ok in checks:

            if ok and key not in said:
                return key

        return None

    def _talk_to_shopkeeper(self):
        """La primera vez, Escupin te cuenta un poquito antes de abrir la
        tienda. Si te ve con una skin roja se sorprende (una sola vez).
        Despues la tienda se abre directo."""

        if self.tutorial is not None:

            self._open_shop()

            return

        pages = []

        if not self.shop_red_seen and self._wearing_red_skin():

            self.shop_red_seen = True

            pages += SHOPKEEPER_RED_PAGES

        first_visit = not self.shop_intro_seen

        if first_visit:

            self.shop_intro_seen = True

            pages += SHOPKEEPER_PAGES

        self.shop_visits += 1

        # una reaccion como maximo por visita, y nunca en la primera
        if not pages:

            reaction = self._shop_reaction()

            if reaction is not None:

                self.shop_said.add(reaction)

                pages += SHOPKEEPER_REACTIONS[reaction]

        if not pages:

            self._open_shop()

            return

        self.tutorial = ShopkeeperDialog(
            (self.width, self.height),
            pages=pages
        )

    def _npc_in_reach(self):
        """El guerrero o el enano a los que se les puede hablar ahora."""

        for npc in self.npcs:

            if npc.can_talk(self.player):
                return npc

        return None

    def _talk_to_npc(self, npc):
        """La primera vez cuentan un poquito; despues una frase suelta.
        Tumbaldo (el viejo) y Ostragar (el guerrero) dan misiones."""

        if npc.key == "phosk" and not self.phosk_met:
            self._phosk_intro(npc)
            return

        book = self.quest_books.get(npc.key)

        # la carta de Emberbeard (mision 4): Ostragar responde y listo
        if npc.key == OSTRAGAR_KEY:

            cur = self.quests.current()

            if (
                cur is not None
                and cur["id"] == "carta_urgente"
                and self.quests.active
                and not self.quests.letter_done
                and self._has_letter_item()
            ):

                def got_reply():
                    self._take_letter_item()
                    self.quests.letter_done = True
                    self.quests.check_ready(self)

                audio.play(NPC_DIALOGS[npc.key]["greet"])

                self.tutorial = NPCDialog(
                    (self.width, self.height),
                    npc.key,
                    pages=list(OSTRAGAR_CARTA_REPLY),
                )

                self.tutorial.on_close = got_reply

                return

        if book is not None:

            npc.met = True

            pages, on_close = book.talk(self)

            audio.play(NPC_DIALOGS[npc.key]["greet"])

            self.tutorial = NPCDialog(
                (self.width, self.height),
                npc.key,
                pages=pages
            )

            # lo que pasa al terminar de hablar (aceptar / cobrar la mision)
            self.tutorial.on_close = on_close

            return

        if npc.met:

            lines = NPC_DIALOGS[npc.key]["repeat"]
            pages = [lines[npc.repeat_i % len(lines)]]
            npc.repeat_i += 1

        else:

            npc.met = True
            pages = None       # usa las paginas de intro del NPC

        audio.play(NPC_DIALOGS[npc.key]["greet"])

        self.tutorial = NPCDialog(
            (self.width, self.height),
            npc.key,
            pages=pages
        )

    def _phosk_intro(self, npc):
        """Primera vez: Phosk te frena, se presenta y te da 40 monedas."""

        audio.play(NPC_DIALOGS["phosk"]["greet"])

        dialog = NPCDialog((self.width, self.height), "phosk")

        # te pregunta el nombre aunque ya tengas uno (viene escrito)
        dialog.ask_pages = {1}
        dialog.name_text = hero_name.get_name()

        def done():
            self.phosk_met = npc.met = True
            self.add_coins(40)
            self.show_message("Phosk te dio 40 monedas")
            npc.scripted = False
            npc.state, npc.timer = "idle", 4.0

        dialog.on_close = done
        self.tutorial = dialog
        npc.scripted = True

    def _phosk_tick(self, dt):
        """Te ve llegar y te interrumpe; mientras habla se te acerca."""

        npc = next((n for n in self.npcs if n.key == "phosk"), None)

        if npc is None or self.phosk_met or not self._m1_here():
            return

        px, py = self.player.rect.center

        if not npc.scripted:

            if (
                (self.tutorial is None or not self.tutorial.active)
                and not self.ysmar.present
                and py < 650
                and math.hypot(px - npc.x, py - npc.y) < 110
            ):
                self._phosk_intro(npc)

            return

        # camina hacia ti sin salir de su recuadro
        side = 22 if px < npc.x else -22
        tx = max(npc.area.left, min(npc.area.right, px + side))
        ty = max(npc.area.top, min(npc.area.bottom, py))
        dx, dy = tx - npc.x, ty - npc.y
        dist = math.hypot(dx, dy)
        npc.moving = dist > 1.0

        if npc.moving:
            step = min(dist, 40.0 * dt)
            npc.x += dx / dist * step
            npc.y += dy / dist * step
            npc.walk_t += dt
            npc.facing = "left" if dx < 0 else "right"
        else:
            npc.facing = "left" if px < npc.x else "right"

        npc.last_facing = npc.facing

    def _after_dialog(self, closed):
        """Cuando termina la charla del vendedor, se abre la tienda."""

        if isinstance(closed, ShopkeeperDialog) and not getattr(
            closed, "no_shop", False
        ):
            self._open_shop()

        # misiones de Tumbaldo: aceptar o cobrar al cerrar el panel
        on_close = getattr(closed, "on_close", None)

        if on_close is not None:
            closed.on_close = None
            on_close()
            self._save()

        if self.map2_scene is not None:

            self.map2_scene.after_dialog(closed)

            if self.map2_scene.done:
                self.map2_scene = None
                self._ensure_fight_checkpoint()

        if self.map2_finale is not None:

            self.map2_finale.after_dialog(closed)

        if self.map2_rescue is not None:

            self.map2_rescue.after_dialog(closed)

    def _open_shop(self, vendor="escupin"):

        if self.shop is not None:
            return

        self._shop_vendor = vendor

        self.tuto_flags.add("shop_opened")

        self.shop = ShopUI(
            self.screen.get_size(),
            self.catalog,
            self.item_defs,
            self.coins,
            MATCH_DURATION,
            gel_coins=self.gel_coins,
            gel_prices=self.shop_gel_prices,
            cart=self.shop_cart,
            locks=self.shop_locks(),
            best_wave=self.best_wave(),
            lock_zones=self.shop_lock_zones(),
            inventory=self.shop_inventory,
            max_stack=self._max_stack,
            inv_slots=self.hud.SLOTS,
            potion_slots=self.hud.POTION_SLOTS,
            held=(list(self.hud.items), list(self.hud.counts)),
            has_light=self.has_match
        )

    def _close_shop(self):

        if self.shop is not None:
            self.shop_cart = dict(self.shop.cart)
            self.shop_inventory = [
                list(slot) if slot else None
                for slot in self.shop.inventory
            ]

        self.shop = None
        self._shop_vendor = "escupin"

    def _talk_to_farolero(self):
        """El Farolero abre su tienda directo (todo desbloqueado)."""

        self._open_shop("farolero")

    def _vendor_spit(self, item_ids):
        """Saca lo comprado por la boca de Escupin o de la mano del Farolero,
        segun quien te atiende."""

        if (
            getattr(self, "_shop_vendor", "escupin") == "farolero"
            and self.farolero is not None
        ):
            return self.farolero.deliver(item_ids, self.collision_map)

        return self.shopkeeper.spit(item_ids, self.collision_map)

    def _shop_notice(self, text):

        if self.shop is not None:
            self.shop._flash(text)
        else:
            self.show_message(text)

    def _buy(self, cart):

        locks = self.shop_locks()

        cart = {i: q for i, q in cart.items() if i not in locks}

        # skins: se desbloquean (una sola vez), no son objetos del juego
        skin_ids = []

        for item_id in [i for i in cart if is_skin_item(i)]:

            skin_id = item_id[len(skin_lib.SHOP_PREFIX):]

            if skin_lib.is_unlocked(skin_id):
                del cart[item_id]
            else:
                cart[item_id] = 1
                skin_ids.append(skin_id)

        if not cart:

            self._shop_notice("Ya tienes esa skin")

            return

        total = sum(
            self.shop_prices.get(item_id, 0) * qty
            for item_id, qty in cart.items()
        )

        if total <= 0:
            return

        if total > self.coins:
            self._shop_notice("No te alcanzan las monedas")
            return

        gel_total = sum(
            self.shop_gel_prices.get(item_id, 0) * qty
            for item_id, qty in cart.items()
        )

        if gel_total > self.gel_coins:
            self._shop_notice("No te alcanzan las gelitas")
            return

        self.coins -= total
        self.gel_coins -= gel_total

        if self.shop is not None:
            self.shop.coins = int(self.coins)
            self.shop.gel_coins = int(self.gel_coins)

        from_farolero = (
            getattr(self, "_shop_vendor", "escupin") == "farolero"
            and self.farolero is not None
        )

        rect = getattr(self.shopkeeper, "rect", None)

        if rect is not None:
            x, y = rect.center
        else:
            x, y = self.player.rect.center

        for skin_id in skin_ids:
            skin_lib.buy(skin_id)

        item_ids = []

        for item_id, qty in cart.items():

            if is_skin_item(item_id):
                continue

            if item_id in ("bolsa", "faro"):

                for _ in range(qty):

                    try:
                        if from_farolero:
                            landing = self.farolero._landing_point(
                                self.collision_map
                            )
                            mouth = self.farolero.hand()
                        else:
                            landing = self.shopkeeper._landing_point(
                                self.collision_map
                            )
                            mouth = self.shopkeeper.MOUTH
                    except Exception:
                        landing = self.player.rect.center
                        mouth = None

                    self.placeables.spawn(
                        item_id, landing[0], landing[1],
                        src=mouth, delay=0.3
                    )

                    if not from_farolero:
                        self.shopkeeper.add_shot(landing, 0.3)

                continue

            item_ids.extend([item_id] * qty)

        for item in (
            self._vendor_spit(item_ids)
            if item_ids else []
        ):

            if isinstance(item, LightItem):
                self.light_drops.append(item)
            else:
                self.world_items.append(item)

        audio.play("buy")

        self.show_message("Compra hecha")

        self.count_stat("purchases")

        if self.shop is not None:
            self.shop.clear()

        self.shop_cart = {}

        self._close_shop()


    def _shop_kind(self, item_id):

        if item_id in LIGHTS:
            return KIND_LIGHT

        if self._is_potion(item_id):
            return KIND_POTION

        return KIND_ITEM

    def _buy_inventory(self, slots):

        locks = self.shop_locks()

        n_items = self.hud.SLOTS
        n_potions = self.hud.POTION_SLOTS

        # El plan llega con la forma del HUD: items, pociones y al final
        # la luz. Se limpia de nuevo por si algo cambio desde que se armo.
        draft = sanitize_draft(
            slots, n_items, n_potions, self._shop_kind,
            lambda item_id: (
                isinstance(item_id, str)
                and item_id in self.shop_prices
                and item_id not in locks
                and item_id not in ("bolsa", "faro")
                and not is_skin_item(item_id)
            )
        )

        total = sum(
            self.shop_prices[slot[0]] * slot[1]
            for slot in draft
            if slot
        )

        if total <= 0:
            return

        if total > self.coins:
            self._shop_notice("No te alcanzan las monedas")
            return

        gel_total = sum(
            self.shop_gel_prices.get(slot[0], 0) * slot[1]
            for slot in draft
            if slot
        )

        if gel_total > self.gel_coins:
            self._shop_notice("No te alcanzan las gelitas")
            return

        # En cada casillero entra una pila (completando las que ya tenes)
        # y lo que no entra sale por la boca del vendedor al piso.
        result = plan_delivery(
            draft, self.hud.items, self.hud.counts,
            n_items, n_potions, self._max_stack, self._shop_kind
        )

        self.coins -= total
        self.gel_coins -= gel_total

        for i in range(n_items + n_potions):
            self.hud.items[i] = result["items"][i]
            self.hud.counts[i] = result["counts"][i]

        spill = list(result["drops"])
        light = result["light"]

        if light is not None:

            if self.has_match:

                # ya tenes una luz en la mano: la nueva sale por la boca
                spill.append(light)

            else:

                self.first_match = False
                self.equip_match(light, 1.0)

        for item in (
            self._vendor_spit(spill)
            if spill else []
        ):

            if isinstance(item, LightItem):
                self.light_drops.append(item)
            else:
                self.world_items.append(item)

        if self.shop is not None:
            self.shop.coins = int(self.coins)
            self.shop.gel_coins = int(self.gel_coins)

        audio.play("buy")

        if spill:
            self.show_message(
                f"Inventario comprado: {len(spill)} "
                f"{'cayó' if len(spill) == 1 else 'cayeron'} al piso"
            )
        else:
            self.show_message("Inventario comprado")

        self.count_stat("purchases")

        self._close_shop()

        self._save()

    # ---- lo del mapa 1 (tienda del escupin, cofres, muñecos, objetos y
    # arenas de combate) no existe en el mapa 2: se oculta y no interactua
    def _m1_here(self):

        return getattr(self, "current_map", "mapa1") == "mapa1"

    @property
    def arenas(self):

        if not self._m1_here():
            return []

        return self._arenas_list

    def _inventory_for_save(self):

        inventory = []

        for i in range(
            self.hud.TOTAL_SLOTS
        ):

            item_id = self.hud.items[i]
            count = self.hud.counts[i]

            if item_id is None or count <= 0:

                inventory.append(None)

            else:

                inventory.append(
                    [
                        item_id,
                        count
                    ]
                )

        return inventory

    # ---- punto de control de la pelea contra las arañas (mapa 2) ----------

    def start_map2_checkpoint(self, phase="horde"):
        """Empieza una pelea del mapa 2: si el jugador muere, reaparece aca
        (donde termino la ultima charla) con los items y la vida que tenia
        en este momento. Nada se cae al piso: es como un reset.

        phase = "intro": la pelea de entrada contra las arañas (despues de
                         los dialogos y el rayo del ojo).
        phase = "horde": la horda que sale despues de la charla del final."""

        self.map2_fight_cp = {
            "phase": phase,
            "x": self.player.rect.centerx,
            "y": self.player.rect.centery,
            "inventory": self._inventory_for_save(),
            "light": self.light_type,
            "has_match": bool(self.has_match),
            "vida": self.vida,
            "escudo": self.escudo,
            "coins": self.coins,
            "gel_coins": self.gel_coins,
            "gems": self.gems,
            "gems_green": self.gems_green,
            "ganzua_uses": self.ganzua_uses,
            "first_match": bool(self.first_match and self.has_match),
            "death_drops": self._collect_drops_for_save(),
        }

        print(
            f"[pelea] punto de control ({phase}): x={self.map2_fight_cp['x']} "
            f"y={self.map2_fight_cp['y']} items={len(self.map2_fight_cp['inventory'])} "
            f"guardar={'si' if self.save_path else 'NO (sin archivo de partida)'}"
        )

        self._save()

    def _ensure_fight_checkpoint(self):
        """Termino la cinematica de entrada (dialogos y rayo) y empieza la
        pelea: si todavia no hay punto de control, se crea ahora, asi no
        depende de que otro archivo lo haga."""

        if (
            getattr(self, "map2_fight_cp", None) is None
            and not self.map2_rescue_done
            and getattr(self, "current_map", "mapa1") == "mapa2"
        ):
            self.start_map2_checkpoint("intro")

    def begin_map2_fight(self):
        """Vuelve a armar la pelea de arañas (al reaparecer tras morir)."""

        from world import map2_intro

        cp = getattr(self, "map2_fight_cp", None) or {}
        phase = cp.get("phase", "horde")

        print(f"[pelea] reaparece ({phase}): se vuelve a armar la pelea de arañas")

        if phase == "intro":

            # pelea de entrada: las arañas quietas y a pelear de nuevo; la
            # charla del final (Map2Finale) viene cuando las limpies
            self.spiders.spawn_intro(
                self, map2_intro.SPIDER_POS, map2_intro.AURA_POS
            )

            self.map2_finale = None
            self.map2_finale_done = False
            self._finale_wait = 0.0

        else:

            # la charla del ojo ya paso: no se repite. Las arañas de la
            # entrada ya estan muertas (si no, no habria llegado la horda):
            # NO se vuelven a poner, solo sale la horda
            self.spiders.clear()
            self.spiders._active = True

            self.map2_finale = None
            self.map2_finale_done = True

            self.spiders.start_horde(
                self,
                map2_intro.HORDE_COUNT,
                getattr(map2_intro, "HORDE_SPIDER_COUNT", 0),
            )

        self.show_message("Volviste al punto de control")

    def _save(self):

        if not self.save_path:
            return

        inventory = self._inventory_for_save()

        data = {
            "x": self.player.rect.centerx,
            "y": self.player.rect.centery,

            "coins": self.coins,
            "gel_coins": self.gel_coins,
            "ganzua_uses": self.ganzua_uses,
            "boss_intro_seen": self.boss_intro_seen,
            "boss2_intro_seen": self.boss2_intro_seen,
            "shop_intro_seen": self.shop_intro_seen,
            "shop_red_seen": self.shop_red_seen,
            "vela_skills_seen": self.vela_skills_seen,
            "torch_skills_seen": self.torch_skills_seen,
            "dash_unlocked": self.dash_unlocked,
            "charge_unlocked": self.charge_unlocked,
            "shop_said": sorted(self.shop_said),
            "shop_visits": self.shop_visits,
            "gems": self.gems,
            "gems_green": self.gems_green,

            "has_match": self.has_match,
            "light": self.light_type,
            "vida": self.vida,

            "escudo": self.escudo,

            "mode": self.mode,

            "finished": self.finished,

            "map2_finale": self.map2_finale_done,
            "map2_rescue": self.map2_rescue_done,

            "inventory": inventory,

            "shop_inventory": [
                list(slot) if slot else None
                for slot in self.shop_inventory
            ],

            "collected": list(
                self.collected
            ),

            "item_seed": self.item_seed,

            "arena_wave": self.arena.wave,
            "stump_done": self.arena.mini_done,
            "duo_done": self.arena.duo_done,
            "duo_charlas": self.duo_visits,
            "ysmar_met": self.ysmar_met,
            "arena_completed": self.arena.completed,
            "arena_left_wave": self.arena_left.wave,
            "arena_left_completed": self.arena_left.completed,

            "broken_doors": sorted(self.doors.broken_ids),
            "door_damage": self.doors.damage_for_save(),
            "first_match": bool(self.first_match and self.has_match),
            "final_door_slots": (
                self.doors.final_door.slots_for_save()
                if self.doors.final_door is not None else {}
            ),
            "current_map": (
                "mapa1" if self._force_home
                else getattr(self, "current_map", "mapa1")
            ),

            "chests": self.chests.save_data(),

            "placeables": self.placeables.save_data(),

            "yunque": self.anvil.save(),

            "quests_v2": self.quests.save_data(),
            "phosk_met": self.phosk_met,
            "caja_mago": self.tijeretas.save_data(),
            "reloj_cera": self.reloj.save_data(),
            "use_counts": dict(self.use_counts),
            "quests_ostragar": self.quests_ostragar.save_data(),

            "enemies_seen": sorted(self.discovered_enemies),
            "enemies_claimed": sorted(self.claimed_enemies),

            "stats": dict(self.stats),
            "zones_seen": sorted(self.zones_seen),
            "shop_unlocked": sorted(self._shop_unlocked or []),
            "tuto_seen": sorted(self.tuto_seen),
            "hero_name": hero_name.get_name(),
            "death_drops": self._collect_drops_for_save(),
            "sombras_mundo": [sh.save() for sh in self.shadows],
            "sombras": int(self.sombras),
            "stump_visits": self.stump_visits,
            "mochila": list(self.backpack) if self.backpack else None,
        }

        if self.objectives is not None:
            data["objective_index"] = self.objectives.index
            data["objective_version"] = OBJECTIVE_VERSION
            data["objectives_minimized"] = self.objectives.minimized

        elif self._objective_saved is not None:
            data["objective_index"] = int(self._objective_saved)
            data["objective_version"] = OBJECTIVE_VERSION

        # durante la pelea el archivo guarda el punto de control (no lo que
        # se junto despues): si muere, vuelve a ese lugar con esos items
        cp = getattr(self, "map2_fight_cp", None)

        if cp:
            data.update({k: v for k, v in cp.items() if k != "phase"})
            data["map2_fight_cp"] = cp

        else:
            # save_progress mezcla con lo que ya habia en el archivo: hay que
            # pisarlo a mano o el punto de control viejo queda para siempre
            data["map2_fight_cp"] = None

        save_progress(
            self.save_path,
            **data
        )

    def discover_enemy(self, key):

        if key in self.discovered_enemies:
            return

        self.discovered_enemies.add(key)

        if set(EnemyEncyclopedia.ORDER) <= self.discovered_enemies:
            achievements.unlock("entomologo")

    def _pending_enemies(self):
        """Criaturas encontradas sin cobrar en la enciclopedia."""

        return len(
            (self.discovered_enemies & set(EnemyEncyclopedia.ORDER))
            - self.claimed_enemies
        )

    def _menu_badge(self):
        """Numero del simbolo de menu: criaturas + skins nuevas."""

        now = time.monotonic()

        # las skins se leen del disco: no hace falta en cada cuadro
        if now >= getattr(self, "_skin_check_at", 0.0):
            self._skin_check_at = now + 0.5
            self._new_skins = skin_lib.new_count()

        return self._pending_enemies() + self._new_skins

    def claim_enemy_reward(self, key, amount):

        """La enciclopedia avisa acá cuando el jugador cobra una criatura."""

        if key in self.claimed_enemies:
            return

        self.claimed_enemies.add(key)

        self.add_coins(amount)

        # cada criatura cobrada da tambien una Skugga
        self.sombras += 1

        self._save()

    def save_progress(self):

        self._save()

    def finish_game(self):
        """El jugador cruzo al mapa 2 por primera vez: se muestra el comic
        final y despues sigue jugando ADENTRO del mapa 2, como si ya
        hubiera entrado a ese cuartito (puede explorarlo todo).

        El jugador ya queda puesto en el mapa 2 detras del comic: asi, si
        cierra el juego en medio, la partida se carga alli.
        """

        self.finished = True

        achievements.unlock("region_1")

        enter_map(self, "mapa2")

        self._save()

    def begin_map2_intro(self):
        """Despues del comic final: el personaje aparece en el punto verde,
        las arañas ya estan ahi quietas y Cenizo explica el peligro (2
        dialogos). Se llama justo antes de la transicion MapReveal."""

        from world import map2_intro

        self.map_switch.ending = False

        self.player.rect.center = map2_intro.PLAYER_POS
        self.player.image_rect.midbottom = (
            self.player.rect.centerx, self.player.rect.bottom + 3
        )
        self.camera.update(self.player)

        self.spiders.spawn_intro(
            self, map2_intro.SPIDER_POS, map2_intro.AURA_POS
        )

        # dialogos (Cenizo y el monstruo), rayo y Cenizo herido; al final
        # empieza el combate con las arañas (ver ui/map2_scene.py)
        self.map2_scene = Map2Scene(self, mark_keys)
        self.map2_scene.start()

        self._save()

    def _update_cenizo(self, dt):
        """Cenizo te sigue mientras dure el tutorial; cuando termina se
        queda un rato y se desvanece (ver ui/cenizo_follower.py). En la
        escena del mapa 2 lo maneja ui/map2_scene.py."""

        c = self.cenizo

        if self.map2_scene is None:

            obj = self.objectives

            in_tutorial = (
                getattr(self, "current_map", "mapa1") == "mapa1"
                and obj is not None
                and not obj.finished
                and not getattr(self, "finished", False)
            )

            if in_tutorial and not c.visible:
                c.appear(
                    pygame.Vector2(self.player.image_rect.center)
                    + (62, -14)
                )

            c.set_hold(in_tutorial or self._cenizo_hold)

        c.update(dt, self.player)

    def eye_monster(self):
        """El monstruo del ojo del comic: vive en el mapa 2 (solo se ve)."""

        if self._eye_monster is None:
            self._eye_monster = EyeMonster()

        return self._eye_monster

    def _eye_visible(self):

        return (
            getattr(self, "current_map", "mapa1") == "mapa2"
            and getattr(self, "finished", False)
            and not getattr(self, "map2_finale_done", False)
        )

    def materialize_drops(self, map_name):

        items = []
        lights = []

        for e in self.pending_drops.pop(map_name, []):

            try:

                if e.get("k") == "light":

                    it = LightItem(
                        e["id"], e["x"], e["y"], e.get("life", 0.5)
                    )
                    lights.append(it)

                else:

                    it = WorldItem(e["id"], e["x"], e["y"])
                    items.append(it)

                it.death_drop = True

                if e.get("ttl") is not None:
                    set_expiry(it, e["ttl"])

            except Exception as error:

                print(f"[drops] No se pudo cargar un item: {error}")

        return items, lights

    @staticmethod
    def _drop_entries(map_name, items, lights):

        out = []

        for it in list(items) + list(lights):

            if getattr(it, "initial", False):
                continue

            if (
                not getattr(it, "death_drop", False)
                and getattr(it, "spawn_id", None) is not None
            ):
                continue

            fly = getattr(it, "fly", None)

            x, y = fly["dst"] if fly is not None else it.rect.center

            # ya se esta esfumando: no se guarda
            if is_vanishing(it):
                continue

            left = getattr(it, "expire_left", None)

            if isinstance(it, LightItem):

                entry = {
                    "k": "light", "id": it.kind, "life": float(it.life),
                    "x": int(x), "y": int(y), "map": map_name,
                }

            else:

                entry = {
                    "k": "item", "id": it.item_id,
                    "x": int(x), "y": int(y), "map": map_name,
                }

            # tiempo que le queda en el piso (los demas items no vencen)
            if left is not None:
                entry["ttl"] = round(float(left), 1)

            out.append(entry)

        return out

    def _collect_drops_for_save(self):

        cur = getattr(self, "current_map", "mapa1")

        out = self._drop_entries(cur, self.world_items, self.light_drops)

        for name, st in getattr(self, "_map_states", {}).items():

            if name != cur:
                out.extend(
                    self._drop_entries(
                        name, st.get("items", []), st.get("drops", [])
                    )
                )

        for entries in self.pending_drops.values():
            out.extend(entries)

        return out

    def _death_landing(self, cx, cy):

        for _ in range(25):

            angle = random.uniform(0, math.tau)
            dist = random.uniform(18, 72)

            x = cx + math.cos(angle) * dist
            y = cy + math.sin(angle) * dist

            if self.collision_map.point_is_walkable(int(x), int(y)):
                return (x, y)

        return (cx, cy)

    def _freeze_player(self):
        """El personaje no se mueve ni reacciona una vez que perdiste."""

        p = self.player

        p.moving = False
        p.grabbed = False
        p.grab_lift = 0.0
        p.hurt_timer = 0.0
        p.invuln_timer = 0.0
        p.hurt_anim = 0.0
        p.kb_vel = pygame.Vector2(0, 0)

        movement = getattr(p, "movement", None)

        if movement is not None:
            movement._rest_x = 0.0
            movement._rest_y = 0.0

        self._fire_hold = False
        self.attack_buffer.clear()

    def _begin_death(self):
        """Arranca la secuencia: guarda quien te mato y cuantos faltaban."""

        # si ya viene con la pantalla negra (te rendiste) no hay secuencia
        if self.fade_alpha >= 255:
            self._death_t = DEATH_SEQ_TIME
        else:
            self._death_t = 0.0

        # mision 10: las Razorwigs desaparecen y la caja vuelve a cerrada
        self.tijeretas.reset_fight(self)
        self.ysmar_cine.cancel()

        if self.ysmar.present and self.ysmar.state != "die":
            # ya se presento: se queda en el medio esperandote
            self.ysmar_met = True
            self.ysmar.wait()

        # el puzzle del reloj se cancela (arranca de nuevo la ronda 1)
        self.reloj.cancel()

        # cuantos enemigos quedaban en la sala donde caiste
        left = None

        for arena in self.arenas:

            if getattr(arena, "state", None) == arena.WAVE:

                n = len([e for e in arena.enemies if not e.dead])

                left = n if left is None else left + n

        self._death_left = left

    def _animate_death(self):

        t = self._death_t

        p = self.player

        p.death_t = t

        p.death_black = min(1.0, t / DEATH_BLACK_TIME)

        p.death_sink = max(
            0.0,
            min(1.0, (t - DEATH_SINK_DELAY) / DEATH_SINK_TIME)
        )

    def _death_lines(self):
        """Textos de la esquina: quien te mato y cuantos enemigos faltaban."""

        lines = []

        if self._death_cause == "rendirse":
            lines.append("Te rendiste")
        elif self._killer:
            lines.append(f"Te mató: {self._killer}")
        else:
            lines.append("Se te apagó la luz")

        left = self._death_left

        if left is not None:

            if left == 1:
                lines.append("Te faltaba 1 enemigo")
            else:
                lines.append(f"Te faltaban {left} enemigos")

        return lines

    def _wrap_death_text(self, font, text, max_w):

        """Parte el texto en renglones que entren en max_w."""

        out = []

        line = ""

        for word in text.split():

            test = f"{line} {word}".strip()

            if line and font.size(test)[0] > max_w:
                out.append(line)
                line = word
            else:
                line = test

        if line:
            out.append(line)

        return out

    def _death_txt(self, text, size, color, outline):

        """Texto con contorno negro (para que se lea sobre cualquier cosa)."""

        font = self._font(max(8, int(size)))

        base = font.render(text, True, color)
        edge = font.render(text, True, (0, 0, 0))

        surf = pygame.Surface(
            (base.get_width() + 2 * outline + 2,
             base.get_height() + 2 * outline + 2),
            pygame.SRCALPHA
        )

        for dx in range(-outline, outline + 1):
            for dy in range(-outline, outline + 1):
                if dx or dy:
                    surf.blit(edge, (outline + 1 + dx, outline + 1 + dy))

        surf.blit(base, (outline + 1, outline + 1))

        return surf

    def _death_frame(self, w, h, unit):

        """Marco 'dibujado a mano' (mismo estilo de la pantalla de derrota).
        Se arma una sola vez por tamano, asi no tiembla."""

        cache = getattr(self, "_death_frame_cache", None)

        if cache is None:
            cache = self._death_frame_cache = {}

        key = (w, h)

        if key in cache:
            return cache[key]

        rng = random.Random(11)

        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        # fondo negro (igual que la pantalla de derrota)
        surf.fill((0, 0, 0, 255))

        pad = max(3, round(5 * unit))
        wob = max(1.0, 1.8 * unit)
        step = max(10, round(16 * unit))

        def side(x0, y0, x1, y1):

            n = max(2, int(math.hypot(x1 - x0, y1 - y0) // step))

            pts = []

            for i in range(n + 1):
                t = i / n
                pts.append((
                    x0 + (x1 - x0) * t + rng.uniform(-wob, wob),
                    y0 + (y1 - y0) * t + rng.uniform(-wob, wob),
                ))

            return pts

        for width, color in (
            (max(1, round(2 * unit)), (120, 120, 130)),
            (max(2, round(3 * unit)), (240, 240, 240)),
        ):

            pts = (
                side(pad, pad, w - pad, pad)
                + side(w - pad, pad, w - pad, h - pad)[1:]
                + side(w - pad, h - pad, pad, h - pad)[1:]
                + side(pad, h - pad, pad, pad)[1:]
            )

            pygame.draw.lines(surf, color, True, pts, width)

        cache[key] = surf

        return surf

    def _draw_death_note(self, alpha):

        """Cartelito de la derrota (abajo a la izquierda): quien te mato y
        cuantos enemigos faltaban, con marco dibujado a mano."""

        sw, sh = self.screen.get_size()

        unit = sh / 768.0

        box = pygame.Rect(
            round(sw * 0.027), round(sh * 0.655),
            round(sw * 0.138), round(sh * 0.292),
        )

        cause = self._death_cause
        killer = self._killer
        left = self._death_left

        if cause == "rendirse":
            label, main = "", "Te rendiste"
        elif killer:
            label, main = "TE MATÓ", str(killer)
        else:
            label, main = "", "Se te apagó la luz"

        inner_w = box.width - round(26 * unit)
        inner_h = box.height - round(22 * unit)

        k = 1.0

        while True:

            o = max(1, round(2 * unit * k))

            gap = max(3, round(7 * unit * k))

            items = []

            if label:
                items.append(self._death_txt(
                    label, 22 * unit * k, (255, 120, 100), o
                ))

            main_font = self._font(max(8, int(32 * unit * k)))

            for row in self._wrap_death_text(main_font, main, inner_w - 2 * o):
                items.append(self._death_txt(
                    row, 32 * unit * k, (245, 245, 245), o
                ))

            sep = max(6, round(10 * unit * k))

            if left is not None:

                items.append(None)  # separador

                items.append(self._death_txt(
                    str(left), 58 * unit * k, (255, 205, 90), o
                ))

                items.append(self._death_txt(
                    "enemigo restante" if left == 1 else "enemigos restantes",
                    20 * unit * k, (200, 200, 205), o
                ))

            total = sum(
                (it.get_height() if it is not None else sep)
                for it in items
            ) + gap * (len(items) - 1)

            widest = max(
                (it.get_width() for it in items if it is not None),
                default=0
            )

            if (total <= inner_h and widest <= inner_w) or k <= 0.4:
                break

            k -= 0.05

        panel = self._death_frame(box.width, box.height, unit).copy()

        y = (box.height - total) // 2

        for it in items:

            if it is None:

                # separador en zigzag (como las rayas del dibujo)
                x0 = round(box.width * 0.22)
                x1 = round(box.width * 0.78)

                pts = []

                n = 8

                for i in range(n + 1):
                    pts.append((
                        x0 + (x1 - x0) * i / n,
                        y + sep // 2 + (-2 if i % 2 else 2) * unit,
                    ))

                pygame.draw.lines(
                    panel, (240, 240, 240), False, pts,
                    max(1, round(2 * unit))
                )

                y += sep + gap

                continue

            panel.blit(it, it.get_rect(midtop=(box.width // 2, y)))

            y += it.get_height() + gap

        # entra deslizandose desde la izquierda mientras aparece
        slide = round((1.0 - alpha / 255.0) * 24 * unit)

        panel.set_alpha(alpha)

        self.screen.blit(panel, (box.x - slide, box.y))

    def _finish_arenas(self):
        """Cierra las salas de combate despues de la secuencia (idempotente)."""

        for arena in self.arenas:

            finish = getattr(arena, "finish_after_death", None)

            if finish is not None:
                finish(self)

    def _drop_death_items(self):

        if self._death_dropped or self.mode == MODE_HARDCORE:
            return

        # en la pelea contra las arañas no se pierde nada: se vuelve al punto
        # de control con los items que tenias antes de pelear
        if getattr(self, "map2_fight_cp", None):
            return

        self._death_dropped = True

        cx, cy = self.player.rect.center

        def launch(it, lst):

            it.death_drop = True

            # lo que se suelta al morir tambien se esfuma a los 5 minutos
            set_expiry(it)

            it.start_fly(
                (cx, cy),
                self._death_landing(cx, cy),
                delay=random.uniform(0.0, 0.35),
                height=random.uniform(24, 44),
                duration=random.uniform(0.5, 0.8),
            )

            lst.append(it)

        # lo que llevabas queda congelado en tu sombra, justo donde moriste.
        # La luz que tenias equipada se pierde y NO vuelve.
        slots = []

        for i in range(self.hud.TOTAL_SLOTS):

            item_id = self.hud.items[i]
            count = self.hud.counts[i]

            if item_id is None or count <= 0:
                slots.append(None)
            else:
                slots.append([item_id, int(count)])

        # cada derrota gasta una sombra
        if self.sombras > 0:

            self.sombras -= 1

            # si no llevabas nada, la sombra anterior (si habia) se queda
            if any(slots):

                cur_map = getattr(self, "current_map", "mapa1")

                # si ya hay otra skugga justo ahi (moriste en el mismo
                # lugar), la nueva se corre un poco para no taparse
                sx = cx
                for k in range(1, 12):
                    if not any(
                        o.map == cur_map
                        and abs(o.anchor[0] - sx) < 16
                        and abs(o.anchor[1] - cy) < 10
                        for o in self.shadows
                    ):
                        break
                    sx = cx + (18 * ((k + 1) // 2)) * (1 if k % 2 else -1)

                self.shadows.append(Sombra(sx, cy, cur_map, slots))

        else:

            # sin sombras no hay quien guarde tus cosas: caen al piso
            for item_id, count in [(s[0], s[1]) for s in slots if s]:

                for _ in range(count):
                    launch(WorldItem(item_id, cx, cy), self.world_items)

    def apply_loss(self):

        if self._loss_applied or not self.save_path:
            return

        self._loss_applied = True

        self._finish_arenas()

        if self.mode == MODE_HARDCORE:

            if DELETE_SAVE_ON_LOSS:
                delete_save(self.save_path)
            else:
                self._save()

            return

        # pelea contra las arañas: no hay perdida. El archivo ya guarda el
        # punto de control, asi que al reaparecer vuelve a ese lugar.
        if getattr(self, "map2_fight_cp", None):
            self._loss_applied = True
            return

        self._drop_death_items()

        self._force_home = True

        for i in range(self.hud.TOTAL_SLOTS):
            self.hud.items[i] = None
            self.hud.counts[i] = 0

        self._clear_potion_effects()

        # los objetos del mapa vuelven a aparecer
        self.collected = set()

        self.has_match = True
        self.first_match = False
        self.light_type = "fosforo"
        self.vida = 1.0
        self.escudo = 0.0

        self.cure_poison()

        if not NORMAL_KEEP_COINS:
            self.coins = 0
            self.gel_coins = 0
            self.gems = 0
            self.gems_green = 0

        spawn_x, spawn_y = get_spawn_point(self.collision_map, "cabana")
        self.player.rect.center = (spawn_x, spawn_y)

        self._save()


    # ---- mochila (un casillero extra, solo dentro del inventario)

    def _load_backpack(self, saved):

        try:
            item_id, count = saved
            count = int(count)
        except (TypeError, ValueError):
            return None

        if not isinstance(item_id, str) or count <= 0:
            return None

        return [item_id, count]

    def backpack_store(self, slot):
        """Pasa el casillero `slot` (solo los 4 normales) a la mochila.
        Entra todo lo que quepa; devuelve True si se movio algo."""

        hud = self.hud

        if not (0 <= slot < hud.SLOTS):
            return False

        item_id = hud.items[slot]
        count = hud.counts[slot]

        if item_id is None or count <= 0:
            return False

        if self.backpack is None:

            moved = count
            self.backpack = [item_id, int(moved)]

        elif self.backpack[0] == item_id:

            room = self._max_stack(item_id) - self.backpack[1]
            moved = min(room, count)

            if moved <= 0:
                self.show_message("La mochila está llena de eso")
                return False

            self.backpack[1] += moved

        else:

            self.show_message("La mochila ya guarda otra cosa")
            return False

        hud.counts[slot] -= moved

        if hud.counts[slot] <= 0:
            hud.items[slot] = None
            hud.counts[slot] = 0

        audio.play("pickup", 0.4)
        self._save()

        return True

    def backpack_take(self):
        """Saca lo de la mochila a los casilleros. Lo que no entre se queda
        adentro. Devuelve True si se movio algo."""

        if self.backpack is None:
            return False

        item_id, count = self.backpack
        hud = self.hud
        moved = 0

        while count > 0:

            slot = self._free_slot_for(item_id)

            if slot is None:
                break

            if hud.items[slot] != item_id:
                hud.items[slot] = item_id
                hud.counts[slot] = 0

            add = min(self._max_stack(item_id) - hud.counts[slot], count)

            if add <= 0:
                break

            hud.counts[slot] += add
            count -= add
            moved += add

        if moved <= 0:

            self.show_message("No tienes lugar en los casilleros")
            return False

        self.backpack = [item_id, count] if count > 0 else None

        audio.play("pickup", 0.4)
        self._save()

        return True

    def open_inventory(self):
        """Abre la pantalla grande de inventario. NO pausa el juego: todo
        sigue corriendo detras (los clicks son solo del panel)."""

        if (
            self.pause_view is not None
            or self.shop is not None
            or self.minigame is not None
            or self.tutorial is not None
        ):
            return

        self.inventory_panel = InventoryPanel(self.screen, self)

        audio.play("pickup", 0.5)

    def close_inventory(self):

        self.inventory_panel = None

        audio.play("pickup", 0.4)

    def handle_event(self, event):

        if self.ability_screen is not None:

            self.ability_screen.handle_event(event)

            return None

        # una vez que perdiste no se puede hacer nada (mover, atacar, usar
        # items, pausar...). El cierre de la ventana lo maneja main.py.
        if self.state in ("dying", "lost"):

            self._fire_hold = False
            self.attack_buffer.clear()

            return None

        # mientras el ojo tira el rayo no se puede hacer nada
        if self.map2_scene is not None and self.map2_scene.ray_active:

            return None

        if self.tutorial is not None:

            result = self.tutorial.handle_event(
                event
            )

            if getattr(self.tutorial, "skip_all", False):

                self._skip_tutorial()

                return None

            if result == "close" or not self.tutorial.active:

                closed = self.tutorial

                self.tutorial = None

                self._after_dialog(closed)

            return None


        if self.minigame is not None:

            result = self.minigame.handle_event(
                event
            )

            if result == "cancel":

                self._finish_chest(
                    False
                )

            return None


        # inventario abierto: el juego sigue corriendo. ESC / I lo cierran,
        # los clicks son solo del panel; el resto de las teclas (moverse,
        # cambiar de casillero...) pasan normal.
        if self.inventory_panel is not None and self.pause_view is None:

            result = self.inventory_panel.handle_event(event)

            if result == "close":

                self.close_inventory()

                return None

            if (
                event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)
                and event.button in (1, 2, 3)
            ):
                return None

        if self.pause_view == "debug_quests":

            result = self.debug_quest_menu.handle_event(event)

            if result == "close":

                self.pause_view = None
                self.debug_quest_menu = None

            elif result is not None:

                # ("jump", clave_del_npc, numero): salta a esa mision
                _, npc_key, number = result

                book = self.quest_books.get(npc_key)

                if book is not None:

                    book.jump_to(self, number)

                    self.show_message(
                        f"PRUEBA: misión {number} de {book.name} lista"
                    )

                    # la caja del mago queda aceptada y cerrada: se va
                    # directo a abrirla (aunque ya la hubieras abierto)
                    quest = book.current()

                    if quest is not None and quest["id"] == "caja_mago":
                        self.tijeretas.debug_reset(self)
                        book._start(self)

                    self._save()

                self.pause_view = None
                self.debug_quest_menu = None

            return None

        if self.pause_view == "pause":

            result = self.pause_menu.handle_event(
                event
            )

            if result == "resume":

                self.pause_view = None

            elif result == "settings":

                self.pause_settings = Settings(
                    self.screen,
                    background="tablet_ajustes.png",
                    controls_background="tablet_ajustes.png"
                )

                self.pause_view = "settings"

            elif result == "enemies":

                self.enemy_encyclopedia = EnemyEncyclopedia(
                    self.screen,
                    self.discovered_enemies,
                    claimed=self.claimed_enemies,
                    on_claim=self.claim_enemy_reward,
                )

                self.pause_view = "enemies"

            elif result == "skins":

                self.pause_skins = SkinsMenu(
                    self.screen,
                    background="tablet_ajustes.png"
                )

                self.pause_view = "skins"

            elif result == "achievements":

                self.pause_achievements = AchievementsMenu(
                    self.screen,
                    background="tablet_ajustes.png"
                )

                self.pause_view = "achievements"

            elif result == "menu":

                self._save()

                return "menu"

            return None


        if self.pause_view == "skins":

            result = self.pause_skins.handle_event(
                event
            )

            if result == "back":

                # la skin se aplica al personaje en el momento
                self.player.load_skin()

                self.pause_view = "pause"
                self.pause_skins = None

            return None


        if self.pause_view == "achievements":

            result = self.pause_achievements.handle_event(
                event
            )

            if result == "back":

                self.pause_view = "pause"
                self.pause_achievements = None

            return None


        if self.pause_view == "settings":

            result = self.pause_settings.handle_event(
                event
            )

            if result == "back":

                self.pause_view = "pause"
                self.pause_settings = None

            return None



        if self.pause_view == "enemies":

            result = self.enemy_encyclopedia.handle_event(
                event
            )

            if result == "back":

                self.pause_view = "pause"
                self.enemy_encyclopedia = None

            return None


        if self.shop is not None:

            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 2
            ):
                self.tuto_flags.add("shop_info")

            result = self.shop.handle_event(
                event
            )

            if (
                result == "close"
                or (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                )
            ):

                self._close_shop()

            elif isinstance(result, dict):

                self._buy(result)

            elif (
                isinstance(result, tuple)
                and len(result) == 2
                and result[0] == "buy"
            ):

                self._buy(result[1])

            elif (
                isinstance(result, tuple)
                and len(result) == 2
                and result[0] == "buy_inventory"
            ):

                self._buy_inventory(result[1])

            return None


        self._record_tuto_input(event)

        menu_arena = self._menu_arena()

        if menu_arena is not None:

            menu_arena.handle_event(
                self,
                event
            )

            return None


        if self._m1_here() and self.placeables.handle_event(self, event):

            return None

        if self.emote_wheel.active:

            if (
                event.type == pygame.KEYDOWN
                and controls.matches("emotes", event.key)
            ):
                self.emote_wheel.close()
                return None

            if self.emote_wheel.handle_event(event):

                chosen = self.emote_wheel.pop_selected()

                if chosen:
                    if self.player.play_emote(chosen) and chosen == "six_seven":
                        self.tuto_flags.add("six_seven")

                return None

        elif (
            event.type == pygame.KEYDOWN
            and controls.matches("emotes", event.key)
            and self.state == "playing"
        ):

            self.emote_wheel.open()
            self.tuto_flags.add("emote_open")

            return None
        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:

                self.pause_view = "pause"

                return None


        menu_button = getattr(
            self.hud,
            "menu_button_rect",
            None
        )

        giveup_button = getattr(self.hud, "giveup_rect", None)

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.state == "playing"
            and self.no_light_timer is not None
            and giveup_button is not None
            and giveup_button.collidepoint(event.pos)
        ):

            self.no_light_timer = 0.0
            self._death_cause = "rendirse"
            self.state = "dying"
            self.fade_alpha = 255
            self.flash_t = 0.0

            return None

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and menu_button is not None
            and menu_button.collidepoint(event.pos)
        ):

            self.pause_view = "pause"

            return None


        if (
            event.type == pygame.MOUSEBUTTONUP
            and event.button == 1
            and self._slot_drag is not None
        ):

            drag = self._slot_drag
            self._slot_drag = None

            target = self.hud.slot_at(event.pos)

            if (
                self.state == "playing"
                and target is not None
                and target != drag["from"]
            ):
                self.move_slot(drag["from"], target)

            return None

        if (
            event.type == pygame.MOUSEWHEEL
            and self.state == "playing"
            and event.y != 0
        ):

            # 1-4 items, 5 y 6 pociones, 7 luz equipada
            order = list(range(self.hud.TOTAL_SLOTS)) + ["equipped"]

            try:
                i = order.index(self.selected_slot)
            except ValueError:
                i = 0

            step = -1 if event.y > 0 else 1

            self.selected_slot = order[(i + step) % len(order)]

            return None


        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 3
            and self.state == "playing"
        ):

            slot = self.hud.slot_at(event.pos)

            if slot is not None:
                self.selected_slot = slot

            if self._selected_item() == "mapa":

                self._map_hold = True

                return None

            if self.selected_slot != "equipped":

                self.use_item(
                    self.selected_slot
                )

            return None


        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.state == "playing"
            and self._hud_attack_mode() is not None
            and self.hud.attack_panel_rect.collidepoint(event.pos)
        ):

            self._toggle_attack_mode()

            return None


        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
        ):

            slot = self.hud.slot_at(event.pos)

            if slot is not None:

                self.selected_slot = slot

                if self.hud.items[slot] is not None:
                    self._slot_drag = {"from": slot, "start": event.pos}

                return None

            equipped_rect = getattr(
                self.hud,
                "equipped_rect",
                None
            )

            if (
                equipped_rect is not None
                and equipped_rect.collidepoint(event.pos)
            ):

                self.selected_slot = "equipped"

                return None


        if (
            self.objectives is not None
            and self.state == "playing"
            and self.objectives.handle_event(event)
        ):

            return None


        if event.type == pygame.KEYDOWN:

            # F5-F10 son trucos: solo andan si data/trucos.json dice true
            # (F3 y F4 no son trucos, andan siempre)
            trucos = (
                pygame.K_F5 <= event.key <= pygame.K_F9
                and trucos_activados()
            )

            if event.key == pygame.K_F2:

                self.hide_aim_arrow = not self.hide_aim_arrow

            elif event.key == pygame.K_F3:

                self.debug_items = not self.debug_items

            elif event.key == pygame.K_F4:

                self.debug_combat = not self.debug_combat

            elif event.key == pygame.K_F5 and trucos:

                self._spawn_dummy()

            elif event.key == pygame.K_F6 and trucos:

                # TRUCO: instakill (se prende y se apaga con F6)
                self.debug_dano = not self.debug_dano

                self.show_message(
                    "TRUCO: instakill " + ("ACTIVADO" if self.debug_dano else "desactivado")
                )

            elif event.key == pygame.K_F7 and trucos:

                # PRUEBA: muestra el cartel de "nuevo item en la tienda"
                self.shop_unlock_toast.push(
                    [(i, self._item_name(i)) for i in ("ganzua",)]
                )

            elif event.key == pygame.K_F8 and trucos:

                # PRUEBA: +100k monedas y +10k monedas de gelea
                self.coins += DEBUG_COINS
                self.gel_coins = int(self.gel_coins) + DEBUG_GEL_COINS

                if self.shop is not None:
                    self.shop.coins = int(self.coins)

                self._save()

            elif event.key == pygame.K_F9 and trucos:

                # al reves de F8 (debug): resta monedas, sin bajar de 0
                self.coins = max(0, self.coins - DEBUG_COINS)

            elif (
                event.key == pygame.K_F11
                and trucos_activados()
                and self.state == "playing"
                and self.pause_view is None
            ):

                # PRUEBA: menu para saltar a cualquier mision de cualquier
                # NPC (ui/debug_quest_menu.py), sin jugar las anteriores ni
                # cumplir su requisito. Despues hablale al NPC para que te
                # la ofrezca.
                self.debug_quest_menu = DebugQuestMenu(
                    self.screen, list(self.quest_books.items())
                )

                self.pause_view = "debug_quests"

            elif (
                event.key == pygame.K_F10
                and trucos_activados()
                and self.map2_scene is None
            ):

                # PRUEBA: salta directo a la escena del monstruo del ojo
                # (mapa 2) sin jugar todo el juego ni ver el comic
                enter_map(self, "mapa2")

                # sin punto de control viejo: se crea de nuevo cuando termina
                # el dialogo y empieza la pelea (ver Map2Scene._finish)
                self.map2_fight_cp = None
                self._fight_restart_pending = False

                # volver a empezar la escena: sin esto, si ya habias pasado el
                # final (o no habias terminado el juego) el monstruo no se ve
                self.finished = True
                self.map2_finale = None
                self.map2_finale_done = False
                self.map2_rescue = None
                self.map2_rescue_done = False
                self.farolero = None
                self.map2_door = RescueDoor(broken=False)
                self.shop_decor = ShopDecor(shown=False)
                self._finale_wait = 0.0

                self.spiders.peace = False

                self.begin_map2_intro()

            elif (
                controls.matches("dash", event.key)
                and self.state == "playing"
            ):

                if (
                    self.dash_unlocked
                    and not self.cinematic_lock()
                    and self.player.dash.start(self.player)
                ):
                    audio.play("fireball")

            elif event.key == pygame.K_SPACE and self.state == "playing":

                # atrapado en una trampa: el espacio llena la barra y no salta
                if not any(
                    a.consume_space(self) for a in self.arenas
                ):

                    # saltito: esquiva las ondas y el barrido del jefe de la zona 2
                    self.player.jump()

            elif controls.slot_for(event.key) is not None:

                slot = controls.slot_for(event.key)

                if slot < self.hud.TOTAL_SLOTS:
                    self.selected_slot = slot

            elif controls.matches("equipped", event.key):

                self.selected_slot = "equipped"

            elif controls.matches("inventory", event.key):

                if self.state == "playing":
                    self.open_inventory()

                return None

            elif controls.matches("pickup", event.key):

                kind, thing = self._nearest_pickup()

                if kind == "light":

                    self.tuto_flags.add("picked")

                    self.light_drops.remove(
                        thing
                    )

                    self.equip_match(
                        thing.kind,
                        thing.life
                    )

                    # el fosforo de la mesa es el "primer fosforo"
                    self.first_match = bool(
                        getattr(thing, "initial", False)
                    )

                    return None

                if (
                    kind is None
                    and self.has_match
                    and self._nearest_light_drop() is not None
                ):

                    self.show_message(
                        "Ya tienes una luz: suéltala primero "
                        f"({controls.label('equipped')} y después "
                        f"{controls.label('drop')}) para agarrar esta"
                    )

                    return None

                if kind == "item":

                    self.pick_up_item(
                        thing
                    )

                    return None


            elif controls.matches("drop", event.key):

                if pygame.key.get_mods() & pygame.KMOD_CTRL:

                    # CTRL + Q: suelta todo el inventario (la luz equipada no)
                    self.drop_all_items()

                elif (
                    pygame.key.get_mods() & pygame.KMOD_SHIFT
                    and self.selected_slot != "equipped"
                ):

                    # SHIFT + Q: suelta todo el stack del casillero elegido
                    self.drop_stack(self.selected_slot)

                elif self.selected_slot == "equipped":

                    if self.has_match:
                        self._drop_match()

                else:

                    self.drop_item(
                        self.selected_slot
                    )

                    # si la mantiene apretada sigue soltando (ver
                    # _update_drop_hold)
                    self._drop_hold = {"t": 0.0, "n": 1}

            elif controls.matches("magnet", event.key):

                if not self._magnet_available():

                    self.show_message(
                        "No tienes el imán: úsalo desde el inventario"
                    )

                else:

                    self.magnet_mode = not self.magnet_mode

                    self.show_message(
                        f"Imán activado ({controls.label('magnet')} para desactivarlo)"
                        if self.magnet_mode
                        else f"Imán desactivado ({controls.label('magnet')} para activarlo)"
                    )

            elif controls.matches("use", event.key):

                # revancha contra Ysmar
                if self.ysmar.state == "waiting" and self.ysmar.near \
                        and self._m1_here() and self.tutorial is None:

                    if self.has_match:
                        self._present_ysmar(False)
                    else:
                        self.show_message("Necesitas una luz encendida")

                    return None

                fd = self.doors.final_door

                if fd is not None and fd.try_interact(self):
                    return None

                if (
                    self.farolero is not None
                    and self.shop is None
                    and self.farolero.can_talk(self.player)
                ):

                    self._talk_to_farolero()

                    return None

                if (
                    self._m1_here()
                    and self.tutorial is None
                    and self.reloj.interact(self.player.rect)
                ):
                    return None

                if self._m1_here() and self.shopkeeper.can_talk(
                    self.player
                ):

                    self._talk_to_shopkeeper()

                    return None

                if self._m1_here() and self.tutorial is None:

                    npc = self._npc_in_reach()

                    if npc is not None:

                        self._talk_to_npc(npc)

                        return None

                if self.tijeretas.try_open(self):
                    return None

                chest = self._chest_in_reach()

                if chest is not None:

                    self._use_chest(chest)

                    return None

                if self.selected_slot != "equipped":

                    self.use_item(
                        self.selected_slot
                    )

            elif controls.matches("attack_mode", event.key):

                self._toggle_attack_mode()

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
        ):

            if self._click_allowed():

                self._fire_hold = True

                self._attack(buffered=True)

            # mantener este click carga el golpe verde
            self.charge.holding = self.charge_unlocked

        return None

    def _aim_arrow_info(self):
        """(mostrar, modo, lista) para la flecha de punteria."""

        if (
            self.hide_aim_arrow
            or self.state != "playing"
            or not self.has_match
            or self.player.grabbed
            or self.shop is not None
            or self.pause_view is not None
            or self.inventory_panel is not None
            or self.tutorial is not None
            or self.cinematic_lock()
        ):
            return False, "golpe", True

        # con una construccion o el martillo en la mano el click no pega
        placeables = getattr(self, "placeables", None)

        if placeables is not None and (
            placeables._held(self) is not None
            or placeables._hammer_selected(self)
        ):
            return False, "golpe", True

        if self._fire_available() and self.attack_mode == "fuego":
            return True, "fuego", self.fire_cooldown <= 0

        return True, "golpe", self.melee.can_attack()

    def _draw_aim_arrow(self):
        """Flecha cerca del jugador que muestra a donde apunta (ver
        ui/aim_arrow.py: imagenes flecha_golpe.png y flecha_fuego.png)."""

        show, mode, ready = self._aim_arrow_info()

        zoom = self.camera.zoom

        px, py = self._attack_pivot()

        pivot = (
            px * zoom - self.camera.x,
            py * zoom - self.camera.y
            - self.player.jump_height * zoom,
        )

        self.aim_arrow.draw(
            self.screen, pivot, pygame.mouse.get_pos(), mode, ready, show
        )

    def _click_allowed(self):
        """Anti-spam: apretar el boton de pegar sin parar (o con ritmo de
        autoclicker) cansa la mano y no deja pegar un rato. En furia no se
        usa."""

        if self.melee.fury or self.state != "playing":
            return True

        allowed, notice = self.click_guard.press()

        if notice:
            self.show_message(notice)

        return allowed


    def _update_ability_screen(self, dt):
        """True mientras la pantalla de habilidad tiene frenado el juego."""

        if self.ability_screen is not None:

            self.ability_screen.update(dt)

            if self.ability_screen.done:
                if self.ability_screen.kind == "dash":
                    self.dash_unlocked = True
                elif self.ability_screen.kind == "carga":
                    self.charge_unlocked = True
                elif self.ability_screen.kind == "antorcha":
                    self.torch_skills_seen = True
                else:
                    self.vela_skills_seen = True

                self.ability_screen = None
                self._save()

            return True

        if (
            self._ability_wait is None
            and not self.dash_unlocked
            and (
                self.gems > 0
                # ya la habia ganado antes (y no esta tirada en el piso)
                or (
                    self.arena.completed
                    and not any(
                        i.item_id == "gema" for i in self.world_items
                    )
                )
            )
        ):
            # tiene la gema de Orkun (o ya la habia ganado antes)
            self._ability_wait = 1.2
            self._ability_kind = "dash"

        if (
            self._ability_wait is None
            and not self.charge_unlocked
            and (
                self.gems_green > 0
                or (
                    self.arena_left.completed
                    and not any(
                        i.item_id == "gema_verde" for i in self.world_items
                    )
                )
            )
        ):
            self._ability_wait = 1.2
            self._ability_kind = "carga"

        if (
            self._ability_wait is None
            or self.state != "playing"
            or self.pause_view is not None
            or self.tutorial is not None
            or self.shop is not None
            or self.minigame is not None
            or self.map_switch.active
            or self.cinematic_lock()
            or self.map2_scene is not None
            or self.map2_finale is not None
            or self.map2_rescue is not None
        ):
            return False

        self._ability_wait -= dt

        if self._ability_wait > 0:
            return False

        self._ability_wait = None
        self._fire_hold = False
        self.attack_buffer.clear()
        self.inventory_panel = None
        # la ultima imagen del juego, para la transicion a negro
        self.ability_screen = AbilityScreen(
            (self.width, self.height), self.player, self.screen.copy(),
            self._ability_kind,
            controls.label(
                "dash" if self._ability_kind == "dash" else "attack_mode"
            )
        )

        return True

    def update(self, dt):

        if self._update_ability_screen(dt):
            return None

        # el inventario no pausa, pero se cierra solo si algo lo tapa
        if self.inventory_panel is not None:

            if (
                self.state != "playing"
                or self.tutorial is not None
                or self.shop is not None
                or self.minigame is not None
                or self.pause_view is not None
            ):
                self.inventory_panel = None
            else:
                self.inventory_panel.update(dt)

        self._update_map_zoom(dt)

        # el fundido de la tiendita tiene que avanzar SIEMPRE (tambien durante
        # las cinematicas y los pasos que cortan el update mas abajo), si no
        # los muebles quedan invisibles en la pelea
        if getattr(self, "_fight_restart_pending", False):

            self._fight_restart_pending = False

            self.begin_map2_fight()

        # llegaste a la salita del mapa 2 y la escena de entrada nunca
        # arranco (o quedo a medias): se pasa de nuevo en vez de hacer nacer
        # arañas sueltas
        if getattr(self, "_intro_restart_pending", False):

            self._intro_restart_pending = False

            if (
                getattr(self, "finished", False)
                and self.state == "playing"
                and self.map2_scene is None
                and self.map2_finale is None
                and self.map2_rescue is None
                and not self.map2_finale_done
                and not self.map2_rescue_done
                and getattr(self, "current_map", "mapa1") == "mapa2"
            ):

                self.begin_map2_intro()
        if getattr(self, "map2_fight_cp", None) and not getattr(self, "_fight_logged", False):
            self._fight_logged = True
            print(f"[pelea] punto de control activo en {self.map2_fight_cp['x']},{self.map2_fight_cp['y']}")

        # la pelea termino (el rescate espanto a las arañas): se borra el punto
        if getattr(self, "map2_fight_cp", None) and (
            self.spiders.peace
            or getattr(self, "current_map", "mapa1") != "mapa2"
        ):

            self.map2_fight_cp = None

            self._save()

        # la tiendita (mesita, estante, etc.) aparece YA al entrar al mapa 2,
        # desde el principio del comic y la cinematica
        decor = self.shop_decor

        if getattr(self, "current_map", "mapa1") == "mapa2" and not decor.shown:
            # se ven los muebles, pero las lamparas quedan apagadas
            decor.reveal(lit=False)
            decor.appear = 1.0

        decor.update(dt)

        if (
            self.fx.hitstop > 0
            and self.state == "playing"
            and self.pause_view is None
            and self.tutorial is None
        ):

            self.fx.hitstop = max(0.0, self.fx.hitstop - dt)
            self.fx.update(dt * 0.25)

            return None

        fd = self.doors.final_door

        if self.state == "playing" and self.map_switch.active:

            self.map_switch.update(dt, self)
            self._update_fx(dt)

            if self.map_switch.ending:

                self.map_switch.ending = False

                self.finish_game()

                return "ending"

            return None

        if self.map2_scene is not None and self.map2_scene.ray_active:

            self.map2_scene.update(dt)
            self._update_fx(dt)

            if self.map2_scene is not None and self.map2_scene.done:
                self.map2_scene = None
                self._ensure_fight_checkpoint()

            return None

        if (
            fd is not None
            and fd.sequence_active
            and self.state == "playing"
        ):

            self._update_fx(dt)
            self.doors.update(dt)

            return None


        if self.tutorial is not None:

            # escena del mapa 2: la camara se desplaza mientras hay dialogo
            if self.map2_scene is not None:
                self.map2_scene.tick(dt)

            if self.map2_finale is not None:
                self.map2_finale.tick(dt)

            if self.map2_rescue is not None:
                self.map2_rescue.tick(dt)

            # la escena de Ysmar corre mientras el habla
            self.ysmar_scene.tick(dt, self)
            self._phosk_tick(dt)

            if self.ysmar.fighting:
                self.camera.update(
                    self.player, focus=self._cinematic_focus())

            self.tutorial.update(
                dt
            )

            if not self.tutorial.active:

                closed = self.tutorial

                self.tutorial = None

                self._after_dialog(closed)

                if getattr(self, "_intro_pending", False):
                    self._intro_pending = False
                    self.intro_t = 0.0
                    self.fx._ring(
                        *self.player.rect.center, 4, 70, 1.1,
                        (255, 215, 140), 3
                    )

            return None


        if self.pause_view is not None:

            if self.pause_view == "pause":

                self.pause_menu.update(
                    dt
                )

            elif self.pause_view == "settings":

                self.pause_settings.update(
                    dt
                )

            elif self.pause_view == "enemies":

                self.enemy_encyclopedia.update(
                    dt
                )

            elif self.pause_view == "skins":

                self.pause_skins.update(
                    dt
                )

            elif self.pause_view == "achievements":

                self.pause_achievements.update(
                    dt
                )

            elif self.pause_view == "debug_quests":

                self.debug_quest_menu.update(dt)

            return None


        if self.state == "dying":

            if not self._defeat_counted:

                self._defeat_counted = True

                achievements.add_defeat()

            self._drop_death_items()

            for it in self.world_items + self.light_drops:

                if getattr(it, "fly", None) is not None:
                    it.update_fly(dt)

            self.flash_t = 0.0

            self._freeze_player()

            if self._death_t is None:
                self._begin_death()

            self._death_t += dt

            self._animate_death()

            # mientras dura la secuencia el mundo queda quieto (los enemigos
            # no se mueven, solo miran) y todavia no se apaga la pantalla
            if self._death_t < DEATH_SEQ_TIME:
                return None

            self.fade_alpha += (
                255 / FADE_DURATION
            ) * dt

            if self.fade_alpha >= 255:

                self.fade_alpha = 255
                self.state = "lost"
                self.lost_timer = LOST_SCREEN_TIME

                self._finish_arenas()

            return None

        if self.state == "lost":

            self._freeze_player()

            self.lost_timer -= dt

            if self.lost_timer <= 0:

                self.apply_loss()

                if self.mode == MODE_HARDCORE and DELETE_SAVE_ON_LOSS:
                    return "menu"

                return "respawn"

            return None


        if self.message_timer > 0:

            self.message_timer -= dt

            if self.message_timer <= 0:

                self.message = ""


        menu_arena = self._menu_arena()

        if menu_arena is not None:

            # el menu frena el juego, pero no el tutorial
            self._tick_objectives(dt)

            menu_arena.update_menu(
                dt
            )

            return None


        if self.minigame is not None:

            update = getattr(
                self.minigame,
                "update",
                None
            )

            result = update(dt) if update is not None else None

            if result == "win":

                self._finish_chest(
                    True
                )

            elif result == "fail":

                self._finish_chest(
                    False
                )

            return None


        # las zonas (Zona 1, Zona 2, avisos) son del mapa 1: en el mapa 2 no
        # se muestran
        if getattr(self, "current_map", "mapa1") != "mapa1":

            self.zone_tracker.current = None
            self._approach_current = None

            # el mapa 2 tiene nombre epico: sale como cartel al entrar
            if not getattr(self, "_map2_title_shown", False):

                self._map2_title_shown = True
                self.zone_banner.show(MAP2_TITLE)

            zone = None

        else:

            self._map2_title_shown = False

            zone = self.zone_tracker.update(
                self.player.rect.center
            )

            if zone is not None:

                self.zone_banner.show(
                    zone.name
                )

            approach = None

            for az in APPROACH_ZONES:

                if az.rect.collidepoint(self.player.rect.center):
                    approach = az
                    break

            if approach is not None and approach is not self._approach_current:

                self.zone_banner.show(approach.name)

            self._approach_current = approach

        if zone is not None:
            self.zones_seen.add(zone.id)

            if (
                zone.id == "cofres"
                and self.stats.get("chests_opened", 0) < 1
            ):
                self.show_message(
                    "Acércate a un cofre y presiona F para abrirlo"
                )

        self.zone_banner.update(
            dt
        )

        self._tick_objectives(dt)

        self.quest_banner.update(dt, self)


        in_shop = self._m1_here() and self.shopkeeper.zone_inset(
            self.player
        ) > 0

        # el cuarto del Farolero cura igual que la sala de la tienda
        if not in_shop and self.farolero is not None:
            in_shop = self.farolero.in_room(self.player)

        lock = self.cinematic_lock()

        if self.has_match:

            if in_shop:

                if POISON_CURED_BY_HEAL:
                    self.cure_poison()

                self.vida = min(
                    1.0,
                    self.vida + dt / SHOP_RECHARGE_TIME
                )

            elif not lock:

                burn = (
                    self.base_burn
                    * yunque.burn_mult(self)
                    * self.burn_factor
                    * (self.pspeed_burn if self.pspeed_timer > 0 else 1.0)
                    * self._first_match_mult()
                )

                self.vida -= (
                    burn
                    * dt
                    / MATCH_DURATION
                )

                if self.vida <= 0:

                    self._burn_out()


        self._update_fury(
            dt
        )

        self._update_potions(dt)

        self._update_poison(dt)


        if self.speed_timer > 0:

            self.speed_timer -= dt

            if self.speed_timer <= 0:

                self.speed_timer = 0
                self.oil_mult = 1.0
                self._refresh_speed()

        if self.burn_timer > 0:

            self.burn_timer -= dt

            if self.burn_timer <= 0:

                self.burn_timer = 0
                self.burn_factor = 1.0

        if self.polvora_timer > 0:

            self.polvora_timer -= dt
            self._polvora_acc += dt

            while self._polvora_acc >= POLVORA_TICK:

                self._polvora_acc -= POLVORA_TICK

                if self.has_match:

                    self._polvora_hit(
                        self.polvora_dps * POLVORA_TICK
                    )

                    self.fx.pulse("polvora")

            if self.polvora_timer <= 0:

                self.polvora_timer = 0
                self.polvora_dps = 0.0
                self._polvora_acc = 0.0

        if self.repel_timer > 0:

            self.repel_timer = max(0.0, self.repel_timer - dt)

        if self.yshield_timer > 0:

            self.yshield_timer = max(0.0, self.yshield_timer - dt)

            if self.yshield_timer <= 0:

                self.fx.yshield_break(*self.player.rect.center)

        if self.yshield_flash > 0:

            self.yshield_flash = max(0.0, self.yshield_flash - dt)

        if self.magnet_timer > 0 and self.magnet_mode:

            self.magnet_timer = max(0.0, self.magnet_timer - dt)

        if self.sphere_timer > 0:

            self.sphere_timer = max(0.0, self.sphere_timer - dt)

            if self.sphere_timer <= 0:
                self.sphere_mult = 1.0

        if self.coin_gain_timer > 0:

            self.coin_gain_timer = max(0.0, self.coin_gain_timer - dt)

            if self.coin_gain_timer <= 0:
                self.coin_gain = 0

        if self.regen_left > 0:

            amount = min(
                self.regen_left,
                self.regen_rate * dt
            )

            self.vida = min(
                1.0,
                self.vida + amount
            )

            self.regen_left -= amount

            if self.regen_left <= 0:

                self.regen_left = 0.0
                self.regen_rate = 0.0


        # los slimes son solidos: no se los puede atravesar
        self.collision_map.dynamic_blockers = [
            s.rect for s in self.slimes.slimes
            if not s.dead and not s.gone
        ]

        # la caja del mago (mision 10) es solida mientras esta puesta
        self.collision_map.dynamic_blockers.extend(
            self.tijeretas.solid_rects(self)
        )

        # las arañas y Aurantulas (y la horda del final) tambien son solidas
        if getattr(self, "current_map", "mapa1") == "mapa2":
            self.collision_map.dynamic_blockers.extend(self.spiders.solid_rects())

        # la puerta cerrada, la tiendita y el Farolero (mapa 2) tambien son solidos
        if getattr(self, "current_map", "mapa1") == "mapa2":

            door_rect = self.map2_door.solid_rect()

            if door_rect is not None:
                self.collision_map.dynamic_blockers.append(door_rect)

            self.collision_map.dynamic_blockers.extend(
                self.shop_decor.solids()
            )

        if self.farolero is not None and self.farolero.visible:
            self.collision_map.dynamic_blockers.append(self.farolero.hitbox())

        # Ysmar es solido: no se lo puede atravesar
        if self._m1_here():
            box = self.ysmar.solid_rect()

            if box is not None and not box.colliderect(self.player.rect):
                self.collision_map.dynamic_blockers.append(box)

        # tu sombra congelada tambien es solida: no se la puede atravesar
        for sh in self._shadows_here():
            self.collision_map.dynamic_blockers.append(sh.solid_rect())

        # el guerrero y el enano (sala central del mapa 1) tambien son solidos
        if self._m1_here():
            for npc in self.npcs:

                box = npc.hitbox()

                if box.width > 0:
                    self.collision_map.dynamic_blockers.append(box)

            solids = [
                r for r in (npc.solid_rect() for npc in self.npcs)
                if r.width > 0
            ]

            # ...y los items que vuelan rebotan contra ellos (world/items.py)
            set_item_solids(solids)

            # ...y los slimes tampoco los atraviesan (el viejo camina)
            self.collision_map.npc_blockers = solids

            # la luz de Ostragar es siempre claramente mas grande que la tuya
            mine = self._light_radius() if self.has_match else 0

            for npc in self.npcs:
                if npc.key == OSTRAGAR_KEY:
                    npc.light = max(
                        NPC_SPOTS["guerrero"]["light"], mine * 1.15
                    )

            # los slimes no se acercan a la luz de Ostragar (el radio de la
            # luz esta en pixeles de pantalla: se pasa a mundo con el zoom)
            zoom = max(0.05, float(self.camera.zoom))

            self.collision_map.fear_zones = [
                (src[0], src[1], src[2] / zoom)
                for src in (
                    npc.light_source(zoom) for npc in self.npcs
                    if npc.key == OSTRAGAR_KEY
                )
                if src is not None
            ]

        else:
            set_item_solids([])
            self.collision_map.npc_blockers = []
            self.collision_map.fear_zones = []

        # el Farolero tambien es solido mientras dura la escena del rescate
        if self.map2_rescue is not None:

            box = self.map2_rescue.hitbox()

            if box is not None:
                self.collision_map.dynamic_blockers.append(box)

        # el monstruo del ojo (mapa 2) tambien es solido
        if self._eye_visible():
            self.collision_map.dynamic_blockers.append(
                self.eye_monster().hitbox()
            )

        if not lock and self.state == "playing":

            self.player.update(
                dt,
                self.collision_map
            )

            # pinchos del mapa 2: saltitos con daño
            map2_props.get().update(dt, self)

            # agua del mapa 2: salpicaduras, ondas y sonido al pisarla
            water.get().update(dt, self)


        self.camera.update(
            self.player,
            focus=self._cinematic_focus()
        )

        self._update_cenizo(dt)
        self.roof.update(dt, self.player.rect.center, self._m1_here())


        pivot = self._attack_pivot()

        self.melee.update(
            dt,
            pivot,
            self._mouse_world()
        )

        self._melee_hits(pivot)

        self._update_charge(dt, pivot)

        self._update_fx(dt)

        self._update_fireballs(dt)

        self._update_attack_buffer(dt)

        self._update_flash(dt)


        if self._m1_here():
            self._update_dummies(
                dt
            )

        self.slimes.update(dt, self)

        self.spiders.update(dt, self)

        # charcos verdes del jefe piña: adentro vas muy lento
        slow = 1.0

        for arena in self.arenas:
            for enemy in arena.enemies:
                if hasattr(enemy, "slow_at"):
                    slow = min(slow, enemy.slow_at(self.player.rect.center))

        if slow != getattr(self, "goo_slow", 1.0):
            self.goo_slow = slow
            self._refresh_speed()

        # fuera de una pelea de jefe los fueguitos estan llenos
        if not flames.fight_active(self):
            self.flames_lost = 0

        self.tijeretas.update(dt, self)
        self._update_ysmar(dt)
        self.ysmar_scene.tick(dt, self)
        self._phosk_tick(dt)

        self._sync_reloj()
        self.reloj.update(
            dt, self.player.rect if self._m1_here() else None
        )

        self._update_elastic(dt)

        self._update_map2_finale(dt)

        self._update_map2_rescue(dt)

        self.map2_door.update(dt)


        # yunque "Manos agiles": cofres con menos espera
        self.chests.wait_reduction = yunque.chest_reduction(self)

        if self._m1_here():
          self.chests.update(
            dt
        )


        self.doors.update(
            dt
        )

        if (
            self.doors.final_door is not None
            and self.current_map == "mapa1"
        ):
            self.doors.final_door.set_player_near(
                self.doors.final_door.player_near(self.player.rect)
            )

        if self.state == "playing":
            self.map_switch.check(self)


        for arena in self.arenas:

            arena.update(
                self,
                dt
            )

        self._check_achievements()

        self.crushers.update(self, dt)

        if self.has_match and self.vida <= 0:

            self._burn_out()


        if self._m1_here():
            self.shopkeeper.update(dt, self.player)

            for npc in self.npcs:

                npc.update(dt, self.player, self)

                # "!" / "?" de las misiones (se esconde cuando le puedes hablar)
                book = self.quest_books.get(npc.key)

                if book is not None:
                    npc.marker = (
                        None if npc.can_talk(self.player)
                        else book.marker(self)
                    )

                    # avisa cuando una mision (visitar, vela...) queda lista
                    book.check_ready(self)

        self._update_drop_hold(dt)

        if self._m1_here():
            self.placeables.update(self, dt)

        for drop in self.light_drops:

            if getattr(drop, "fly", None) is not None:
                drop.update_fly(dt)

        # lo que quedo en el piso de ESTE mapa se va esfumando
        gone = tick_expiry(self.light_drops, dt, self.fx)
        gone += tick_expiry(self.world_items, dt, self.fx)

        # autoguardado: si un item se esfumo, o cada tanto para ir
        # actualizando el tiempo que les queda, se guarda. Sin esto, al
        # volver a cargar la partida los items que ya habian desaparecido
        # reaparecian (con el tiempo de la ultima vez que se guardo).
        self._drops_save_t = getattr(self, "_drops_save_t", 0.0) + dt

        if gone or self._drops_save_t >= DROPS_AUTOSAVE_EVERY:

            self._drops_save_t = 0.0

            if self.save_path and self.state == "playing":
                self._save()

        px, py = self.player.rect.center

        magnet_on = self._magnet_active()

        for item in list(
            self.world_items
        ):

            if getattr(item, "fly", None) is not None:
                item.update_fly(dt)
                continue

            # item que salio de la sombra: lo atrae el jugador
            if getattr(item, "_sh_t", None) is not None:
                self._shadow_loot_update(item, dt)
                continue

            ix, iy = item.rect.center

            dist = math.hypot(
                ix - px,
                iy - py
            )

            if magnet_on and self._magnet_can_take(item):

                if dist <= MAGNET_PICKUP_DISTANCE:

                    self.pick_up_item(
                        item
                    )

                    continue

                if dist <= self._magnet_radius():

                    self._magnet_pull(
                        item,
                        px,
                        py,
                        dist,
                        dt
                    )

                    continue

            self._magnet_release(item)

            if item.item_id not in COIN_VALUES:
                continue

            if dist <= COIN_PICKUP_DISTANCE:

                self.pick_up_item(
                    item
                )


        if self.shop is not None:

            if self.shop.tab == "inv":
                self.tuto_flags.add("shop_inv")

            self.shop.update(
                dt
            )


        in_shop_now = self._m1_here() and self.shopkeeper.zone_inset(
            self.player
        ) > 0

        if not in_shop_now and self.farolero is not None:
            in_shop_now = self.farolero.in_room(self.player)

        if not self.has_match and in_shop_now:

            self.no_light_timer = None

        elif not self.has_match:

            if self.no_light_timer is None:

                self.no_light_timer = NO_LIGHT_COUNTDOWN

            else:

                self.no_light_timer -= dt

                if self.no_light_timer <= 0:

                    self.no_light_timer = 0.0
                    self.state = "dying"
                    self.fade_alpha = 0
                    self.flash_t = 0.0

        else:

            self.no_light_timer = None

        return None


    def _selected_item(self):

        if not isinstance(self.selected_slot, int):
            return None

        if not 0 <= self.selected_slot < self.hud.TOTAL_SLOTS:
            return None

        return self.hud.items[self.selected_slot]

    def _map_info(self):
        """Lo que el mapa muestra ademas de la forma: tu posicion, el estado
        de los cofres y la oleada de cada zona."""

        info = {
            "player": self.player.rect.center,
            "chests": [],
            "subs": {},
        }

        if getattr(self, "current_map", "mapa1") != "mapa1":
            return info

        chests = self.chests.chests

        info["chests"] = [
            (c.rect.centerx, c.rect.centery, c.ready) for c in chests
        ]

        if chests:

            ready = sum(1 for c in chests if c.ready)

            if ready:
                text = f"{ready}/{len(chests)} listos"
            else:
                waits = [c.cooldown for c in chests if c.cooldown > 0]
                text = (
                    f"próximo en {format_time(min(waits))}"
                    if waits else "en uso"
                )

            info["subs"]["cofres"] = text

        for zone_id, arena in (
            (("combate", self.arena), ("combate_izq", self.arena_left))
            if self._m1_here() else ()
        ):

            cfg = arena.cfg

            if arena.completed:
                text = "Completada"
            elif arena.mini_now():
                text = "Miniboss"
            elif cfg.boss and arena.wave >= cfg.last_wave:
                text = "Boss"
            elif cfg.show_total:
                text = f"Oleada {min(arena.wave, cfg.last_wave)}/{cfg.last_wave}"
            else:
                text = f"Oleada {arena.wave}"

            info["subs"][zone_id] = text

        return info

    def _map_held(self):

        if not self._map_hold:
            return False

        if not pygame.mouse.get_pressed()[2]:

            self._map_hold = False

            return False

        if (
            self.state != "playing"
            or self.pause_view is not None
            or self.shop is not None
            or self.minigame is not None
            or self.tutorial is not None
            or self._selected_item() != "mapa"
        ):

            self._map_hold = False

            return False

        return True

    def _magnet_radius(self):

        # yunque "Manos agiles": imán más amplio
        return MAGNET_RADIUS + yunque.magnet_bonus(self)

    def _magnet_available(self):

        return self.magnet_timer > 0 or not MAGNET_NEEDS_ITEM

    def _magnet_active(self):

        return self.magnet_mode and self._magnet_available()

    def _magnet_can_take(self, item):

        item_id = item.item_id

        if is_vanishing(item):
            return False

        if item_id in COIN_VALUES or item_id in (
            "gema", "gema_verde", "sombra"
        ):
            return True

        return (
            self._free_slot_for(item_id) is not None
            or self.placeables.can_deposit(self, item_id)
        )

    def _magnet_release(self, item):

        # el objeto ya no esta siendo atraido: vuelve a su estado normal
        if getattr(item, "_mag_t", 0) > 0:

            item._mag_t = 0.0
            item._mag_trail = []
            item._lift = 0.0

    def _magnet_pull(self, item, px, py, dist, dt):

        t = getattr(item, "_mag_t", 0.0)

        if t <= 0:

            # recien lo agarra el iman: destello + semilla del giro
            item._mag_trail = []
            item._mag_spin = random.choice((-1.0, 1.0))

            self.fx.magnet_grab(
                item.rect.centerx, item.rect.centery,
                self.fx.item_color(item)
            )

        t += dt
        item._mag_t = t

        k = 1.0 - min(1.0, dist / self._magnet_radius())

        # primero "despierta" (se levanta y retrocede un poquito) y
        # despues acelera cada vez mas fuerte hacia el jugador
        ramp = min(1.0, t / MAGNET_WAKE)

        speed = (
            MAGNET_SPEED_FAR
            + (MAGNET_SPEED_NEAR - MAGNET_SPEED_FAR) * (k ** 1.4)
        ) * (0.25 + 0.75 * ramp) * (1.0 + min(1.0, t) * 0.6)

        if t < MAGNET_WAKE:
            speed = -26.0 * (1.0 - t / MAGNET_WAKE)

        step = min(abs(speed) * dt, dist) * (1 if speed >= 0 else -1)

        fx = getattr(item, "_mag_x", None)
        fy = getattr(item, "_mag_y", None)

        if fx is None or (
            abs(fx - item.rect.centerx) > 1.5
            or abs(fy - item.rect.centery) > 1.5
        ):

            fx, fy = item.rect.center

        dx = (px - fx) / max(0.01, dist)
        dy = (py - fy) / max(0.01, dist)

        # curva: un empuje de costado que se apaga al acercarse, asi
        # los objetos entran en espiral en vez de ir en linea recta
        swirl = item._mag_spin * (1.0 - k) * 0.55 * min(1.0, t / 0.4)

        mx = dx - dy * swirl
        my = dy + dx * swirl

        norm = max(0.01, math.hypot(mx, my))

        nx = fx + mx / norm * step
        ny = fy + my / norm * step

        walk = self.collision_map.point_is_walkable

        if walk(nx, ny):

            fx, fy = nx, ny

        elif walk(nx, fy):

            fx = nx

        elif walk(fx, ny):

            fy = ny

        item._mag_x = fx
        item._mag_y = fy

        item.rect.center = (round(fx), round(fy))

        # flota mientras viaja y baja al llegar
        item._lift = 6.0 * min(1.0, t / 0.2) * (1.0 - 0.7 * k)

        trail = item._mag_trail

        trail.append((fx, fy - item._lift))

        if len(trail) > MAGNET_TRAIL:
            del trail[0]


    def _lit_rects(self):

        rects = []

        zone = getattr(
            self.shopkeeper,
            "ZONE",
            None
        )

        if isinstance(zone, pygame.Rect):

            rects.append(
                (
                    zone,
                    1.0,
                    getattr(
                        self.shopkeeper,
                        "ZONE_FEATHER",
                        22
                    )
                )
            )

        return rects


    def _load_magnet_imgs(self):

        hud_dir = (
            Path(__file__).resolve().parent.parent
            / "assets" / "maps" / "hud"
        )

        def load(name):

            try:
                return pygame.image.load(
                    str(hud_dir / name)
                ).convert_alpha()
            except (pygame.error, FileNotFoundError):
                return None

        on = load("modo_iman.png")

        if on is None:

            on = pygame.Surface((64, 64), pygame.SRCALPHA)

            pygame.draw.rect(
                on, (86, 92, 104), (2, 2, 60, 60), border_radius=12
            )
            pygame.draw.arc(
                on, (214, 52, 60), (16, 12, 32, 32), 3.14, 6.28, 8
            )
            pygame.draw.rect(on, (214, 52, 60), (16, 28, 8, 16))
            pygame.draw.rect(on, (214, 52, 60), (40, 28, 8, 16))

        off = load("modo_iman_off.png")

        if off is None:

            off = on.copy()
            shade = pygame.Surface(off.get_size(), pygame.SRCALPHA)
            shade.fill((40, 40, 40, 150))
            off.blit(shade, (0, 0))
            w, h = off.get_size()
            pygame.draw.line(
                off, (204, 66, 70), (w // 5, h // 5),
                (w * 4 // 5, h * 4 // 5), max(2, w // 12)
            )

        key = load("O.png")

        if key is None:

            key = pygame.Surface((32, 32), pygame.SRCALPHA)

            pygame.draw.rect(
                key, (111, 121, 130), (2, 2, 28, 28), border_radius=7
            )
            pygame.draw.rect(
                key, (70, 82, 92), (2, 2, 28, 28), 2, border_radius=7
            )
            font = load_font(26)
            txt = font.render("O", True, (40, 48, 56))
            key.blit(txt, txt.get_rect(center=(16, 16)))

        size = max(1, self.hud.coin_icon.get_height())
        key_size = max(8, int(size * 0.5))

        self._magnet_imgs = {
            "on": pygame.transform.smoothscale(on, (size, size)),
            "off": pygame.transform.smoothscale(off, (size, size)),
            "key": pygame.transform.smoothscale(
                key, (key_size, key_size)
            ),
        }

    def _draw_magnet_mode(self):

        if self.state != "playing" or not self._magnet_available():
            return

        if self._magnet_imgs is None:
            self._load_magnet_imgs()

        img = self._magnet_imgs[
            "on" if self.magnet_mode else "off"
        ]

        rect = img.get_rect(
            topright=(
                self.hud.gcoin_rect.left - 8,
                self.hud.gcoin_rect.top
            )
        )

        self.screen.blit(img, rect.topleft)

        key = self._magnet_imgs["key"]

        self.screen.blit(
            key,
            key.get_rect(
                bottomright=(rect.right + 4, rect.bottom + 4)
            ).topleft
        )

    def _draw_gems(self):
        """Antes dibujaba arriba a la derecha las Skugga y las gemas.

        Ahora esos contadores viven en la pantalla de inventario (ver
        ui/inventory_panel.py), asi que ya no se dibuja nada. Se deja el
        metodo (y `_gems_bottom` en 0) porque el cartel de objetivos lo
        consulta para no taparlas.
        """

        self._gems_bottom = 0

    def _draw_debug_items(self):

        for item in self.world_items:

            pygame.draw.rect(
                self.screen,
                (0, 255, 0),
                self.camera.apply(item.rect),
                1
            )

        for drop in self.light_drops:

            pygame.draw.rect(
                self.screen,
                (255, 200, 0),
                self.camera.apply(drop.rect),
                1
            )

        text = self._font(22).render(
            f"objetos: {len(self.world_items)}  "
            f"luces: {len(self.light_drops)}",
            True,
            (0, 255, 0)
        )

        self.screen.blit(
            text,
            (10, self.height - 30)
        )

    def draw(self):

        if self.ability_screen is not None:

            self.ability_screen.draw(self.screen)

            return

        shake_x, shake_y = self.fx.shake_offset()

        self.camera.x += shake_x
        self.camera.y += shake_y

        self._draw_scene()

        self.camera.x -= shake_x
        self.camera.y -= shake_y

        self.achievement_toast.draw(self.screen)

        self._check_shop_unlocks()
        self.shop_unlock_toast.draw(self.screen)

    def _draw_player_boost(self):

        # vuelve a dibujar al personaje por encima de la oscuridad para
        # que se lo vea bien durante la transicion (sin agregar luz)
        screen = self.screen

        rect = self.camera.apply(self.player.image_rect).inflate(48, 48)

        rect = rect.clip(screen.get_rect())

        if rect.width < 2 or rect.height < 2:
            return

        dark = screen.subsurface(rect).copy()

        self.player.draw(screen, self.camera)

        lit = screen.subsurface(rect).copy()

        screen.blit(dark, rect)

        lit.set_alpha(int(255 * min(1.0, self.cine_player_boost)))

        screen.blit(lit, rect)

    def _cine_ui_begin(self):

        # guarda el mundo ya dibujado (sin interfaz) mientras la
        # interfaz todavia esta apareciendo (buffer reutilizado)
        if self.cine_ui_alpha >= 1.0:
            self._cine_active = False
            return

        if self._cine_base is None:
            self._cine_base = pygame.Surface(self.screen.get_size())
            self._cine_top = pygame.Surface(self.screen.get_size())

        self._cine_base.blit(self.screen, (0, 0))
        self._cine_active = True

    def _cine_ui_end(self):

        if not getattr(self, "_cine_active", False):
            return

        self._cine_active = False

        alpha = max(0.0, min(1.0, self.cine_ui_alpha))

        if alpha <= 0.0:
            self.screen.blit(self._cine_base, (0, 0))
            return

        self._cine_top.blit(self.screen, (0, 0))
        self.screen.blit(self._cine_base, (0, 0))
        self._cine_top.set_alpha(int(255 * alpha))
        self.screen.blit(self._cine_top, (0, 0))

    def _draw_scene(self):

        self.world_map.draw(
            self.screen,
            self.camera
        )

        if self._m1_here():
            crisol.draw(self.screen, self.camera,
                        pygame.time.get_ticks() / 1000.0)

        if getattr(self, "current_map", "mapa1") == "mapa2":

            self.map2_door.draw(self.screen, self.camera)

            self.shop_decor.draw(self.screen, self.camera)

            map2_props.get().draw_spikes(self.screen, self.camera)

            # el agua va pegada al piso, debajo de los personajes
            water.get().draw(self.screen, self.camera)

        if self._m1_here():
            self.shopkeeper.draw_body(self.screen, self.camera)

        for drop in self.light_drops:
            drop.draw(self.screen, self.camera)

        for item in self.world_items:
            item.draw(self.screen, self.camera)

        # la sombra va detras del jugador si el esta mas abajo (mas cerca de
        # la camara); si pasas por detras de ella, queda adelante
        for sh in self._shadows_here():
            if sh.rect.bottom <= self.player.rect.bottom + 3:
                sh.draw(self.screen, self.camera)

        cur_map = getattr(self, "current_map", "mapa1")

        for rem in self.shadow_remains:
            if rem.map == cur_map:
                rem.draw_sink(self.screen, self.camera)

        self.doors.draw(self.screen, self.camera)

        if self._m1_here():
            self.chests.draw(self.screen, self.camera)

        if self._m1_here():
            self.placeables.draw(self.screen, self.camera)

        if self._m1_here():
            self.shopkeeper.draw(self.screen, self.camera)

        # reloj de cera y velas: lo que tiene los pies mas arriba que el
        # jugador va detras
        if self._m1_here():
            self.reloj.draw(
                self.screen, self.camera, self.player.rect.bottom,
                front=False
            )

        # guerrero y enano: los que estan mas arriba que el jugador van detras
        if self._m1_here():
            for npc in self.npcs:
                if npc.y <= self.player.rect.bottom:
                    npc.draw(self.screen, self.camera)

        for dummy in (self.dummies if self._m1_here() else []):
            dummy.draw(self.screen, self.camera)

        in_map2 = getattr(self, "current_map", "mapa1") == "mapa2"

        if in_map2:
            map2_props.get().draw_blocks(
                self.screen, self.camera, self.player.rect.bottom, front=False
            )

        self.slimes.draw(self.screen, self.camera)

        for shot in self.elastic_shots:
            shot.draw(self.screen, self.camera)

        self.spiders.draw(self.screen, self.camera)

        self.tijeretas.draw(self.screen, self.camera, self)

        if self._eye_visible():
            self.eye_monster().draw(
                self.screen, self.camera,
                look_at=self.player.image_rect.center,
            )

        self.crushers.draw(self.screen, self.camera)

        for arena in self.arenas:
            arena.draw_world(self.screen, self.camera)

        held_id = self._selected_item()

        # mirando hacia arriba la mano queda detras del cuerpo
        self.held_item.draw(
            self.screen, self.camera, self.player, held_id, behind=True
        )

        self.player.charge_glow = self.charge.glow()

        self.player.draw(
            self.screen,
            self.camera
        )

        self.held_item.draw(
            self.screen, self.camera, self.player, held_id, behind=False
        )

        for sh in self._shadows_here():
            if sh.rect.bottom > self.player.rect.bottom + 3:
                sh.draw(self.screen, self.camera)

        if self._m1_here():
            for npc in self.npcs:
                if npc.y > self.player.rect.bottom:
                    npc.draw(self.screen, self.camera)

            self.reloj.draw(
                self.screen, self.camera, self.player.rect.bottom,
                front=True
            )

        if in_map2:
            # velo de agua en las piernas y gotas en el aire
            water.get().draw_front(self.screen, self.camera, self.player)

        if in_map2:
            map2_props.get().draw_blocks(
                self.screen, self.camera, self.player.rect.bottom, front=True
            )

        # techo de tu casa: encima de todo lo que esta en el mapa, pero
        # antes de la oscuridad (asi sigue la misma luz del resto)
        self.roof.draw(self.screen, self.camera)

        sources = []

        for arena in self.arenas:
            sources.extend(arena.light_sources())

        for drop in self.light_drops:

            fly = getattr(drop, "fly", None)

            if fly is not None and fly["delay"] > 0:
                continue

            sources.append((
                drop.rect.centerx,
                drop.rect.centery,
                drop.light_radius
            ))

        if self._m1_here():
            sources.extend(self.placeables.light_sources())
            sources.extend(self.reloj.light_sources())


        # las sombras congeladas dan una luz celeste tenue (world/sombra.py);
        # se dibujan aparte para que no se tiñan del naranja de las demas
        self._shadow_src = []

        for sh in self._shadows_here():

            src = sh.light_source()

            if src is not None:
                self._shadow_src.append(src)
                sources.append(src)

        # el viejo y el encapuchado alumbran (world/npcs.py: "light")
        self._guard_src = []
        self._elder_src = []

        if self._m1_here():

            for npc in self.npcs:

                src = npc.light_source(self.camera.zoom)

                if src is not None:
                    sources.append(src)

                    if npc.key == OSTRAGAR_KEY:
                        self._guard_src.append(src)

                    elif npc.key == "enano":
                        self._elder_src.append(src)

        if self.has_match:

            radius = self._light_radius()

            inset = self.shopkeeper.zone_inset(self.player) if self._m1_here() else 0

            if inset > 0:
                radius *= max(0.0, 1.0 - inset / SHOP_LIGHT_FADE)

            if self.intro_t is not None:

                k = min(1.0, self.intro_t / INTRO_TIME)

                radius *= 0.3 + 0.7 * (1 - (1 - k) ** 3)

            if self.state in ("dying", "lost"):
                # al perder el personaje ya no ilumina nada
                radius = 0.0

            if self.vida < FLICKER_THRESHOLD:

                self._flicker_time += 0.02

                calm = 0.78 + 0.22 * math.sin(self._flicker_time * 5)
                wild = 0.55 + 0.45 * abs(math.sin(self._flicker_time * 18))

                flicker = calm + (wild - calm) * flash_level()

                radius *= flicker

            self._light_radius_px = radius

            if radius >= 2:

                sources.append((
                    self.player.rect.centerx,
                    self.player.rect.centery,
                    radius
                ))

        for ball in self.fireballs:
            sources.append(ball.light_source())

        rescue = self.map2_rescue

        if rescue is not None:
            sources.extend(rescue.light_sources(self.camera.zoom))

        if self.farolero is not None:
            sources.extend(self.farolero.light_sources(self.camera.zoom))

        if self.shop_decor.visible(self):
            sources.extend(self.shop_decor.light_sources(self.camera.zoom))

        if self.tutorial is None and DOOR_GLOW_RADIUS > 0:

            for door in self.doors.doors:

                if door.id != "cabana":
                    continue

                sources.append((
                    door.rect.centerx,
                    door.rect.centery,
                    int(DOOR_GLOW_RADIUS * self.camera.zoom)
                ))

                break

        lit_rects = list(self._lit_rects())

        if rescue is not None:
            lit_rects.extend(rescue.lit_rects())

        if self.farolero is not None:
            lit_rects.extend(self.farolero.lit_rects())

        # luz verde y cuadrada de Ysmar y su cetro (world/ysmar.py)
        if self._m1_here():
            lit_rects.extend(self.ysmar.lit_rects())

        self.light.draw(
            self.screen,
            self.camera,
            sources,
            lit_rects
        )

        self._draw_warm_glows(sources)

        # tienda del Farolero: lamparas que titilan y destellos flotando
        if self.shop_decor.visible(self):
            self.shop_decor.draw_glow(self.screen, self.camera, self.light)

        # tono de fuego (naranja) del cuarto del Farolero
        if rescue is not None:
            rescue.draw_room_tint(self.screen, self.camera)

        if self.farolero is not None:
            self.farolero.draw_room_tint(self.screen, self.camera)

        if self._eye_visible():
            self.eye_monster().draw_glow(
                self.screen, self.camera,
                look_at=self.player.image_rect.center,
            )

        if self.cenizo.visible:
            self.cenizo.draw(self.screen, self.camera)

        if rescue is not None:
            rescue.draw(self.screen, self.camera)

        if self.farolero is not None:
            self.farolero.draw(self.screen, self.camera)

        # estelas y destellos del dash (por encima de la oscuridad: brillan)
        self.player.dash.draw(self.screen, self.camera)

        if self.cine_player_boost > 0.01:
            self._draw_player_boost()

        if self.has_match and self._light_radius_px >= 8:

            cx = self.player.rect.centerx * self.camera.zoom - self.camera.x
            cy = self.player.rect.centery * self.camera.zoom - self.camera.y

            if self.polvora_timer > 0:
                self.fx.draw_aura(
                    self.screen, "polvora", cx, cy,
                    self._light_radius_px, (255, 140, 40),
                    pygame.time.get_ticks() / 1000.0 + self.polvora_timer
                )

            if self.repel_timer > 0:
                self.fx.draw_aura(
                    self.screen, "repel", cx, cy,
                    self._light_radius_px, REPEL_RING_COLOR,
                    pygame.time.get_ticks() / 1000.0 * 0.8 + self.repel_timer, 0.8
                )

            if self._magnet_active():
                self.fx.draw_aura(
                    self.screen, "iman", cx, cy,
                    self._magnet_radius() * self.camera.zoom, (110, 180, 255),
                    pygame.time.get_ticks() / 1000.0 * 0.6, 0.55
                )

        self._draw_yellow_shield()

        self.placeables.draw_ghost(self, self.screen)

        for arena in self.arenas:
            arena.draw_fx(self.screen, self.camera)

        if self._m1_here():
            self.ysmar.draw(self.screen, self.camera)

        now = pygame.time.get_ticks() / 1000.0

        for item in self.world_items:

            if getattr(item, "sparkle", False):
                self.fx.draw_item_glow(self.screen, self.camera, item, now)

        if self._magnet_active():
            self.fx.draw_magnet_pull(
                self.screen, self.camera, self.world_items,
                self.player.rect.center
            )

        self.fx.draw_shadow_loot(self.screen, self.camera, self.world_items)

        self.fx.draw(self.screen, self.camera)

        self.use_anims.draw(
            self.screen, self.camera, self.player.image_rect.center
        )

        if (
            self.doors.final_door is not None
            and self.current_map == "mapa1"
        ):
            self.doors.final_door.draw_fx(self.screen, self.camera)

        elif (
            self.doors.final_door is None
            and self.current_map == "mapa1"
            and "puerta_final" in self.doors.broken_ids
        ):
            draw_placed_gems(
                self.screen, self.camera,
                pygame.time.get_ticks() / 1000.0
            )

        self.melee.draw(
            self.screen,
            self.camera,
            self._attack_pivot()
        )

        self.charge.draw(self.screen, self.camera, self._attack_pivot())

        for ball in self.fireballs:
            ball.draw(self.screen, self.camera)

        for burst in self.fire_bursts:
            burst.draw(self.screen, self.camera)

        self._draw_aim_arrow()

        if self.debug_combat:

            self.melee.draw_debug(
                self.screen,
                self.camera,
                self._attack_pivot()
            )

        if self.state == "playing":

            _, near_thing = self._nearest_pickup()

            if near_thing is not None:
                near_thing.draw_prompt(self.screen, self.camera)

        if (
            self.state == "playing"
            and self.shop is None
            and self._m1_here()
            and self.shopkeeper.can_talk(self.player)
        ):
            self.shopkeeper.draw_prompt(self.screen, self.camera)

        if (
            self.state == "playing"
            and self.shop is None
            and self.tutorial is None
            and self._m1_here()
        ):
            near_npc = self._npc_in_reach()

            if near_npc is not None:
                near_npc.draw_prompt(self.screen, self.camera)

        if (
            self.state == "playing"
            and self.shop is None
            and self.farolero is not None
            and self.farolero.can_talk(self.player)
        ):
            self.farolero.draw_prompt(self.screen, self.camera)

        if self.state == "playing" and self.minigame is None:

            self.tijeretas.draw_prompt(
                self.screen, self.camera, self, self.shopkeeper.f_icon
            )

            if self._m1_here() and self.tutorial is None:
                self.reloj.draw_prompt(
                    self.screen, self.camera, self.player.rect,
                    self.shopkeeper.f_icon
                )

            near_chest = self._chest_in_reach()

            if near_chest is not None and near_chest.ready:

                dest = self.camera.apply(near_chest.rect)

                icon = self.shopkeeper.f_icon

                self.screen.blit(
                    icon,
                    icon.get_rect(
                        midbottom=(dest.centerx, dest.top - 6)
                    )
                )

        self._cine_ui_begin()

        self.dungeon_map.draw(
            self.screen,
            self.collision_map.walkable,
            self._map_held(),
            self._font(28),
            map_name=getattr(self, "current_map", "mapa1"),
            info=self._map_info(),
        )

        self.hud.selected = (
            self.selected_slot
            if isinstance(self.selected_slot, int)
            else None
        )

        self.hud.draw(
            self.screen,
            vida=self.vida if self.has_match else 0.0,
            escudo=self.escudo,
            countdown=self.no_light_timer,
            coins=self.coins,
            menu_badge=self._menu_badge(),
            gel_coins=getattr(self, "gel_coins", 0),
            equipped_selected=self.selected_slot == "equipped",
            coin_gain=self.coin_gain if self.coin_gain_timer > 0 else 0,
            coin_gain_alpha=min(
                1.0,
                self.coin_gain_timer / COIN_GAIN_FADE
            ),
            attack_mode=self._hud_attack_mode()
        )

        # fueguitos arriba de la vida
        if self._m1_here():
            self.ysmar.draw_bar(self.screen)
            self.ysmar_cine.draw(self.screen)

        flames.draw(self.screen, self.hud.vida_pos, self)

        self._draw_gems()

        self._draw_magnet_mode()

        active = {}

        if self.state == "playing":
            active = self._active_effects()

        self.effects_bar.draw(self.screen, active)

        if self.state == "playing":

            if self.objectives is not None:

                # que el objetivo no tape las gemas
                gems_bottom = getattr(self, "_gems_bottom", 0)

                self.objectives.top = max(
                    OBJECTIVES_TOP,
                    gems_bottom + 8 if gems_bottom else 0
                )

                self.objectives.draw(self.screen)

            self.quest_banner.draw(self.screen, self._quest_banner_top())

            self._draw_guidance()

            self._draw_npc_guard()

            self.zone_banner.draw(self.screen)

        drag_item = self._dragged_item()

        if pygame.mouse.get_pressed()[0] and drag_item is None:
            _slot = self.hud.slot_at(pygame.mouse.get_pos())
            if _slot is not None and self.hud.items[_slot] in self.item_defs:
                self.tuto_flags.add("inspected")

        self.hud.draw_overlay(
            self.screen,
            self.item_defs,
            pygame.mouse.get_pos(),
            pygame.mouse.get_pressed()[0] and drag_item is None,
            self.message if self.message_timer > 0 else "",
            self.message_color
        )

        self._draw_dragged_item(drag_item)

        for arena in self.arenas:
            arena.draw_hud(self.screen)

        self.placeables.draw_panel(self, self.screen)

        self.fx.draw_overlay(self.screen)

        if (
            self.doors.final_door is not None
            and self.current_map == "mapa1"
        ):
            self.doors.final_door.draw_overlay(self.screen)

        self.map_switch.draw(self.screen)

        if self.intro_t is not None:

            k = min(1.0, self.intro_t / INTRO_TIME)

            fade = pygame.Surface((self.width, self.height))
            fade.fill((0, 0, 0))
            fade.set_alpha(int(200 * (1 - k) ** 2))

            self.screen.blit(fade, (0, 0))

        self._draw_flashbang()

        if self.debug_items:

            self._draw_debug_items()
        self.emote_wheel.draw(self.screen)
        if self.inventory_panel is not None and self.pause_view is None:
            self.inventory_panel.draw()

        if self.pause_view == "pause":
            self.pause_menu.pending_enemies = self._pending_enemies()
            self.pause_menu.new_skins = skin_lib.new_count()
            self.pause_menu.draw()

        elif self.pause_view == "settings":
            self.pause_settings.draw()

        elif self.pause_view == "enemies":
            self.enemy_encyclopedia.draw()

        elif self.pause_view == "skins":
            self.pause_skins.draw()

        elif self.pause_view == "achievements":
            self.pause_achievements.draw()

        elif self.pause_view == "debug_quests":
            self.debug_quest_menu.draw()

        menu_arena = self._menu_arena()

        if menu_arena is not None and self.pause_view is None:
            menu_arena.draw_menu(self.screen, self)

        if self.pause_view is None:

            if self.minigame is not None:
                self.minigame.draw(self.screen)

            if self.shop is not None:
                self.shop.draw(self.screen)

            if self.tutorial is not None:
                self.tutorial.draw(self.screen)

        if self.map2_scene is not None:
            self.map2_scene.draw_overlay(self.screen)

        self._draw_zoom_fade()

        self._cine_ui_end()

        if self.state in ("dying", "lost"):

            self.fade_overlay.set_alpha(int(self.fade_alpha))

            self.screen.blit(self.fade_overlay, (0, 0))

        if self.state == "lost":

            if self.mode == MODE_HARDCORE and DELETE_SAVE_ON_LOSS:
                lost_img = self.pantalla_perdiste
            else:
                lost_img = self.pantalla_perdiste_normal

            lost_a = int(
                255 * min(1.0, (LOST_SCREEN_TIME - self.lost_timer) / 0.6)
            )

            lost_img.set_alpha(lost_a)

            self.screen.blit(lost_img, (0, 0))

            self._draw_death_note(lost_a)