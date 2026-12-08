# Benchmark du stockage (TP 12)

Généré par `python -m nutriscope bench`. Données : produits nettoyés du TP 9.

## Taille sur disque

| Stockage | Taille (Mo) |
|---|---|
| CSV | 282 |
| Parquet partitionné (ZSTD) | 43 |

## Temps et mémoire (médiane de 5 exécutions)

| Requête | Stockage | Temps (s) | Hausse de mémoire du processus (Mo) |
|---|---|---|---|
| Comptage par rayon | CSV + pandas | 0.311 | 41.0 |
| Comptage par rayon | PostgreSQL | 0.085 | 0.5 |
| Comptage par rayon | Parquet + DuckDB | 0.034 | 15.5 |
| Sucres moyens par note | CSV + pandas | 0.323 | 35.6 |
| Sucres moyens par note | PostgreSQL | 0.239 | 0.1 |
| Sucres moyens par note | Parquet + DuckDB | 0.039 | 23.1 |
| Recherche d'un code-barres | CSV + pandas | 0.533 | 83.6 |
| Recherche d'un code-barres | PostgreSQL | 0.002 | 0.1 |
| Recherche d'un code-barres | Parquet + DuckDB | 0.046 | 9.5 |

## Limites de la mesure

- La mémoire est la hausse de la RSS du processus Python (psutil), relevée toutes les 5 ms : pandas, pyarrow et DuckDB sont comptés. PostgreSQL tourne dans un autre processus (Docker) : sa mémoire de travail n'est pas comptée, seul le résultat renvoyé l'est. Un pic plus court que 5 ms peut échapper à la mesure.
- La mémoire libérée n'est pas toujours rendue au système : une requête mesurée après une autre peut réutiliser de la mémoire déjà réservée, et paraître plus légère qu'elle ne l'est. Pour limiter cet effet, la mémoire est mesurée avant les exécutions chronométrées.
- PostgreSQL tourne dans Docker : son temps inclut l'aller-retour réseau local.
- Les fichiers sont lus depuis le cache du système après la première exécution : la médiane mesure des lectures « à chaud ».
- Une seule machine, un seul jeu de données : les écarts comptent plus que les valeurs.

Données : © Open Food Facts contributors, licence ODbL.
