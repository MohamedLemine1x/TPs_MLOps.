"""Phase C - enchaine les trois etapes, trace tout dans MLflow,
puis applique la regle de validation.

  run parent  (medicaments-pipeline)
    |- preparer   (run enfant)
    |- entrainer  (run enfant)
    |- evaluer    (run enfant)

Code de sortie 0 : modele accepte et enregistre au registre.
Code de sortie 1 : modele refuse, rien n'entre au registre.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import mlflow
import pandas as pd
import yaml
from mlflow.models import infer_signature

RACINE = Path(__file__).resolve().parent


def etape(nom, script):
    """Execute une etape dans un run enfant imbrique."""
    with mlflow.start_run(run_name=nom, nested=True):
        mlflow.set_tag("etape", nom)
        print(f"\n=== etape : {nom} ===")
        r = subprocess.run([sys.executable, "-u", str(RACINE / "src" / script)],
                           cwd=RACINE, text=True)
        mlflow.log_param("script", f"src/{script}")
        if r.returncode != 0:
            mlflow.set_tag("resultat", "echec")
            raise SystemExit(f"l'etape {nom} a echoue (code {r.returncode})")
        mlflow.set_tag("resultat", "succes")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--algorithme", default="",
                    help="prioritaire sur params.yaml ; vide = valeur du fichier")
    args = ap.parse_args()

    p = yaml.safe_load(open(RACINE / "params.yaml", encoding="utf-8"))
    if args.algorithme:
        p["algorithme"] = args.algorithme
        yaml.safe_dump(p, open(RACINE / "params.yaml", "w", encoding="utf-8"),
                       sort_keys=False, allow_unicode=True)
    cfg = p["mlflow"]
    seuil = float(p["validation"]["seuil"])
    metrique = p["validation"]["metrique"]

    mlflow.set_tracking_uri(cfg["uri_suivi"])
    # Lance par « mlflow run », le run parent existe deja et son experience est
    # imposee par la ligne de commande : on ne doit pas en choisir une autre.
    lance_par_mlflow_run = bool(os.environ.get("MLFLOW_RUN_ID"))
    if not lance_par_mlflow_run:
        mlflow.set_experiment(cfg["experience"])

    with mlflow.start_run(run_name=f"pipeline-{p['algorithme']}") as parent:
        print(f"run parent : {parent.info.run_id}")
        etape("preparer", "preparer.py")
        etape("entrainer", "entrainer.py")
        etape("evaluer", "evaluer.py")

        infos = json.load(open(RACINE / "models/entrainement.json", encoding="utf-8"))
        metriques = json.load(open(RACINE / "reports/metrics.json", encoding="utf-8"))

        parametres = {
            "algorithme": p["algorithme"],
            "famille": infos["famille"],
            "nb_variables": len(infos["variables"]),
            "test_size": p["decoupage"]["test_size"],
            "random_state": p["decoupage"]["random_state"],
            "seuil_validation": seuil,
            **{f"hp_{k}": v for k, v in infos["hyperparametres"].items()},
        }
        # « mlflow run » a deja journalise ses propres parametres sur ce run :
        # on ne rejournalise pas une cle existante, MLflow l'interdit.
        deja = mlflow.get_run(parent.info.run_id).data.params
        mlflow.log_params({k: v for k, v in parametres.items() if k not in deja})
        mlflow.log_metrics({**metriques,
                            "duree_entrainement_s": infos["duree_entrainement_s"]})
        mlflow.log_artifact(str(RACINE / "reports/confusion.png"))
        mlflow.log_artifact(str(RACINE / "reports/metrics.json"))
        mlflow.log_artifact(str(RACINE / "params.yaml"))
        mlflow.set_tag("jeu_de_donnees", "referentiel-des-medicaments-CNOPS-2014")

        valeur = metriques[metrique]
        print(f"\n=== regle de validation : {metrique} = {valeur:.4f} "
              f"vs seuil {seuil} ===")

        if valeur < seuil:
            mlflow.set_tags({"validation": "refuse",
                             "raison_refus": f"{metrique}={valeur:.4f} < {seuil}"})
            print(f"REFUSE : {valeur:.4f} < {seuil}. "
                  "Aucun modele n'est enregistre au registre.")
            sys.exit(1)

        # --- modele accepte : signature puis enregistrement -------------------
        import joblib
        modele = joblib.load(RACINE / "models/modele.pkl")
        test = pd.read_csv(RACINE / p["donnees"]["dossier_prepare"] / "test.csv")
        X = test.drop(columns=["generique", "code"]).astype("float64")
        exemple = X.head(5)
        # la sortie est declaree comme une colonne entiere (long), pas un tenseur :
        # c'est ce que renvoie le serveur sous la cle "predictions".
        sortie = pd.Series(modele.predict(exemple).astype("int64"), name="generique")
        signature = infer_signature(exemple, sortie)

        mlflow.sklearn.log_model(
            sk_model=modele,
            name="modele",
            signature=signature,
            input_example=exemple,
            registered_model_name=cfg["modele_enregistre"],
            skops_trusted_types=p.get("types_approuves_skops") or None,
        )
        mlflow.set_tags({"validation": "accepte"})
        print(f"ACCEPTE : {valeur:.4f} >= {seuil}. "
              f"Modele enregistre sous « {cfg['modele_enregistre']} ».")
        print("signature :")
        print(signature)


if __name__ == "__main__":
    main()
