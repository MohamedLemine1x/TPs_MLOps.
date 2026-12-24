"""Transforme chaque sortie de terminal archivee (captures/*.txt) en une image
de fenetre Terminal, lisible dans le compte rendu.

Le texte n'est pas retouche : c'est la sortie reelle des commandes.
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[1]
ENTREE = RACINE / "captures"
SORTIE = RACINE / "captures/png"
SORTIE.mkdir(parents=True, exist_ok=True)

POLICE = "/System/Library/Fonts/Menlo.ttc"
TAILLE = 22
MARGE = 26
BARRE = 42
LARGEUR_MAX = 132            # colonnes avant repli
FOND = (30, 32, 40)
BARRE_FOND = (52, 55, 65)
TEXTE = (226, 229, 235)
INVITE = (126, 211, 133)     # vert pour la ligne de commande
ERREUR = (240, 138, 130)
ACCENT = (240, 196, 109)


def couleur(ligne):
    if re.match(r"^\S+@\S+ .* % ", ligne):
        return INVITE
    bas = ligne.lower()
    if ("error" in bas or "exception" in bas or "traceback" in bas
            or bas.startswith("refuse") or "failed" in bas):
        return ERREUR
    if (ligne.startswith("===") or ligne.startswith("ACCEPTE")
            or re.match(r"^\s*\d+\. ", ligne)):
        return ACCENT
    return TEXTE


def replier(lignes):
    sortie = []
    for l in lignes:
        l = l.rstrip("\n").replace("\t", "    ")
        while len(l) > LARGEUR_MAX:
            sortie.append(l[:LARGEUR_MAX])
            l = "    " + l[LARGEUR_MAX:]
        sortie.append(l)
    return sortie


def rendre(chemin):
    lignes = replier(chemin.read_text(encoding="utf-8", errors="replace").splitlines())
    police = ImageFont.truetype(POLICE, TAILLE)
    gras = ImageFont.truetype(POLICE, TAILLE, index=1)
    petite = ImageFont.truetype(POLICE, 17)

    mesure = Image.new("RGB", (10, 10))
    d0 = ImageDraw.Draw(mesure)
    largeur_car = d0.textlength("M", font=police)
    hauteur_ligne = int(TAILLE * 1.42)

    colonnes = max((len(l) for l in lignes), default=20)
    L = int(2 * MARGE + max(colonnes, 60) * largeur_car)
    H = BARRE + 2 * MARGE + max(len(lignes), 1) * hauteur_ligne

    img = Image.new("RGB", (L, H), FOND)
    d = ImageDraw.Draw(img)

    # barre de fenetre facon macOS
    d.rectangle([0, 0, L, BARRE], fill=BARRE_FOND)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([18 + i * 22, 15, 30 + i * 22, 27], fill=c)
    titre = f"{chemin.stem}  —  zsh  —  projet-medicaments"
    d.text((L / 2 - d.textlength(titre, font=petite) / 2, 12), titre,
           font=petite, fill=(168, 174, 186))

    y = BARRE + MARGE
    for l in lignes:
        d.text((MARGE, y), l, font=(gras if couleur(l) is INVITE else police),
               fill=couleur(l))
        y += hauteur_ligne

    cible = SORTIE / f"{chemin.stem}.png"
    img.save(cible)
    print(f"  {cible.name}  ({L}x{H}, {len(lignes)} lignes)")


def main():
    for f in sorted(ENTREE.glob("*.txt")):
        rendre(f)
    # les extraits ecrasent la version complete, c'est eux qui vont au rapport
    for f in sorted((ENTREE / "extraits").glob("*.txt")):
        rendre(f)


if __name__ == "__main__":
    main()
