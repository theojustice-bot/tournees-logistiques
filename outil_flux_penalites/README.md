# Outil d'aide à la décision — optimisation des flux logistiques par la méthode des pénalités
*A4.7 – Projet Recherche Opérationnelle / Supply Chain*

Application **Python / Streamlit / Folium** qui calcule le plan de distribution
usines → entrepôts de coût minimal par la **méthode des pénalités cellule par cellule**,
puis l'affiche sur une carte interactive.

## Installation et lancement

```bash
pip install -r requirements.txt
streamlit run app.py
```
Sous Windows, double-cliquer sur `lancer.bat`. L'application s'ouvre dans le navigateur
(http://localhost:8501) avec le **jeu de données de l'annexe** préchargé. L'exemple du cours
(Rennes, La Roche-sur-Yon, Cholet) est disponible dans la barre latérale.

## Fonctionnalités (cahier des charges)

| Exigence du sujet | Où dans l'outil |
|---|---|
| 1. Ajouter et gérer les usines et entrepôts (nom, capacité / demande, latitude / longitude) | Onglet *Usines & entrepôts* : formulaire *Ajouter* (géolocalisation automatique) et tableaux modifiables |
| 2. Coûts unitaires de transport ; coûts de production (optionnel) | Onglet *Coûts* (matrice usines × entrepôts) ; colonne *Coût de production* + option dans la barre latérale |
| 3. Plan de distribution par la méthode des pénalités, coût minimal de transport | Onglet *Plan de distribution* ; tout le calcul est détaillé dans l'onglet *Détail du calcul* |
| 4. Carte interactive : usines en bleu, entrepôts en rouge, liaisons colorées d'épaisseur proportionnelle à la quantité, infobulle avec quantité, coût unitaire et coût total | Onglet *Plan de distribution* (export HTML possible) |

En plus :
- tableaux des pénalités demandes, capacités et globales, et journal des saturations successives, comme dans le cours ;
- équilibrage automatique si l'offre ≠ la demande (usine ou entrepôt fictif à coût 0) ;
- vérification de l'optimalité et amélioration par la **méthode des potentiels** (variables duales u, v) ;
- estimation des coûts à partir des distances ;
- import / export du scénario (JSON) et du plan (CSV).

## Méthode des pénalités

Pour chaque cellule (usine i, entrepôt j) :
- **pénalité demande** : écart entre c(i,j) et l'entrepôt de substitution de la même usine,
  le moins cher parmi les plus chers (0 si c'est déjà le plus cher) ;
- **pénalité capacité** : écart entre c(i,j) et l'usine de substitution du même entrepôt ;
- **pénalité globale** = somme des deux.

On sature la cellule de pénalité globale maximale avec min(capacité restante, demande restante),
puis on barre la ligne (capacité épuisée) ou la colonne (demande satisfaite), et on recommence.
En cas d'égalité de pénalité, on choisit la cellule la moins chère.

## Résultats

| Jeu de données | Méthode des pénalités | Optimum (méthode des potentiels) |
|---|---|---|
| Exemple du cours | **5 689 000 €** (identique au cours) | 5 263 000 € |
| Annexe du sujet | **38 280 000 €** (plan identique à l'annexe) | 31 980 000 € (−16,5 %) |

La méthode des pénalités est une heuristique : elle donne rapidement une très bonne solution,
mais pas toujours l'optimum. La méthode des potentiels calcule u(i) + v(j) = c(i,j) sur les
liaisons utilisées ; tant qu'un coût réduit c(i,j) − u(i) − v(j) est négatif, on peut encore
baisser le coût. Les deux optimums ont été vérifiés par programmation linéaire.

## Tests

```bash
python -m pytest
```

## Structure

```
app.py                  interface Streamlit
flux/penalites.py       méthode des pénalités, équilibrage, méthode des potentiels
flux/donnees.py         annexe, exemple du cours, coordonnées des villes
flux/geo.py             géocodage (Nominatim), distances et arcs de grand cercle
flux/carte.py           carte Folium
tests/test_penalites.py tests unitaires
```
