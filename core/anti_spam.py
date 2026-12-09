"""Anti-spam de clics (y autoclicker) para pegar.

El golpe ya tiene su espera (cooldown), asi que clickear mas rapido que eso
no sirve de nada... salvo que el juego se lo "regale" a quien aprieta sin
parar. Esto lo corta: si apretas el boton de pegar demasiadas veces seguidas,
o con un ritmo de robot (siempre exactamente igual), la mano se "cansa" y no
pegas por un rato. Pegar con ritmo normal (un golpe cuando toca) nunca se
bloquea.

En FURIA no se usa: ahi se pega rapido manteniendo el click apretado (ver
Melee.FURY_MAX_HITS_PER_SEC para el tope de velocidad).

No importa pygame: solo mide tiempos, asi que se puede probar suelto.
"""

import time
from collections import deque


# --- demasiados clics juntos
WINDOW = 1.0            # segundos que se miran para contar los clics
MAX_CLICKS = 6          # mas de esto dentro de WINDOW = spam
LOCK_SPAM = 1.5         # segundos sin poder pegar

# --- ritmo de robot (autoclicker): todos los intervalos casi iguales
ROBOT_SAMPLES = 10      # clics seguidos que se comparan
ROBOT_MAX_GAP = 0.7     # solo cuenta si van mas rapido que esto entre clics
ROBOT_SPREAD = 0.010    # desvio (seg) por debajo del cual no parece humano
LOCK_ROBOT = 4.0

TIRED_MESSAGE = "Tu mano se cansó: espera un momento"


class ClickGuard:

    def __init__(self, clock=None):

        self._clock = clock or time.perf_counter
        self._clicks = deque(maxlen=ROBOT_SAMPLES)
        self._locked_until = 0.0

    def reset(self):

        self._clicks.clear()
        self._locked_until = 0.0

    def locked(self, now=None):

        now = self._clock() if now is None else now

        return now < self._locked_until

    def press(self, now=None):
        """Registra un clic. Devuelve (vale, aviso).

        vale:  True si este clic puede pegar.
        aviso: texto para mostrar cuando recien se bloquea (si no, None).
        """

        now = self._clock() if now is None else now

        self._clicks.append(now)

        if now < self._locked_until:
            return False, None

        reason = self._spam_lock(now)

        if reason is None:
            return True, None

        self._locked_until = now + reason

        return False, TIRED_MESSAGE

    def _spam_lock(self, now):
        """Segundos de bloqueo si los ultimos clics son spam o robot."""

        recent = sum(1 for t in self._clicks if now - t <= WINDOW)

        if recent > MAX_CLICKS:
            return LOCK_SPAM

        if len(self._clicks) < ROBOT_SAMPLES:
            return None

        clicks = list(self._clicks)

        gaps = [b - a for a, b in zip(clicks, clicks[1:])]

        if max(gaps) > ROBOT_MAX_GAP:
            return None

        mean = sum(gaps) / len(gaps)

        spread = (sum((g - mean) ** 2 for g in gaps) / len(gaps)) ** 0.5

        if spread < ROBOT_SPREAD:
            return LOCK_ROBOT

        return None