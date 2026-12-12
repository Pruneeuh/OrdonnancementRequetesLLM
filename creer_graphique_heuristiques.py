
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
HEURISTIQUES = None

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


def graphique_heuristiques_temps(df):

    fig, axes = plt.subplots(1, 2, figsize=(15, 6))

    for ax, (solveur, colonnes) in zip(axes, SOLVEURS.items()):

        lances = df.dropna(subset=[colonnes["temps"]])

        statistiques = (
            lances.groupby(["Heuristique", "Taille"])[colonnes["temps"]]
            .median()
            .reset_index()
        )

        for heuristique in sorted(statistiques["Heuristique"].unique()):
            donnees = statistiques[
                statistiques["Heuristique"] == heuristique
            ]

            ax.plot(
                donnees["Taille"],
                donnees[colonnes["temps"]],
                marker="o",
                label=heuristique
            )

        ax.set_title(solveur)
        ax.set_xlabel("Nombre de requêtes (n)")
        ax.set_ylabel("Temps médian (s)")
        ax.set_yscale("log")
        ax.grid(linestyle=":", alpha=0.6)
        ax.legend()

    fig.suptitle("Comparaison des temps d'exécution selon les heuristiques")
    fig.tight_layout()

    fig.savefig(DOSSIER_SORTIE / "04_heuristiques_temps.png", dpi=200)

    plt.show()
    plt.close(fig)


# ============================================================
# GRAPHIQUE 2 : VALEUR DE L'OBJECTIF
# ============================================================


def graphique_heuristiques_objectif(df):

    fig, axes = plt.subplots(1, 2, figsize=(15, 6))

    for ax, (solveur, colonnes) in zip(axes, SOLVEURS.items()):

        donnees_valides = df.dropna(subset=[colonnes["objectif"]])

        statistiques = (
            donnees_valides
            .groupby(["Heuristique", "Taille"])[colonnes["objectif"]]
            .median()
            .reset_index()
        )

        for heuristique in sorted(statistiques["Heuristique"].unique()):
            donnees = statistiques[
                statistiques["Heuristique"] == heuristique
            ]

            ax.plot(
                donnees["Taille"],
                donnees[colonnes["objectif"]],
                marker="o",
                label=heuristique
            )

        ax.set_title(solveur)
        ax.set_xlabel("Nombre de requêtes (n)")
        ax.set_ylabel("Objectif médian")
        ax.grid(linestyle=":", alpha=0.6)
        ax.legend()

    fig.suptitle("Comparaison des objectifs selon les heuristiques")
    fig.tight_layout()

    fig.savefig(DOSSIER_SORTIE / "05_heuristiques_objectif.png", dpi=200)

    plt.show()
    plt.close(fig)



# ============================================================
# GRAPHIQUE 3 : NOMBRE D'INSTANCES OPTIMALES
# ============================================================


def graphique_heuristiques_optimalite(df):

    fig, axes = plt.subplots(1, 2, figsize=(15, 6))

    for ax, (solveur, colonnes) in zip(axes, SOLVEURS.items()):

        lances = df.dropna(subset=[colonnes["temps"]]).copy()

        lances["_optimal"] = (
            lances[colonnes["atteint"]]
            .astype(str)
            .str.strip()
            .str.lower()
            .eq("oui")
        )

        statistiques = (
            lances.groupby(["Heuristique", "Taille"])
            .agg(
                total=("_optimal", "size"),
                optimales=("_optimal", "sum")
            )
            .reset_index()
        )

        statistiques["pourcentage"] = (
            100 * statistiques["optimales"] / statistiques["total"]
        )

        for heuristique in sorted(statistiques["Heuristique"].unique()):

            donnees = statistiques[
                statistiques["Heuristique"] == heuristique
            ]

            ax.plot(
                donnees["Taille"],
                donnees["pourcentage"],
                marker="o",
                label=heuristique
            )

            for _, ligne in donnees.iterrows():
                ax.annotate(
                    f'{int(ligne["optimales"])}/{int(ligne["total"])}',
                    (ligne["Taille"], ligne["pourcentage"]),
                    xytext=(0, 6),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8
                )

        ax.set_title(solveur)
        ax.set_xlabel("Nombre de requêtes (n)")
        ax.set_ylabel("Instances optimales (%)")
        ax.set_ylim(0, 110)
        ax.set_yticks(range(0, 101, 10))
        ax.set_yticklabels([f"{i} %" for i in range(0, 101, 10)])
        ax.grid(linestyle=":", alpha=0.6)
        ax.legend()

    fig.suptitle("Taux de résolution à l'optimalité selon les heuristiques")
    fig.tight_layout()

    fig.savefig(
        DOSSIER_SORTIE / "06_heuristiques_optimalite.png",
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

    graphique_heuristiques_temps(df)
    graphique_heuristiques_objectif(df)
    graphique_heuristiques_optimalite(df)

    print("\nGraphiques générés dans le dossier :", DOSSIER_SORTIE)
    print("1. 01_temps_execution.png")
    print("2. 02_valeur_objectif.png")
    print("3. 03_instances_optimales.png")

    print("\nNombre d'instances analysées :", len(df))


if __name__ == "__main__":
    main()
