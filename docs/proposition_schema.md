# Schéma de la base NutriScope (TP 4)

Schéma retenu pour la base PostgreSQL NutriScope. Il est pensé à partir des besoins de
l'application (fiche produit, score, substitution, assistant) et non à partir des 211 colonnes
d'Open Food Facts.

- DDL : `sql/schema_nutriscope.sql`
- Chargement : `python -m nutriscope load` (code dans `src/nutriscope/data/` : `tables.py`
  prépare les tables en pandas, `database.py` recrée le schéma et insère, `load.py` enchaîne)
- Requêtes de contrôle : `sql/requetes_controle.sql`
- Source : `data/processed/food_france_clean.parquet`, les produits français nettoyés par
  `python -m nutriscope clean` (TP 9), eux-mêmes extraits par `python -m nutriscope filter`

Données : © Open Food Facts contributors, licence ODbL ; images CC-BY-SA.

## Données chargées : nettoyées en amont

Le chargement ne lit que le fichier nettoyé (TP 9) : la base ne reçoit que des données propres.
La lecture du CSV retire les lignes que PostgreSQL refuserait (produits sans code ou sans nom,
textes contenant un caractère NUL) ; le nettoyage garde ensuite une ligne par code-barres,
la plus complète. Les règles et leurs effets sont dans `docs/data/rapport_nettoyage.md`.
Plusieurs choix ci-dessous en découlent.

## Tables

**`pnns_groupes_1`** : `id` (PK), `libelle` (unique).

**`pnns_groupes_2`** : `id` (PK), `libelle` (unique), `pnns_1_id` (FK vers `pnns_groupes_1`).
Le produit ne pointe que vers son PNNS 2 ; son PNNS 1 se retrouve par jointure. Une combinaison
incohérente (ex. PNNS 1 « Beverages » avec PNNS 2 « Sweets ») est donc impossible.

**`marques`** : `id` (PK), `libelle` (unique). `brands` est multi-valué (marques séparées par
une virgule) : chaque valeur est découpée et débarrassée de ses espaces autour, puis gardée telle
quelle. Les variantes d'orthographe d'une même marque (casse, `&`/`and`…) ne sont **pas**
fusionnées à ce stade : elles donnent des marques distinctes.

**`categories`** : `id` (PK), `libelle` (unique, tag OFF tel quel, ex. `en:hazelnut-spreads`).
Tous les tags sont gardés, y compris les tags non anglais (`fr:`, `de:`…) : un usage précis
(ex. features du modèle) filtrera à la demande.

**`produits`** : `code` (PK, `TEXT` pour préserver les zéros de tête du code-barres), `nom`
(obligatoire), `nutriscore_score`, `nutriscore_grade`, `est_bio` (vrai si `labels_tags`
contient `en:organic`), `image_url`, `pnns_2_id` (FK vers `pnns_groupes_2`, peut être NULL).

**`nutriments`** : `code_produit` (PK et FK vers `produits`, relation un-à-un) et dix colonnes
`NUMERIC` pour 100 g ou 100 mL : `energie_kj`, `energie_kcal`, `graisses`,
`graisses_saturees`, `glucides`, `sucres`, `fibres`, `proteines`, `sel`,
`fruits_legumes_legumineuses`. Les deux unités d'énergie sont stockées telles que fournies par
OFF. NULL signifie « valeur inconnue », jamais 0.

**`produits_marques`** / **`produits_categories`** : tables de liaison (`code_produit` +
`marque_id` / `categorie_id`, clé primaire composée), pour les deux relations
plusieurs-à-plusieurs. Un index sur `marque_id` et sur `categorie_id` accélère les recherches
« tous les produits d'une marque / d'une catégorie ».

## Contraintes

- `produits.code` : unicité garantie par la clé primaire.
- Intégrité référentielle : toutes les colonnes `*_id` et `code_produit` sont des clés
  étrangères. Celles qui pointent vers `produits`, `marques` et `categories` sont en
  `ON DELETE CASCADE` ; celle de `pnns_groupes_2` vers `pnns_groupes_1` ne l'est pas.
- Types : nutriments en `NUMERIC`, `nutriscore_score` en `INTEGER`. Les valeurs non numériques
  du CSV deviennent NULL au chargement.
- **Pas de `CHECK`** de plausibilité sur les nutriments ni sur `nutriscore_grade` : les données
  n'étant pas encore nettoyées, une seule valeur aberrante ferait échouer tout le chargement.
- Rejouable : le DDL commence par des `DROP TABLE IF EXISTS … CASCADE`, et le chargement se fait
  dans une seule transaction (tout ou rien).

## Normalisation

Schéma en 1NF (tables de liaison pour `brands` et `categories_tags`, multi-valués), 2NF (les
tables à clé composée ne portent aucune colonne hors clé) et 3NF à une exception assumée près :
`nutriscore_grade` dépend de `nutriscore_score` plutôt que directement de `code`.
Dénormalisation volontaire, gardée pour la lecture plutôt que recalculée à la volée.

## Évolution depuis la première version (01/09/2026)

La première version du schéma (voir `docs/journal.md`, séance du 01/09) partait de l'extrait légèrement
nettoyé du périmètre. La version actuelle lit les produits français bruts ; d'où trois écarts :

| Point | Première version | Version actuelle |
|---|---|---|
| `CHECK` de plausibilité | Gardés en base | Retirés (données pas encore nettoyées) |
| Énergie | `energy_kcal` seulement | `energie_kj` et `energie_kcal` |
| Variantes de marques | Fusionnées (`normalize_brand_key`) | Gardées telles quelles |
