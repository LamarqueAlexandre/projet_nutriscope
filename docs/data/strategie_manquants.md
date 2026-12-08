# Stratégie des valeurs manquantes (TP 9)

Taux mesurés sur le fichier nettoyé `data/processed/food_france_clean.parquet` (925 630 produits).

## Principe

Une décision par colonne **et par usage** : la base et l'affichage d'un côté, le modèle de l'autre.

| Décision | Quand | Où |
|---|---|---|
| Imputation métier | La valeur se calcule à partir d'une autre colonne du même produit | Nettoyage (`cleaning.py`), avant tout split |
| Ne jamais imputer | Cible du modèle, colonne qui en dérive, identifiant, texte | — |
| Garder | Le manque n'empêche pas l'usage ; on n'invente pas de valeur | Base |
| Drapeau | L'absence est une information (manquant MNAR) | Modèle |
| Imputation après split | Manquant ordinaire : statistique apprise sur le train seulement | `Pipeline` scikit-learn (TP 13-14) |
| Supprimer | La ligne ou la colonne ne peut servir à rien | Lecture ou nettoyage |

Règle d'ordre : d'abord ce qui se déduit du produit lui-même (dans le nettoyage), ensuite ce qui
demande de regarder d'autres produits (après le split, pour éviter les fuites de données).

## Décisions par colonne

| Colonne | % manquant | Base et affichage (TP 9, appliqué) | Modèle (TP 13-14) | Pourquoi |
|---|---|---|---|---|
| `code` | 0 | Supprimer la ligne | — | Identifiant : un produit sans code-barres ne peut être ni scanné ni stocké (clé primaire) |
| `product_name` | 0 | Supprimer la ligne | — | Colonne obligatoire dans la base : un produit sans nom ne peut pas être affiché |
| `nutriscore_grade` | 49,2 | Ne jamais imputer ; `unknown` et `not-applicable` → NA | Ne jamais imputer : les produits sans note sortent du jeu d'entraînement, pas de la base | C'est la cible du modèle : l'inventer reviendrait à apprendre sur des réponses fabriquées |
| `nutriscore_score` | 49,2 | Ne jamais imputer | Exclue des variables | Dérive directement de la cible : la donner au modèle serait une fuite |
| `energy-kcal_100g`, `energy-kj_100g` | 1,4 | Imputation métier : l'une depuis l'autre (× ou ÷ 4,184) ; si aucune énergie, kcal = 4 × glucides + 4 × protéines + 9 × lipides | Imputation après split : médiane par rayon | Relations exactes (ou estimation reconnue par le cours) sur le produit lui-même ; le reste est rare |
| `salt_100g`, `sodium_100g` | 8,4 | Imputation métier : sel = sodium × 2,5 | Imputation après split : médiane par rayon | Relation exacte ; le sodium n'est lu que pour cela, il n'est pas stocké |
| `fat_100g`, `saturated-fat_100g`, `carbohydrates_100g`, `sugars_100g`, `proteins_100g` | 2,0 à 2,4 | Garder (valeurs impossibles ou incohérentes → NA) | Imputation après split : médiane par rayon | Aucune relation exacte pour les recalculer ; manquants rares, sans signification particulière |
| `fiber_100g` | 57,1 | Garder | Drapeau `fiber_manquant`, valeur laissée NA (à revoir selon le modèle choisi au TP 14) | Les fibres ne sont pas toujours obligatoires sur l'étiquette : leur absence dit quelque chose du produit (exemple du cours : charcuterie) |
| `fruits-vegetables-legumes_100g` | 63,7 | Garder | Drapeau, valeur laissée NA | Très creuse, mais utilisée par la formule officielle du Nutri-Score : on ne la supprime pas ; elle n'est renseignée que lorsqu'elle compte |
| `pnns_groups_1`, `pnns_groups_2` | 48,2 | Garder ; `unknown` → NA | Imputation par une constante « inconnu » (catégorie à part) | On n'invente pas un rayon ; un produit sans rayon n'entre pas dans la substitution par rayon |
| `brands` | 40,1 | Garder | Non utilisée par le modèle de la V1 ; si elle l'est, drapeau | Information d'affichage ; l'absence peut signaler une fiche peu remplie |
| `categories_tags` | 42,5 | Garder | — | Sert à la substitution ; sans catégorie, on se rabat sur le rayon |
| `labels_tags` | 53,7 | Garder ; l'absence de label vaut « non bio » (`est_bio` = faux) | — | Une liste de labels vide veut dire « aucun label déclaré », pas « inconnu » |
| `image_url` | 5,4 | Garder | — | Manque au hasard, sans conséquence : l'application affiche la fiche sans image |
| Ligne entière | — | Supprimer si aucune énergie ni aucun nutriment (246 070 produits) | — | Sans nutriment, ni score ni substitution possibles : hors périmètre (cours 3.2) |
| Autres colonnes d'Open Food Facts (environ 190) | — | Supprimer : non lues | — | Sans usage dans l'application (périmètre du TP 4) |

## Où c'est codé

- Lecture : `src/nutriscope/data/tables.py`, fonction `read_source`
- Nettoyage et imputation métier : `src/nutriscope/data/cleaning.py`, fonction `clean`
- Effets mesurés : `docs/data/rapport_nettoyage.md`, généré par `python -m nutriscope clean`
- Imputation après split et drapeaux : à coder au TP 13-14, dans le `Pipeline` scikit-learn

Données : © Open Food Facts contributors, licence ODbL.
