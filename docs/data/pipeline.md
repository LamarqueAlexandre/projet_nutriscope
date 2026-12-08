# Pipeline de données NutriScope (TP 13, jalon J3)

Une commande reconstruit toutes les données, du CSV brut d'Open Food Facts au jeu ML figé :

```
python -m nutriscope pipeline
```

Données : © Open Food Facts contributors, base sous licence ODbL, images sous licence CC-BY-SA.

## Schéma du flux

```mermaid
flowchart LR
    pg{{PostgreSQL joignable ?}} --> download
    download["download<br/>data/raw/food.csv.gz"] --> filter["filter<br/>data/interim/food_france.csv.gz"]
    filter --> clean["clean<br/>data/processed/food_france_clean.parquet<br/>+ docs/data/rapport_nettoyage.md"]
    clean --> load["load<br/>base PostgreSQL<br/>(sert l'API et l'assistant)"]
    load --> partition["partition<br/>data/parquet/rayon=…/<br/>(sert l'analyse et le ML)"]
    partition --> control["control<br/>5 requêtes DuckDB"]
    control --> features["features<br/>data/features/features_&lt;date&gt;.parquet<br/>+ schema.json"]
    features --> split["split<br/>data/exports/nutriscore_&lt;date&gt;.parquet<br/>+ nutriscore_&lt;date&gt;.json"]
```

Couches : bronze = `data/raw/` (brut, jamais modifié) ; argent = `data/processed/`, `data/parquet/` et la base ;
or = `data/features/` et `data/exports/`. Tout `data/` est hors Git et se régénère avec la commande ci-dessus.

## Les étapes

Chaque étape se lance aussi seule : `python -m nutriscope <étape>`.

| Étape | Lit | Écrit | Règles appelées (testées dans `tests/`) |
|---|---|---|---|
| `download` | URL Open Food Facts | `data/raw/food.csv.gz` | `data/download.py` |
| `filter` | `data/raw/food.csv.gz` | `data/interim/food_france.csv.gz` | `data/filtering.py` |
| `clean` | `data/interim/food_france.csv.gz` | `data/processed/food_france_clean.parquet`, `docs/data/rapport_nettoyage.md` | `data/cleaning.py`, `data/clean_file.py` |
| `load` | `data/processed/food_france_clean.parquet`, `sql/schema_nutriscope.sql` | base PostgreSQL | `data/tables.py`, `data/database.py`, `data/load.py` |
| `partition` | `data/processed/food_france_clean.parquet` | `data/parquet/rayon=…/` | `data/storage.py` |
| `control` | `data/parquet/`, `sql/requetes_controle_duckdb.sql` | écran | `analysis/control.py` |
| `features` | `data/parquet/` | `data/features/features_<date>.parquet` + `.schema.json` | `ml/features.py` |
| `split` | dernier `data/features/features_<date>.parquet` | `data/exports/nutriscore_<date>.parquet` + `.json` | `ml/split.py` |

Hors pipeline : `python -m nutriscope bench` (mesure ponctuelle du TP 12, réécrit `docs/data/benchmark.md`).

## Comportements à connaître

- **PostgreSQL obligatoire** : le pipeline vérifie la connexion avant de commencer et s'arrête sinon
  (`docker compose up -d db`). Le contrôle est fait au début pour ne pas échouer après 5 minutes de filtrage.
- **Tout est refait** : dans le pipeline, `download` et `filter` remplacent les fichiers existants
  (`overwrite=True`). Lancées seules, ces deux commandes gardent un fichier déjà présent.
  Chaque lancement repart donc de la version du jour d'Open Food Facts.
- **Idempotent** : chaque étape remplace sa sortie (fichier réécrit, base recréée), sans rien accumuler.
  Deux lancements le même jour donnent les mêmes fichiers datés, écrasés.
- **Arrêt à la première erreur** : une étape qui échoue arrête le pipeline et affiche son erreur.
- **Observable** : chaque étape affiche ce qu'elle écrit et sa durée ; un récapitulatif termine le lancement.

## Le jeu ML figé (`data/exports/`)

- `nutriscore_<date>.parquet` : toutes les lignes de l'export features, plus une colonne `split` (`train` ou `test`).
- Découpage : 80 % / 20 %, **stratifié** sur `nutriscore_grade` (chaque note garde la même proportion
  en train et en test), graine `42`. L'export features est trié par code produit, donc mêmes données en entrée = même découpage.
- `nutriscore_<date>.json` : empreinte SHA-256 du fichier, source, graine, part de test, effectifs par note et par split.
- Les TP 14 et 15 lisent ce fichier et ne recalculent jamais le découpage : les modèles sont comparés sur les mêmes lignes.
  Pour citer le jeu utilisé : son nom et son SHA-256.

Exemple du 08/12/2026 : `nutriscore_2026-12-08.parquet`, 489 821 produits, SHA-256 `bc90578c…2a2a05`.

| Note | Train | Test |
|---|---|---|
| a | 52 610 | 13 153 |
| b | 41 477 | 10 369 |
| c | 80 828 | 20 207 |
| d | 104 402 | 26 101 |
| e | 112 539 | 28 135 |

## Volumes et durées

Mesuré le 08/12/2026, poste Windows 11 local, PostgreSQL dans Docker.

| Étape | Durée (s) | Volume produit |
|---|---|---|
| download | 25,5 | 1,56 Go (CSV mondial compressé) |
| filter | 280,2 | 468 Mo, 1 173 731 produits français |
| clean | 21,6 | 84 Mo, 927 210 produits |
| load | 371,2 | base PostgreSQL |
| partition | 2,7 | 41 Mo |
| control | 2,2 | — |
| features | 0,3 | 9,8 Mo, 489 821 produits notés A à E |
| split | 0,7 | 12 Mo |
| **total** | **704,4** (≈ 12 min) | |

`load` (53 %) et `filter` (40 %) font l'essentiel du temps. Ce coût est accepté : le pipeline complet
ne tourne que pour tout reconstruire ; pendant le développement on relance une étape seule.

Pistes d'amélioration, non faites :
- `load` : remplacer les `INSERT` groupés de `to_sql` par la commande `COPY` de PostgreSQL, prévue pour le chargement en masse.
- `filter` : lire seulement les colonnes utiles du CSV mondial, ou filtrer avec DuckDB (à tester : le CSV contient des lignes mal formées).

## Reproduire sur une machine vierge

```
git clone <url du dépôt> && cd projet_nutriscope
python -m venv .venv
.venv\Scripts\activate            # Windows (Linux / macOS : source .venv/bin/activate)
pip install -r requirements.txt
pip install -e .
copy .env.example .env            # Linux / macOS : cp ; puis changer le mot de passe
docker compose up -d db
python -m nutriscope pipeline
```

Prévoir environ 3 Go d'espace disque libre pour `data/`.
