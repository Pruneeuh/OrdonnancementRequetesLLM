#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Génère un CSV comparant les résultats CP-SAT et Chuffed.

Arborescence attendue :
sorties/
└── priorite/          # heuristique
    ├── cp_sat/        # résultats CP-SAT
    └── chuffed/       # résultats Chuffed

Le nom complet du fichier est utilisé comme nom d'instance.
Lancer depuis le dossier contenant "sorties" :
    python generer_comparaison.py
"""

from pathlib import Path
import csv
import re

DOSSIER_SORTIES = Path("sorties")
FICHIER_CSV = Path("comparaison_solveurs.csv")

DOSSIERS_SOLVEURS = {
    "cp_sat": "CP-SAT",
    "chuffed": "Chuffed",
}


def derniere_valeur(patterns, texte, conversion=str):
    """Renvoie la dernière valeur trouvée parmi les expressions régulières."""
    for pattern in patterns:
        valeurs = re.findall(
            pattern, texte, flags=re.IGNORECASE | re.MULTILINE
        )
        if valeurs:
            try:
                return conversion(valeurs[-1])
            except (ValueError, TypeError):
                return valeurs[-1]
    return ""


def lire_resultat(chemin):
    texte = chemin.read_text(encoding="utf-8", errors="replace")

    objectif = derniere_valeur(
        [
            r"%%%mzn-stat:\s*objective\s*=\s*(-?\d+(?:[.,]\d+)?)",
            r"\bobjectif\s*=\s*(-?\d+(?:[.,]\d+)?)",
        ],
        texte,
    )
    if isinstance(objectif, str):
        objectif = objectif.replace(",", ".")

    # Le temps demandé est le dernier "time elapsed", pas la statistique
    # interne "mzn-stat: time".
    temps = derniere_valeur(
        [r"%\s*time elapsed:\s*([0-9]+(?:[.,][0-9]+)?)\s*s"],
        texte,
    )
    if isinstance(temps, str):
        temps = temps.replace(",", ".")

    echecs = derniere_valeur(
        [r"%%%mzn-stat:\s*failures\s*=\s*(\d+)"],
        texte,
        int,
    )

    # "==========" indique que la recherche est terminée et que
    # l'optimalité a été prouvée. Une limite de temps ne la prouve pas.
    if "=====UNSATISFIABLE=====" in texte.upper():
        atteint = "Non (irréalisable)"
    elif "==========" in texte or "=====OPTIMAL=====" in texte.upper():
        atteint = "Oui"
    elif "Time limit exceeded" in texte or "=====UNKNOWN=====" in texte.upper():
        atteint = "Non (non prouvé)"
    elif objectif != "":
        atteint = "Non (non prouvé)"
    else:
        atteint = "Non (aucune solution)"

    return {
        "objectif": objectif,
        "atteint": atteint,
        "temps": temps,
        "echecs": echecs,
    }


def indexer_fichiers(dossier):
    """Retourne les fichiers du dossier, indexés par leur nom complet."""
    resultats = {}
    if dossier.exists():
        for chemin in dossier.rglob("*"):
            if chemin.is_file():
                resultats[chemin.name] = chemin
    return resultats


def main():
    if not DOSSIER_SORTIES.is_dir():
        raise FileNotFoundError(
            f"Impossible de trouver '{DOSSIER_SORTIES}'. "
            "Place ce script dans le dossier qui contient 'sorties'."
        )

    lignes = []

    # Chaque dossier directement sous sorties/ correspond à une heuristique.
    for dossier_heuristique in sorted(
        p for p in DOSSIER_SORTIES.iterdir() if p.is_dir()
    ):
        heuristique = dossier_heuristique.name
        fichiers = {
            nom_affiche: indexer_fichiers(dossier_heuristique / nom_dossier)
            for nom_dossier, nom_affiche in DOSSIERS_SOLVEURS.items()
        }

        instances = set()
        for index in fichiers.values():
            instances.update(index)

        for nom_instance in sorted(instances):
            ligne = {
                "Instance": nom_instance,
                "Heuristique": heuristique,
            }

            for solveur in DOSSIERS_SOLVEURS.values():
                chemin = fichiers[solveur].get(nom_instance)

                if chemin is None:
                    resultat = {
                        "objectif": "",
                        "atteint": "Fichier absent",
                        "temps": "",
                        "echecs": "",
                    }
                else:
                    resultat = lire_resultat(chemin)

                ligne[f"Objectif {solveur}"] = resultat["objectif"]
                ligne[f"Objectif atteint {solveur}"] = resultat["atteint"]
                ligne[f"Temps (s) {solveur}"] = resultat["temps"]
                ligne[f"Échecs {solveur}"] = resultat["echecs"]

            lignes.append(ligne)

    colonnes = [
        "Instance",
        "Heuristique",
        "Objectif CP-SAT",
        "Objectif atteint CP-SAT",
        "Temps (s) CP-SAT",
        "Échecs CP-SAT",
        "Objectif Chuffed",
        "Objectif atteint Chuffed",
        "Temps (s) Chuffed",
        "Échecs Chuffed",
    ]

    # Le séparateur ; et l'encodage UTF-8 avec BOM facilitent l'ouverture
    # directe dans Excel en configuration française.
    with FICHIER_CSV.open("w", newline="", encoding="utf-8-sig") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=colonnes, delimiter=";")
        writer.writeheader()
        writer.writerows(lignes)

    print(f"CSV généré : {FICHIER_CSV.resolve()}")
    print(f"Nombre d'instances : {len(lignes)}")


if __name__ == "__main__":
    main()
