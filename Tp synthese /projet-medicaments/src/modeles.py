"""Catalogue des algorithmes compares.

Six algorithmes, cinq familles differentes. RandomForest et LightGBM sont
interdits par le cahier des charges et n'apparaissent donc pas.
La mise a l'echelle est dans un Pipeline : elle est ajustee sur
l'entrainement seul, le jeu de test ne fuit jamais vers l'apprentissage.
"""
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

# nom -> (famille, besoin de mise a l'echelle)
FAMILLES = {
    "logistique": "modele lineaire",
    "knn": "plus proches voisins",
    "arbre": "arbre de decision seul",
    "boosting": "boosting de gradient",
    "svm": "machine a vecteurs de support",
    "bayes": "bayesien naif",
}
A_METTRE_A_L_ECHELLE = {"logistique", "knn", "svm"}


def construire(nom, graine=42, **hp):
    """Retourne un estimateur pret a entrainer pour l'algorithme demande."""
    if nom == "logistique":
        noyau = LogisticRegression(max_iter=int(hp.get("max_iter", 2000)),
                                   C=float(hp.get("C", 1.0)))
    elif nom == "knn":
        noyau = KNeighborsClassifier(n_neighbors=int(hp.get("n_neighbors", 15)))
    elif nom == "arbre":
        noyau = DecisionTreeClassifier(max_depth=int(hp.get("max_depth", 8)),
                                       min_samples_leaf=int(hp.get("min_samples_leaf", 5)),
                                       random_state=graine)
    elif nom == "boosting":
        noyau = HistGradientBoostingClassifier(
            max_iter=int(hp.get("max_iter", 300)),
            learning_rate=float(hp.get("learning_rate", 0.1)),
            max_depth=None if hp.get("max_depth") in (None, "None") else int(hp["max_depth"]),
            random_state=graine)
    elif nom == "svm":
        noyau = SVC(C=float(hp.get("C", 1.0)), kernel=hp.get("kernel", "rbf"),
                    random_state=graine)
    elif nom == "bayes":
        noyau = GaussianNB()
    else:
        raise ValueError(f"algorithme inconnu : {nom}")

    if nom in A_METTRE_A_L_ECHELLE:
        return Pipeline([("echelle", StandardScaler()), ("modele", noyau)])
    return Pipeline([("modele", noyau)])
