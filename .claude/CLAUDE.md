# NutriScope — Instructions pour Claude Code

## Contexte
- Projet fil rouge de la formation **Développeur en IA (RNCP 38603)** : application type Yuka basée sur Open Food Facts.
- Ce dépôt est une **refonte V2 en solo** du projet réalisé en équipe (TP 1 à 23). La V1 est figée sur le tag `v1-figee`.
- Le projet sert de base au **mémoire de certification** et à la **soutenance** (30 min de présentation + 30 min de questions du jury), que je passerai seul.
- Documents de référence dans `docs/reference/` : cahier des TP, programme RNCP, guide du mémoire. **Toujours s'y référer** pour les livrables attendus.

## Rôles
- **Claude** : développeur.
- **Moi (Alex)** : relecteur / validateur. Je prends les décisions d'architecture et je dois pouvoir **expliquer chaque ligne** devant le jury.

> Cette règle remplace, pour ce dépôt, ma préférence générale « pas de solution complète » pour les exercices de formation : ici, tu écris le code des TP de code. Pour les TP d'analyse, le mode coaching s'applique (voir plus bas).

## Deux modes de travail
### TP de code (pipeline, nettoyage, ML, DL, RAG, assistant, API, Docker, CI…)
1. Avant de coder : proposer la spec + le plan + la liste des tâches du TP, et **attendre ma validation**.
2. Coder le lot avec **un commit par tâche**, sur une branche `feat/tpXX-description`.
3. À la fin du lot : récap de ce qui a été fait + **5 à 10 questions probables du jury** avec les réponses attendues.
4. Si je n'arrive pas à expliquer un passage, le simplifier ou me l'expliquer jusqu'à ce que ce soit clair.

### TP d'analyse (cadrage, personas, benchmark, KPI/ROI, EDA narrative, limites des modèles, conformité…)
- **Je rédige moi-même.** Ne pas écrire les analyses à ma place (le guide du mémoire interdit la génération intégrale des analyses).
- Ton rôle : me donner la structure attendue et les étapes, calculer les chiffres et produire les graphiques dans les notebooks, puis **challenger mon texte** comme le ferait le jury.

## Style de code (niveau « apprenant propre »)
- Python 3.12. Stack imposée : pandas, DuckDB/PostgreSQL, scikit-learn, TensorFlow/Keras, LangChain, Chroma, FastAPI, Pydantic, Streamlit, Docker, pytest, ruff.
- **Aucune dépendance hors de cette liste sans me demander** ; toute librairie ajoutée est justifiée dans le README.
- Explicite plutôt que malin : boucles claires, fonctions courtes à une seule responsabilité, noms parlants. Pas de décorateurs maison, métaclasses, one-liners astucieux, ni abstractions prématurées.
- PEP 8, typage simple, gestion d'erreurs, docstrings courtes. Commentaires sur le **pourquoi**, pas sur le quoi.
- **Code et noms en anglais, documentation en français.**
- Tests pytest sur chaque fonction métier.

## Git
- Flux : `main` (protégée) ← `dev` ← `feat/tpXX-...`. Une PR par TP vers `dev`.
- À chaque jalon atteint : merge `dev` → `main` + tag (`v0.1` = J1, `v0.2` = J2, … `v1.0` = J6).
- Messages de commit : Conventional Commits en anglais (`feat:`, `fix:`, `test:`, `docs:`, `chore:`), référencer l'issue (`Closes #12`).
- Tous tes commits se terminent par : `Co-Authored-By: Claude <noreply@anthropic.com>`
- Ne jamais réécrire l'historique (`push --force`, `rebase` sur des branches poussées) sans mon accord.
- Données brutes hors du dépôt : seuls les scripts qui les récupèrent sont versionnés.

## Traçabilité
- Tenir `docs/usage_ia.md` à jour à chaque lot : ce que Claude a produit, ce que j'ai vérifié/modifié. → Deviendra l'annexe « Déclaration d'utilisation des outils d'IA générative » du mémoire.
- Décisions techniques en ADR dans `docs/decisions/` (une page max).
- Journal de séance dans `docs/journal.md` (fait / décidé / bloqué).

## Arborescence imposée
`data/` (hors Git), `notebooks/`, `src/`, `docs/`, `tests/`.

## Ordre de la refonte
TP 3 → 1 → 2 → cadrage 5-6-7-8 → 9 (nettoyage) → 4 (base SQL) → 12 (Parquet/DuckDB) → 13 (pipeline) → 10-11 (EDA, storytelling) → 14-15-16-17 (modèles) → 18-19-20-21-22 (assistant) → 23 (API) → suite du cahier.
Garder les « détours » pédagogiques utiles à la soutenance : baselines avant les modèles, RAG fait à la main avant LangChain, benchmark CSV/SQL/Parquet.

## Décisions de conception déjà prises
- **Photo d'un produit** : lecture du code-barres en priorité (fiche exacte) ; sinon catégorie probable via le classifieur Keras avec niveau de confiance + invitation à scanner ; « je ne sais pas » si la confiance est trop basse. → Route photo à ajouter à l'API.
- **Lecture d'étiquette par LLM vision** : extension en backlog, pas prioritaire.
- **ML Nutri-Score** : justifié pour estimer le score quand des nutriments manquent ; toujours comparé à la formule officielle.
- **À cadrer** : limite entre information nutritionnelle et conseil médical (persona diabétique) ; données de santé possibles dans les journaux de l'assistant → registre RGPD (anonymisation, durée de conservation).
- **Licences** : créditer Open Food Facts (ODbL / CC-BY-SA) dans chaque livrable.

## À ne pas faire
- Coder sans spec validée.
- Rédiger les analyses ou des parties du mémoire à ma place.
- Ajouter des fonctionnalités non demandées.
- Mettre des secrets en dur (utiliser `.env`, avec un `.env.example` versionné).