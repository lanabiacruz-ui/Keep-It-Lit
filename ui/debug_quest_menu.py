"""Menu de PRUEBAS (F11, solo con trucos activados): salta a cualquier
mision de cualquier NPC sin jugar las anteriores ni cumplir su requisito.

Controles:
    Izquierda / Derecha (o Tab)   cambia de NPC
    Arriba / Abajo (o la rueda)   elige la mision
    Enter / Espacio / click       salta a esa mision
    Esc / F11                     cierra

El juego lo abre como una vista de pausa ("debug_quests"): mientras esta
abierto el mundo no avanza. Se alimenta solo de los libros de misiones
(game.quest_books), asi que una mision o un NPC nuevo aparece solo.
"""

import pygame

from core.fonts import load_font

PANEL_W = 640
ROW_H = 30

BG = (18, 16, 26, 235)
BORDER = (214, 170, 90)
TEXT = (244, 226, 188)
DIM = (150, 140, 120)
SEL_BG = (92, 64, 30)
TAB_ON = (214, 170, 90)
TAB_OFF = (70, 60, 48)
DONE = (120, 190, 120)
CURRENT = (255, 214, 120)


class DebugQuestMenu:

    def __init__(self, screen, books):
        """books: lista de (clave, libro) en el orden de las pestañas."""

        self.screen = screen
        self.books = list(books)

        self.tab = 0
        self.sel = 0

        self.font_title = load_font(26)
        self.font = load_font(20)
        self.font_small = load_font(16)

        self._rows = []
        self._tabs = []

        self._select_current()

    # ---- helpers
    @property
    def book(self):

        return self.books[self.tab][1]

    def _select_current(self):
        """Arranca parado en la mision en curso de ese NPC."""

        count = len(self.book.quests)

        self.sel = max(0, min(count - 1, int(self.book.index)))

    def _move(self, delta):

        count = len(self.book.quests)

        if count:
            self.sel = (self.sel + delta) % count

    def _change_tab(self, delta):

        self.tab = (self.tab + delta) % len(self.books)

        self._select_current()

    def _jump(self):
        """Devuelve la orden de salto para que la ejecute el juego."""

        key, book = self.books[self.tab]

        return ("jump", key, self.sel + 1)

    # ---- eventos
    def handle_event(self, event):
        """None, 'close' o ('jump', clave_npc, numero_de_mision)."""

        if event.type == pygame.KEYDOWN:

            if event.key in (pygame.K_ESCAPE, pygame.K_F11):
                return "close"

            if event.key == pygame.K_UP:
                self._move(-1)

            elif event.key == pygame.K_DOWN:
                self._move(1)

            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self._change_tab(-1)

            elif event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                self._change_tab(1)

            elif event.key in (
                pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE
            ):
                return self._jump()

        elif event.type == pygame.MOUSEWHEEL:

            self._move(-event.y)

        elif event.type == pygame.MOUSEMOTION:

            for i, rect in self._rows:

                if rect.collidepoint(event.pos):
                    self.sel = i

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            for i, rect in self._tabs:

                if rect.collidepoint(event.pos):

                    self.tab = i
                    self._select_current()

                    return None

            for i, rect in self._rows:

                if rect.collidepoint(event.pos):

                    self.sel = i

                    return self._jump()

        return None

    def update(self, dt):

        pass

    # ---- dibujo
    def _text(self, font, text, color):

        return font.render(str(text), True, color)

    def draw(self):

        sw, sh = self.screen.get_size()

        dim = pygame.Surface((sw, sh), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 150))
        self.screen.blit(dim, (0, 0))

        count = len(self.book.quests)

        panel_h = 150 + count * ROW_H + 40

        panel = pygame.Rect(0, 0, PANEL_W, min(panel_h, sh - 20))
        panel.center = (sw // 2, sh // 2)

        surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        surf.fill(BG)
        self.screen.blit(surf, panel.topleft)

        pygame.draw.rect(self.screen, BORDER, panel, 3, border_radius=6)

        title = self._text(
            self.font_title, "PRUEBAS: saltar a una misión", CURRENT
        )

        self.screen.blit(
            title, title.get_rect(midtop=(panel.centerx, panel.top + 14))
        )

        # pestañas (un NPC por pestaña)
        self._tabs = []

        x = panel.left + 20
        y = panel.top + 58

        for i, (key, book) in enumerate(self.books):

            label = self._text(
                self.font, getattr(book, "name", key),
                (30, 22, 10) if i == self.tab else TEXT,
            )

            tab = pygame.Rect(x, y, label.get_width() + 28, 30)

            pygame.draw.rect(
                self.screen,
                TAB_ON if i == self.tab else TAB_OFF,
                tab, border_radius=5,
            )

            self.screen.blit(label, label.get_rect(center=tab.center))

            self._tabs.append((i, tab))

            x = tab.right + 8

        # misiones del NPC elegido
        self._rows = []

        top = panel.top + 100

        book = self.book

        for i, quest in enumerate(book.quests):

            row = pygame.Rect(
                panel.left + 14, top + i * ROW_H, panel.width - 28, ROW_H - 2
            )

            if row.bottom > panel.bottom - 34:
                break

            if i == self.sel:
                pygame.draw.rect(self.screen, SEL_BG, row, border_radius=4)

            if i < book.index or book.all_done:
                mark, color = "hecha", DONE

            elif i == book.index:
                mark, color = ("en curso" if book.active else "actual"), CURRENT

            else:
                mark, color = "", TEXT

            name = self._text(
                self.font, f"{i + 1}. {quest.get('titulo', quest['id'])}",
                color if mark else TEXT,
            )

            self.screen.blit(name, (row.left + 10, row.centery - name.get_height() // 2))

            if mark:

                tag = self._text(self.font_small, mark, color)

                self.screen.blit(
                    tag,
                    (row.right - tag.get_width() - 10,
                     row.centery - tag.get_height() // 2),
                )

            self._rows.append((i, row))

        hint = self._text(
            self.font_small,
            "Izq/Der: NPC    Arriba/Abajo: misión    Enter: saltar    Esc o F11: cerrar",
            DIM,
        )

        self.screen.blit(
            hint, hint.get_rect(midbottom=(panel.centerx, panel.bottom - 10))
        )