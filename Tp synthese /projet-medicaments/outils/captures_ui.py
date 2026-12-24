"""Captures de l'interface MLflow, pilotees par Playwright sur le Chrome local.

Usage : .venv/bin/python outils/captures_ui.py
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5002"
RUN_PARENT = sys.argv[1] if len(sys.argv) > 1 else ""
SORTIE = Path(__file__).resolve().parents[1] / "captures/ui"
SORTIE.mkdir(parents=True, exist_ok=True)


def fermer_bulles(pg):
    # le panneau « MLflow Assistant » occupe un quart de l'ecran : on le replie
    for sel in ["button:has-text('Got it')", "button:has-text('Dismiss')",
                "button[data-component-id='mlflow.assistant.chat_panel.close']"]:
        for el in pg.locator(sel).all():
            try:
                if el.is_visible():
                    el.click(timeout=800)
                    pg.wait_for_timeout(250)
            except Exception:
                pass


def aller(pg, chemin, attente=5000):
    pg.goto(f"{BASE}/#{chemin}", wait_until="load")
    pg.wait_for_timeout(attente)
    fermer_bulles(pg)
    pg.wait_for_timeout(500)


def shot(pg, nom):
    pg.screenshot(path=str(SORTIE / f"{nom}.png"))
    print("  ecrit", nom)


def ajouter_colonnes(pg, noms):
    """Coche les colonnes demandees dans le menu « Columns »."""
    pg.get_by_test_id("column-selection-dropdown").first.click()
    pg.wait_for_timeout(900)
    recherche = pg.get_by_placeholder("Search columns")
    for n in noms:
        recherche.fill(n)
        pg.wait_for_timeout(800)
        case = pg.locator(
            f"div.du-bois-light-tree-treenode:has(strong:text-is('{n}')) "
            f"span.du-bois-light-tree-checkbox")
        try:
            case.first.click(timeout=3000)
            pg.wait_for_timeout(400)
        except Exception:
            print("    (colonne introuvable)", n)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(1500)


def deplier_runs(pg):
    """Deplie les runs parents pour montrer les trois etapes imbriquees.

    On part du bas : deplier une ligne ne decale que celles d'en dessous.
    """
    cellules = pg.locator("div[role='gridcell'][col-id='attributes.`Run Name`']")
    boites = [cellules.nth(i).bounding_box() for i in range(cellules.count())]
    for b in reversed([b for b in boites if b]):
        pg.mouse.click(b["x"] + 23, b["y"] + b["height"] / 2)
        pg.wait_for_timeout(900)


def main():
    with sync_playwright() as pw:
        nav = pw.chromium.launch(channel="chrome", headless=True)
        pg = nav.new_page(viewport={"width": 1760, "height": 820},
                          device_scale_factor=2)

        print("B3 : tableau des runs avec colonnes de metriques")
        aller(pg, "/experiments/1/runs")
        # on retire les colonnes inutiles pour laisser la place aux metriques
        ajouter_colonnes(pg, ["Dataset", "Source", "Models",
                              "f1_generique", "precision_generique",
                              "rappel_generique", "duree_entrainement_s"])
        shot(pg, "B3-tableau-runs")

        print("B4 : vue graphique de comparaison")
        pg.locator("label:has(input[name='runs-view-mode'][value='CHART'])").first.click()
        pg.wait_for_timeout(6000)
        fermer_bulles(pg)
        shot(pg, "B4-graphique-runs")

        print("C8 : runs imbriques du pipeline, refus visible")
        aller(pg, "/experiments/3/runs")
        ajouter_colonnes(pg, ["Dataset", "Source", "f1_generique"])
        deplier_runs(pg)
        shot(pg, "C8-runs-imbriques")

        if RUN_PARENT:
            print("C9 : page du run parent")
            aller(pg, f"/experiments/3/runs/{RUN_PARENT}")
            shot(pg, "C9-run-parent")
            print("C10 : artefacts du run parent")
            aller(pg, f"/experiments/3/runs/{RUN_PARENT}/artifacts")
            pg.get_by_text("confusion.png", exact=True).first.click()
            pg.wait_for_timeout(3500)
            shot(pg, "C10-artefacts-confusion")

        print("D6 : le modele au registre")
        aller(pg, "/models/medicament-generique")
        shot(pg, "D6-registre-modele")

        nav.close()


if __name__ == "__main__":
    main()
