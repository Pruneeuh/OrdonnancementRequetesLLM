
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# ============================================================
# CONFIGURATION
# ============================================================

FICHIER_CSV = Path("comparaison_solveurs.csv")
DOSSIER_SORTIE = Path("graphiques")

# Heuristiques à comparer.
# None = toutes les heuristiques présentes dans le CSV.
HEURISTIQUES = ["priorite"]

SOLVEURS = {
    "CP-SAT": {
        "objectif": "Objectif CP-SAT",
        "atteint": "Objectif atteint CP-SAT",
        "temps": "Temps (s) CP-SAT"
    },
    "Chuffed": {
        "objectif": "Objectif Chuffed",
        "atteint": "Objectif atteint Chuffed",
        "temps": "Temps (s) Chuffed"
    }
}


# ============================================================
# CHARGEMENT ET PRÉPARATION DES DONNÉES
# ============================================================

def charger_donnees():

    if not FICHIER_CSV.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {FICHIER_CSV.resolve()}"
        )

    # Lecture du CSV séparé par des points-virgules
    df = pd.read_csv(
        FICHIER_CSV,
        sep=";",
        encoding="utf-8-sig"
    )

    df.columns = df.columns.str.strip()

    # Suppression des lignes de bilan
    df = df[
        df["Instance"].astype(str).str.startswith("inst_")
    ].copy()

    # Extraction de la taille n depuis le nom de l'instance
    # Exemple : inst_n12_high_s0.txt -> 12
    df["Taille"] = pd.to_numeric(
        df["Instance"].str.extract(r"_n(\d+)_")[0],
        errors="coerce"
    )

    df = df.dropna(subset=["Taille"])
    df["Taille"] = df["Taille"].astype(int)

    # Filtrage éventuel des heuristiques
    if HEURISTIQUES is not None:
        df = df[df["Heuristique"].isin(HEURISTIQUES)]

    # Conversion des colonnes numériques
    for solveur, colonnes in SOLVEURS.items():

        for type_colonne in ["objectif", "temps"]:
            colonne = colonnes[type_colonne]

            df[colonne] = pd.to_numeric(
                df[colonne].astype(str).str.replace(",", ".", regex=False),
                errors="coerce"
            )

        # Optimalité prouvée uniquement si la valeur est "Oui"
        colonne = colonnes["atteint"]

        df[colonne] = (
            df[colonne]
            .astype(str)
            .str.strip()
            .str.lower()
            .eq("oui")
        )

    return df


# ============================================================
# GRAPHIQUE 1 : TEMPS D'EXÉCUTION
# ============================================================

def graphique_temps(df):

    fig, ax = plt.subplots(figsize=(10, 6))

    styles = {
        "CP-SAT": "o-",
        "Chuffed": "s--"
    }

    for solveur, colonnes in SOLVEURS.items():

        statistiques = (
            df.dropna(subset=[colonnes["temps"]])
            .groupby("Taille")[colonnes["temps"]]
            .median()
            .sort_index()
        )

        ax.plot(
            statistiques.index,
            statistiques.values,
            styles[solveur],
            linewidth=2,
            markersize=7,
            label=solveur
        )

    ax.set_title(
        "Temps d'exécution médian selon la taille des instances"
    )
    ax.set_xlabel("Nombre de requêtes (n)")
    ax.set_ylabel("Temps médian (secondes)")
    ax.set_yscale("log")

    ax.set_xticks(sorted(df["Taille"].unique()))
    ax.grid(True, which="both", linestyle=":", alpha=0.6)
    ax.legend()

    fig.tight_layout()
    fig.savefig(
        DOSSIER_SORTIE / "01_temps_execution.png",
        dpi=200
    )
    plt.show()
    plt.close(fig)


# ============================================================
# GRAPHIQUE 2 : VALEUR DE L'OBJECTIF
# ============================================================

def graphique_objectif(df):

    fig, ax = plt.subplots(figsize=(10, 6))

    styles = {
        "CP-SAT": "o-",
        "Chuffed": "s--"
    }

    for solveur, colonnes in SOLVEURS.items():

        statistiques = (
            df.dropna(subset=[colonnes["objectif"]])
            .groupby("Taille")[colonnes["objectif"]]
            .median()
            .sort_index()
        )

        ax.plot(
            statistiques.index,
            statistiques.values,
            styles[solveur],
            linewidth=2,
            markersize=7,
            label=solveur
        )

    ax.set_title(
        "Valeur médiane de l'objectif selon la taille des instances"
    )
    ax.set_xlabel("Nombre de requêtes (n)")
    ax.set_ylabel("Valeur médiane de l'objectif")

    ax.set_xticks(sorted(df["Taille"].unique()))
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend()

    fig.tight_layout()
    fig.savefig(
        DOSSIER_SORTIE / "02_valeur_objectif.png",
        dpi=200
    )
    plt.show()
    plt.close(fig)


# ============================================================
# GRAPHIQUE 3 : NOMBRE D'INSTANCES OPTIMALES
# ============================================================

def graphique_optimalite(df):

    fig, ax = plt.subplots(figsize=(11, 6))

    tailles = sorted(df["Taille"].unique())

    largeur = 0.35
    positions = list(range(len(tailles)))

    for solveur, decalage in [
        ("CP-SAT", -largeur / 2),
        ("Chuffed", largeur / 2)
    ]:

        colonnes = SOLVEURS[solveur]

        pourcentages = []
        annotations = []

        # On ne conserve que les instances réellement lancées
        lances = df.dropna(subset=[colonnes["temps"]])

        # Nombre d'instances lancées par taille
        total = lances.groupby("Taille").size()

        # Nombre d'instances optimales parmi les instances lancées
        optimales = (
            lances.groupby("Taille")[colonnes["atteint"]]
            .sum()
        )

        for taille in tailles:

            total_taille = total.get(taille, 0)
            optimales_taille = optimales.get(taille, 0)

            pourcentage = (
                100 * optimales_taille / total_taille
                if total_taille > 0
                else 0
            )

            pourcentages.append(pourcentage)

            annotations.append(
                f"{optimales_taille}/{total_taille}"
                if total_taille > 0
                else "—"
            )

        barres = ax.bar(
            [p + decalage for p in positions],
            pourcentages,
            largeur,
            label=solveur
        )

        # Annotation au-dessus de chaque barre
        for barre, annotation in zip(barres, annotations):

            hauteur = barre.get_height()

            ax.annotate(
                annotation,
                xy=(barre.get_x() + barre.get_width() / 2, hauteur),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9
            )

    ax.set_title(
        "Pourcentage d'instances résolues à l'optimalité"
    )
    ax.set_xlabel("Nombre de requêtes (n)")
    ax.set_ylabel("Instances optimales (%)")

    ax.set_ylim(0, 110)
    ax.set_yticks(range(0, 101, 10))
    ax.set_yticklabels([f"{i} %" for i in range(0, 101, 10)])

    ax.set_xticks(positions)
    ax.set_xticklabels(tailles)

    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.set_axisbelow(True)
    ax.legend()

    fig.tight_layout()

    fig.savefig(
        DOSSIER_SORTIE / "03_instances_optimales.png",
        dpi=200
    )

    plt.show()
    plt.close(fig)



# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():

    DOSSIER_SORTIE.mkdir(exist_ok=True)

    df = charger_donnees()

    if df.empty:
        print("Aucune donnée à afficher.")
        return

    graphique_temps(df)
    graphique_objectif(df)
    graphique_optimalite(df)

    print("\nGraphiques générés dans le dossier :", DOSSIER_SORTIE)
    print("1. 01_temps_execution.png")
    print("2. 02_valeur_objectif.png")
    print("3. 03_instances_optimales.png")

    print("\nNombre d'instances analysées :", len(df))


if __name__ == "__main__":
    main()
