# API NutriScope

Cette API permet de consulter un produit alimentaire, de lire son Nutri-Score, de trouver de
meilleures alternatives et de poser une question à l'assistant NutriScope.

Données : © Open Food Facts contributors, licence ODbL.

## Lancer l'API

Prérequis :
- Python 3.12 ou plus ;
- le fichier `data/clean/nutriscope_ml_sample.parquet` (absent de Git, à récupérer séparément) ;
- pour l'assistant uniquement : Ollama lancé, avec le modèle `qwen3:8b` (`ollama pull qwen3:8b`).

Depuis la racine du projet, environnement virtuel activé :

```bash
python -m pip install -e ".[dev]"
python -m uvicorn api.main:app --app-dir src
```

L'API répond alors sur `http://127.0.0.1:8000`.

## Documentation Swagger

La documentation de référence est générée par FastAPI à partir du code. Elle est disponible sur
`http://127.0.0.1:8000/docs` quand l'API est lancée.

![Vue d'ensemble](captures/swagger.png)

![Détail de GET /produits/{code}](captures/swagger_deplie.png)

## Routes

| Route | Rôle | Codes de retour |
|---|---|---|
| `GET /produits/{code}` | Nom, marque et valeurs nutritionnelles pour 100 g | 200, 404, 422 |
| `GET /produits/{code}/score` | Score et lettre du Nutri-Score | 200, 404, 422 |
| `GET /produits/{code}/substituts` | Au plus 5 produits de la même catégorie, mieux notés | 200, 404, 422 |
| `POST /assistant` | Réponse de l'assistant à une question | 200, 422, 503 |

`GET /health` indique seulement que l'API est démarrée.

### Exemples

```bash
curl http://127.0.0.1:8000/produits/0000112302660
```

```json
{"code": "0000112302660", "nom": "Soupe potiron et kiri", "marque": "Liebig",
 "kcal": 38.3, "sucres": 2.0, "sel": 0.74, "fibres": 0.8}
```

Une valeur inconnue vaut `null`, jamais 0.

```bash
curl http://127.0.0.1:8000/produits/0000112302660/score
```

```json
{"code": "0000112302660", "score": 3, "lettre": "C"}
```

Plus le score est bas, meilleur est le produit. Pour `/substituts`, la réponse est une liste de ces
objets, avec le nom en plus. Elle est vide (code 200) si aucun produit n'est mieux noté.

`POST /assistant` attend une question de 1 à 500 caractères :

```json
{"question": "Le coca, est-ce un bon produit ?"}
```

et renvoie `{"reponse": "..."}`.

### Erreurs

| Code | Cause | Corps de la réponse |
|---|---|---|
| 404 | Le code-barres est valide, mais le produit est inconnu | `{"detail": "Produit inconnu"}` |
| 422 | Le code-barres n'a pas 8 ou 13 chiffres, ou la question est absente, vide ou trop longue | Détail de l'erreur de validation |
| 503 | Ollama est injoignable, trop lent, ou renvoie une erreur | `{"detail": "Assistant indisponible"}` |

## Tests

```bash
python -m pytest tests/api -v
```

13 tests couvrent les cas nominaux et les cas d'erreur de chaque route. L'assistant y est remplacé par
une fausse fonction : Ollama n'est pas nécessaire. Le fichier de données, lui, l'est.

## Latence

Mesures du 30/11/2026 avec `src/api/mesurer_latence.py`, en local
(Intel i7-11700, 32 Go de RAM, NVIDIA Quadro RTX 4000).

| Route | Premier appel | Médiane | Maximum |
|---|---|---|---|
| `GET /produits/{code}` | 11,0 ms | 1,7 ms | 8,6 ms |
| `GET /produits/{code}/score` | 1,8 ms | 1,4 ms | 2,1 ms |
| `GET /produits/{code}/substituts` | 7,2 ms | 5,4 ms | 6,5 ms |
| `POST /assistant` | 8,9 s | 2,6 s | 2,6 s |

La médiane et le maximum sont calculés sans le premier appel, sur 20 appels pour les routes `GET` et
5 appels pour l'assistant. Avant la mesure, le modèle avait été déchargé d'Ollama : le premier appel à
l'assistant comprend donc son chargement en mémoire.

Limites de ces mesures :
- un seul utilisateur à la fois, sans réseau réel : elles ne disent rien de la tenue en charge ;
- un seul produit et une seule question, répétés ;
- peu d'appels à l'assistant : c'est un ordre de grandeur.

### Routes à surveiller en production

**`POST /assistant` est la route à risque.** Une question qui utilise un outil demande deux appels au
modèle : un pour choisir l'outil, un pour rédiger la réponse. Le modèle et la machine étant partagés,
l'attente devrait augmenter avec le nombre d'utilisateurs simultanés.

| Option | Intérêt | Limite |
|---|---|---|
| Garder le modèle chargé (`keep_alive` d'Ollama) | Évite le premier appel lent | Occupe la mémoire en permanence |
| Streaming de la réponse | L'utilisateur voit le texte arriver plus tôt | Le temps total ne change pas |
| Cache des questions fréquentes | Réponse immédiate si la question est déjà connue | Réponses à renouveler quand les données changent |
| Modèle plus petit | Réponses probablement plus rapides | Qualité et respect des refus à retester |
| Limite du nombre de requêtes | Protège le serveur | Certains utilisateurs doivent attendre |
| Modèle hébergé par un fournisseur | Moins de charge sur notre serveur | Coût, et données envoyées à un tiers |

Déjà en place : un délai d'attente de 60 s sur les échanges avec Ollama, et une réponse limitée à
300 tokens par appel au modèle. Le délai ne s'applique pas à la requête entière.

**`GET /produits/{code}/substituts`** est la plus lente des routes `GET`, car elle parcourt tous les
produits à chaque appel. Avec les 30 041 produits actuels, cela reste rapide. Sur un catalogue plus
grand, une base de données avec un index sur la catégorie serait préférable.

## Limites connues

- **Catalogue** : l'API utilise un échantillon de 30 041 produits. Un produit réel peut donc renvoyer 404.
- **Codes-barres** : seuls les codes de 8 ou 13 chiffres sont acceptés. 232 produits de l'échantillon ne
  sont donc pas accessibles directement, mais peuvent apparaître dans `/substituts`.
- **Score** : `/score` lit le Nutri-Score enregistré, il n'appelle pas le modèle de prédiction.
- **Substituts** : ils sont choisis sur la catégorie et le score uniquement, sans tenir compte du goût, du
  prix, des allergènes ou de la disponibilité.
- **Assistant** : il utilise 10 produits de test, et non le catalogue de l'API. Son outil de substitution
  renvoie toujours le même produit, et sa recherche documentaire (RAG) n'est pas encore reliée.
- **Réponses de l'assistant** : elles peuvent être fausses, même avec un code 200. Les résultats des tests
  d'attaque sont dans [tests_croises.md](tests_croises.md).
- **Mémoire** : chaque question est indépendante, l'assistant ne retient pas la conversation.
- **Sécurité** : il n'y a ni authentification ni limite du nombre de requêtes.
