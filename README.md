Déjà utiliser pour générer différentes instances  
`python gen_instances.py --out instances --sizes 10 15 20 30 --seeds 5`  
qui sont stockées dans `instances\`

Pour lancer les scripts minizinc et enregistrer les réultats dans le dossier `sorties\`
`minizinc --solver cp-sat -f -s --output-time Modele1.mzn instances\inst_n10_high_s0.dzn > sorties\inst_n10_high_s0.txt`
`minizinc --solver chuffed -f -s --output-time Modele1.mzn instances\inst_n10_high_s0.dzn > sorties\inst_n10_high_s0.txt`

Pour visualiser le résultat sous forme de schéma temporel : 
`python visualiser.py instances\inst_n10_high_s0.dzn sorties\inst_n10_high_s0.txt`
![Visulation par ordre chronologique](image.png)