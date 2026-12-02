# Déploiement

## Tailles des images et temps de build (TP 25)

- **Date** : 01/12/2026
- **Machine** : Intel Core i7-11700, 32 Go de RAM, Windows 11
- **Versions** : Docker 29.10.1, Docker Compose 5.8.1

### Images construites par le projet

| Image | Taille | Build sans cache | Build avec cache |
|---|---:|---:|---:|
| `api` | 2,32 Go | 121,0 s (2 min 1 s) | 0,9 à 1,0 s |
| `front` | 814 Mo | 37,7 s | 0,9 à 1,0 s |

### Images téléchargées

| Image | Taille |
|---|---:|
| `ollama/ollama:0.40.19` | 8,55 Go |
| `chromadb/chroma:1.5.9` | 826 Mo |
| `postgres:16` | 667 Mo |
| `adminer:latest` | 232 Mo |

Les tailles sont celles de la colonne « DISK USAGE » de `docker images`.

### Durée d'une reconstruction complète

| Étape | Durée |
|---|---:|
| Téléchargement des quatre images | 147,0 s |
| Build de `api` | 121,0 s |
| Build de `front` | 37,7 s |
| Démarrage (`docker compose up -d`) | 7,3 s |
| Téléchargement de `qwen3:8b` (5,2 Go) | 118,5 s |
| Téléchargement de `qwen3-embedding:0.6b` (639 Mo) | 16,0 s |
| **Total** | **447,5 s (7 min 27 s)** |

### Méthode

Conteneurs, images, volumes et cache de build sont supprimés au préalable. Les étapes sont lancées
l'une après l'autre, chacune chronométrée avec `Measure-Command` (PowerShell) :

```bash
docker compose pull --ignore-buildable
docker compose build api
docker compose build front
docker compose up -d
docker compose exec -T ollama ollama pull qwen3:8b
docker compose exec -T ollama ollama pull qwen3-embedding:0.6b
```

Exemple: powershell -NoProfile -Command "Measure-Command { docker compose pull --ignore-buildable | Out-Default }"

Les builds et les tailles d'images sont lus avec `docker buildx history ls` et `docker images`.

### Limites

- Une seule mesure par étape ; les durées dépendent du réseau.
- `front` est construit après `api` : il peut réutiliser l'image de base `python:3.12-slim` déjà téléchargée.
- `postgres:16` et `adminer:latest` ne sont pas figés à une version précise : leur contenu et leur taille
  peuvent changer entre deux téléchargements.
- À ce stade, l'API et le front sont provisoires.

## Versions des dépendances Python

`requirements.txt` fige les versions exactes de toutes les dépendances de l'API, directes et indirectes.
Il est généré dans un conteneur Linux vierge, avec la même image de base que l'API, à partir de
`pyproject.toml`. Le `.venv` local n'est pas utilisé : il a été installé sous Windows et contient des
outils de développement.

Après toute modification des dépendances dans `pyproject.toml`, régénérer le fichier depuis la racine
du projet (cmd), puis remettre l'en-tête de commentaires en haut du fichier :

```bat
docker run --rm -v "%cd%:/projet:ro" python:3.12.16-slim sh -c "cp -r /projet/pyproject.toml /projet/src /tmp/ && cd /tmp && pip install --no-cache-dir --quiet --root-user-action=ignore . && pip freeze --exclude nutriscope" > requirements.txt
```

Le front a son propre fichier, `docker/front/requirements.txt`. Il ne dépend pas de `pyproject.toml` :
ses dépendances directes (`streamlit`, `requests`) sont nommées dans la commande. Pour en ajouter une,
l'ajouter à la fin de la commande, régénérer, puis remettre l'en-tête :

```bat
docker run --rm python:3.12.16-slim sh -c "pip install --no-cache-dir --quiet --root-user-action=ignore streamlit requests && pip freeze" > docker\front\requirements.txt
```
