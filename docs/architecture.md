# Architecture des données : qui lit quoi

Mise à jour au TP 12. Un seul pipeline alimente deux stockages, chacun pour un usage.

```mermaid
flowchart LR
    A[Export CSV Open Food Facts<br>data/raw/] -->|download, filter| B[Produits France<br>data/interim/]
    B -->|clean, TP 9| C[Parquet nettoyé<br>data/processed/]
    C -->|load, TP 4| D[(PostgreSQL<br>base relationnelle)]
    C -->|partition, TP 12| E[Parquet partitionné par rayon<br>data/parquet/rayon=…/]
    E -->|features, TP 12| F[features_date.parquet<br>+ schema.json<br>data/features/]
    D --> G[API FastAPI / front Streamlit]
    E --> H[Analyse : EDA, contrôles DuckDB, benchmark]
    F --> I[ML : TP 13 split figé, TP 14 modèles]
```

## Rôle de chaque stockage

| Stockage | Écrit par | Lu par | Pourquoi ce format |
|---|---|---|---|
| `data/processed/food_france_clean.parquet` | `python -m nutriscope clean` | `load`, `partition` | Point de passage unique : tout part du fichier nettoyé |
| PostgreSQL (schéma `sql/schema_nutriscope.sql`) | `python -m nutriscope load` | l'application (API, front, assistant) | Accès à un produit par code-barres (clé primaire indexée), intégrité (clés étrangères), écritures concurrentes |
| `data/parquet/rayon=…/` (ZSTD) | `python -m nutriscope partition` | DuckDB : `control`, `bench`, analyses | Lecture par colonnes, compression, filtrage par rayon sans ouvrir les autres dossiers |
| `data/features/features_<date>.parquet` + `.schema.json` | `python -m nutriscope features` | ML (TP 13, 14) | Fichier figé et daté : un modèle peut dire sur quelles données il a appris |

## Règles

- La base et le Parquet sont reconstruits par le pipeline. On ne les modifie jamais à la main.
- L'application ne lit pas les Parquet, et l'analyse ne lit pas la base : chaque usage a son stockage.
- Les commandes sont relançables. `load` recrée le schéma, et `partition` réécrit le dossier en entier.
- Les mesures qui justifient ce partage sont dans `docs/data/benchmark.md` (`python -m nutriscope bench`).

Données : © Open Food Facts contributors, licence ODbL ; images CC-BY-SA.
