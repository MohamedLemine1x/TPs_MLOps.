"""Phase A - exploration du referentiel des medicaments (aucun MLflow ici)."""
import hashlib
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preparation import FICHIER_BRUT, lire_brut, preparer  # noqa: E402


def titre(t):
    print("\n" + t)
    print("-" * len(t))


def main():
    octets = FICHIER_BRUT.read_bytes()
    titre("1. Fichier source")
    print(f"chemin    : {FICHIER_BRUT}")
    print(f"taille    : {len(octets)} octets")
    print(f"md5       : {hashlib.md5(octets).hexdigest()}")

    brut = lire_brut()
    titre("2. Dimensions et colonnes")
    print(f"lignes x colonnes : {brut.shape[0]} x {brut.shape[1]}")
    for i, c in enumerate(brut.columns, 1):
        print(f"  {i:2d}. {c}")

    titre("3. Valeurs manquantes par colonne")
    na = brut.isna().sum()
    for c, n in na.items():
        print(f"  {c:<22} {n}")

    titre("4. Repartition de la cible PRINCEPS_GENERIQUE")
    vc = brut["PRINCEPS_GENERIQUE"].value_counts(dropna=False)
    for k, v in vc.items():
        print(f"  {str(k):<6} {v:>5}  ({100*v/len(brut):.1f} %)")

    titre("5. Repartition du taux de remboursement")
    for k, v in brut["TAUX_REMBOURSEMENT"].value_counts(dropna=False).items():
        print(f"  {str(k):<6} {v:>5}")

    titre("6. Prix public de vente (PPV)")
    ppv = pd.to_numeric(brut["PPV"], errors="coerce")
    print(f"  lignes non numeriques : {int(ppv.isna().sum())}")
    print(f"  lignes a 0            : {int((ppv == 0).sum())}")
    print(f"  mediane               : {ppv.median():.2f} DH")
    print(f"  moyenne               : {ppv.mean():.2f} DH")
    print(f"  minimum / maximum     : {ppv.min():.2f} / {ppv.max():.2f} DH")

    titre("7. Molecules (DCI1)")
    print(f"  nombre de DCI1 differentes : {brut['DCI1'].nunique()}")
    print("  les 5 plus frequentes :")
    for k, v in brut["DCI1"].value_counts().head(5).items():
        print(f"    {k:<30} {v}")

    titre("8. Sortie de la fonction de preparation")
    prep = preparer(brut)
    print(f"  tableau numerique : {prep.shape[0]} lignes x {prep.shape[1]-1} colonnes "
          f"(+ 1 identifiant)")
    print(f"  valeurs manquantes restantes : {int(prep.isna().sum().sum())}")
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(prep.drop(columns=["code"]).describe().T[["mean", "50%", "min", "max"]].round(3))


if __name__ == "__main__":
    main()
