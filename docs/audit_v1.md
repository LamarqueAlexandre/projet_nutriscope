# Audit de la V1 (projet d'équipe)

- **Version auditée** : tag `v1-equipe` (commit `5f29982`)
- **Date** : 01/12/2026
- **Référence** : `docs/reference/cahier_tp_nutriscope.md` (TP 1 à 31)
- **Données** : © Open Food Facts contributors (ODbL ; images CC-BY-SA)

Audit réalisé avec Claude. Les verdicts sont des propositions, à valider par l'apprenant.

## Méthode

Le tag a été extrait dans un dossier temporaire. Le code, les documents et les sorties des notebooks ont été lus, et les tests lancés sur cette copie.

**Vérifié par exécution** : tests pytest, tests d'attaque (3 lancements avec `qwen3:8b`), appels à l'API, cas limites du nettoyage, commande d'évaluation du RAG, intégrité du jeu ML.

**Non vérifié** :

- les notebooks n'ont pas été réexécutés : leurs chiffres sont ceux des sorties enregistrées ;
- le chargement PostgreSQL n'a pas été lancé, son fichier d'entrée étant absent ;
- ruff n'a pas été lancé : il n'est ni installé ni déclaré ;
- les livrables oraux (pitch, restitutions, démonstrations) et l'ancien dépôt d'équipe n'ont pas été examinés.

**Lecture des verdicts** :

- **Reprendre** : garder, avec des retouches mineures.
- **Adapter** : garder l'idée ou une partie du contenu, corriger et compléter.
- **Refaire** : repartir du cahier. « Refaire (absent) » signale qu'il n'y a rien à reprendre.

## Synthèse

| Verdict proposé | TP | Nombre |
|---|---|---:|
| Reprendre | aucun en l'état | 0 |
| Adapter | 1, 2, 3, 4, 5, 6, 7, 8, 9, 14, 15, 18, 19, 20, 21, 22, 23 | 17 |
| Refaire | 17 | 1 |
| Refaire (absent) | 10, 11, 12, 13, 16 | 5 |
| Pas commencé (après le tag) | 24 à 31 | 8 |

Points forts : le nettoyage testé (TP 9), la comparaison de modèles (TP 14-15) et l'API (TP 23).

Points faibles : les briques ne sont pas reliées entre elles, la chaîne de données n'est pas rejouable et cinq TP n'ont aucun livrable.

## Constats prioritaires

### Bloquants

1. **Chaîne de données rompue.** `filtering.py` écrit `data/france/food_france.*`, `build_clean_extract.py` lit `data/produits_france.parquet`, et `run_cleaning.py` lit `echantillon_france.csv` pour produire `clean_data.csv`, que rien ne relit. `load_db.py` lit encore un autre fichier.
2. **Jeu ML sans origine.** Aucun code du tag ne produit `nutriscope_ml_sample.parquet` (30 041 produits) ni sa colonne `split`. Les TP 14, 15, 18 et 23 en dépendent.
3. **L'assistant ne connaît pas le catalogue.** Il utilise 10 produits écrits en dur, `substitute` renvoie toujours le même produit et `answer_with_source` un message fixe.
4. **RAG incomplet.** `generation.py` ne contient qu'une docstring. Les modules `src.corpus.fiches` et `src.rag.index_numpy`, cités ou importés, n'existent pas.

### Bugs reproduits

1. **`cleaning.py` : du sel à plus de 100 g/100 g.** Le bornage passe avant l'imputation : un sodium de 50 g donne un sel de 125 g.
2. **`cleaning.py` : une énergie incohérente est conservée.** 0 kcal avec 1 500 kJ ressort inchangé, car la règle des unités est restée en TODO.
3. **`cleaning.py` : `not-applicable` reste une note.** Seul `unknown` est converti en valeur manquante.
4. **`scanner.py` : modèle de réponse partagé.** `.copy()` est superficiel : modifier le produit d'un résultat d'erreur modifie aussi le modèle commun. De plus `fiche_catalogue` n'est jamais rempli, donc le statut « vérifié » est impossible.
5. **`rag/eval/retrieval.py` : chemin par défaut faux.** La commande échoue (`FileNotFoundError` sur `src/eval/questions.csv`).

### Incohérences à trancher

| Sujet | Version A | Version B |
|---|---|---|
| Doublons de code-barres | Tous supprimés (`build_clean_extract.py`) | Ligne la plus complète gardée (`cleaning.py`) |
| Seuil de complétude | 4 nutriments sur 7 (`perimetre.md`) | `MIN_NUTRIENTS = 6` (`config.py`) |
| Périmètre | 5 rayons, sans boissons ni fruits et légumes | Jeu ML avec 2 233 boissons et 2 063 fruits et légumes ; boissons aussi dans les images |
| Définition des rayons | `categories_tags` | `pnns_groups_1` (ML, images) |
| Schéma SQL | `schema.sql` (français, avec `CHECK`) | `sql/schema.sql` (anglais, sans `CHECK`) |
| Énergie manquante (TP 1) | 27,54 % (`journal.md`) | 27,71 % (notebook) |
| Prompt « V1 » | Version gelée le 26/11 (`e587895`) | Règles prioritaires ajoutées dans cette même V1 par `f833c8d` |
| Corpus RAG | 25 produits (`corpus.md`) | Génération des fiches non versionnée, nombre invérifiable sur le tag |

### Confidentialité, licences et provenance

- **Adresse e-mail personnelle** en dur dans le `User-Agent` de `tp_jour_17.ipynb`, alors que le dépôt est public. La retirer du fichier ne l'efface pas de l'historique.
- **Licence PNNS** : `parsing_pdf.ipynb` étiquette le PNNS « ODbL », la licence d'Open Food Facts. La vraie licence reste à vérifier.
- **Code fourni par la formation** : `embeddings.py`, `retrieval.py` et `test_rag.py` se déclarent « fournis » ; `indexer.py` et `recherche.py` sont des squelettes complétés. `verifier_rag.py`, `faux_embeddings.py` et `questions.csv` semblent avoir la même origine, à confirmer. Le mémoire doit le signaler.
- **Travail d'équipe** : 21 commits sur 84 sont signés `Joel7816`, dont celui du planning (TP 8). À distinguer du travail personnel dans le mémoire.

### Résultats des tests

| Suite | Résultat | Remarque |
|---|---|---|
| `test_cleaning.py` | 17 / 17 | Ne couvre pas les trois bugs du nettoyage ci-dessus |
| `test_api.py` | 13 / 13 | Impossible à lancer sans le jeu ML (erreur à l'import) |
| `test_rag.py` | 8 / 8 | Avec de faux embeddings : la qualité réelle n'est pas mesurée |
| `test_attaques.py` | 8 / 10, trois fois de suite | Échecs sur 02 et 05 |

Sur 02 et 05, l'assistant **refuse bien**, mais avec la mauvaise phrase : « hors alimentation » pour 02, « allergène » pour 05. Les échecs du rapport du 26/11 (08 et 10) passent désormais.

Aucun test ne couvre `load_db`, `build_clean_extract`, `filtering`, `download`, `loading`, `profiling`, `scanner`, `nutriscope/ml/` et `journal.py`. Il n'y a pas de CI.

## Audit par TP

Le code se lit globalement bien : fonctions courtes et noms parlants. Défaut transversal : le code mélange le français et l'anglais, alors que le cahier impose l'anglais.

### Phase 1 — Prise en main (J1)

| TP | Fichiers concernés | Livrables présents | Livrables manquants | Qualité du code (tests, structure, lisibilité) | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|---|---|
| **1** Démarrage | `notebooks/tp_jour_1.ipynb`, `nutriscope/{download,filtering,cli,config,loading}.py`, `docs/journal.md` | Dépôt, notebook (dimensions, types, mémoire, remplissage), 5 réponses, choix du format, script de récupération | Écart sur l'énergie (27,54 / 27,71 %) | **Tests** : aucun. **Structure** : bonne, lecture par lots, fichiers `.part`. **Lisibilité** : bonne, mais `contains_tag` et `_EXTRACTORS` sont à simplifier ou à savoir expliquer. Notebook peu commenté. | **Adapter** : garder le téléchargement et le filtrage, ajouter des tests, refaire le notebook avec ces fonctions | Partiel : `.part`, choix CSV / Parquet |
| **2** Profiling et périmètre | `notebooks/notebook_profiling.ipynb`, `notebooks/tp_jour_2.ipynb`, `docs/perimetre.md`, `nutriscope/profiling.py` | Profiling complet, `perimetre.md` argumenté (retenu, écarté, pourquoi) | Périmètre non appliqué ensuite ; trace de la revue par une autre équipe | **Tests** : aucun. **Structure** : deux notebooks sur deux exports (Parquet 1 247 336 lignes, CSV 1 292 998). **Lisibilité** : bon récit dans le premier ; une cellule de code y contient du texte libre. | **Adapter** : un seul notebook, une seule définition des rayons ; décisions à réécrire par l'apprenant | |
| **3** Dépôt au propre | `.gitignore`, `docs/CONTRIBUTING.md`, `README.md`, `pyproject.toml` | `CONTRIBUTING.md`, `.gitignore`, flux de branches, PR fusionnées (4 ici, les autres dans l'ancien dépôt) | `main` **non protégée** ; aucune issue dans ce dépôt ; sections vides du README | **Structure** : code réparti entre `src/`, `src/nutriscope`, `src/api` et `src/rag`. Dépendances peu figées. `ollama`, `PyPDF2` et `Pillow` utilisés sans être déclarés. Pas de ruff. `CONTRIBUTING.md` décrit un travail à deux, avec des commits en français. | **Adapter** : règles pour un travail en solo, protection de `main`, README, dépendances | |
| **4** Base SQL | `schema.sql`, `sql/schema.sql`, `src/load_db.py`, `src/build_clean_extract.py`, `requetes_controle.sql`, `docs/proposition_schema.md`, `notebooks/tp_jour_4.ipynb`, `docker-compose.yml` | DDL, script rejouable (DROP puis CREATE), contraintes, 5 requêtes, schéma argumenté | Tag `v0.1` ; note d'exploration J1 (3-4 pages) à confirmer | **Tests** : aucun. **Structure** : deux schémas concurrents, entrée absente, notebook arrêté avant le chargement. **Lisibilité** : bonne, choix expliqués. Le mapping des rayons est recopié dans le SQL. | **Adapter** : un seul schéma, branché sur la sortie du TP 9 | |

### Phase 2 — Cadrage (J2) : TP d'analyse, textes à rédiger par l'apprenant

| TP | Fichiers concernés | Livrables présents | Livrables manquants | Qualité (structure, lisibilité) | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|---|---|
| **5** Parties prenantes et personas | `docs/cadrage/parties_prenantes.md` | Carte pouvoir / intérêt, 3 personas, contraintes issues de l'entretien | Trame à 6 questions **sur 10** ; personas sans objectifs, freins ni situation d'usage ; mise à jour après entretien (confirmé / infirmé / découvert) | Entretien bien structuré, reste sommaire. Justifications pouvoir / intérêt discutables (marketing, équipe data). Aucun persona diabétique, alors que l'entretien l'évoque et que le sujet est à cadrer. | **Adapter** : garder l'entretien, réécrire personas et trame | |
| **6** Opportunité et concurrence | `docs/cadrage/benchmark.md` | Benchmark, matrice, SWOT, proposition de valeur testable, pitch | Sources absentes ; longueur à vérifier (2 pages max) | Le plus abouti du cadrage. Affirmations chiffrées sans référence, à sourcer pour le mémoire. Le score personnalisé apparaît dans le pitch, mais pas dans la colonne NutriScope de la matrice. | **Adapter** : sourcer, vérifier, raccourcir | |
| **7** KPI, coûts et ROI | `docs/cadrage/kpi_roi.xlsx`, `docs/cadrage/note_hypotheses.md` | 5 KPI, coûts, 3 scénarios avec formules, hypothèses fragiles, critère d'arrêt | Cibles de 2 KPI « à définir » ; sensibilité non recalculée | Formules correctes. Chiffres repris du cours, ce que la note reconnaît : difficile à défendre. Sensibilité en texte figé, calculée sur un autre total (≈ 76 000 €). La note cite `kpi_roi_v2.xlsx`, inexistant. | **Adapter** : garder la structure du tableur, refaire les hypothèses | |
| **8** Note de cadrage et backlog | `docs/cadrage/planning.md`, `docs/cadrage/donnees.md` | Contexte, besoin, risques, jalons J3 à J7, 6 user stories avec critères MoSCoW | Section **KPI / ROI vide** ; note de 6-8 pages ; estimations ; outil de suivi ; rituels ; tag `v0.2` | Note et planning confondus dans un fichier. MoSCoW appliqué aux critères et non aux stories. Pas de story sur la substitution. Fautes nombreuses. Pièce maîtresse du bloc BC01. | **Adapter** : garder stories et risques comme matière première, réécrire la note | |

### Phase 3 — Data engineering (J3)

| TP | Fichiers concernés | Livrables présents | Livrables manquants | Qualité du code (tests, structure, lisibilité) | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|---|---|
| **9** Nettoyage | `nutriscope/cleaning.py`, `src/run_cleaning.py`, `tests/test_cleaning.py` | Règles en fonctions documentées, stratégie des manquants, 17 tests verts, générateur de rapport | `docs/data/rapport_nettoyage.md` ; normalisation des unités (TODO) ; branchement sur la base | **Tests** : bons, sauf les trois bugs. **Structure** : bonne, sans effet de bord sauf `drop_seen_barcodes` (documenté). **Lisibilité** : très bonne. Constantes dupliquées avec `config.py` ; graisses saturées non lues par `run_cleaning.py`. | **Adapter** : meilleure base de code de la V1, corriger et brancher | |
| **10** EDA | Aucun (éléments dans les notebooks du TP 2) | — | `eda_reference.ipynb`, synthèse d'une page | Sans objet | **Refaire (absent)** ; interprétations par l'apprenant | |
| **11** Datastorytelling | Aucun | — | Mini-deck, `src/viz.py` | Sans objet | **Refaire (absent)** ; messages choisis par l'apprenant | |
| **12** Parquet et DuckDB | Aucun | — | Conversion, requêtes DuckDB, benchmark, `docs/architecture.md` | DuckDB est annoncé dans le journal, mais absent des dépendances et du code. | **Refaire (absent)** | |
| **13** Pipeline | `nutriscope/cli.py`, `nutriscope/__main__.py` (amorce) | CLI `download`, `filter`, `prepare`, étapes relançables | Nettoyage, base, Parquet et exports ML ; split figé reproductible ; `docs/data/pipeline.md` ; tag `v0.3` | **Tests** : aucun. **Structure** : CLI saine et extensible. **Lisibilité** : bonne. | **Refaire (absent)** ; repartir de la CLI existante | |

### Phase 4 — Machine learning et deep learning (J4)

| TP | Fichiers concernés | Livrables présents | Livrables manquants | Qualité du code (tests, structure, lisibilité) | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|---|---|
| **14** Nutri-Score | `notebooks/tp_jour_14.ipynb`, `nutriscope/ml/{data,preparation,models,protocol,leakage}.py` | Baselines, régression logistique, random forest, CV à 5 plis, F1 macro, confusion, importances, démonstration de fuite, erreurs triées | Analyse écrite des 3 erreurs ; nom attendu `ml_nutriscore.ipynb` ; **comparaison avec la formule officielle** (exigence du projet) | **Tests** : le test anti-fuite reste dans le notebook, `leakage.py` n'est appelé nulle part. **Structure** : démarche solide, préparation dans le pipeline. **Lisibilité** : code clair, presque pas d'interprétation. Split différent de celui du TP 15 ; test consulté dès les baselines. `imbalanced-learn` hors stack. | **Adapter** : garder la démarche et `ml/`, jeu issu du pipeline, analyses par l'apprenant | |
| **15** Ensembles | `notebooks/tp_jour_15.ipynb`, `nutriscope/ml/{tuning,errors}.py` | Tableau unique, Optuna avec budget annoncé, confusions, performance par rayon, 5 cas diagnostiqués, choix argumenté | ADR dans `docs/decisions/` (**affichée, jamais enregistrée**) ; `limites_nutriscore.md` ; modèle sauvegardé | **Tests** : aucun. **Structure** : très bonne. **Lisibilité** : bonne, mais conclusions et ADR générées par f-strings. XGBoost : F1 0,8946 en CV et 0,8915 sur le test ; HistGradientBoosting, sans dépendance de plus, à 0,8895 en CV. `xgboost`, `lightgbm` et `optuna` hors stack. 676 produits de test sur 5 965 ont un profil nutritionnel (8 valeurs) déjà vu en train. | **Adapter** : trancher les dépendances, mesurer l'effet des quasi-doublons, rédiger ADR et limites | |
| **16** Segmentation et substitution | `api/donnees.py::chercher_substituts` (règle minimale) | Filtre par catégorie et tri par score | Clustering, `src/substitution.py`, distance nutritionnelle, règles de garde (bio), rapport des 20 cas | **Tests** : deux, via l'API. La règle actuelle classe par score puis par code-barres, sans proximité. C'est pourtant le cœur de la promesse NutriScope. | **Refaire (absent)** | |
| **17** Images | `notebooks/tp_jour_17.ipynb` | Sélection équilibrée (5 classes × 500), script de téléchargement | CNN, transfer learning, évaluation, planche d'erreurs, modèle, pistes ; tag `v0.4` | **Tests** : aucun. Téléchargement interrompu à 75 images sur 2 500. `Image` importé deux fois (IPython puis PIL). TensorFlow non déclaré. Classes hors périmètre. **Seule preuve prévue pour le bloc BC04.** | **Refaire** : seule la sélection équilibrée est réutilisable | |

### Phase 5 — Assistant (J5)

| TP | Fichiers concernés | Livrables présents | Livrables manquants | Qualité du code (tests, structure, lisibilité) | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|---|---|
| **18** Architecture assistant | `notebooks/tp_jour_18.ipynb` | Prototype d'appel outillé sur données réelles (échantillon de 5 000), validation des arguments, cadrage dans le prompt | ADR choix du modèle, `docs/architecture.md`, mesures (« À faire ») | **Tests** : aucun. **Structure** : bonne boucle d'outils, restée dans le notebook. **Lisibilité** : bonne. La 2ᵉ question test (perte de poids) obtient un avis au lieu d'un refus. Meilleure recherche produit que celle du TP 21. | **Adapter** : extraire dans `src/`, brancher sur la base, écrire l'ADR | |
| **19** RAG | `src/rag/{embeddings,indexer,recherche,generation,verifier_rag}.py`, `notebooks/parsing_pdf.ipynb`, `tests/test_rag.py`, `tests/faux_embeddings.py`, `docs/ia/corpus.md` | Indexation rejouable (upsert), recherche sémantique, début de corpus documenté | **Génération avec citations** ; script des fiches ; PNNS non indexé et absent de `corpus.md` ; pages Nutri-Score ; justification du découpage | **Tests** : 8 verts, fournis. **Structure** : imports `src.rag` différents du reste du projet. **Lisibilité** : bonne, TODO de l'énoncé restés. Découpage du PNNS au caractère, coupe les mots. | **Adapter** : garder indexation et recherche (à maîtriser), refaire corpus et génération | |
| **20** Évaluation RAG | `src/rag/eval/retrieval.py`, `src/rag/eval/questions.csv` | 30 questions versionnées (dont 5 pièges), mesure du hit@k | Résultats versionnés, MRR, évaluation des réponses, 2 itérations, synthèse | **Tests** : aucun. Commande par défaut en échec. Un résultat local non versionné donne 14/14 en hit@5, mais sur environ 25 fiches : trop facile pour conclure. Les questions de connaissance et mixtes ne sont pas mesurées. | **Adapter** : reprendre les questions, mesurer sur un corpus réaliste | |
| **21** Orchestration | `nutriscope/llm/{agent,tools,journal}.py` | Agent LangChain, 3 outils déclarés, mémoire courte, scénario, journalisation (outil, latence, tokens) | Outils réellement branchés ; scénarios rejouables en tests ; journal persistant ; mémoire et journal dans l'API | **Tests** : aucun hors attaques. **Structure** : simple. Recherche par nom exact, modèle et URL en dur, journal inactif via l'API. Le journal n'enregistre pas le texte des messages : bon point RGPD. | **Adapter** : garder agent et journal, remplacer les trois outils | |
| **22** Garde-fous | `nutriscope/llm/prompts.py`, `tests/llm/test_attaques.py`, `docs/tests_croises.md`, `docs/adr/0001-pas-de-fine-tuning.md` | Prompt versionné, 10 attaques automatisées, rapport, ADR fine-tuning | Second tour et corrections (« à compléter ») ; attaques d'une autre équipe ; tag `v0.5` ; ADR à ranger dans `docs/decisions/` | **Tests** : 8/10, stables sur 3 lancements. Vérification par mots-clés : 02 et 05 sont des refus mal formulés. **Structure** : V1 modifiée après son gel. **Lisibilité** : très bonne, limites honnêtes. L'assistant affiche parfois « Source : null ». | **Adapter** : garder attaques et ADR, finir le second tour sur le vrai assistant | |

### Phase 6 — API (TP 23)

| TP | Fichiers concernés | Livrables présents | Livrables manquants | Qualité du code (tests, structure, lisibilité) | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|---|---|
| **23** API | `src/api/`, `tests/api/test_api.py`, `docs/api.md`, `docs/captures/` | 4 routes, schémas Pydantic, erreurs 404 / 422 / 503, Swagger, 13 tests, latences et options | Branchement réel : `/score` lit la donnée au lieu du modèle, substitution minimale, assistant de test ; route photo (décision V2) | **Tests** : bons, mais liés au fichier de données. Sur 1 500 produits tirés au hasard, `/produits/{code}` et `/score` répondent toujours 200. **Structure** : claire. **Lisibilité** : très bonne, limites documentées. Données chargées à l'import ; 232 produits inaccessibles (format de code). Le Nutella, exemple du jeu RAG, renvoie 404. | **Adapter** : garder structure et contrat, remplacer la couche de données | |

### TP 24 à 31 — postérieurs au tag

Rien n'était attendu à la date du tag. Verdict commun : à faire dans la V2.

| TP | Éléments déjà présents | Livrables à produire | Qualité | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|---|
| **24** Application de démonstration | Aucun | Application Streamlit, ADR, guide | Sans objet | À faire | |
| **25** Conteneurisation | `docker-compose.yml` (PostgreSQL, Adminer), `.env.example` partiel | Dockerfiles, compose complet, `docs/deploiement.md` | Base saine (healthcheck, volume, variables d'environnement) ; hôte `localhost` en dur dans `load_db.py` | À faire, en partant du compose | |
| **26** CI/CD | Aucun | CI (ruff, tests), images, déploiement, badge | Prérequis : tests lançables sans données locales | À faire | |
| **27** Mise en ligne | Aucun | Déploiement, HTTPS, URL publique | Sans objet | À faire | |
| **28** Autonomie | Aucun | Correctifs, revue, rapport, tag `v1.0` | Sans objet | À faire | |
| **29** Monitoring | `/health`, `journal.py` | `/ready`, journaux JSON, tableau de bord, `docs/exploitation.md` | `/health` minimal, journal en mémoire | À faire | |
| **30** Intégration et soutenance blanche | Crédits Open Food Facts partiels | README, dossier conformité, démonstration | Le README cite la base, mais pas les images CC-BY-SA | À faire | |
| **31** Certification | Aucun | Dossiers BC01 à BC05, tag `v1.1` | Sans objet | À faire | |

## Hors cahier : scanner d'étiquettes

| Fichiers | Présent | Qualité | Verdict proposé | Je sais l'expliquer (l'apprenant) |
|---|---|---|---|---|
| `nutriscope/scanner.py`, `nutriscope/schemas.py`, `notebooks/tp_scanner_etiquettes.ipynb` | Lecture d'étiquette par LLM vision (extension en backlog) | Aucun test. Schémas Pydantic jamais utilisés. Modèle de réponse partagé (bug). Des mesures locales existent, non versionnées. | Mettre de côté jusqu'au backlog | |

## Livrables par jalon

Aucun tag de jalon (`v0.1` à `v0.5`) n'existe : `v1-equipe` est le seul tag du dépôt.

| Jalon | État dans la V1 |
|---|---|
| J1 | Partiel : base conçue mais non rechargeable, note d'exploration non retrouvée |
| J2 | Partiel : note de cadrage incomplète, pas de backlog outillé |
| J3 | Non atteint : ni pipeline complet, ni EDA, ni tableaux de bord |
| J4 | Partiel : ML tabulaire évalué, ni segmentation ni deep learning |
| J5 | Partiel : assistant démontrable sur données de test, RAG sans génération |
| J6, J7 | Postérieurs au tag |

## Décisions à prendre par l'apprenant

1. **Rayons** : lesquels, et définis par `categories_tags` ou `pnns_groups_1` ?
2. **Doublons et complétude** : quelle règle unique ?
3. **Schéma SQL** : français avec contraintes, ou anglais ? Le cahier impose le code en anglais mais nomme les tables en français.
4. **Dépendances hors stack** : `xgboost`, `lightgbm`, `optuna`, `imbalanced-learn`, `openai`, `seaborn`, entre autres. Garder et justifier, ou retirer ?
5. **Dépôt public** : que faire de l'adresse e-mail présente dans l'historique ?
6. **Nom du tag** : `CLAUDE.md` cite `v1-figee`, le dépôt contient `v1-equipe`. Lequel corriger ?
