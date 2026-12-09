include "circuit.mzn"; 

% Ordonnancement de requêtes LLM avec préfixes partagés et échéances

% ----- Constantes ------
int : n;     %nb de requêtes
set of int: REQ = 1..n;     % ensemble des requêtes 
set of int: REQ0 = 0..n;     %0 = requête fictive, le cache vide au début 

array[REQ] of int: reception;   % date de réception
array[REQ] of int: deadline;   % date d'échéance
array[REQ] of int: longueur;     % longeur de la requête
% array[REQ] of bool: urgent;       % urgence de la tâche ou non 
int: Tmax;                         % borne supérieur des dates de fin dans le pire des cas 

array[REQ0,REQ0] of int: prefixe_commun; 
array[REQ0,REQ0] of int: cout;               %cout[i,j] = cout de j si i prècède

% ----- Variables -----

% Dates de début et fin des requêtes 
array[REQ0] of var 0..Tmax : debut; 
array[REQ0] of var 0..Tmax : fin; 

% Successeurs 
array[REQ0] of var REQ0: suivant; 

% Retard 
array[REQ] of var 0..Tmax: retard; 

% ----- Contraintes -----

% Requête fictive 
constraint debut[0] = 0; 
constraint fin[0] = 0; 

% Requête peut pas démarrer avant sa reception 
constraint forall (i in REQ) (debut[i] >= reception[i]); 

% La requête suivante ne peux pas commencer avant la fin de la précédente
constraint forall (i in REQ0) (suivant[i] != 0 -> ( debut[suivant[i]] >= fin[i]) );

% La durée d'une requête dépend de son prédecesseur : 
constraint forall (i in REQ0) (suivant[i] != 0 -> (debut[suivant[i]] + cout[i,suivant[i]] = fin[suivant[i]]));
    
% Calcul du retard de chaque requête
constraint forall (i in REQ) (retard[i] = max(0,fin[i] - deadline[i])); 

% On passe une seule fois par chaque requête 
constraint circuit(suivant); 

% ----- Heuristique ------
% Calcul de la priorité 

% Marge pour effectuer la tâche
array[REQ] of int: marge = [max(0,deadline[j] - reception[j] - cout[0,j]) | j in REQ];  % si on traite j seule 
% Urgence = 1/ marge -> puis normalisation 
array[REQ] of float: urg = [(1 / marge[j]) | j in REQ];
array[REQ] of float: urgence = [(urg[j] / max(urg)) | j in REQ];
array[REQ] of int: heuristique_urgence = arg_sort([-urgence[j] | j in REQ]); 

% Potentiel de partage avec les autres requêtes
array[REQ] of float: part = [(sum(i in REQ) (prefixe_commun[i,j])) / longueur[j] | j in REQ]; 
array[REQ] of float: partage = [if (max(part) > 0) then (part[j] / max(part)) else 0 endif | j in REQ]; 
array[REQ] of int: heuristique_partage = arg_sort([-partage[j] | j in REQ]); 


% priorité : score plus elevé = priorité + importante
array[REQ] of float: score = [urgence[j] + partage[j] | j in REQ ];
array[REQ] of int: priorite = arg_sort([-score[j] | j in REQ]); 

% ----- Fonction objective -----
var int: cout_total = sum(j in REQ) (retard[j]); 

%solve minimize cout_total; %sans heuristique
solve :: int_search([suivant[priorite[k]] | k in 1..n] ++ [suivant[0]], input_order, indomain_min)  minimize cout_total;  %urgence + partage
%solve :: int_search([suivant[heuristique_urgence[k]] | k in 1..n] ++ [suivant[0]], input_order, indomain_min)  minimize cout_total;  %urgence seule 
%solve :: int_search([suivant[heuristique_partage[k]] | k in 1..n] ++ [suivant[0]], input_order, indomain_min)  minimize cout_total;  %partage seul



output [
  "objectif = ", show(cout_total), "\n",
  "suivant = ", show(suivant), "\n",
  "debut = ", show(debut), "\n",
  "fin = ", show(fin), "\n",
  "retard = ", show(retard), "\n"
];
