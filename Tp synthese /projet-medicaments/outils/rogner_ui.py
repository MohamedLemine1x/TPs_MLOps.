"""Retire le bas vide des captures d'interface, pour qu'elles tiennent
proprement dans le compte rendu."""
from pathlib import Path

from PIL import Image

DOSSIER = Path(__file__).resolve().parents[1] / "captures/ui"
HAUTEURS = {  # hauteur utile a garder, en pixels de l'image (facteur 2)
    "B3-tableau-runs": 1000,
    "B4-graphique-runs": 1640,
    "C8-runs-imbriques": 1420,
    "C9-run-parent": 1640,
    "C10-artefacts-confusion": 1640,
    "D6-registre-modele": 1180,
}

for f in sorted(DOSSIER.glob("*.png")):
    h = HAUTEURS.get(f.stem)
    if not h:
        continue
    im = Image.open(f)
    if im.height > h:
        im.crop((0, 0, im.width, h)).save(f)
        print(f"  {f.name} : {im.height} -> {h}")
    else:
        print(f"  {f.name} : inchangee ({im.height})")
