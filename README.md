# NutriScope - Application de scan produits

> NutriScope est une application qui permet de scanner un produit et d'obtenir son nutriscore

## Contexte

> Cette application est le projet fil rouge de la certification "Développeur - Intelligence Artificielle", proposée par M2I formation et LAHO.

## Fonctionnalités

* Scan de produit
* Prédiction du NutriScore
* Assistant conversationnel
* Moteur de substitution produit

## Stack technique

* Python 3.12
* Pandas
* Scikit-learn
* PostgreSQL
* DuckDB : outil imposé par la formation. Il interroge en SQL les fichiers Parquet
  (analyse, contrôles, benchmark, export ML) sans serveur. PostgreSQL reste la base de
  l'application (voir [docs/architecture.md](./docs/architecture.md)).
* psutil : mesure la mémoire du processus dans le benchmark du TP 12 (tracemalloc ne voit
  ni DuckDB ni les colonnes pyarrow de pandas 3).

Voir [pyproject.toml](./pyproject.toml) pour la liste complète des dépendances.

## Installation

Prérequis : Python 3.12, Docker, environ 3 Go d'espace disque libre.

```
git clone <url du dépôt> && cd projet_nutriscope
python -m venv .venv
.venv\Scripts\activate            # Windows (Linux / macOS : source .venv/bin/activate)
pip install -r requirements.txt
pip install -e .
copy .env.example .env            # Linux / macOS : cp ; puis changer le mot de passe
docker compose up -d db
```

## Utilisation

Reconstruire toutes les données, du CSV brut Open Food Facts au jeu ML figé (environ 12 minutes) :

```
python -m nutriscope pipeline
```

Chaque étape se lance aussi seule : `download`, `filter`, `clean`, `load`, `partition`, `control`,
`features`, `split` (par exemple `python -m nutriscope features`). Détail des étapes, des sorties
et des durées : [docs/data/pipeline.md](docs/data/pipeline.md).

Lancer les tests : `pytest`.

## Structure du projet

## Modèles et données

Données provenant d'Open Food Fact, sous licence OdBL.

## Limites et perspectives

## Auteur
