"""Pantalla grande de inventario (al estilo Hollow Knight).

Se abre y se cierra con la tecla "Abrir inventario" (I por defecto, ver
core/controls.py). NO pausa el juego: sigue corriendo detras (ver
`open_inventory` en states/new_game.py).

Muestra, todo en un solo lugar:
  * la luz que llevas (cual es, cuanta vida le queda, sus numeros)
  * tus tesoros: monedas, monedas de gelea, gemas, gemas verdes y Skugga
    (las "sombras": cada derrota gasta una y guarda tus cosas)
  * los objetos: los 4 casilleros y los 2 de pociones
  * la MOCHILA: un casillero extra que solo existe aca. Click en un casillero
    lo guarda en la mochila; click en la mochila lo devuelve a los casilleros
    (ver `backpack_store` / `backpack_take` en states/new_game.py)

Antes las gemas y las Skugga estaban siempre en una columna arriba a la
derecha de la pantalla; ahora viven aca.

Usa las imagenes assets/maps/hud/inv_*.png (panel, tarjetas, casilleros,
barra de luz, marco de luz y boton de cerrar). Si falta alguna, ese pedazo
se dibuja con codigo como antes. Lo unico que modifica es la mochila (con
los clicks).
"""

import pygame

from core.controls import controls
from core.fonts import load_font
from ui.hud import format_coins
from world.items import HUD_DIR, get_gem_icon, get_green_gem_icon, load_icon
from world.lights import light_stats


# colores (los mismos del cartel de objetos del HUD)
# mas suave que antes: el juego sigue corriendo detras y se tiene que ver
C_DIM = (0, 0, 0, 110)
C_PANEL = (150, 160, 168)
C_CARD = (176, 186, 194)
C_EDGE = (70, 78, 90)
C_TEXT = (40, 46, 56)
C_TEXT_SOFT = (74, 82, 94)
C_SLOT = (206, 214, 220)
C_POTION = (126, 93, 151)
C_POTION_EDGE = (68, 47, 84)
C_BAD = (178, 54, 48)
C_BAR_BACK = (84, 92, 104)
C_BACKPACK = (214, 200, 168)
C_BACKPACK_HOVER = (232, 220, 190)
C_BACKPACK_EDGE = (96, 80, 54)

# tamano de referencia: todo se escala con el tamano real de la pantalla
REF_W, REF_H = 1280, 720


class InventoryPanel:

    def __init__(self, screen, game):

        self.screen = screen
        self.game = game

        self.t = 0.0
        self.close_rect = pygame.Rect(0, 0, 0, 0)

        # se llenan al dibujar (para los clicks de la mochila)
        self.slot_rects = []
        self.backpack_rect = pygame.Rect(0, 0, 0, 0)

        self._fonts = {}
        self._icons = {}
        self._art_cache = {}
        self._dim = None
        self._dim_size = None

    # ------------------------------------------------------------------
    # eventos
    # ------------------------------------------------------------------

    def handle_event(self, event):
        """Devuelve "close" cuando hay que cerrar la pantalla."""

        if event.type == pygame.KEYDOWN:

            # ESC o la misma tecla que la abrio (Abrir inventario / I)
            if event.key == pygame.K_ESCAPE:
                return "close"

            if controls.matches("inventory", event.key):
                return "close"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            if self.close_rect.collidepoint(event.pos):
                return "close"

            # click en la mochila: saca lo que guarda a los casilleros
            if self.backpack_rect.collidepoint(event.pos):
                self.game.backpack_take()
                return None

            # click en un casillero normal: lo guarda en la mochila
            normal = int(getattr(self.game.hud, "SLOTS", 4))

            for i, rect in enumerate(self.slot_rects[:normal]):

                if rect.collidepoint(event.pos):
                    self.game.backpack_store(i)
                    return None

        return None

    def update(self, dt):

        self.t += dt

    # ------------------------------------------------------------------
    # ayudas de dibujo
    # ------------------------------------------------------------------

    def _font(self, size):

        size = max(10, int(size))

        if size not in self._fonts:
            self._fonts[size] = load_font(size)

        return self._fonts[size]

    def _icon(self, key, size):
        """Icono escalado a size x size (o None si no existe)."""

        size = max(8, int(size))

        cache_key = (key, size)

        if cache_key not in self._icons:

            if key == "__gema__":
                icon = get_gem_icon()
            elif key == "__gema_verde__":
                icon = get_green_gem_icon()
            else:
                icon = load_icon(key)

            if icon is not None:
                icon = pygame.transform.smoothscale(icon, (size, size))

            self._icons[cache_key] = icon

        return self._icons[cache_key]

    def _art(self, name, size):
        """Imagen assets/maps/hud/<name>.png estirada a size (w, h), o None
        si no existe."""

        size = (max(2, int(size[0])), max(2, int(size[1])))

        key = (name, size)

        if key not in self._art_cache:

            path = HUD_DIR / f"{name}.png"

            img = None

            if path.exists():

                try:
                    img = pygame.image.load(str(path)).convert_alpha()
                    img = pygame.transform.smoothscale(img, size)
                except pygame.error:
                    img = None

            self._art_cache[key] = img

        return self._art_cache[key]

    def _card(self, rect, art_name, fill, edge, width, radius):
        """Fondo con imagen; si no esta, la caja de siempre."""

        img = self._art(art_name, rect.size)

        if img is not None:
            self.screen.blit(img, rect.topleft)
        else:
            self._box(self.screen, rect, fill, edge, width, radius)

    def _text(self, text, size, color, max_w=None):

        surf = self._font(size).render(str(text), True, color)

        if max_w is not None and surf.get_width() > max_w:

            factor = max_w / surf.get_width()

            surf = pygame.transform.smoothscale(
                surf,
                (
                    max(1, int(max_w)),
                    max(1, int(surf.get_height() * factor)),
                ),
            )

        return surf

    @staticmethod
    def _wrap(font, text, max_width):

        lines = []
        line = ""

        for word in str(text).split():

            test = f"{line} {word}".strip()

            if line and font.size(test)[0] > max_width:
                lines.append(line)
                line = word
            else:
                line = test

        if line:
            lines.append(line)

        return lines

    @staticmethod
    def _box(screen, rect, fill, edge, width, radius):

        pygame.draw.rect(screen, fill, rect, border_radius=radius)
        pygame.draw.rect(
            screen, edge, rect, width=width, border_radius=radius
        )

    # ------------------------------------------------------------------
    # dibujo
    # ------------------------------------------------------------------

    def draw(self):

        screen = self.screen
        game = self.game

        w, h = screen.get_size()

        s = max(0.6, min(1.6, min(w / REF_W, h / REF_H)))

        # fondo oscuro sobre el juego congelado
        if self._dim is None or self._dim_size != (w, h):

            self._dim = pygame.Surface((w, h), pygame.SRCALPHA)
            self._dim.fill(C_DIM)
            self._dim_size = (w, h)

        screen.blit(self._dim, (0, 0))

        pw = min(int(1060 * s), w - 30)
        ph = min(int(680 * s), h - 30)

        panel = pygame.Rect(0, 0, pw, ph)
        panel.center = (w // 2, h // 2)

        self._card(panel, "inv_panel", C_PANEL, C_EDGE, max(3, int(5 * s)),
                   int(18 * s))

        m = int(22 * s)
        header_h = int(64 * s)

        title = self._text("Inventario", int(46 * s), C_TEXT)
        screen.blit(
            title,
            title.get_rect(
                midtop=(panel.centerx, panel.top + int(10 * s))
            ),
        )

        self._draw_close(panel, s)

        # --- tres bloques: luz, tesoros y mochila -----------------------
        bag_h = int(176 * s)

        top = panel.top + header_h
        # (el margen de abajo deja lugar al texto de "cerrar")
        top_h = panel.height - header_h - bag_h - m * 2 - int(14 * s)

        left_w = int((panel.width - m * 3) * 0.40)
        right_w = panel.width - m * 3 - left_w

        light_rect = pygame.Rect(panel.left + m, top, left_w, top_h)

        treasure_rect = pygame.Rect(
            light_rect.right + m, top, right_w, top_h
        )

        bag_rect = pygame.Rect(
            panel.left + m,
            top + top_h + m,
            panel.width - m * 2,
            bag_h,
        )

        self._draw_light(light_rect, s)
        self._draw_treasures(treasure_rect, s)
        self._draw_bag(bag_rect, s)
        self._draw_backpack(bag_rect, s)

        hint = self._text(
            f"{controls.label('inventory')} o ESC para cerrar",
            int(22 * s),
            C_TEXT_SOFT,
        )

        screen.blit(
            hint,
            hint.get_rect(
                midbottom=(panel.centerx, panel.bottom - int(6 * s))
            ),
        )

        # el cartel de un casillero va por encima de todo
        self._draw_tooltip(bag_rect, s)

    # -- boton de cerrar ------------------------------------------------

    def _draw_close(self, panel, s):

        size = int(40 * s)

        self.close_rect = pygame.Rect(
            panel.right - size - int(14 * s),
            panel.top + int(12 * s),
            size,
            size,
        )

        hover = self.close_rect.collidepoint(pygame.mouse.get_pos())

        img = self._art(
            "inv_close_hover" if hover else "inv_close", self.close_rect.size
        )

        if img is not None:
            self.screen.blit(img, self.close_rect.topleft)
            return

        self._box(
            self.screen,
            self.close_rect,
            (196, 90, 80) if hover else (168, 70, 62),
            C_EDGE,
            max(2, int(3 * s)),
            int(8 * s),
        )

        pad = int(11 * s)
        r = self.close_rect

        for a, b in (
            ((r.left + pad, r.top + pad), (r.right - pad, r.bottom - pad)),
            ((r.left + pad, r.bottom - pad), (r.right - pad, r.top + pad)),
        ):
            pygame.draw.line(
                self.screen, (255, 255, 255), a, b, max(2, int(4 * s))
            )

    # -- luz equipada ---------------------------------------------------

    def _draw_light(self, rect, s):

        screen = self.screen
        game = self.game

        self._card(rect, "inv_card_luz", C_CARD, C_EDGE, max(2, int(3 * s)),
                   int(14 * s))

        pad = int(28 * s)

        heading = self._text("Luz equipada", int(30 * s), C_TEXT)
        screen.blit(heading, (rect.left + pad, rect.top + int(20 * s)))

        y = rect.top + int(66 * s)

        if not getattr(game, "has_match", False):

            msg = self._text("Sin luz", int(40 * s), C_BAD)
            screen.blit(msg, (rect.left + pad, y + int(10 * s)))

            sub = self._text(
                "Busca una luz y agárrala del piso.",
                int(22 * s),
                C_TEXT_SOFT,
                rect.width - pad * 2,
            )
            screen.blit(sub, (rect.left + pad, y + int(62 * s)))

            return

        kind = getattr(game, "light_type", None)
        stats = light_stats(kind)

        icon_size = int(96 * s)

        # marco del icono
        icon_box = pygame.Rect(rect.left + pad, y, icon_size, icon_size)

        self._card(icon_box, "inv_marco_luz", C_SLOT, C_EDGE,
                   max(2, int(3 * s)), int(12 * s))

        # el icono del fosforo trae su propio marco redondo: se usa la
        # version sin marco (icon_fosforo_solo.png) para que no se doble
        icon = None

        if kind == "fosforo":
            icon = self._icon("fosforo_solo", int(icon_size * 0.82))

        if icon is None:
            icon = self._icon(kind, int(icon_size * 0.82))

        if icon is not None:
            screen.blit(icon, icon.get_rect(center=icon_box.center))

        name = self._text(
            stats.get("nombre", str(kind)).capitalize(),
            int(40 * s),
            C_TEXT,
            rect.width - icon_size - pad * 3,
        )

        screen.blit(
            name,
            (icon_box.right + pad, icon_box.top + int(6 * s)),
        )

        mode = getattr(game, "attack_mode", None)

        if kind == "antorcha" and mode in ("golpe", "fuego"):

            mode_text = self._text(
                "Modo: " + ("bola de fuego" if mode == "fuego" else "golpe"),
                int(22 * s),
                C_TEXT_SOFT,
                rect.width - icon_size - pad * 3,
            )

            screen.blit(
                mode_text,
                (icon_box.right + pad, icon_box.top + int(56 * s)),
            )

        # barra de vida de la luz
        y = icon_box.bottom + int(18 * s)

        life = max(0.0, min(1.0, float(getattr(game, "vida", 0.0))))

        label = self._text(
            f"Vida de la luz: {round(life * 100)}%",
            int(24 * s),
            C_TEXT,
            rect.width - pad * 2,
        )

        screen.blit(label, (rect.left + pad, y))

        y += label.get_height() + int(6 * s)

        bar = pygame.Rect(
            rect.left + pad, y, rect.width - pad * 2, int(22 * s)
        )

        bar_img = self._art("inv_barra_luz", bar.size)

        if bar_img is not None:
            screen.blit(bar_img, bar.topleft)
        else:
            pygame.draw.rect(
                screen, C_BAR_BACK, bar, border_radius=int(8 * s)
            )

        if life > 0:

            if life > 0.5:
                color = (96, 176, 84)
            elif life > 0.25:
                color = (226, 160, 56)
            else:
                color = (214, 76, 62)

            # con la imagen, el relleno va por dentro del marco
            inner = bar.inflate(-int(10 * s), -int(10 * s)) \
                if bar_img is not None else bar

            fill = inner.copy()
            fill.width = max(int(8 * s), int(inner.width * life))

            pygame.draw.rect(
                screen, color, fill, border_radius=int(8 * s)
            )

        if bar_img is None:
            pygame.draw.rect(
                screen, C_EDGE, bar, width=max(2, int(3 * s)),
                border_radius=int(8 * s)
            )

        # numeros de la luz
        y = bar.bottom + int(16 * s)

        lines = [
            f"Alcance: {stats.get('radio', 0)}",
            f"Daño: {stats.get('dano', 1)}",
            f"Gasto: x{stats.get('consumo', 1.0):g}",
        ]

        for line in lines:

            surf = self._text(
                line, int(24 * s), C_TEXT_SOFT, rect.width - pad * 2
            )

            if y + surf.get_height() > rect.bottom - int(6 * s):
                break

            screen.blit(surf, (rect.left + pad, y))

            y += surf.get_height() + int(2 * s)

    # -- tesoros --------------------------------------------------------

    def _treasure_rows(self):

        game = self.game

        skugga = int(getattr(game, "sombras", 0))

        return [
            (
                "moneda",
                "Monedas",
                int(getattr(game, "coins", 0)),
                "La plata que gastas en la tienda.",
                False,
            ),
            (
                "moneda_gelea",
                "Gelitas",
                int(getattr(game, "gel_coins", 0)),
                "Se hacen en la máquina de gelea. Las pide el yunque.",
                False,
            ),
            (
                "__gema__",
                "Gemas",
                int(getattr(game, "gems", 0)),
                "Las recompensas de las zonas. Abren la puerta final.",
                False,
            ),
            (
                "__gema_verde__",
                "Gemas verdes",
                int(getattr(game, "gems_green", 0)),
                "Las recompensas de los jefes. Abren la puerta final.",
                False,
            ),
            (
                "sombra",
                "Skugga",
                skugga,
                (
                    "Cada derrota gasta una y guarda tus cosas."
                    if skugga > 0
                    else "No te quedan: si pierdes, tus cosas caen al piso."
                ),
                skugga <= 0,
            ),
        ]

    def _draw_treasures(self, rect, s):

        screen = self.screen

        self._card(rect, "inv_card_tesoros", C_CARD, C_EDGE,
                   max(2, int(3 * s)), int(14 * s))

        pad = int(28 * s)

        heading = self._text("Tesoros", int(30 * s), C_TEXT)
        screen.blit(heading, (rect.left + pad, rect.top + int(20 * s)))

        rows = self._treasure_rows()

        top = rect.top + int(62 * s)
        row_h = (rect.bottom - int(8 * s) - top) // len(rows)

        icon_size = min(int(46 * s), row_h - int(8 * s))

        for i, (key, name, amount, caption, warn) in enumerate(rows):

            y = top + i * row_h

            if i > 0:
                pygame.draw.line(
                    screen,
                    (150, 160, 170),
                    (rect.left + pad, y),
                    (rect.right - pad, y),
                    max(1, int(2 * s)),
                )

            cy = y + row_h // 2

            icon = self._icon(key, icon_size)

            if icon is not None:
                screen.blit(
                    icon,
                    icon.get_rect(
                        midleft=(rect.left + pad, cy)
                    ),
                )

            text_x = rect.left + pad + icon_size + int(14 * s)

            amount_text = self._text(
                format_coins(amount),
                int(36 * s),
                C_BAD if warn else C_TEXT,
            )

            amount_rect = amount_text.get_rect(
                midright=(rect.right - pad, cy)
            )

            screen.blit(amount_text, amount_rect)

            max_w = amount_rect.left - text_x - int(12 * s)

            name_text = self._text(name, int(28 * s), C_TEXT, max_w)

            cap_text = self._text(
                caption,
                int(19 * s),
                C_BAD if warn else C_TEXT_SOFT,
                max_w,
            )

            block_h = name_text.get_height() + cap_text.get_height()

            ty = cy - block_h // 2

            screen.blit(name_text, (text_x, ty))
            screen.blit(
                cap_text, (text_x, ty + name_text.get_height())
            )

    # -- mochila --------------------------------------------------------

    def _slot_rects(self, rect, s):
        """Rect de cada uno de los 6 casilleros (4 + 2 de pociones)."""

        game = self.game

        total = int(getattr(game.hud, "TOTAL_SLOTS", 6))
        normal = int(getattr(game.hud, "SLOTS", 4))

        size = int(76 * s)
        gap = int(14 * s)
        sep = int(36 * s)           # espacio extra antes de las pociones

        width = total * size + (total - 1) * gap + sep

        x = rect.centerx - width // 2
        y = rect.top + int(52 * s)

        rects = []

        for i in range(total):

            if i == normal:
                x += sep

            rects.append(pygame.Rect(x, y, size, size))

            x += size + gap

        return rects

    def _draw_bag(self, rect, s):

        screen = self.screen
        game = self.game
        hud = game.hud

        self._card(rect, "inv_card_objetos", C_CARD, C_EDGE,
                   max(2, int(3 * s)), int(14 * s))

        pad = int(28 * s)

        heading = self._text("Objetos", int(30 * s), C_TEXT)
        screen.blit(heading, (rect.left + pad, rect.top + int(20 * s)))

        tip = self._text(
            "Click en un casillero: guardarlo en la mochila  ·  "
            "Click en la mochila: sacarlo",
            int(19 * s),
            C_TEXT_SOFT,
            rect.width - heading.get_width() - pad * 3,
        )

        screen.blit(
            tip,
            tip.get_rect(
                topright=(rect.right - pad, rect.top + int(26 * s))
            ),
        )

        normal = int(getattr(hud, "SLOTS", 4))

        self.slot_rects = self._slot_rects(rect, s)

        mouse = pygame.mouse.get_pos()

        for i, slot in enumerate(self.slot_rects):

            potion = i >= normal

            fill = C_POTION if potion else C_SLOT
            edge = C_POTION_EDGE if potion else C_EDGE

            hovered = slot.collidepoint(mouse)

            if potion:
                art_name = (
                    "inv_slot_pocion_hover" if hovered else "inv_slot_pocion"
                )
            elif hovered and i < normal:
                art_name = "inv_slot_hover"
            else:
                art_name = "inv_slot"

            self._card(slot, art_name, fill, edge, max(2, int(3 * s)),
                       int(12 * s))

            # las pociones no tienen imagen de hover: se marca con un borde
            if (
                potion and hovered
                and self._art("inv_slot_pocion_hover", slot.size) is None
            ):
                pygame.draw.rect(
                    screen, (255, 255, 255), slot,
                    width=max(2, int(3 * s)), border_radius=int(12 * s)
                )

            item_id = hud.items[i] if i < len(hud.items) else None
            count = hud.counts[i] if i < len(hud.counts) else 0

            # los 4 normales se pueden mandar a la mochila con un click
            if (
                i < normal
                and item_id is not None
                and hovered
                and self._art("inv_slot_hover", slot.size) is None
            ):
                pygame.draw.rect(
                    screen, (255, 255, 255), slot,
                    width=max(2, int(3 * s)), border_radius=int(12 * s)
                )

            if item_id is not None and count > 0:

                icon = self._icon(item_id, int(slot.width * 0.8))

                if icon is not None:
                    screen.blit(icon, icon.get_rect(center=slot.center))

                if count > 1:

                    shadow = self._text(count, int(26 * s), (30, 34, 40))
                    label = self._text(count, int(26 * s), (255, 255, 255))

                    pos = label.get_rect(
                        bottomright=(
                            slot.right - int(5 * s),
                            slot.bottom - int(3 * s),
                        )
                    )

                    screen.blit(shadow, pos.move(1, 1))
                    screen.blit(label, pos)

            # tecla del casillero (1, 2, 3, 4, 5, 6)
            key_name = controls.label(
                ("slot1", "slot2", "slot3", "slot4",
                 "potion1", "potion2")[i]
            ) if i < 6 else ""

            if key_name:

                key_text = self._text(
                    key_name, int(20 * s), C_TEXT_SOFT, slot.width
                )

                screen.blit(
                    key_text,
                    key_text.get_rect(
                        midtop=(slot.centerx, slot.bottom + int(3 * s))
                    ),
                )

    def _draw_backpack(self, bag_rect, s):
        """El casillero de la mochila (a la derecha de la tarjeta de
        objetos). Es un boton: click = sacar lo que guarda."""

        screen = self.screen

        size = int(76 * s)

        self.backpack_rect = pygame.Rect(
            bag_rect.right - int(16 * s) - size - int(24 * s),
            bag_rect.top + int(52 * s),
            size,
            size,
        )

        slot = self.backpack_rect

        hover = slot.collidepoint(pygame.mouse.get_pos())

        self._card(
            slot,
            "inv_slot_mochila_hover" if hover else "inv_slot_mochila",
            C_BACKPACK_HOVER if hover else C_BACKPACK,
            C_BACKPACK_EDGE, max(2, int(3 * s)), int(12 * s),
        )

        stored = getattr(self.game, "backpack", None)

        if stored:

            item_id, count = stored

            icon = self._icon(item_id, int(slot.width * 0.8))

            if icon is not None:
                screen.blit(icon, icon.get_rect(center=slot.center))

            if count > 1:

                shadow = self._text(count, int(26 * s), (30, 34, 40))
                label = self._text(count, int(26 * s), (255, 255, 255))

                pos = label.get_rect(
                    bottomright=(
                        slot.right - int(5 * s),
                        slot.bottom - int(3 * s),
                    )
                )

                screen.blit(shadow, pos.move(1, 1))
                screen.blit(label, pos)

        name = self._text("Mochila", int(22 * s), C_TEXT, slot.width + int(30 * s))

        screen.blit(
            name,
            name.get_rect(midtop=(slot.centerx, slot.bottom + int(3 * s))),
        )

    def _draw_tooltip(self, bag_rect, s):
        """Nombre y descripcion del objeto bajo el mouse."""

        game = self.game
        hud = game.hud

        mouse = pygame.mouse.get_pos()

        slots = list(self._slot_rects(bag_rect, s))

        # el ultimo "casillero" es la mochila
        slots.append(self.backpack_rect)

        for i, slot in enumerate(slots):

            if not slot.collidepoint(mouse):
                continue

            if i == len(slots) - 1:
                stored = getattr(game, "backpack", None)
                item_id = stored[0] if stored else None
            else:
                item_id = hud.items[i] if i < len(hud.items) else None

            if item_id is None or item_id not in game.item_defs:
                return

            d = game.item_defs[item_id]

            potion = (
                i != len(slots) - 1 and i >= int(getattr(hud, "SLOTS", 4))
            )

            title = self._text(
                d.get("nombre", item_id),
                int(28 * s),
                C_POTION_EDGE if potion else C_TEXT,
            )

            body_font = self._font(int(22 * s))

            lines = [
                body_font.render(
                    t, True, C_POTION_EDGE if potion else C_TEXT_SOFT
                )
                for t in self._wrap(
                    body_font, d.get("descripcion", ""), int(300 * s)
                )
            ]

            pad = int(10 * s)

            width = max(
                [title.get_width()] + [l.get_width() for l in lines]
            ) + pad * 2

            height = (
                title.get_height()
                + int(4 * s)
                + sum(l.get_height() for l in lines)
                + pad * 2
            )

            box = pygame.Rect(0, 0, width, height)
            box.midbottom = (slot.centerx, slot.top - int(8 * s))
            box.clamp_ip(self.screen.get_rect())

            fill, edge = (
                ((126, 93, 151), C_POTION_EDGE)
                if potion
                else ((150, 160, 168), C_EDGE)
            )

            self._box(self.screen, box, fill, edge, max(2, int(3 * s)),
                      int(10 * s))

            y = box.top + pad

            self.screen.blit(title, (box.left + pad, y))

            y += title.get_height() + int(4 * s)

            for line in lines:
                self.screen.blit(line, (box.left + pad, y))
                y += line.get_height()

            return