import pygame

from core.controls import controls


# Ayuda en las esquinas. Las paredes del mapa estan dibujadas a mano y tienen
# dientes de 1 a 3 px: caminando derecho te trababas en cualquier borde. Si
# vas en linea recta y chocas, pero hay lugar a pocos px de costado, el
# personaje se corre solo hacia ese lado y sigue (como pasar por una puerta
# que no apuntaste perfecto). Solo actua si hay espacio libre de verdad: contra
# una pared lisa no se mueve.
CORNER_NUDGE = 3        # px maximos que se corre para esquivar un borde


def resolve_axis(since_neg, since_pos):
    """Eje con dos teclas opuestas: gana la ultima que apretaste.

    `since_*` es el orden en que se apreto cada tecla (0 = no esta apretada).
    Antes, izquierda + derecha a la vez te dejaba quieto y habia que soltar
    una; ahora el personaje va hacia la tecla mas nueva, que es lo que uno
    espera al cambiar de direccion sin soltar la anterior.

    Devuelve -1, 0 o +1.
    """

    if since_neg and since_pos:
        return -1 if since_neg > since_pos else 1

    if since_neg:
        return -1

    if since_pos:
        return 1

    return 0


class PlayerMovement:

    DIRS = ("left", "right", "up", "down")

    def __init__(self, speed=95):

        self.speed = speed

        self.speed_mult = 1.0

        self._rest_x = 0.0
        self._rest_y = 0.0

        # orden en que se apretaron las teclas de direccion (para resolver
        # izquierda+derecha y arriba+abajo: gana la ultima)
        self._press_no = 0
        self._since = dict.fromkeys(self.DIRS, 0)

    def _read_input(self):
        """(dx, dy) con -1/0/+1 segun las teclas, ganando la ultima apretada."""

        keys = pygame.key.get_pressed()

        down = {
            "left": controls.pressed("left", keys) or keys[pygame.K_LEFT],
            "right": controls.pressed("right", keys) or keys[pygame.K_RIGHT],
            "up": controls.pressed("up", keys) or keys[pygame.K_UP],
            "down": controls.pressed("down", keys) or keys[pygame.K_DOWN],
        }

        for name in self.DIRS:

            if down[name]:

                if not self._since[name]:
                    self._press_no += 1
                    self._since[name] = self._press_no

            else:
                self._since[name] = 0

        return (
            resolve_axis(self._since["left"], self._since["right"]),
            resolve_axis(self._since["up"], self._since["down"]),
        )

    def update(
        self,
        player_rect,
        collision_map,
        dt
    ):

        dx, dy = self._read_input()

        moving = dx != 0 or dy != 0

        if not moving:

            self._rest_x = 0.0
            self._rest_y = 0.0

            return False, None

        direction = pygame.Vector2(
            dx,
            dy
        ).normalize()

        self._rest_x += direction.x * self.speed * self.speed_mult * dt
        self._rest_y += direction.y * self.speed * self.speed_mult * dt

        step_x = int(self._rest_x)
        step_y = int(self._rest_y)

        self._rest_x -= step_x
        self._rest_y -= step_y

        # la ayuda de esquinas solo va cuando avanzas en linea recta: en
        # diagonal ya te deslizas por la pared con el otro eje
        self._move(player_rect, collision_map, step_x, 0, assist=(dy == 0))
        self._move(player_rect, collision_map, 0, step_y, assist=(dx == 0))

        if dx < 0:
            facing = "left"
        elif dx > 0:
            facing = "right"
        elif dy < 0:
            facing = "up"
        else:
            facing = "down"

        return True, facing

    @staticmethod
    def _free(collision_map, test, current):
        """True si `test` es un lugar valido (sin paredes ni cosas moviles)."""

        if not collision_map.can_move(test, spikes=False):
            return False

        hits = getattr(collision_map, "hits_dynamic", None)

        if hits is not None and hits(test, current):
            return False

        return True

    def _move(
        self,
        rect,
        collision_map,
        step_x,
        step_y,
        assist=False
    ):

        sign_x = (step_x > 0) - (step_x < 0)
        sign_y = (step_y > 0) - (step_y < 0)

        for _ in range(abs(step_x) + abs(step_y)):

            test = rect.move(sign_x, sign_y)

            if self._free(collision_map, test, rect):
                rect.x = test.x
                rect.y = test.y
                continue

            # chocaste: si es un borde chico, correrse de costado en vez de
            # trabarse (gasta este paso, y el siguiente ya avanza)
            if assist and self._nudge(rect, collision_map, sign_x, sign_y):
                continue

            break

    def _nudge(self, rect, collision_map, sign_x, sign_y):
        """Corre `rect` 1 px de costado si, a unos px, el camino sigue libre.

        Mira de cada lado hasta CORNER_NUDGE px: el costado tiene que estar
        libre en todo el recorrido (no se atraviesa nada) y el lugar de
        adelante tiene que estar libre al llegar. Elige el lado que lo logra
        con menos px. Devuelve True si se movio.
        """

        # eje perpendicular al avance
        ux, uy = (0, 1) if sign_x else (1, 0)

        best_k = None
        best_side = 0

        for side in (1, -1):

            for k in range(1, CORNER_NUDGE + 1):

                if best_k is not None and k >= best_k:
                    break

                aside = rect.move(ux * side * k, uy * side * k)

                if not self._free(collision_map, aside, rect):
                    break

                ahead = aside.move(sign_x, sign_y)

                if self._free(collision_map, ahead, rect):
                    best_k = k
                    best_side = side
                    break

        if best_k is None:
            return False

        rect.x += ux * best_side
        rect.y += uy * best_side

        return True