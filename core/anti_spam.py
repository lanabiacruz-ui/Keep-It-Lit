"""Anti-autoclicker para pegar.

El golpe ya tiene su espera (cooldown), asi que clickear mas rapido que eso
no sirve de nada. Lo unico que esto corta es el AUTOCLICKER: un programa que
clickea con ritmo de robot (todos los intervalos casi exactamente iguales,
algo que una mano humana no hace). Si lo detecta, no deja pegar por unos
segundos. Clickear rapido a mano, o hasta spamear, NUNCA se bloquea.

En FURIA no se usa: ahi se pega rapido manteniendo el click apretado (ver
Melee.FURY_MAX_HITS_PER_SEC para el tope de velocidad).

No importa pygame: solo mide tiempos, asi que se puede probar suelto.
"""

import time
from collections import deque


# --- ritmo de robot (autoclicker): todos los intervalos casi iguales
ROBOT_SAMPLES = 28      # clics seguidos que se comparan. Con pocos (10) un
                        # humano que clickea rapido o parejo se bloqueaba por
                        # casualidad; con 28 no, y un robot se corta igual
ROBOT_MAX_GAP = 0.7     # solo cuenta si van mas rapido que esto entre clics
ROBOT_SPREAD = 0.010    # desvio (seg) por debajo del cual no parece humano
LOCK_ROBOT = 4.0        # segundos sin poder pegar

AUTOCLICK_MESSAGE = "Autoclicker detectado: espera un momento"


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

        if not self._looks_like_robot():
            return True, None

        self._locked_until = now + LOCK_ROBOT

        return False, AUTOCLICK_MESSAGE

    def _looks_like_robot(self):
        """True si los ultimos clics van con un ritmo demasiado perfecto."""

        if len(self._clicks) < ROBOT_SAMPLES:
            return False

        clicks = list(self._clicks)

        gaps = [b - a for a, b in zip(clicks, clicks[1:])]

        if max(gaps) > ROBOT_MAX_GAP:
            return False

        mean = sum(gaps) / len(gaps)

        spread = (sum((g - mean) ** 2 for g in gaps) / len(gaps)) ** 0.5

        return spread < ROBOT_SPREAD