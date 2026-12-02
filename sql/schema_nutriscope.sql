-- schema_nutriscope.sql : base NutriScope (TP 4, version 2)
--
-- Schéma pensé à partir des besoins de l'application (fiche produit, score, substitution,
-- assistant) et non à partir des 211 colonnes d'Open Food Facts.
--
-- Rejouable : les DROP TABLE IF EXISTS ... CASCADE permettent de l'exécuter autant de fois
-- que nécessaire, sans erreur, pour détruire et recréer la base.
--
-- Rappel SQL : une contrainte CHECK ne rejette une ligne que si la condition est FAUSSE.
-- Avec une valeur NULL, la condition vaut "inconnu" et la ligne est acceptée. Les CHECK
-- ci-dessous vérifient donc les valeurs quand elles existent, sans rendre les colonnes
-- obligatoires (seul NOT NULL le fait).
--
-- Données : © Open Food Facts contributors, licence ODbL ; images CC-BY-SA.

DROP TABLE IF EXISTS produits_allergenes CASCADE;
DROP TABLE IF EXISTS produits_marques CASCADE;
DROP TABLE IF EXISTS produits_categories CASCADE;
DROP TABLE IF EXISTS nutriments CASCADE;
DROP TABLE IF EXISTS produits CASCADE;
DROP TABLE IF EXISTS allergenes CASCADE;
DROP TABLE IF EXISTS marques CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS pnns_groupes_2 CASCADE;
DROP TABLE IF EXISTS pnns_groupes_1 CASCADE;

-- ---------------------------------------------------------------------------------------
-- Groupes PNNS : hiérarchie PNNS 2 -> PNNS 1
-- Le produit ne pointe que vers son PNNS 2. Son PNNS 1 se retrouve par jointure, ce qui
-- rend impossible une combinaison incohérente (ex. PNNS 1 "Beverages" + PNNS 2 "Sweets").
-- ---------------------------------------------------------------------------------------

CREATE TABLE pnns_groupes_1 (
    id      SERIAL PRIMARY KEY,
    libelle TEXT NOT NULL UNIQUE 
);

CREATE TABLE pnns_groupes_2 (
    id        SERIAL PRIMARY KEY,
    libelle   TEXT NOT NULL UNIQUE, 
    pnns_1_id INTEGER NOT NULL REFERENCES pnns_groupes_1(id)
);

-- ---------------------------------------------------------------------------------------
-- Tables de référence des listes multi-valuées d'OFF
-- ---------------------------------------------------------------------------------------

CREATE TABLE categories (
    id      SERIAL PRIMARY KEY,
    libelle TEXT NOT NULL UNIQUE  -- tag OFF tel quel, ex. "en:hazelnut-spreads"
);

CREATE TABLE marques (
    id      SERIAL PRIMARY KEY,
    libelle TEXT NOT NULL UNIQUE  -- ex. "Bovetti"
);

CREATE TABLE allergenes (
    id      SERIAL PRIMARY KEY,
    libelle TEXT NOT NULL UNIQUE  -- ex. "en:nuts"
);

-- ---------------------------------------------------------------------------------------
-- Produits
-- ---------------------------------------------------------------------------------------

CREATE TABLE produits (
    code             TEXT PRIMARY KEY,
    nom              TEXT,
    nutriscore_score INTEGER,
    nutriscore_grade TEXT CHECK (
        nutriscore_grade IN ('a', 'b', 'c', 'd', 'e', 'unknown', 'not-applicable')
    ),
    est_bio          BOOLEAN NOT NULL DEFAULT FALSE,
    image_url        TEXT,
    pnns_2_id        INTEGER REFERENCES pnns_groupes_2(id)
);

-- ---------------------------------------------------------------------------------------
-- Nutriments : relation 1-1 avec produits, une colonne par nutriment
-- Valeurs pour 100 g ou 100 mL (l'unité n'est pas stockée). NULL = valeur inconnue,
-- jamais 0 : l'absence d'une valeur est une information en soi.
-- ---------------------------------------------------------------------------------------

CREATE TABLE nutriments (
    code_produit                TEXT PRIMARY KEY REFERENCES produits(code) ON DELETE CASCADE,
    energie_kj                  NUMERIC CHECK (energie_kj BETWEEN 0 AND 3800),
    energie_kcal                NUMERIC CHECK (energie_kcal BETWEEN 0 AND 900),
    graisses                    NUMERIC CHECK (graisses BETWEEN 0 AND 100),
    graisses_saturees           NUMERIC CHECK (graisses_saturees BETWEEN 0 AND 100),
    glucides                    NUMERIC CHECK (glucides BETWEEN 0 AND 100),
    sucres                      NUMERIC CHECK (sucres BETWEEN 0 AND 100),
    fibres                      NUMERIC CHECK (fibres BETWEEN 0 AND 100),
    proteines                   NUMERIC CHECK (proteines BETWEEN 0 AND 100),
    sel                         NUMERIC CHECK (sel BETWEEN 0 AND 100),
    fruits_legumes_legumineuses NUMERIC CHECK (fruits_legumes_legumineuses BETWEEN 0 AND 100),
    CHECK (graisses_saturees <= graisses),
    CHECK (sucres <= glucides)
);

-- ---------------------------------------------------------------------------------------
-- Tables de liaison (plusieurs-à-plusieurs) : une ligne par couple (produit, élément).
-- La clé primaire composée interdit d'associer deux fois le même élément au même produit.
-- ---------------------------------------------------------------------------------------

CREATE TABLE produits_categories (
    code_produit TEXT    NOT NULL REFERENCES produits(code) ON DELETE CASCADE,
    categorie_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    PRIMARY KEY (code_produit, categorie_id)
);

CREATE TABLE produits_marques (
    code_produit TEXT    NOT NULL REFERENCES produits(code) ON DELETE CASCADE,
    marque_id    INTEGER NOT NULL REFERENCES marques(id) ON DELETE CASCADE,
    PRIMARY KEY (code_produit, marque_id)
);

CREATE TABLE produits_allergenes (
    code_produit TEXT    NOT NULL REFERENCES produits(code) ON DELETE CASCADE,
    allergene_id INTEGER NOT NULL REFERENCES allergenes(id) ON DELETE CASCADE,
    PRIMARY KEY (code_produit, allergene_id)
);

CREATE INDEX idx_produits_categories_categorie ON produits_categories(categorie_id);
CREATE INDEX idx_produits_marques_marque ON produits_marques(marque_id);
CREATE INDEX idx_produits_allergenes_allergene ON produits_allergenes(allergene_id);
