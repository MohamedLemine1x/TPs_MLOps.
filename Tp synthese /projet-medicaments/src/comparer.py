"""Phase B - comparer les algorithmes et tracer chaque essai dans MLflow."""
import argparse
import sys
import time
from pathlib import Path

import mlflow
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modeles import FAMILLES, construire            # noqa: E402
from preparation import CIBLE, VARIABLES, charger_prepare  # noqa: E402

SUIVI = "http://127.0.0.1:5002"
EXPERIENCE = "medicaments-exploration"
SOURCE = "data.gov.ma / CNOPS - ref-des-medicaments-cnops-2014.xlsx"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sans", default=None,
                    help="retire une variable, pour mesurer son apport (bonus)")
    ap.add_argument("--suffixe", default="")
    ap.add_argument("--experience", default=EXPERIENCE,
                    help="experience MLflow d'accueil des runs")
    args = ap.parse_args()

    variables = [v for v in VARIABLES if v != args.sans]
    if args.sans and len(variables) == len(VARIABLES):
        raise SystemExit(f"variable inconnue : {args.sans}")

    df = charger_prepare()
    X, y = df[variables], df[CIBLE]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y)
    print(f"entrainement {len(X_tr)} lignes | test {len(X_te)} lignes | "
          f"{len(variables)} variables")

    mlflow.set_tracking_uri(SUIVI)
    mlflow.set_experiment(args.experience)

    resultats = []
    for nom in FAMILLES:
        essai = f"{nom}{args.suffixe}"
        with mlflow.start_run(run_name=essai):
            modele = construire(nom)
            t0 = time.perf_counter()
            modele.fit(X_tr, y_tr)
            duree = time.perf_counter() - t0
            pred = modele.predict(X_te)

            f1 = f1_score(y_te, pred, pos_label=1)
            prec = precision_score(y_te, pred, pos_label=1)
            rapp = recall_score(y_te, pred, pos_label=1)

            mlflow.log_params({
                "algorithme": nom,
                "famille": FAMILLES[nom],
                "nb_variables": len(variables),
                "variables": ",".join(variables),
                "test_size": 0.25,
                "random_state": 42,
                "mise_a_l_echelle": nom in {"logistique", "knn", "svm"},
            })
            mlflow.log_metrics({"f1_generique": f1, "precision_generique": prec,
                                "rappel_generique": rapp, "duree_entrainement_s": duree})
            mlflow.set_tags({"jeu_de_donnees": "referentiel-des-medicaments-CNOPS-2014",
                             "source": SOURCE,
                             "variante": args.sans and f"sans-{args.sans}" or "complet"})
            resultats.append((nom, FAMILLES[nom], f1, prec, rapp, duree))
            print(f"  {essai:<22} F1={f1:.4f}  prec={prec:.4f}  "
                  f"rappel={rapp:.4f}  {duree:.2f} s")

    print("\n%-14s %-30s %8s %9s %8s %8s" %
          ("algorithme", "famille", "F1", "precision", "rappel", "duree"))
    for r in sorted(resultats, key=lambda r: -r[2]):
        print("%-14s %-30s %8.4f %9.4f %8.4f %7.2fs" % r)
    print(f"\nmeilleur : {max(resultats, key=lambda r: r[2])[0]}")


if __name__ == "__main__":
    main()
