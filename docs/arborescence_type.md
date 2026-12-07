# Arborescence type d'un projet data / IA

Convention courante, inspirée de *Cookiecutter Data Science* et adaptée, présentée par Claude
comme point de comparaison. **Ce n'est pas encore l'arborescence décidée pour NutriScope.**
Le `CLAUDE.md` impose déjà les dossiers `data/`, `notebooks/`, `src/`, `docs/` et `tests/`.

```
projet/
├── README.md, pyproject.toml, requirements.txt, .env.example
├── docker-compose.yml
├── data/                 # hors Git
│   ├── raw/              # brut, jamais modifié
│   ├── interim/          # étapes intermédiaires
│   └── processed/        # sortie finale du pipeline
├── models/               # artefacts entraînés (hors Git ou versionnés à part)
├── notebooks/            # exploration, numérotés : 01_profiling.ipynb…
├── src/
│   └── nom_du_projet/    # UN seul paquet importable
│       ├── data/         # téléchargement, nettoyage, chargement
│       ├── ml/
│       ├── llm/ ou rag/
│       ├── api/
│       └── front/
├── tests/                # même découpage que src/
├── sql/                  # schéma, requêtes
├── docker/               # Dockerfiles
└── docs/
    └── decisions/        # ADR
```

## Principes

1. **Les données ne vont que dans un sens** : `raw` → `interim` → `processed`. On ne modifie
   jamais le brut, et tout peut être régénéré par le pipeline.
2. **Un seul paquet dans `src/`**, donc une seule façon d'importer : `from nutriscope.ml import …`.
3. **Les notebooks explorent, `src/` produit.** Une fonction utile écrite dans un notebook est
   déplacée dans `src/`, testée, puis importée depuis le notebook.
4. **`tests/` reprend la structure de `src/`** : chaque module a son test, rangé au même endroit.
5. **Rien ne traîne à la racine** en dehors de la configuration.
