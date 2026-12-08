# Synthèse de l'EDA de référence (TP 10)

Détail, code et figures : `notebooks/eda_reference.ipynb` ; figures dans `docs/figures/eda/` ;
calculs testés dans `src/nutriscope/analysis/eda.py`.

## Contexte

- **Données** : sortie du nettoyage du TP 9 (`data/processed/food_france_clean.parquet`), 925 630 produits français.
- **Périmètre** : produits à rayon connu (`pnns_groups_1`), soit **479 149 produits (51,8 %)**, en 11 rayons ;
  de 103 164 (snacks sucrés) à 2 537 (aliments pour bébés).
- **Méthode** : médiane et quartiles, Spearman, lecture par rayon, effectif donné avec chaque chiffre.
  Les résultats sont des signaux exploratoires, pas des preuves statistiques.

## Messages

1. **Les snacks sucrés sont à part** : 36,4 g de sucres médians pour 100 g ; aucun autre rayon ne dépasse 7 g.
2. **Le sel se concentre** dans les viandes-poissons-œufs (1,5 g médian), les snacks salés (1,3 g) et les sauces (1,0 g).
3. **Les fibres sont le point faible des données** : 93,9 % des fiches sont complètes sur six nutriments, 51,1 % en ajoutant les fibres.
4. **Bébés et alcools n'ont presque jamais de Nutri-Score** (0 % et 1,1 % de notes) : il ne s'applique pas à eux.
5. **Énergie, graisses saturées et lipides annoncent le mieux le score** (Spearman 0,56, 0,55 et 0,50) ; les protéines presque pas (0,06) ; fibres et fruits-légumes vont dans l'autre sens.
6. **Le rayon pèse sur la note** : V de Cramér 0,34 (0,47 avec le sous-rayon) ; 66 % de E en snacks sucrés, 48 % de A en fruits et légumes.
7. **Le lien sel-score est masqué par le mélange des rayons** : 0,37 tous rayons confondus, de 0,62 à 0,83 dans six rayons.
8. **Les marques de distributeurs ont les fiches les plus complètes** (79,7 % contre 56,4 % pour les autres marques) ; les fiches sans marque sont les moins fiables (18,2 %).

## Registre d'hypothèses

| | Hypothèse | Résultat | Décision |
|---|---|---|---|
| H1 | Les produits A ont moins de sucres que les E, dans tous les rayons | Vraie dans 7 rayons sur 9 ; fausse en sauces et en snacks salés, où le gras et le sel font la note | Rejetée telle quelle, reformulée : « dans les rayons où le sucre domine (boissons, sucré, fruits) » |
| H2 | Le sel est plus lié au score dans un rayon que tous rayons confondus | 0,62 à 0,83 dans six rayons contre 0,37 globalement | Gardée : le rayon est un facteur de confusion |
| H3 | Les marques de distributeurs ont des fiches moins complètes | 79,7 % contre 56,4 % : l'inverse | Rejetée ; la prudence porte sur les fiches sans marque |

## Décisions pour la suite

| TP | Décision |
|---|---|
| TP 11 (récit) | Les huit messages ci-dessus deviennent les graphiques du mini-deck. |
| TP 12 (DuckDB) | Bornes par rayon pour les erreurs résiduelles (sel > 30 g hors condiments, protéines > 80 g hors poudres) ; complétude par marque sur l'extrait complet. |
| TP 13 (pipeline) | Jeu d'entraînement sans les aliments pour bébés ni les boissons alcoolisées ; split stratifié sur la note. |
| TP 14 (modèle) | Rayon ou sous-rayon donné au modèle ; fibres avec drapeau, sans médiane ; une seule variable de la paire lipides / saturés (ρ = 0,91) pour un modèle linéaire ; marque brute non utilisée. |

## Limites

- Le périmètre écarte 48 % des produits nettoyés (rayon inconnu) : les chiffres décrivent les fiches classées, pas tout le catalogue.
- Des erreurs de saisie ont passé le nettoyage : 168 produits à plus de 30 g de sel (dont un whisky), 64 à plus de 80 g de protéines (dont une vodka), quelques produits classés dans un mauvais rayon.
- Marque = première marque citée, en minuscules ; la liste des marques de distributeurs est fixée à la main.
- Aucune hypothèse n'est confirmée au sens statistique : pas de test confirmatoire, pas de correction pour comparaisons multiples.

Données : © Open Food Facts contributors, licence ODbL.
