"""Fonction unique de preparation : tableau brut XLSX -> tableau numerique.

Elle est importee par la comparaison (phase B) ET par le pipeline (phase C),
pour que le meme traitement soit applique partout et ecrit une seule fois.
"""
from pathlib import Path

import numpy as np
import pandas as pd

FICHIER_BRUT = Path("data/brut/ref-des-medicaments-cnops-2014.xlsx")

# Les 9 variables numeriques finales. 5 sont construites (marquees *).
VARIABLES = [
    "ppv",                    # prix public de vente
    "ph",                     # prix hopital
    "prix_br",                # base de remboursement
    "dosage_num",             # dosage rendu numerique
    "taux_remb",              # * taux "70%" -> 0.70
    "nb_presentations_dci",   # * nombre de presentations de la meme molecule
    "ratio_ppv_median_dci",   # * prix relatif a la mediane de sa molecule
    "ratio_br_ppv",           # * part remboursee du prix public
    "ecart_ppv_ph",           # * marge officine = PPV - PH
]
CIBLE = "generique"
IDENTIFIANT = "code"   # CODE du fichier : sert a retrouver le medicament, jamais au modele


def lire_brut(chemin=FICHIER_BRUT):
    """Lit le XLSX tel quel, sans aucune modification du fichier source."""
    return pd.read_excel(chemin, engine="openpyxl")


def preparer(brut):
    """Transforme le tableau brut en tableau numerique (variables + cible).

    Choix de traitement, tous justifies dans le compte rendu :
      - prix : to_numeric(errors="coerce"), les 0 deviennent NaN car un prix
        nul n'est pas une information de prix et casserait les divisions ;
      - DOSAGE1 : to_numeric apres nettoyage du separateur decimal, puis
        imputation par la mediane de la molecule, sinon mediane globale ;
      - TAUX_REMBOURSEMENT : texte "70%" / "0%" -> 0.70 / 0.00 ;
      - variables par groupe : calculees sur DCI1 (la molecule).
    """
    df = brut.copy()
    df["code"] = df["CODE"].astype(str).str.strip()

    # --- cible : G = generique (1), P = princeps (0) -------------------------
    cible = df["PRINCEPS_GENERIQUE"].astype(str).str.strip().str.upper()
    df = df[cible.isin(["P", "G"])].copy()
    df[CIBLE] = (cible[cible.isin(["P", "G"])] == "G").astype(int)

    # --- prix : numeriques, 0 traite comme valeur manquante ------------------
    for src, dst in [("PPV", "ppv"), ("PH", "ph"), ("PRIX_BR", "prix_br")]:
        v = pd.to_numeric(df[src], errors="coerce")
        df[dst] = v.where(v > 0)

    # --- dosage : texte -> nombre, puis imputation par molecule --------------
    dos = (df["DOSAGE1"].astype(str)
           .str.replace(",", ".", regex=False)
           .str.extract(r"([0-9]*\.?[0-9]+)")[0])
    df["dosage_num"] = pd.to_numeric(dos, errors="coerce")

    # --- taux de remboursement : "70%" -> 0.70 -------------------------------
    taux = (df["TAUX_REMBOURSEMENT"].astype(str)
            .str.replace("%", "", regex=False)
            .str.replace(",", ".", regex=False)
            .str.strip())
    df["taux_remb"] = pd.to_numeric(taux, errors="coerce") / 100.0

    # --- variables construites par groupe de molecule (DCI1) -----------------
    dci = df["DCI1"].astype(str).str.strip().str.upper()
    df["nb_presentations_dci"] = dci.map(dci.value_counts()).astype(float)
    mediane_dci = df.groupby(dci)["ppv"].transform("median")
    df["ratio_ppv_median_dci"] = df["ppv"] / mediane_dci

    # --- variables construites ligne a ligne ---------------------------------
    df["ratio_br_ppv"] = df["prix_br"] / df["ppv"]
    df["ecart_ppv_ph"] = df["ppv"] - df["ph"]

    # --- imputation finale ---------------------------------------------------
    df["dosage_num"] = df["dosage_num"].fillna(
        df.groupby(dci)["dosage_num"].transform("median"))
    for col in VARIABLES:
        df[col] = df[col].replace([np.inf, -np.inf], np.nan)
        df[col] = df[col].fillna(df[col].median())

    return df[[IDENTIFIANT] + VARIABLES + [CIBLE]].reset_index(drop=True)


def charger_prepare(chemin=FICHIER_BRUT):
    return preparer(lire_brut(chemin))
