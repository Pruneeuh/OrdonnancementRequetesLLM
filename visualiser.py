#!/usr/bin/env python3
"""
Usage :
  minizinc --solver chuffed modele_cp.mzn inst.dzn > sortie.txt
  python visualisation.py inst.dzn sortie.txt
-> affiche le tableau et écrit image
"""
import re, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

dzn_path, sortie_path = sys.argv[1], sys.argv[2]
dzn = re.sub(r"%.*", "", open(dzn_path, encoding="utf-8").read())
sortie = open(sortie_path, encoding="utf-8").read()

def liste(texte, nom):
    m = re.search(rf"\b{nom}\s*=\s*\[(.*?)\]", texte, re.S)
    return [int(x) for x in m.group(1).split(",")]

n = int(re.search(r"\bn\s*=\s*(\d+)\s*;", dzn).group(1))
reception, deadline = liste(dzn, "reception"), liste(dzn, "deadline")
suivant = liste(sortie, "suivant")      # donné par MiniZinc
debut, fin = liste(sortie, "debut"), liste(sortie, "fin")   # index 0 = requête fictive

# Ordre de traitement : on suit les successeurs à partir de 0
ordre, cur = [], suivant[0]
while cur != 0 and len(ordre) < n:
    ordre.append(cur)
    cur = suivant[cur]

lignes, prev = [], 0
for pos, j in enumerate(ordre, 1):
    lignes.append(dict(position=pos, requete=j, precedente=prev,
                       reception=reception[j - 1], debut=debut[j], fin=fin[j],
                       echeance=deadline[j - 1],
                       retard=max(0, fin[j] - deadline[j - 1])))
    prev = j
df = pd.DataFrame(lignes)

pd.set_option("display.width", 200)
print(df.to_string(index=False))
print("\n Retard total =", df.retard.sum())
base = sortie_path.rsplit(".", 1)[0]

fig, ax = plt.subplots(figsize=(10, 0.5 * n + 1.5))
for _, r in df.iterrows():
    y = n - r.position
    ax.barh(y, r.fin - r.debut, left=r.debut, color="blue",
            edgecolor="red" if r.retard else "black", linewidth=2 if r.retard else 0.5)
    ax.plot(r.echeance, y, "|", color="red", ms=14, mew=2)
    ax.plot(r.reception,y, "|", color = "green", ms=14,mew=2)
ax.set_yticks([n - p for p in df.position])
ax.set_yticklabels([f"R{r}" for r in df.requete])
ax.set_xlabel("temps (| vert = début, | rouge = échéance, contour rouge = en retard)")
ax.set_title(f"Retard total = {df.retard.sum()}")
fig.savefig(base + "_visualisation.png", dpi=120, bbox_inches="tight")
print("Écrit :", base + "_visualisation.png")