import heapq
import math

import pygame

from core.fonts import load_font
from world.items import HUD_DIR
from world.zones import ZONES


# Puntos de paso del mapa 1 (puertas y salas). La flecha guia siguiendo
# estos caminos asi no apunta a traves de las paredes.
NODES = {
    "cabin": (940, 960),
    "cabana": (941, 877),
    "hub_abajo": (943, 642),
    "central": (944, 510),
    "hub_arriba": (942, 370),
    "sup_abajo": (943, 197),
    "tienda": (944, 130),
    "izq_central": (838, 138),
    "izq_sala": (614, 137),
    "cofres": (452, 132),
    "hub_izq": (806, 518),
    "sala_izq": (682, 518),
    "comb_izq": (400, 540),
    "hub_der": (1090, 520),
    "sala_der": (1214, 519),
    "comb_der": (1460, 520),
}

EDGES = [
    ("cabin", "cabana"),
    ("cabana", "hub_abajo"),
    ("hub_abajo", "central"),
    ("central", "hub_arriba"),
    ("hub_arriba", "sup_abajo"),
    ("sup_abajo", "tienda"),
    ("tienda", "izq_central"),
    ("izq_central", "izq_sala"),
    ("izq_sala", "cofres"),
    ("central", "hub_izq"),
    ("hub_izq", "sala_izq"),
    ("sala_izq", "comb_izq"),
    ("central", "hub_der"),
    ("hub_der", "sala_der"),
    ("sala_der", "comb_der"),
]

REACH = 40          # a esta distancia de un punto de paso se pasa al siguiente
DIRECT_DIST = 90    # si el objetivo esta tan cerca, se apunta directo

ARROW_COLOR = (255, 176, 64)
ARROW_OUTLINE = (30, 18, 8)

CHECK_BG = (28, 54, 120, 205)
CHECK_BORDER = (140, 185, 250)
CHECK_DONE = (96, 214, 120)
CHECK_TEXT = (240, 246, 255)
CHECK_MUTED = (150, 178, 230)

STEP_PX = 50        # cuantos pixeles del mundo valen "un paso" en la flecha
NEAR_DIST = 120     # mas cerca que esto: solo se muestra el marcador
POP_TIME = 0.55     # animacion de tilde recien completado


# Sprites de la guia (los dibujas tu, en assets/maps/hud/):
#   guia_camino.png   flecha grande       apunta a la DERECHA  (44x44)
#   guia_estela.png   flechita de estela  apunta a la DERECHA  (22x22)
#   guia_marcador.png flecha sobre el objetivo, apunta ABAJO   (40x28)
#   guia_anillo.png   anillo que late en el piso               (56x56)
def _load_sprite(name):

    path = HUD_DIR / name

    if not path.exists():
        print(f"[guia] Falta el sprite {path}")
        return None

    return pygame.image.load(str(path)).convert_alpha()


def _dist(a, b):

    return math.hypot(a[0] - b[0], a[1] - b[1])


def _graph():

    adj = {name: [] for name in NODES}

    for a, b in EDGES:

        d = _dist(NODES[a], NODES[b])

        adj[a].append((b, d))
        adj[b].append((a, d))

    return adj


ADJ = _graph()


def _all_distances():

    result = {}

    for start in NODES:

        best = {start: 0.0}
        heap = [(0.0, start)]

        while heap:

            d, node = heapq.heappop(heap)

            if d > best.get(node, 1e18):
                continue

            for nxt, w in ADJ[node]:

                nd = d + w

                if nd < best.get(nxt, 1e18):
                    best[nxt] = nd
                    heapq.heappush(heap, (nd, nxt))

        result[start] = best

    return result


GD = _all_distances()


def _zone_of(point):

    for zone in ZONES:

        if zone.rect.collidepoint(point):
            return zone.id

    return None


def _seg_dist(p, a, b):

    ax, ay = a
    bx, by = b

    dx, dy = bx - ax, by - ay

    length2 = dx * dx + dy * dy

    if length2 == 0:
        return _dist(p, a)

    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / length2))

    return _dist(p, (ax + dx * t, ay + dy * t))


def nearest_node(point):

    return min(NODES, key=lambda n: _dist(point, NODES[n]))


def next_point(player, target):
    """Punto del mundo hacia el que hay que caminar para llegar a target."""

    player = (float(player[0]), float(player[1]))
    target = (float(target[0]), float(target[1]))

    if _dist(player, target) <= DIRECT_DIST:
        return target

    zone = _zone_of(player)

    if zone is not None and zone == _zone_of(target):
        return target

    goal = nearest_node(target)

    a, b = min(
        EDGES,
        key=lambda e: _seg_dist(player, NODES[e[0]], NODES[e[1]])
    )

    cost_a = _dist(player, NODES[a]) + GD[a][goal]
    cost_b = _dist(player, NODES[b]) + GD[b][goal]

    node = a if cost_a <= cost_b else b

    if _dist(player, NODES[node]) > REACH:
        return NODES[node]

    if node == goal:
        return target

    best = min(
        ADJ[node], key=lambda nw: nw[1] + GD[nw[0]][goal]
    )

    return NODES[best[0]]


class Guide:

    def __init__(self):

        self.t = 0.0

        self.font = load_font(24)
        self.title_font = load_font(20)
        self.dist_font = load_font(22)

        self._arrow_cache = {}
        self._chevron_cache = {}

        self.img_path = _load_sprite("guia_camino.png")
        self.img_trail = _load_sprite("guia_estela.png")
        self.img_marker = _load_sprite("guia_marcador.png")
        self.img_ring = _load_sprite("guia_anillo.png")

        # para animar los tildes que se completan
        self._done_seen = {}
        self._pops = {}
        self._checks_key = None

    def update(self, dt):

        self.t += dt

        for key in list(self._pops):

            self._pops[key] += dt

            if self._pops[key] > POP_TIME:
                del self._pops[key]

    # ----------------------------------------------------------- flecha

    def _arrow_surface(self, angle_deg):

        if self.img_path is None:
            return None

        key = int(round(angle_deg / 5.0)) * 5

        if key not in self._arrow_cache:
            self._arrow_cache[key] = pygame.transform.rotate(
                self.img_path, -key
            )

        return self._arrow_cache[key]

    def _chevron_surface(self, angle_deg):
        """Flechita chica de la estela que 'corre' hacia el objetivo."""

        if self.img_trail is None:
            return None

        key = int(round(angle_deg / 10.0)) * 10

        if key not in self._chevron_cache:
            self._chevron_cache[key] = pygame.transform.rotate(
                self.img_trail, -key
            )

        return self._chevron_cache[key]

    def draw_arrow(self, screen, camera, player_rect, target):

        player = player_rect.center

        total = _dist(player, target)

        near = total <= NEAR_DIST

        if not near:

            wp = next_point(player, target)

            dx = wp[0] - player[0]
            dy = wp[1] - player[1]

            if abs(dx) >= 1 or abs(dy) >= 1:
                self._draw_path_arrow(
                    screen, camera, player, math.degrees(math.atan2(dy, dx)),
                    total
                )

        self._draw_marker(screen, camera, target, near)

    def _draw_path_arrow(self, screen, camera, player, angle, total):

        pulse = 0.5 + 0.5 * math.sin(self.t * 6)

        origin = camera.apply(
            pygame.Rect(player[0], player[1], 1, 1)
        ).topleft

        rad = math.radians(angle)

        # estela: tres flechitas que avanzan hacia donde hay que ir
        chevron = self._chevron_surface(angle)

        for i in range(3 if chevron is not None else 0):

            phase = (self.t * 1.4 + i / 3.0) % 1.0

            r = 38 + phase * 40

            alpha = int(230 * math.sin(phase * math.pi))

            img = chevron.copy()
            img.set_alpha(alpha)

            pos = (origin[0] + math.cos(rad) * r, origin[1] + math.sin(rad) * r)

            screen.blit(img, img.get_rect(center=(int(pos[0]), int(pos[1]))))

        radius = 92 + 8 * pulse

        pos = (
            origin[0] + math.cos(rad) * radius,
            origin[1] + math.sin(rad) * radius,
        )

        arrow = self._arrow_surface(angle)

        rect = pygame.Rect(0, 0, 44, 44)
        rect.center = (int(pos[0]), int(pos[1]))

        if arrow is not None:
            rect = arrow.get_rect(center=(int(pos[0]), int(pos[1])))
            screen.blit(arrow, rect)

        # cuantos pasos faltan
        steps = max(1, int(total / STEP_PX))

        label = f"{steps} pasos"

        text = self.dist_font.render(label, True, (255, 236, 200))
        shadow = self.dist_font.render(label, True, ARROW_OUTLINE)

        spot = text.get_rect(
            center=(rect.centerx, rect.centery + 28)
        )

        screen.blit(shadow, spot.move(1, 1))
        screen.blit(text, spot)

    def _draw_marker(self, screen, camera, target, near):

        spot = camera.apply(
            pygame.Rect(int(target[0]), int(target[1]), 1, 1)
        ).topleft

        if not screen.get_rect().inflate(-40, -40).collidepoint(spot):
            return

        # anillo que late en el piso, para ver el punto exacto
        ring = 0.5 + 0.5 * math.sin(self.t * 4)

        if self.img_ring is not None:

            r = int(16 + 10 * ring)

            img = pygame.transform.smoothscale(
                self.img_ring, (r * 2 + 4, r * 2 + 4)
            )
            img.set_alpha(int(150 - 90 * ring) + 90)

            screen.blit(img, img.get_rect(center=spot))

        if self.img_marker is not None:

            bob = int(math.sin(self.t * 5) * (9 if near else 6))

            x, y = spot[0], spot[1] - 46 + bob

            screen.blit(
                self.img_marker,
                self.img_marker.get_rect(midtop=(x, y - 3))
            )

    # -------------------------------------------------------- checklist

    def _track_checks(self, entries):
        """Detecta que tildes se completaron recien para animarlos."""

        key = tuple(text for text, _ in entries)

        if key != self._checks_key:

            # lista nueva (otro paso): no hay nada que festejar todavia
            self._checks_key = key
            self._done_seen = {text: done for text, done in entries}
            self._pops = {}

            return

        for text, done in entries:

            if done and not self._done_seen.get(text, False):
                self._pops[text] = 0.0

            self._done_seen[text] = done

    def draw_checklist(self, screen, entries, top=14):
        """entries: lista de (texto, hecho)."""

        if not entries:
            return

        self._track_checks(entries)

        pad = 10
        row_h = 26

        done_count = sum(1 for _, done in entries if done)

        title = self.title_font.render(
            f"PRUEBA TODO  {done_count}/{len(entries)}", True, CHECK_BORDER
        )

        labels = [
            self.font.render(text, True, CHECK_TEXT if not done else CHECK_DONE)
            for text, done in entries
        ]

        width = max(
            [title.get_width()] + [l.get_width() + 30 for l in labels]
        ) + pad * 2

        bar_h = 6

        height = (
            pad + title.get_height() + 4 + bar_h + 6
            + row_h * len(entries) + pad - 4
        )

        panel = pygame.Surface((width, height), pygame.SRCALPHA)

        all_done = done_count == len(entries)

        pygame.draw.rect(panel, CHECK_BG, panel.get_rect(), border_radius=10)
        pygame.draw.rect(
            panel,
            CHECK_DONE if all_done else CHECK_BORDER,
            panel.get_rect(), width=2, border_radius=10
        )

        panel.blit(title, (pad, pad))

        # barra de progreso
        bar = pygame.Rect(
            pad, pad + title.get_height() + 4, width - pad * 2, bar_h
        )

        pygame.draw.rect(panel, (20, 38, 90), bar, border_radius=3)

        fill = bar.copy()
        fill.width = int(bar.width * done_count / len(entries))

        if fill.width > 0:
            pygame.draw.rect(panel, CHECK_DONE, fill, border_radius=3)

        y = bar.bottom + 6

        for (text, done), label in zip(entries, labels):

            pop = self._pops.get(text)

            box = pygame.Rect(pad, y + 3, 16, 16)

            if pop is not None:

                # el cuadradito "salta" un poco al completarse
                k = 1.0 + 0.55 * math.sin(min(1.0, pop / POP_TIME) * math.pi)

                grown = int(16 * k)

                box = pygame.Rect(0, 0, grown, grown)
                box.center = (pad + 8, y + 11)

            pygame.draw.rect(
                panel, CHECK_DONE if done else CHECK_MUTED, box,
                width=0 if done else 2, border_radius=3
            )

            if done:
                cx, cy = box.center

                pygame.draw.lines(
                    panel, (20, 40, 24), False,
                    [(cx - 5, cy), (cx - 1, cy + 4), (cx + 5, cy - 4)], 3
                )

            panel.blit(label, (pad + 24, y + 1))

            y += row_h

        screen.blit(panel, panel.get_rect(midtop=(screen.get_width() // 2, top)))