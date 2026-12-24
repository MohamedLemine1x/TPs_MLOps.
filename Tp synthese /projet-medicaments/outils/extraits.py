"""Fabrique des extraits lisibles des captures les plus longues.

Rien n'est reecrit : on garde les lignes utiles et on marque les coupures.
Les fichiers complets restent dans captures/.
"""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SRC = RACINE / "captures"
DST = RACINE / "captures/extraits"
DST.mkdir(exist_ok=True)

COUPURE = "        [...]"


def extraire(nom, garder):
    """garder : liste de tranches (debut, fin) en numeros de ligne, 1-indexes."""
    lignes = (SRC / f"{nom}.txt").read_text(encoding="utf-8").splitlines()
    out, precedent = [], 0
    for a, b in garder:
        if precedent and a > precedent + 1:
            out.append(COUPURE)
        out.extend(lignes[a - 1:b])
        precedent = b
    if precedent < len(lignes):
        out.append(COUPURE)
    (DST / f"{nom}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"  {nom} : {len(lignes)} -> {len(out)} lignes")


if __name__ == "__main__":
    extraire("C4-erreur-skops", [(1, 1), (28, 28), (31, 31), (38, 38), (44, 44),
                                 (60, 60), (64, 65)])
    extraire("C7-erreur-mlflow-run-param", [(1, 5), (51, 54)])
    extraire("C6-erreur-mlflow-run-experience", [(1, 4), (13, 16)])
    extraire("C3-mlflow-run", [(1, 4), (19, 40)])
    extraire("C1-pipeline-accepte", [(1, 14), (18, 38)])
