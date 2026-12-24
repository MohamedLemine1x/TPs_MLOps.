"""Bonus - un decoupage plus honnete : toutes les presentations d'une meme
molecule restent du meme cote du decoupage (GroupShuffleSplit sur DCI1).

Le fichier contient des lignes presque identiques (meme medicament, codes
differents). Un decoupage aleatoire place ces jumelles de part et d'autre :
le modele retrouve au test ce qu'il a memorise a l'entrainement, et le F1
est optimiste. Ce script mesure l'ecart.
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modeles import FAMILLES, construire                       # noqa: E402
from preparation import CIBLE, VARIABLES, lire_brut, preparer  # noqa: E402


def f1_pour(X_tr, y_tr, X_te, y_te, nom):
    m = construire(nom)
    m.fit(X_tr, y_tr)
    return f1_score(y_te, m.predict(X_te), pos_label=1)


def main():
    brut = lire_brut()
    df = preparer(brut)
    groupes = brut["DCI1"].astype(str).str.strip().str.upper().reset_index(drop=True)
    X, y = df[VARIABLES], df[CIBLE]

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y)

    gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    i_tr, i_te = next(gss.split(X, y, groups=groupes))

    print(f"decoupage aleatoire   : {len(X_tr)} / {len(X_te)} lignes")
    print(f"decoupage par molecule: {len(i_tr)} / {len(i_te)} lignes, "
          f"{groupes.iloc[i_te].nunique()} molecules au test, "
          f"aucune partagee avec l'entrainement")
    print()
    print("%-14s %12s %14s %9s" % ("algorithme", "F1 aleatoire", "F1 par molecule", "ecart"))
    for nom in FAMILLES:
        a = f1_pour(X_tr, y_tr, X_te, y_te, nom)
        b = f1_pour(X.iloc[i_tr], y.iloc[i_tr], X.iloc[i_te], y.iloc[i_te], nom)
        print("%-14s %12.4f %14.4f %+9.4f" % (nom, a, b, b - a))


if __name__ == "__main__":
    main()
