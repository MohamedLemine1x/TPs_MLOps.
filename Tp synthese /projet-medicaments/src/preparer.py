"""Etape 1 du pipeline - lit le XLSX brut, ecrit train.csv et test.csv."""
import sys
from pathlib import Path

import yaml
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preparation import CIBLE, lire_brut, preparer  # noqa: E402


def main():
    p = yaml.safe_load(open("params.yaml", encoding="utf-8"))
    dossier = Path(p["donnees"]["dossier_prepare"])
    dossier.mkdir(parents=True, exist_ok=True)

    df = preparer(lire_brut(Path(p["donnees"]["fichier_brut"])))
    train, test = train_test_split(
        df,
        test_size=p["decoupage"]["test_size"],
        random_state=p["decoupage"]["random_state"],
        stratify=df[CIBLE],
    )
    train.to_csv(dossier / "train.csv", index=False)
    test.to_csv(dossier / "test.csv", index=False)

    print(f"[preparer] lignes d'entrainement : {len(train)}")
    print(f"[preparer] lignes de test        : {len(test)}")
    print(f"[preparer] variables             : {df.shape[1] - 1}")
    print(f"[preparer] ecrit {dossier/'train.csv'} et {dossier/'test.csv'}")


if __name__ == "__main__":
    main()
