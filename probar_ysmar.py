"""Deja tu partida "123" terminada con la mision de Ysmar ya aceptada.
Cierra el juego, pon este archivo junto a main.py y ejecutalo. Guarda una
copia de la partida (.antes_de_ysmar) antes de tocarla."""

import json
import shutil
from pathlib import Path

from world.quests import QUESTS

saves = Path(__file__).resolve().parent / "data" / "saves"
index = next(i for i, q in enumerate(QUESTS) if q["id"] == "ysmar")
found = 0

for path in sorted(saves.glob("save_*.json")):

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        continue

    if str(data.get("player_name")) != "123" or not data.get("finished"):
        continue

    backup = path.with_name(path.name + ".antes_de_ysmar")

    if not backup.exists():
        shutil.copy2(path, backup)

    book = dict(data.get("quests_v2") or {})
    book.update(index=index, active=True, event_done=False, met=True)
    data.update(quests_v2=book, current_map="mapa1")
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False),
                    encoding="utf-8")
    found += 1
    print("Lista:", path.name)

print(f"{found} partida(s) preparada(s). Ve a la sala del reloj con luz.")
input("Enter para salir...")