"""Abre el NICHO de la caja del mago en la mascara de colision del mapa 1.

El nicho es el hueco de la derecha de la sala central (junto a la casita de
Tumbaldo): x 1086-1137, y 460-504. Antes era pared; ahora es piso caminable
y se entra desde el pasillo de abajo.

La caja NO queda solida en el PNG: la hace solida el juego mientras esta
puesta (world/tijeretas.py), asi antes de la mision no hay un muro invisible.

Uso (desde la carpeta del proyecto):

    python tools/abrir_nicho.py

Es seguro correrlo mas de una vez. Hace una copia mapa_colision.png.bak.
Despues podes regenerar la vista previa con --preview.
"""

import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MASK = ROOT / "assets" / "maps" / "region_01" / "mapa_colision.png"

# nicho (x0, y0, x1, y1), inclusivo, en pixeles del mundo
NICHO = (1086, 460, 1137, 504)

WALKABLE = (255, 255, 255, 255)


def main():

    if not MASK.exists():
        sys.exit(f"No encuentro {MASK}")

    img = Image.open(MASK).convert("RGBA")

    if img.size != (1920, 1080):
        sys.exit(f"La mascara mide {img.size}, esperaba 1920x1080")

    x0, y0, x1, y1 = NICHO
    px = img.load()

    cerrados = sum(
        1
        for y in range(y0, y1 + 1)
        for x in range(x0, x1 + 1)
        if px[x, y][3] < 128
    )

    if cerrados == 0:
        print("El nicho ya estaba abierto: no hay nada que hacer.")
        return

    shutil.copy(MASK, str(MASK) + ".bak")

    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = WALKABLE

    img.save(MASK)

    print(f"Nicho abierto ({cerrados} pixeles). Copia: {MASK.name}.bak")

    if "--preview" in sys.argv:

        prev = img.crop((1002, 411, 1232, 563)).resize((460, 304), Image.NEAREST)
        prev.save(ROOT / "preview_colision.png")
        print("preview_colision.png guardado")


if __name__ == "__main__":
    main()