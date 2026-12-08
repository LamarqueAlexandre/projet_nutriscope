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

## Utilisation

## Structure du projet

## Modèles et données

Données provenant d'Open Food Fact, sous licence OdBL.

## Limites et perspectives

## Auteur
