"""Phase D - registre : versions, alias, promotion, retour arriere.

Le code qui charge le modele ne change jamais : il demande toujours
models:/<nom>@production. C'est l'alias qui bouge, pas l'application.
"""
import sys
from pathlib import Path

import mlflow
import pandas as pd
import yaml
from mlflow import MlflowClient

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from preparation import CIBLE, IDENTIFIANT, VARIABLES, lire_brut  # noqa: E402

P = yaml.safe_load(open(RACINE / "params.yaml", encoding="utf-8"))
NOM = P["mlflow"]["modele_enregistre"]
URI_PRODUCTION = f"models:/{NOM}@production"


def charger_production():
    """Seul chemin d'acces de l'application au modele. Jamais modifie."""
    return mlflow.sklearn.load_model(URI_PRODUCTION)


def tableau(c, titre):
    alias_de = {}
    for alias, version in c.get_registered_model(NOM).aliases.items():
        alias_de.setdefault(str(version), []).append(alias)
    print(f"\n{titre}")
    print("-" * len(titre))
    print("%-8s %-12s %9s %-14s %s" % ("version", "algorithme", "F1", "alias", "run"))
    for v in sorted(c.search_model_versions(f"name='{NOM}'"),
                    key=lambda v: int(v.version)):
        r = c.get_run(v.run_id)
        print("%-8s %-12s %9.4f %-14s %s" % (
            v.version,
            r.data.params.get("algorithme", "?"),
            r.data.metrics.get("f1_generique", float("nan")),
            ",".join(alias_de.get(str(v.version), [])) or "-",
            v.run_id[:8]))


def repond(etiquette, exemples):
    modele = charger_production()
    meta = mlflow.models.get_model_info(URI_PRODUCTION)
    pred = [int(x) for x in modele.predict(exemples)]
    print(f"  {etiquette} -> repond le modele du run {meta.run_id[:8]} | "
          f"predictions = {pred}")
    return pred


def choisir_exemples(c):
    """Deux medicaments reels du jeu de test : un generique, un princeps.

    On prend, dans chaque classe, la ligne sur laquelle le modele de
    production est le plus sur de lui : ce sont les deux medicaments que
    l'on citera dans la requete HTTP.
    """
    test = pd.read_csv(RACINE / "data/prepare/test.csv", dtype={IDENTIFIANT: str})
    X = test[VARIABLES].astype("float64")
    modele = charger_production()
    proba = modele.predict_proba(X)[:, 1]
    test = test.assign(_proba=proba)

    brut = lire_brut()
    brut["code"] = brut["CODE"].astype(str).str.strip()
    noms = brut.set_index("code")[["NOM", "DCI1", "PPV", "PRINCEPS_GENERIQUE"]]

    gen = test[test[CIBLE] == 1].sort_values("_proba", ascending=False).head(1)
    pri = test[test[CIBLE] == 0].sort_values("_proba").head(1)
    choix = pd.concat([gen, pri])

    print("\n3. Deux medicaments reels tires du jeu de test")
    for _, l in choix.iterrows():
        info = noms.loc[l[IDENTIFIANT]]
        if isinstance(info, pd.DataFrame):
            info = info.iloc[0]
        print(f"   code {l[IDENTIFIANT]:>10}  {str(info['NOM'])[:34]:<34} "
              f"{str(info['DCI1'])[:22]:<22} {info['PPV']:>8} DH  "
              f"reel={info['PRINCEPS_GENERIQUE']}")
    return choix, choix[VARIABLES].astype("float64"), list(choix[CIBLE])


def main():
    mlflow.set_tracking_uri(P["mlflow"]["uri_suivi"])
    c = MlflowClient()

    versions = sorted(c.search_model_versions(f"name='{NOM}'"),
                      key=lambda v: int(v.version))
    if len(versions) < 2:
        raise SystemExit(f"il faut deux versions au registre, trouve {len(versions)}")

    tableau(c, "1. Etat initial du registre")

    notes = [(v, c.get_run(v.run_id).data.metrics.get("f1_generique", 0.0))
             for v in versions]
    meilleure = max(notes, key=lambda t: t[1])[0]
    autre = min(notes, key=lambda t: t[1])[0]

    c.set_registered_model_alias(NOM, "production", meilleure.version)
    c.set_registered_model_alias(NOM, "staging", autre.version)
    for v, role in ((meilleure, "Version de production"), (autre, "Repli plus simple")):
        r = c.get_run(v.run_id)
        c.update_model_version(NOM, v.version, description=(
            f"{role}. Algorithme {r.data.params.get('algorithme')}, "
            f"F1 generique = {r.data.metrics['f1_generique']:.4f} sur "
            f"{int(r.data.metrics['lignes_test'])} lignes de test, "
            f"seuil de validation {P['validation']['seuil']}."))
    tableau(c, "2. Apres pose des alias")

    choix, exemples, verite = choisir_exemples(c)
    print(f"   verite terrain = {verite}")
    repond("production", exemples)

    print(f"\n4. Promotion : l'alias production passe sur la candidate "
          f"(version {autre.version})")
    c.set_registered_model_alias(NOM, "production", autre.version)
    c.set_registered_model_alias(NOM, "staging", meilleure.version)
    tableau(c, "   registre apres promotion")
    repond("production", exemples)

    print(f"\n5. Retour arriere : production revient sur la version "
          f"{meilleure.version}")
    c.set_registered_model_alias(NOM, "production", meilleure.version)
    c.set_registered_model_alias(NOM, "staging", autre.version)
    tableau(c, "   registre apres retour arriere")
    repond("production", exemples)

    # le corps de requete HTTP est ecrit sur disque pour la phase suivante
    corps = {"dataframe_split": {"columns": list(exemples.columns),
                                 "data": exemples.values.tolist()}}
    import json
    (RACINE / "reports").mkdir(exist_ok=True)
    json.dump(corps, open(RACINE / "reports/requete_valide.json", "w"), indent=2)
    json.dump({"dataframe_split": {
        "columns": ["ppv", "ph"],
        "data": [["gratuit", 12.0]]}},
        open(RACINE / "reports/requete_invalide.json", "w"), indent=2)

    print("\nLe code de chargement n'a pas change d'une ligne : il demande "
          f"toujours {URI_PRODUCTION}")


if __name__ == "__main__":
    main()
