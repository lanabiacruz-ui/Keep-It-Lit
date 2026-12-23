"""La carta de Emberbeard abierta (click derecho con la carta elegida).

Es una IMAGEN (assets/maps/ui/carta.png) con el texto escrito encima. Para
usar tu propio dibujo: reemplaza carta.png y, si tu papel es de otro
tamano, ajusta TEXT_AREA (la zona donde va el texto, en pixeles de la
imagen).

Se comporta como un dialogo mas (self.tutorial): frena el juego, se cierra
con click, Esc, Enter, Espacio o E.
"""

from pathlib import Path

import pygame

from core.fonts import load_font


UI_DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "ui"

PAPER_FILE = "carta.png"

# zona del papel donde se escribe (x, y, ancho, alto) en pixeles de la imagen
TEXT_AREA = pygame.Rect(54, 56, 412, 470)

# la imagen se achica si no entra en la pantalla (sobra este margen)
SCREEN_MARGIN = 30

INK = (66, 44, 24)
DIM = (0, 0, 0, 150)

FONT_MAX = 30
FONT_MIN = 14
PARAGRAPH_GAP = 10
FADE_TIME = 0.18

CLOSE_KEYS = (
    pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER,
    pygame.K_SPACE, pygame.K_e,
)


def _wrap(font, text, width):

    lines = []
    line = ""

    for word in str(text).split():

        test = f"{line} {word}".strip()

        if line and font.size(test)[0] > width:
            lines.append(line)
            line = word
        else:
            line = test

    if line:
        lines.append(line)

    return lines or [""]


class LetterView:
    """Misma interfaz que Tutorial: active, update, handle_event, draw."""

    def __init__(self, screen_size, paragraphs, paper=None, ink=None):

        self.width, self.height = screen_size

        self.paragraphs = [str(p) for p in paragraphs]

        # otro papel / otra tinta (ej. la carta del mago: sello violeta)
        self.paper_file = paper or PAPER_FILE
        self.ink = ink or INK

        self.active = True
        self.on_close = None
        self.skip_all = False

        self.t = 0.0

        self._paper = self._load_paper()
        self._page = self._build_page()

    # ------------------------------------------------------------------

    def _load_paper(self):

        try:
            img = pygame.image.load(str(UI_DIR / self.paper_file)).convert_alpha()

        except (pygame.error, FileNotFoundError):

            # sin imagen: papel liso de respaldo (el juego no se rompe)
            img = pygame.Surface(
                (TEXT_AREA.right + 54, TEXT_AREA.bottom + 100), pygame.SRCALPHA
            )
            pygame.draw.rect(
                img, (236, 220, 176), img.get_rect(), border_radius=10
            )
            pygame.draw.rect(
                img, (92, 64, 34), img.get_rect(), width=4, border_radius=10
            )

        return img

    def _build_page(self):
        """Papel + texto, ya escrito, achicado si hace falta."""

        page = self._paper.copy()

        area = TEXT_AREA

        # el texto se achica hasta que entre en el papel
        for size in range(FONT_MAX, FONT_MIN - 1, -1):

            font = load_font(size)

            blocks = [
                _wrap(font, p, area.width) for p in self.paragraphs
            ]

            total = sum(len(b) for b in blocks) * font.get_linesize()
            total += PARAGRAPH_GAP * (len(blocks) - 1)

            if total <= area.height:
                break

        y = area.top

        for block in blocks:

            for line in block:

                page.blit(font.render(line, True, self.ink), (area.left, y))

                y += font.get_linesize()

            y += PARAGRAPH_GAP

        # que entre en la pantalla
        max_h = self.height - SCREEN_MARGIN * 2
        max_w = self.width - SCREEN_MARGIN * 2

        scale = min(1.0, max_h / page.get_height(), max_w / page.get_width())

        if scale < 1.0:
            page = pygame.transform.smoothscale(
                page,
                (int(page.get_width() * scale), int(page.get_height() * scale)),
            )

        return page

    # ------------------------------------------------------------------

    def update(self, dt):

        self.t = min(FADE_TIME, self.t + dt)

    def handle_event(self, event):

        if event.type == pygame.MOUSEBUTTONDOWN:

            self.active = False
            return "close"

        if event.type == pygame.KEYDOWN and event.key in CLOSE_KEYS:

            self.active = False
            return "close"

        return None

    def draw(self, screen):

        k = self.t / FADE_TIME

        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((DIM[0], DIM[1], DIM[2], int(DIM[3] * k)))
        screen.blit(veil, (0, 0))

        page = self._page

        if k < 1.0:
            page = page.copy()
            page.set_alpha(int(255 * k))

        rect = page.get_rect(center=screen.get_rect().center)

        # un poquito de subida al aparecer
        rect.y += int((1.0 - k) * 14)

        screen.blit(page, rect)

        # el aviso va abajo de todo, fuera del papel
        font = load_font(20)

        pos = (screen.get_width() // 2, screen.get_height() - 10)

        shadow = font.render("Click para cerrar", True, (0, 0, 0))
        text = font.render("Click para cerrar", True, (235, 225, 195))

        screen.blit(shadow, shadow.get_rect(midbottom=(pos[0] + 1, pos[1] + 1)))
        screen.blit(text, text.get_rect(midbottom=pos))