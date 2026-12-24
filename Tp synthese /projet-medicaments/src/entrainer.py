"""Etape 2 du pipeline - lit train.csv, entraine, ecrit models/modele.pkl."""
import json
import sys
import time
from pathlib import Path

import joblib
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modeles import FAMILLES, construire  # noqa: E402
from preparation import CIBLE, IDENTIFIANT  # noqa: E402


def main():
    p = yaml.safe_load(open("params.yaml", encoding="utf-8"))
    algo = p["algorithme"]
    hp = p["hyperparametres"].get(algo) or {}

    train = pd.read_csv(Path(p["donnees"]["dossier_prepare"]) / "train.csv")
    X = train.drop(columns=[CIBLE, IDENTIFIANT])
    y = train[CIBLE]

    modele = construire(algo, graine=p["decoupage"]["random_state"], **hp)
    t0 = time.perf_counter()
    modele.fit(X, y)
    duree = time.perf_counter() - t0

    Path("models").mkdir(exist_ok=True)
    joblib.dump(modele, "models/modele.pkl")
    json.dump({"algorithme": algo, "famille": FAMILLES[algo],
               "hyperparametres": hp, "duree_entrainement_s": round(duree, 3),
               "variables": list(X.columns)},
              open("models/entrainement.json", "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)

    print(f"[entrainer] algorithme  : {algo} ({FAMILLES[algo]})")
    print(f"[entrainer] hyperparam. : {hp}")
    print(f"[entrainer] duree       : {duree:.2f} s")
    print("[entrainer] ecrit models/modele.pkl")


if __name__ == "__main__":
    main()
