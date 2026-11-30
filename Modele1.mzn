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

% ----- Fonction objective -----
var int: cout_total = sum(j in REQ) (retard[j]); 
solve minimize cout_total; 

output [
  "objectif = ", show(cout_total), "\n",
  "suivant = ", show(suivant), "\n",
  "debut = ", show(debut), "\n",
  "fin = ", show(fin), "\n",
  "retard = ", show(retard), "\n"
];
