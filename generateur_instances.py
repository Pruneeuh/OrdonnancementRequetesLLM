#!/usr/bin/env python3
"""
Générateur d'instances : ordonnancement de requêtes LLM avec réutilisation de préfixe.

Modèle (machine unique, sans préemption, 1 | r_j, s_ij | sum T_j) :
  - Requête j : date de réception r[j], échéance d[j], longueur L[j] (tokens).
  - Si j suit i : seul le préfixe commun lcp[i][j] est réutilisé.
      p[i][j] = base + ceil(alpha * (L[j] - lcp[i][j]))   (coût jusqu'au 1er token)
  - Requête dummy 0 en tête (cache vide) : lcp[0][j] = 0.
  - Objectif : minimiser sum_j max(0, C_j - d[j]).

Usage : python gen_instances.py --out instances --sizes 10 15 20 30 --seeds 5
"""
import argparse, os, random, math

def make_instance(n, seed, n_groups=None, urgent_frac=0.3, share_level="medium"):
    rng = random.Random(seed)
    n_groups = n_groups or max(2, n // 4)
    # Niveau de partage : longueur du préfixe commun relative à la requête
    pfx_range = {"low": (20, 60), "medium": (60, 200), "high": (150, 400)}[share_level]

    # Arbre de préfixes à 2 niveaux : groupe (prompt système) -> sous-groupe (gabarit/few-shot)
    groups = []
    for g in range(n_groups):
        P1 = rng.randint(*pfx_range)
        subs = [rng.randint(10, max(11, P1 // 2)) for _ in range(rng.randint(1, 3))]
        groups.append((P1, subs))

    reqs = []
    for j in range(n):
        g = rng.randrange(n_groups)
        s = rng.randrange(len(groups[g][1]))
        P1, subs = groups[g]
        pre = P1 + subs[s]
        L = pre + rng.randint(5, 80)  # suffixe unique
        reqs.append(dict(g=g, s=s, pre=pre, P1=P1, P2=subs[s], L=L))

    def lcp(a, b):
        if a["g"] != b["g"]:
            return 0
        if a["s"] != b["s"]:
            return min(a["P1"], a["L"], b["L"])
        return min(a["pre"], a["L"], b["L"])

    alpha, base = 0.1, 2          # coût = base + ceil(alpha * tokens à recalculer)
    def cost(i, j):               # i = None => cache vide
        l = 0 if i is None else lcp(reqs[i], reqs[j])
        return base + math.ceil(alpha * (reqs[j]["L"] - l))

    full = [cost(None, j) for j in range(n)]
    mean_p = sum(full) / n
    horizon = int(mean_p * n * 0.6)  # arrivées étalées -> charge ~ élevée

    r, d, urgent = [], [], []
    for j in range(n):
        rj = rng.randint(0, horizon)
        is_urg = rng.random() < urgent_frac
        slack = rng.uniform(1.0, 2.0) if is_urg else rng.uniform(3.0, 8.0)
        r.append(rj)
        d.append(rj + int(slack * full[j]))
        urgent.append(is_urg)

    # Matrices (index 0 = dummy, 1..n = requêtes)
    lcpM = [[0] * (n + 1) for _ in range(n + 1)]
    pM = [[0] * (n + 1) for _ in range(n + 1)]
    for j in range(n):
        pM[0][j + 1] = cost(None, j)
        for i in range(n):
            if i != j:
                lcpM[i + 1][j + 1] = lcp(reqs[i], reqs[j])
                pM[i + 1][j + 1] = cost(i, j)
    return dict(n=n, r=r, d=d, L=[q["L"] for q in reqs], lcp=lcpM, p=pM,
                urgent=urgent, group=[q["g"] for q in reqs], horizon=horizon)

def fmt_matrix(M):
    rows = ",\n  ".join("| " + ", ".join(map(str, row)) for row in M)
    return "[" + rows + " |]"

def write_dzn(inst, path):
    n = inst["n"]
    # Borne supérieure simple sur la fin du dernier job
    tmax = max(inst["r"]) + sum(max(row) for row in inst["p"])
    with open(path, "w") as f:
        f.write(f"n = {n};\n")
        f.write(f"reception = {inst['r']};\n")
        f.write(f"deadline = {inst['d']};\n")
        f.write(f"longueur = {inst['L']};\n")
        #f.write(f"group = {[g + 1 for g in inst['group']]};\n")
        #f.write(f"urgent = {[str(u).lower() for u in inst['urgent']]};\n".replace("'", ""))
        f.write(f"Tmax = {tmax};\n")
        f.write("% index 0 = requete fictive (cache vide), 1..n = requetes\n")
        f.write("prefixe_commun = array2d(0..n, 0..n,\n  " + str([x for row in inst["lcp"] for x in row]) + ");\n")
        f.write("cout = array2d(0..n, 0..n,\n  " + str([x for row in inst["p"] for x in row]) + ");\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="instances")
    ap.add_argument("--sizes", type=int, nargs="+", default=[10, 15, 20, 30])
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--share", nargs="+", default=["low", "medium", "high"])
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for n in a.sizes:
        for sh in a.share:
            for s in range(a.seeds):
                inst = make_instance(n, seed=1000 * n + s, share_level=sh)
                write_dzn(inst, os.path.join(a.out, f"inst_n{n}_{sh}_s{s}.dzn"))
    print("Instances générées dans", a.out)