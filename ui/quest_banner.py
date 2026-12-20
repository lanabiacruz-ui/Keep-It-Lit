"""Cartel de mision: arriba a la derecha, debajo del cartel de "Objetivo".

Aparece (deslizandose desde el borde, como el de objetivo) cuando aceptas una
mision de Emberbeard o de Ostragar y se queda mientras la tengas en curso.
Muestra:

  * la cabeza del NPC que te la dio
  * el nombre de la mision (y el progreso, p. ej. 1/3, arriba a la derecha)
  * el premio: monedas, Skuggas y objetos, cada uno con su icono

Cuando ya la cumpliste el cartel pasa a verde ("Lista") y te dice con quien
volver. Si cumples otra mision de otro NPC a la vez, los cartelitos se
apilan.

Imagenes (assets/maps/ui/, salen de tools/make_mision_art.py):

  mision.png                  360x168   cartel en curso
  mision_lista.png            360x168   cartel cumplido (verde)
  mision_cabeza_<npc>.png     68x68     cabeza (enano, guerrero)

Las zonas donde se escribe estan en las constantes de abajo (en pixeles de
la imagen). Si falta alguna imagen se dibuja una version simple con codigo,
asi el juego nunca se rompe.

Solo lee el estado de las misiones (game.quest_books), no lo modifica.
"""

from pathlib import Path

import pygame

from core.fonts import load_font
from world.items import load_icon


UI_DIR = Path(__file__).resolve().parent.parent / "assets" / "maps" / "ui"

FRAME_NORMAL = "mision.png"
FRAME_READY = "mision_lista.png"
HEAD_FILE = "mision_cabeza_{key}.png"

MARGIN = 18             # igual que el cartel de objetivo
GAP = 10                # espacio entre cartelitos apilados
SLIDE_TIME = 0.45       # lo que tarda en entrar o salir

TEXT_COLOR = (245, 245, 245)
SHADOW_COLOR = (0, 0, 0)
PROGRESS_COLOR = (255, 236, 190)
READY_NOTE_COLOR = (190, 245, 190)

# zonas dentro de la imagen (x, y, ancho, alto); ver tools/make_mision_art.py
SIZE = (360, 168)
SLOT = pygame.Rect(22, 46, 76, 76)
HEAD_SIZE = 68
NAME_AREA = pygame.Rect(110, 46, 232, 76)
REWARD_AREA = pygame.Rect(110, 128, 232, 34)
PROGRESS_RIGHT = (342, 13)

# el cartel se dibuja achicado para no tapar la pantalla (1.0 = tamano original)
SCALE = 0.6

NAME_FONT_MAX = 26
NAME_FONT_MIN = 16
REWARD_ICON = 28
REWARD_FONT = 24
REWARD_GAP = 12

# boton de minimizar (esquina de arriba a la derecha del cartel)
BTN_SIZE = 20
BTN_PAD = 6

# cartelito minimizado
PILL_H = 34
PILL_HEAD = 26

# nombre que sale al pasar el mouse por encima del premio
REWARD_NAMES = {
    "moneda": "monedas",
    "sombra": "Skuggas",
}

# color del circulito de respaldo si falta la cabeza
FALLBACK_HEAD = {
    "enano": (150, 140, 128),
    "guerrero": (74, 60, 60),
}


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


def _text(font, text, color):
    """Texto con sombra (el mismo estilo que el cartel de objetivo)."""

    main = font.render(str(text), True, color)
    shadow = font.render(str(text), True, SHADOW_COLOR)

    surf = pygame.Surface(
        (main.get_width() + 1, main.get_height() + 1), pygame.SRCALPHA
    )

    surf.blit(shadow, (1, 1))
    surf.blit(main, (0, 0))

    return surf


class QuestBanner:

    def __init__(self, screen_size):

        self.width, self.height = screen_size

        self._frames = {}
        self._heads = {}
        self._icons = {}
        self._built = {}

        # clave del NPC -> {"snap": datos, "t": 0..1, "on": bool}
        self.entries = {}

        # claves de los NPC cuyo cartel esta minimizado (cada uno por su
        # cuenta): pasan a ser una pastilla chica
        self.minimized_keys = set()

        # clave -> rect en pantalla (para clicks y el cartel de premios)
        self._rects = {}
        self._reward_rects = {}

        # para detectar el click sin depender de new_game.py
        self._was_down = False
        self._consumed = False

    # ------------------------------------------------------------------
    # imagenes
    # ------------------------------------------------------------------

    def _frame(self, ready):

        name = FRAME_READY if ready else FRAME_NORMAL

        if name not in self._frames:

            try:
                img = pygame.image.load(str(UI_DIR / name)).convert_alpha()
            except (pygame.error, FileNotFoundError):
                img = self._fallback_frame(ready)

            self._frames[name] = img

        return self._frames[name]

    @staticmethod
    def _fallback_frame(ready):

        fill = (55, 74, 59) if ready else (150, 112, 62)
        edge = (37, 51, 40) if ready else (78, 54, 30)

        img = pygame.Surface(SIZE, pygame.SRCALPHA)

        pygame.draw.rect(img, edge, img.get_rect(), border_radius=20)
        pygame.draw.rect(
            img, fill, img.get_rect().inflate(-12, -12), border_radius=14
        )
        pygame.draw.rect(
            img, (226, 210, 174), SLOT, border_radius=10
        )

        title = load_font(30).render(
            "¡Lista!" if ready else "Misión", True, (255, 214, 120)
        )
        img.blit(title, (26, 8))

        label = load_font(22).render("Premio:", True, (244, 226, 188))
        img.blit(label, (24, 134))

        return img

    def _head(self, key, name):

        if key not in self._heads:

            try:
                img = pygame.image.load(
                    str(UI_DIR / HEAD_FILE.format(key=key))
                ).convert_alpha()

            except (pygame.error, FileNotFoundError):

                img = pygame.Surface(
                    (HEAD_SIZE, HEAD_SIZE), pygame.SRCALPHA
                )

                pygame.draw.circle(
                    img,
                    FALLBACK_HEAD.get(key, (120, 120, 120)),
                    (HEAD_SIZE // 2, HEAD_SIZE // 2),
                    HEAD_SIZE // 2 - 2,
                )

                letter = load_font(40).render(
                    (name or "?")[0].upper(), True, (245, 245, 245)
                )

                img.blit(
                    letter,
                    letter.get_rect(center=(HEAD_SIZE // 2, HEAD_SIZE // 2)),
                )

            self._heads[key] = img

        return self._heads[key]

    def _icon(self, item_id):

        if item_id not in self._icons:

            icon = load_icon(item_id)

            if icon is not None:
                icon = pygame.transform.smoothscale(
                    icon, (REWARD_ICON, REWARD_ICON)
                )

            self._icons[item_id] = icon

        return self._icons[item_id]

    # ------------------------------------------------------------------
    # estado
    # ------------------------------------------------------------------

    @staticmethod
    def _snapshot(key, book, game):
        """Lo que hay que mostrar de la mision en curso de un NPC."""

        quest = book.current()

        have, need = book.progress(game)

        coins = int(round(int(quest.get("monedas", 0)) * book.coin_mult))

        rewards = []

        if coins > 0:
            rewards.append(("moneda", coins))

        shadows = max(0, int(quest.get("sombras", 1)))

        if shadows > 0:
            rewards.append(("sombra", shadows))

        for item_id, count in (quest.get("items") or {}).items():
            rewards.append((item_id, int(count)))

        return {
            "key": key,
            "npc": book.name,
            "title": quest["titulo"],
            "have": have,
            "need": need,
            "ready": book.is_ready(game),
            "rewards": tuple(rewards),
        }

    def update(self, dt, game):

        books = getattr(game, "quest_books", None) or {}

        for key, book in books.items():

            active = book.active and book.current() is not None

            entry = self.entries.get(key)

            if active:

                snap = self._snapshot(key, book, game)

                if entry is None:
                    entry = {"snap": snap, "t": 0.0, "on": True}
                    self.entries[key] = entry

                entry["snap"] = snap
                entry["on"] = True

            elif entry is not None:
                # la cumpliste o se cancelo: sale deslizandose
                entry["on"] = False

        step = dt / SLIDE_TIME

        for key in list(self.entries):

            entry = self.entries[key]

            if entry["on"]:
                entry["t"] = min(1.0, entry["t"] + step)
            else:
                entry["t"] = max(0.0, entry["t"] - step)

                if entry["t"] <= 0.0:
                    del self.entries[key]

    def clear(self):
        """Quita todos los cartelitos (al cambiar de partida o morir)."""

        self.entries.clear()

    # ------------------------------------------------------------------
    # dibujo
    # ------------------------------------------------------------------

    def _build(self, snap):
        """Cartel ya escrito y achicado (se guarda mientras no cambie nada)."""

        cache_key = (
            snap["key"], snap["title"], snap["have"], snap["need"],
            snap["ready"], snap["rewards"],
        )

        cached = self._built.get(cache_key)

        if cached is not None:
            return cached

        surf = self._frame(snap["ready"]).copy()

        # cabeza del NPC en el hueco del retrato
        head = self._head(snap["key"], snap["npc"])

        surf.blit(
            head,
            head.get_rect(center=SLOT.center),
        )

        # el progreso va a la izquierda del boton de minimizar
        if snap["need"] > 1:

            progress = _text(
                load_font(26),
                f"{snap['have']}/{snap['need']}",
                PROGRESS_COLOR,
            )

            surf.blit(
                progress,
                progress.get_rect(topright=(PROGRESS_RIGHT[0] - 34, PROGRESS_RIGHT[1])),
            )

        self._draw_name(surf, snap)
        rects = self._draw_rewards(surf, snap)

        # achicamos todo junto
        w, h = surf.get_size()
        size = (int(w * SCALE), int(h * SCALE))

        small = pygame.transform.smoothscale(surf, size)

        rects = [
            (pygame.Rect(
                int(r.x * SCALE), int(r.y * SCALE),
                max(1, int(r.w * SCALE)), max(1, int(r.h * SCALE)),
            ), label)
            for r, label in rects
        ]

        # guardamos pocos: se descartan los viejos
        if len(self._built) > 24:
            self._built.clear()

        self._built[cache_key] = (small, rects)

        return self._built[cache_key]

    def _draw_name(self, surf, snap):

        area = NAME_AREA.copy()

        note = None

        if snap["ready"]:

            note = _text(
                load_font(22),
                f"Vuelve con {snap['npc']}",
                READY_NOTE_COLOR,
            )

            area.height -= note.get_height() + 2

        # el nombre se achica hasta que entre en la zona
        for size in range(NAME_FONT_MAX, NAME_FONT_MIN - 1, -1):

            font = load_font(size)
            lines = _wrap(font, snap["title"], area.width)

            if font.get_linesize() * len(lines) <= area.height:
                break

        line_h = font.get_linesize()

        # si ni al tamano minimo entra, se corta con "..."
        max_lines = max(1, area.height // line_h)

        if len(lines) > max_lines:

            lines = lines[:max_lines]

            while (
                lines[-1]
                and font.size(lines[-1] + "...")[0] > area.width
            ):
                lines[-1] = lines[-1][:-1]

            lines[-1] = lines[-1].rstrip() + "..."

        total = line_h * len(lines)

        y = area.top + (area.height - total) // 2

        for line in lines:

            surf.blit(_text(font, line, TEXT_COLOR), (area.left, y))

            y += line_h

        if note is not None:

            surf.blit(
                note,
                (NAME_AREA.left, NAME_AREA.bottom - note.get_height()),
            )

    def _reward_label(self, item_id, amount):

        name = REWARD_NAMES.get(item_id)

        if name is None:
            name = str(item_id).replace("_", " ")

        return f"{amount} {name}"

    def _draw_rewards(self, surf, snap):
        """Dibuja los premios y devuelve [(rect, texto)] de cada uno.

        Si no entran todos en la fila se achican los iconos y numeros, asi
        nunca se esconde ningun premio.
        """

        scale = 1.0

        def measure(sc):
            font = load_font(max(12, int(REWARD_FONT * sc)))
            icon_w = int(REWARD_ICON * sc)
            total = 0
            for item_id, amount in snap["rewards"]:
                label = _text(font, f"+{amount}", TEXT_COLOR)
                total += icon_w + 4 + label.get_width() + REWARD_GAP
            return total - REWARD_GAP

        while scale > 0.6 and measure(scale) > REWARD_AREA.width:
            scale -= 0.05

        font = load_font(max(12, int(REWARD_FONT * scale)))
        icon_size = int(REWARD_ICON * scale)

        x = REWARD_AREA.left
        cy = REWARD_AREA.centery

        out = []

        for item_id, amount in snap["rewards"]:

            label = _text(font, f"+{amount}", TEXT_COLOR)

            icon = self._icon(item_id)

            start = x

            if icon is not None:
                icon = pygame.transform.smoothscale(
                    icon, (icon_size, icon_size)
                )
                surf.blit(icon, icon.get_rect(midleft=(x, cy)))

            x += icon_size + 4

            surf.blit(label, label.get_rect(midleft=(x, cy)))

            x += label.get_width()

            out.append((
                pygame.Rect(start, cy - icon_size // 2, x - start, icon_size),
                self._reward_label(item_id, amount),
            ))

            x += REWARD_GAP

        return out

    # ------------------------------------------------------------------
    # minimizar
    # ------------------------------------------------------------------

    def toggle(self, key):

        if key in self.minimized_keys:
            self.minimized_keys.discard(key)
        else:
            self.minimized_keys.add(key)

    def handle_event(self, event):
        """Click en el boton "-" (o en la pastilla) de UN cartel: solo ese
        se minimiza o se abre."""

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False

        for key, rect in self._rects.items():

            if key in self.minimized_keys:
                hit = rect

            else:
                hit = pygame.Rect(0, 0, BTN_SIZE + 6, BTN_SIZE + 6)
                hit.topright = (rect.right - BTN_PAD + 3, rect.top + BTN_PAD - 3)

            if hit.collidepoint(event.pos):
                self.toggle(key)
                self._consumed = True
                return True

        return False

    def _poll_click(self):
        """Detecta el click con el mouse por su cuenta (cuando new_game.py
        no le pasa los eventos). Si handle_event ya lo atendio, no hace nada."""

        down = pygame.mouse.get_pressed()[0]

        if down and not self._was_down and not self._consumed:

            pos = pygame.mouse.get_pos()

            self.handle_event(
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN, button=1, pos=pos
                )
            )

        self._was_down = down
        self._consumed = False

    def _draw_button(self, screen, rect):

        btn = pygame.Rect(0, 0, BTN_SIZE, BTN_SIZE)
        btn.topright = (rect.right - BTN_PAD, rect.top + BTN_PAD)

        hover = btn.collidepoint(pygame.mouse.get_pos())

        pygame.draw.rect(
            screen, (96, 66, 36) if hover else (78, 54, 30),
            btn, border_radius=5,
        )
        pygame.draw.rect(
            screen, (226, 210, 174), btn, width=2, border_radius=5
        )
        pygame.draw.line(
            screen, (255, 236, 190),
            (btn.left + 5, btn.centery), (btn.right - 6, btn.centery), 3,
        )

    def _draw_pill(self, screen, snap, ready, topright):
        """Version minimizada: cabeza + progreso (o "Lista")."""

        head = pygame.transform.smoothscale(
            self._head(snap["key"], snap["npc"]), (PILL_HEAD, PILL_HEAD)
        )

        if ready:
            txt = _text(load_font(20), "Lista", READY_NOTE_COLOR)
        elif snap["need"] > 1:
            txt = _text(
                load_font(20), f"{snap['have']}/{snap['need']}", PROGRESS_COLOR
            )
        else:
            txt = _text(load_font(20), "Misión", PROGRESS_COLOR)

        w = 8 + PILL_HEAD + 6 + txt.get_width() + 10

        rect = pygame.Rect(0, 0, w, PILL_H)
        rect.topright = topright

        edge = (37, 51, 40) if ready else (78, 54, 30)
        fill = (55, 74, 59) if ready else (150, 112, 62)

        pygame.draw.rect(screen, edge, rect, border_radius=12)
        pygame.draw.rect(screen, fill, rect.inflate(-4, -4), border_radius=10)

        screen.blit(head, head.get_rect(midleft=(rect.left + 8, rect.centery)))
        screen.blit(txt, txt.get_rect(midleft=(rect.left + 8 + PILL_HEAD + 6, rect.centery)))

        return rect

    def _draw_tooltip(self, screen, text, pos):

        label = _text(load_font(20), text, TEXT_COLOR)

        box = label.get_rect().inflate(14, 8)
        box.topright = (pos[0] - 6, pos[1] + 14)
        box.clamp_ip(screen.get_rect())

        pygame.draw.rect(screen, (40, 28, 16), box, border_radius=6)
        pygame.draw.rect(screen, (226, 210, 174), box, width=1, border_radius=6)

        screen.blit(label, label.get_rect(center=box.center))

    def draw(self, screen, top):
        """Dibuja los cartelitos apilados, desde la altura `top`."""

        y = top

        # los rects son los del cuadro anterior: sirven para el click
        self._poll_click()

        self._rects = {}
        self._reward_rects = {}

        mouse = pygame.mouse.get_pos()

        hovered = None

        for key in list(self.entries):

            entry = self.entries[key]

            snap = entry["snap"]

            ease = 1 - (1 - entry["t"]) ** 3

            if key in self.minimized_keys:

                width = 8 + PILL_HEAD + 6 + 60 + 10

                slide = int((width + MARGIN + 12) * (1 - ease))

                rect = self._draw_pill(
                    screen, snap, snap["ready"],
                    (self.width - MARGIN + slide, y),
                )

                self._rects[key] = rect

                y += int((PILL_H + 6) * ease)

                continue

            surf, rewards = self._build(snap)

            slide = int((surf.get_width() + MARGIN + 12) * (1 - ease))

            rect = surf.get_rect(
                topright=(self.width - MARGIN + slide, y)
            )

            screen.blit(surf, rect)

            self._rects[key] = rect

            if ease > 0.99:

                self._draw_button(screen, rect)

                for r, label in rewards:
                    moved = r.move(rect.topleft)
                    self._reward_rects[key, label] = moved

                    if moved.inflate(6, 6).collidepoint(mouse):
                        hovered = label

            # al salir, los de abajo suben de a poco
            y += int((surf.get_height() + GAP) * ease)

        if hovered is not None:
            self._draw_tooltip(screen, hovered, mouse)