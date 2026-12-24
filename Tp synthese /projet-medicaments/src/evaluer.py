"""Etape 3 du pipeline - lit le modele et test.csv, ecrit metrics.json + image."""
import json
import sys
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd              # noqa: E402
import yaml                      # noqa: E402
from sklearn.metrics import (ConfusionMatrixDisplay, confusion_matrix,  # noqa: E402
                             f1_score, precision_score, recall_score)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preparation import CIBLE, IDENTIFIANT  # noqa: E402


def main():
    p = yaml.safe_load(open("params.yaml", encoding="utf-8"))
    test = pd.read_csv(Path(p["donnees"]["dossier_prepare"]) / "test.csv")
    X = test.drop(columns=[CIBLE, IDENTIFIANT])
    y = test[CIBLE]

    modele = joblib.load("models/modele.pkl")
    pred = modele.predict(X)

    metriques = {
        "f1_generique": float(f1_score(y, pred, pos_label=1)),
        "precision_generique": float(precision_score(y, pred, pos_label=1)),
        "rappel_generique": float(recall_score(y, pred, pos_label=1)),
        "lignes_test": int(len(y)),
    }
    Path("reports").mkdir(exist_ok=True)
    json.dump(metriques, open("reports/metrics.json", "w"), indent=2)

    fig, ax = plt.subplots(figsize=(4.2, 4))
    ConfusionMatrixDisplay(confusion_matrix(y, pred),
                           display_labels=["princeps", "generique"]).plot(
        ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"Matrice de confusion - {p['algorithme']}")
    ax.set_xlabel("prediction")
    ax.set_ylabel("verite")
    fig.tight_layout()
    fig.savefig("reports/confusion.png", dpi=150)

    for k, v in metriques.items():
        print(f"[evaluer] {k:<22} {v}")
    print("[evaluer] ecrit reports/metrics.json et reports/confusion.png")


if __name__ == "__main__":
    main()
