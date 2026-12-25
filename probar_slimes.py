"""Deja tu partida "123" TERMINADA justo despues de la oleada 8 para pelear con los
slimes. Cierra el juego, pon este archivo junto a main.py y ejecutalo.
Guarda una copia de cada partida (.antes_de_probar) antes de tocarla."""

import json
import shutil
from pathlib import Path

saves = Path(__file__).resolve().parent / "data" / "saves"
found = 0

for path in sorted(saves.glob("save_*.json")):

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        continue

    if str(data.get("player_name")) != "123":
        continue

    backup = path.with_name(path.name + ".antes_de_probar")

    # la otra "123" no se toca; si la version anterior la cambio, se recupera
    if not data.get("finished"):

        if backup.exists():
            shutil.move(backup, path)
            print("Recuperada:", path.name)

        continue

    if not backup.exists():
        shutil.copy2(path, backup)

    data.update(arena_wave=9, arena_completed=False,
                stump_done=True, duo_done=False, duo_charlas=0)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False),
                    encoding="utf-8")
    found += 1
    print("Lista:", path.name)

print(f"{found} partida(s) 123 terminada(s) preparada(s).")
input("Enter para salir...")