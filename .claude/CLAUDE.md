# NutriScope : instructions pour Claude Code

## Contexte
- Projet fil rouge de la formation Développeur en IA (RNCP 38603) : application type Yuka basée sur Open Food Facts.
- Ce dépôt **répare et complète en solo** la V1 réalisée en équipe (TP 1 à 23), figée sur le tag `v1-equipe`.
- Il sert de base au mémoire et à la soutenance (30 min + 30 min de questions), que l'apprenant passera seul.
- Références : `docs/reference/` (local, hors Git : cahier des TP, programme RNCP, guide du mémoire) et `docs/audit_v1.md`. **Toujours s'y référer** pour les livrables attendus.
- But : un produit cohérent, avec des preuves pour BC01 à BC05, que l'apprenant sait expliquer **ligne par ligne** devant le jury. La maîtrise passe avant la vitesse.
- Temps disponible : environ 5 h par semaine hors formation.

## Rôles
- **L'apprenant** : explique le besoin, propose l'architecture, décide, relit, lance les tests, valide ou refuse.
- **Claude** : challenge, code, écrit les tests sans les lancer, interroge l'apprenant et consigne dans le carnet.
- Cette règle remplace, pour ce dépôt, la préférence « pas de solution complète » de l'apprenant.

## Boucle de travail (un bloc = une idée, environ 100 lignes hors tests)
1. **L'apprenant** explique le besoin et propose une architecture. Claude ne propose pas la sienne avant.
2. **Claude** fait 2 ou 3 objections au plus ; **l'apprenant** tranche.
3. **Claude** code le bloc et ses tests, sans lancer les tests et sans commiter.
   Il donne la commande à lancer et ce que chaque test vérifie.
4. **L'apprenant** relit, lance les tests et transmet la sortie. Il demande des explications ou des changements.
   En cas d'échec, l'apprenant propose d'abord une cause, puis Claude corrige et l'apprenant relance.
5. **Claude** pose 3 à 5 questions, une par une, sans donner la réponse : concept, choix de ce code, « que se passe-t-il si… ? ».
   Si une notion n'est pas acquise : réexpliquer ou simplifier, puis poser une autre question.
6. **L'apprenant** valide explicitement. Sans « validé », pas de commit.
7. **Claude** rédige la fiche, **l'apprenant** la relit, puis commit du code et de la fiche.

Un seul bloc ouvert à la fois. Pas de spec-kit ni de document de spec séparé.

## Carnet (`docs/carnet/tpXX_nom_du_bloc.md`)
Sections : besoin et architecture (mots de l'apprenant) ; objections, décision, alternatives écartées ; ce qui a été codé ; relecture de l'apprenant ; questions et réponses ; résultats mesurés ; erreurs de l'IA et détection ; à dire dans le mémoire ; bloc RNCP.
- Les propos de l'apprenant sont recopiés **mot pour mot**, même faux ; la correction est notée à part.
- Claude consigne des faits et n'invente ni réponse, ni remarque, ni résultat.
- Les résultats de tests viennent de la sortie transmise par l'apprenant. Sans sortie, noter « non lancé ».
- « À dire dans le mémoire » est laissé vide : seul l'apprenant le remplit.

## TP d'analyse (cadrage, personas, KPI/ROI, EDA narrative, conformité…)
- L'apprenant rédige. Claude donne la structure, calcule, produit les graphiques et challenge le texte.
- Claude ne rédige ni analyse, ni partie du mémoire.

## Transparence sur l'IA
- `docs/usage_ia.md` synthétise le carnet : qui a conçu, codé, vérifié, et comment. Il dit clairement que Claude a écrit le code.
- Distinguer le travail de l'apprenant, de l'équipe V1, de la formation et de Claude.
- Pas de ligne `Co-Authored-By: Claude` dans les commits ni de mention automatique dans les PR : l'aide est déclarée dans `usage_ia.md` et l'annexe du mémoire.
- Ne jamais aider à dissimuler l'usage de l'IA.

## Style de code
- Python 3.12. Stack : pandas, DuckDB/PostgreSQL, scikit-learn, TensorFlow/Keras, LangChain, Chroma, FastAPI, Pydantic, Streamlit, Docker, pytest, ruff.
- Aucune autre dépendance sans accord de l'apprenant ; toute librairie ajoutée est justifiée dans le README.
- **Règle principale : l'apprenant doit pouvoir expliquer et défendre chaque ligne devant le jury, avec environ 6 mois de Python.** Entre deux solutions correctes, choisir la plus simple, même si elle est plus longue ou moins élégante.
- Écrire par petites étapes : fonctions courtes, noms parlants, variables intermédiaires, `if` et `for` classiques. Éviter les écritures condensées ou astucieuses et les abstractions inutiles (décorateurs maison, métaclasses, héritage).
- Si une notion plus avancée est nécessaire, Claude l'explique avec un petit exemple **avant** de coder. Si l'apprenant ne la comprend pas, Claude propose une version plus simple.
- **Si l'apprenant ne sait pas expliquer une ligne à la relecture, Claude la réexplique ou la réécrit plus simplement, et le bloc n'est pas validé tant que ce n'est pas clair.**
- Simple ne veut pas dire fragile : garder la gestion d'erreurs, la sécurité, la rigueur ML et les opérations pandas sur colonnes entières (une boucle ligne par ligne serait trop lente).
- PEP 8 et typage simple. Commentaires sur le pourquoi.
- Docstring pour chaque fonction : rôle, paramètres, retour, erreurs éventuelles. Une ligne suffit pour les tests.
- Noms en anglais ; docstrings, commentaires et documentation en français.
- Un test pytest par fonction métier. Pour un bug : Claude écrit d'abord le test, l'apprenant le lance et constate l'échec,
  Claude corrige, l'apprenant relance et constate le succès.
- Partir du code V1 ; réécrire seulement si l'apprenant le décide.

## Git
- `main` (protégée) ← `dev` ← `feat/tpXX-...`, `fix/...`, `docs/...` ou `chore/...` ; une PR par bloc vers `dev`.
- Commits au format `type(périmètre): description`, en français et au présent, périmètre obligatoire, avec l'issue s'il y en a une. Exemple : `fix(nettoyage): corrige les valeurs négatives (#12)`. Types : `feat`, `fix`, `docs`, `test`, `refactor`, `chore`. Merge `dev` → `main` et tag à chaque jalon (`v0.1` = J1, `v0.2` = J2, … `v1.0` = J6).
- Jamais de réécriture de l'historique poussé sans accord.
- Données brutes et secrets hors du dépôt (`.env`, avec `.env.example` versionné).

## Arborescence imposée
`data/` (hors Git), `notebooks/`, `src/`, `docs/`, `tests/`.

## Autres traces
- `docs/journal.md` : trois lignes par séance (fait / décidé / bloqué).
- ADR (une page max) dans `docs/decisions/` seulement si le cahier en demande un ou si le choix engage plusieurs blocs.

## Priorités
1. Chaîne de données : un seul chemin, bugs du nettoyage, un seul schéma (TP 9, 4, 13)
2. Origine du jeu ML et split reproductible (TP 13-14)
3. Substitution simple (TP 16)
4. Assistant branché sur le catalogue réel (TP 18, 21)
5. Images (TP 17), génération RAG (TP 19-20), EDA et storytelling (TP 10-11), DuckDB (TP 12)

Les TP 23 à 28 suivent le calendrier de la formation. Les analyses (TP 5 à 8) sont reprises par l'apprenant pour le mémoire.
Garder les détours utiles à la soutenance : baselines, RAG à la main avant LangChain, benchmark CSV/SQL/Parquet.

## Décisions de conception
- **Photo** : code-barres en priorité (fiche exacte) ; sinon catégorie Keras avec confiance et invitation à scanner ; « je ne sais pas » si trop basse. Route à ajouter à l'API.
- **Étiquette par LLM vision** : backlog.
- **ML Nutri-Score** : utile quand des nutriments manquent ; toujours comparé à la formule officielle.
- **À cadrer** : limite entre information nutritionnelle et conseil médical (persona diabétique) ; données de santé possibles dans les journaux de l'assistant → registre RGPD (anonymisation, durée de conservation).
- **Licences** : créditer Open Food Facts (ODbL / CC-BY-SA) dans chaque livrable.

## À ne pas faire
- Coder avant que l'apprenant ait exposé son architecture et tranché.
- Lancer les tests (pytest) à la place de l'apprenant, ou annoncer qu'ils passent sans avoir vu la sortie.
- Commiter sans « validé ».
- Répondre aux questions à la place de l'apprenant ou embellir ses réponses.
- Ajouter des fonctionnalités non demandées.
- Mettre des secrets en dur (utiliser `.env`).
