-- requetes_controle_duckdb.sql : les cinq requêtes de contrôle du TP 4, rejouées en DuckDB (TP 12)
--
-- Elles lisent directement le Parquet partitionné (data/parquet/rayon=...), sans base.
-- Lancement : python -m nutriscope control
-- La commande crée d'abord la vue produits, qui lit tous les fichiers Parquet.
--
-- Différence avec PostgreSQL : le Parquet est une seule table « à plat ». Marques et
-- catégories y sont des listes de texte ("Carrefour, Reflets de France"). Les deux vues
-- ci-dessous les découpent en une ligne par couple (produit, valeur), comme le faisait
-- split_list dans tables.py pour remplir les tables de liaison de la base.
-- Lecture seule : aucune requête ne modifie les fichiers.
--
-- Données : © Open Food Facts contributors, licence ODbL.


-- ---------------------------------------------------------------------------------------
-- Vues de liaison : l'équivalent de produits_marques et produits_categories.
-- string_split coupe le texte à chaque virgule et renvoie une liste ; UNNEST transforme
-- cette liste en autant de lignes. TRIM retire les espaces au bord, et les valeurs vides
-- sont écartées. DISTINCT retire les couples en double, comme drop_duplicates en pandas.
-- ---------------------------------------------------------------------------------------

CREATE OR REPLACE VIEW produits_marques AS
SELECT DISTINCT code, TRIM(marque) AS marque
FROM (
    SELECT code, UNNEST(string_split(brands, ',')) AS marque
    FROM produits
    WHERE brands IS NOT NULL
) AS decoupe
WHERE TRIM(marque) <> '';

CREATE OR REPLACE VIEW produits_categories AS
SELECT DISTINCT code, TRIM(categorie) AS categorie
FROM (
    SELECT code, UNNEST(string_split(categories_tags, ',')) AS categorie
    FROM produits
    WHERE categories_tags IS NOT NULL
) AS decoupe
WHERE TRIM(categorie) <> '';


-- ---------------------------------------------------------------------------------------
-- 1. Volumétrie : l'équivalent du nombre de lignes de chaque table de la base.
-- Les tables de référence deviennent des comptes de valeurs distinctes.
-- Les produits sans PNNS 1 sont rangés dans rayon='inconnu' : on ne les compte pas comme
-- un groupe PNNS, pour rester comparable à la table pnns_groupes_1.
-- ---------------------------------------------------------------------------------------

SELECT 'pnns_groupes_1' AS nom_table, COUNT(DISTINCT rayon) AS nb_lignes
FROM produits WHERE rayon <> 'inconnu'
UNION ALL
SELECT 'pnns_groupes_2', COUNT(DISTINCT pnns_groups_2) FROM produits
UNION ALL
SELECT 'categories', COUNT(DISTINCT categorie) FROM produits_categories
UNION ALL
SELECT 'marques', COUNT(DISTINCT marque) FROM produits_marques
UNION ALL
SELECT 'produits', COUNT(*) FROM produits
UNION ALL
SELECT 'produits_marques', COUNT(*) FROM produits_marques
UNION ALL
SELECT 'produits_categories', COUNT(*) FROM produits_categories;


-- ---------------------------------------------------------------------------------------
-- 2. Produits sans catégorie : le nombre, puis 10 exemples.
-- Plus besoin de LEFT JOIN : un produit sans catégorie a categories_tags vide (NULL).
-- On garde quand même la vue, pour compter aussi les listes qui ne contiennent que des
-- virgules ou des espaces, comme dans la base.
-- ---------------------------------------------------------------------------------------

SELECT COUNT(*) AS nb_produits_sans_categorie
FROM produits AS p
WHERE p.code NOT IN (SELECT code FROM produits_categories);

SELECT p.code, p.product_name AS nom
FROM produits AS p
WHERE p.code NOT IN (SELECT code FROM produits_categories)
ORDER BY p.code
LIMIT 10;


-- ---------------------------------------------------------------------------------------
-- 3. Top 10 des marques : celles qui ont le plus de produits.
-- ---------------------------------------------------------------------------------------

SELECT marque, COUNT(*) AS nb_produits
FROM produits_marques
GROUP BY marque
ORDER BY nb_produits DESC
LIMIT 10;


-- ---------------------------------------------------------------------------------------
-- 4. Complétude du Nutri-Score par rayon (rayon = groupe PNNS de niveau 2, comme au TP 4).
-- « Complet » = un grade de a à e. 100.0 évite la division entière.
-- Tri par taux croissant : les rayons les moins bien renseignés en premier.
-- ---------------------------------------------------------------------------------------

SELECT
    rayon,
    nb_produits,
    nb_avec_grade,
    ROUND(100.0 * nb_avec_grade / nb_produits, 1) AS pct_complet
FROM (
    SELECT
        COALESCE(pnns_groups_2, '(sans PNNS)') AS rayon,
        COUNT(*) AS nb_produits,
        COUNT(*) FILTER (WHERE nutriscore_grade IN ('a', 'b', 'c', 'd', 'e')) AS nb_avec_grade
    FROM produits
    GROUP BY pnns_groups_2
) AS comptes_par_rayon
ORDER BY pct_complet, nb_produits DESC;


-- ---------------------------------------------------------------------------------------
-- 5. Doublons restants : même nom (minuscules, sans espaces au bord) et même marque,
-- mais codes-barres différents.
-- ---------------------------------------------------------------------------------------

-- 5a. Nombre de groupes de doublons et nombre de produits concernés.
SELECT
    COUNT(*) AS nb_groupes_doublons,
    SUM(nb_codes) AS nb_produits_concernes
FROM (
    SELECT LOWER(TRIM(p.product_name)) AS nom_normalise, pm.marque, COUNT(*) AS nb_codes
    FROM produits AS p
    JOIN produits_marques AS pm ON pm.code = p.code
    GROUP BY LOWER(TRIM(p.product_name)), pm.marque
    HAVING COUNT(*) > 1
) AS doublons;

-- 5b. Les 20 groupes les plus gros, avec la liste de leurs codes.
SELECT
    LOWER(TRIM(p.product_name)) AS nom_normalise,
    pm.marque,
    COUNT(*) AS nb_codes,
    STRING_AGG(p.code, ', ' ORDER BY p.code) AS codes
FROM produits AS p
JOIN produits_marques AS pm ON pm.code = p.code
GROUP BY LOWER(TRIM(p.product_name)), pm.marque
HAVING COUNT(*) > 1
ORDER BY nb_codes DESC, nom_normalise
LIMIT 20;
