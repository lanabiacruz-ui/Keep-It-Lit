"""Prueba del reloj de cera SIN abrir el juego.

Uso (desde la raiz del proyecto):

    python tools/test_reloj_cera.py

Simula a un jugador: aparece el reloj, acepta la mision, mira la secuencia,
se equivoca, la repite, la resuelve, cancela por alejarse, guarda y carga.
Si todo anda imprime "TODO OK".
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame

pygame.init()
pygame.display.set_mode((320, 200))

from world import reloj_cera as rc


class FakeCollision:

    def __init__(self):
        self.obstacles = []


def fake_player(pos):
    return pygame.Rect(pos[0] - 3, pos[1] - 2, 6, 4)


def run(reloj, seconds, player=None, step=0.05):
    t = 0.0
    while t < seconds:
        reloj.update(step, player)
        t += step


def wait_phase(reloj, phase, player, limit=30.0):
    t = 0.0
    while reloj.phase != phase and t < limit:
        reloj.update(0.05, player)
        t += 0.05
    assert reloj.phase == phase, f"nunca llego a {phase} (esta en {reloj.phase})"


def stand_at(i):
    return fake_player(rc.CANDLES[i][1])


def check(cond, text):
    assert cond, text
    print("  ok:", text)


def main():
    messages = []
    solved = []
    cmap = FakeCollision()

    reloj = rc.RelojCera(None)
    reloj.attach(cmap, messages.append)
    reloj.on_solved = lambda: solved.append(True)

    near = fake_player((943, 520))

    print("1) antes de la mision 10")
    check(reloj.visible and reloj.state == "parado", "el reloj esta desde el inicio")
    check(rc.CLOCK_BLOCK in cmap.obstacles, "bloquea el paso")
    check(reloj.interact(near) is True and messages[-1] == rc.MSG_PARADO,
          "solo dice que esta parado")

    print("2) mision 10 completa: sigue parado")
    reloj.aparecer()
    check(reloj.visible and reloj.state == "parado", "aparece parado")
    check(rc.CLOCK_BLOCK in cmap.obstacles, "ahora bloquea el paso")
    check(reloj.interact(near) is True and messages[-1] == rc.MSG_PARADO,
          "sin aceptar la mision solo dice que esta parado")

    print("3) mision 11 aceptada: arranca el puzzle")
    reloj.activar()
    check(reloj.interact(near) is True and reloj.phase == "show",
          "la tecla de uso inicia la muestra")
    check(len(reloj.sequence) == 2, "ronda 1: 2 velas")
    seq1 = list(reloj.sequence)
    wait_phase(reloj, "turn", near)
    check(not any(reloj.lit), "al terminar de mostrar, todas apagadas")

    print("4) equivocarse repite LA MISMA secuencia")
    wrong = (seq1[0] + 1) % 4
    check(reloj.interact(stand_at(wrong)) is True and reloj.phase == "error",
          "vela equivocada -> error")
    check(reloj.smoke, "las velas largan humo")
    wait_phase(reloj, "show", near)
    check(reloj.sequence == seq1, "se repite la misma secuencia")
    wait_phase(reloj, "turn", near)

    print("5) acertar las 3 rondas")
    for ronda, largo in enumerate(rc.ROUNDS):

        check(len(reloj.sequence) == largo, f"ronda {ronda + 1}: {largo} velas")

        for i in list(reloj.sequence):
            assert reloj.interact(stand_at(i)) is True

        if ronda < len(rc.ROUNDS) - 1:
            check(reloj.phase == "ok", "ronda superada")
            wait_phase(reloj, "turn", near)

    check(reloj.phase == "end", "ultima ronda superada")
    run(reloj, rc.END_TIME + 0.5, near)
    check(reloj.state == "reparado", "el reloj queda reparado")
    check(solved == [True], "se aviso a la mision (una sola vez)")
    check(reloj.paginas_sueltas, "quedo el flag de las hojas sueltas")
    check(len(reloj.light_sources()) == 5, "4 velas + el reloj dan luz")
    run(reloj, rc.PAGES_TIME + 0.5, near)
    check(reloj._pages == [], "las hojas terminan de volar")
    check(reloj.interact(near) is True and messages[-1] == rc.MSG_YA_ARREGLADO,
          "despues dice que marca la hora")

    print("6) alejarse cancela el puzzle")
    r2 = rc.RelojCera({"estado": "parado", "activo": True})
    r2.attach(FakeCollision(), messages.append)
    r2.interact(near)
    wait_phase(r2, "turn", near)
    r2.update(0.05, fake_player((943 + 200, 496)))
    check(r2.phase == "idle", "lejos -> vuelve a idle")
    check(r2.round == 0, "y arranca de la ronda 1")

    print("7) guardar y cargar")
    data = reloj.save_data()
    r3 = rc.RelojCera(data)
    check(r3.state == "reparado" and r3.paginas_sueltas, "carga reparado")
    check(r3._solved_called, "no vuelve a cobrar la mision al cargar")
    r4 = rc.RelojCera({"estado": "inventado", "activo": "x"})
    check(r4.state == "parado", "un save raro no rompe nada")
    r5 = rc.RelojCera(None)
    check(r5.state == "parado" and not r5.activo, "save viejo (sin campo) -> parado")

    print("8) dibujo en varias escalas de camara")
    from world.camera import Camera
    screen = pygame.Surface((320, 200))
    for zoom in (2, 4, 6):
        cam = Camera(320, 200, 1920, 1080, zoom=zoom)
        for front in (False, True):
            reloj.draw(screen, cam, 500, front)
            reloj.draw(screen, cam, 400, front)
    check(True, "dibuja sin errores con zoom 2, 4 y 6")

    print("\nTODO OK")


if __name__ == "__main__":
    main()