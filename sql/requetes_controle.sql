-- requetes_controle.sql : cinq requêtes de contrôle de la base NutriScope (TP 4)
--
-- À lancer après `python -m nutriscope load`, pour vérifier que le chargement est plausible.
-- Lecture seule : aucune requête ne modifie la base.
--
-- Lancement (base dans Docker) :
--   docker exec -i nutriscope_db psql -U nutriscope -d nutriscope < sql/requetes_controle.sql
--
-- Données : © Open Food Facts contributors, licence ODbL.


-- ---------------------------------------------------------------------------------------
-- 1. Volumétrie par table : nombre de lignes de chaque table.
-- Les chiffres doivent correspondre à ceux affichés par la commande load, et ne pas
-- doubler quand on relance le chargement (preuve qu'il est rejouable).
-- ---------------------------------------------------------------------------------------

SELECT 'pnns_groupes_1' AS nom_table, COUNT(*) AS nb_lignes FROM pnns_groupes_1
UNION ALL
SELECT 'pnns_groupes_2', COUNT(*) FROM pnns_groupes_2
UNION ALL
SELECT 'categories', COUNT(*) FROM categories
UNION ALL
SELECT 'marques', COUNT(*) FROM marques
UNION ALL
SELECT 'produits', COUNT(*) FROM produits
UNION ALL
SELECT 'nutriments', COUNT(*) FROM nutriments
UNION ALL
SELECT 'produits_categories', COUNT(*) FROM produits_categories
UNION ALL
SELECT 'produits_marques', COUNT(*) FROM produits_marques;


-- ---------------------------------------------------------------------------------------
-- 2. Produits sans catégorie : le nombre, puis 10 exemples.
-- LEFT JOIN garde tous les produits ; ceux qui n'ont aucune ligne dans produits_categories
-- ressortent avec une colonne pc.code_produit à NULL.
-- ---------------------------------------------------------------------------------------

SELECT COUNT(*) AS nb_produits_sans_categorie
FROM produits AS p
LEFT JOIN produits_categories AS pc ON pc.code_produit = p.code
WHERE pc.code_produit IS NULL;

SELECT p.code, p.nom
FROM produits AS p
LEFT JOIN produits_categories AS pc ON pc.code_produit = p.code
WHERE pc.code_produit IS NULL
ORDER BY p.code
LIMIT 10;


-- ---------------------------------------------------------------------------------------
-- 3. Top 10 des marques : celles qui ont le plus de produits.
-- ---------------------------------------------------------------------------------------

SELECT m.libelle AS marque, COUNT(*) AS nb_produits
FROM marques AS m
JOIN produits_marques AS pm ON pm.marque_id = m.id
GROUP BY m.libelle
ORDER BY nb_produits DESC
LIMIT 10;


-- ---------------------------------------------------------------------------------------
-- 4. Complétude du Nutri-Score par rayon (rayon = groupe PNNS de niveau 2).
-- « Complet » = un grade de a à e. Les valeurs 'unknown' et 'not-applicable' d'OFF
-- comptent comme manquantes, sinon le taux serait surestimé.
-- Les produits sans PNNS forment leur propre ligne, pour ne pas disparaître du bilan.
-- Deux étages : la sous-requête compte, la requête extérieure calcule le pourcentage.
-- 100.0 (et non 100) évite la division entière, qui donnerait 0 pour 45 / 100.
-- Tri par taux croissant : les rayons les moins bien renseignés en premier.
-- ---------------------------------------------------------------------------------------

SELECT
    rayon,
    nb_produits,
    nb_avec_grade,
    ROUND(100.0 * nb_avec_grade / nb_produits, 1) AS pct_complet
FROM (
    SELECT
        COALESCE(g.libelle, '(sans PNNS)') AS rayon,
        COUNT(*) AS nb_produits,
        COUNT(*) FILTER (WHERE p.nutriscore_grade IN ('a', 'b', 'c', 'd', 'e')) AS nb_avec_grade
    FROM produits AS p
    LEFT JOIN pnns_groupes_2 AS g ON g.id = p.pnns_2_id
    GROUP BY g.libelle
) AS comptes_par_rayon
ORDER BY pct_complet, nb_produits DESC;


-- ---------------------------------------------------------------------------------------
-- 5. Doublons restants : même nom et même marque, mais codes-barres différents.
-- Le code-barres est la clé primaire, il ne peut donc pas être en double. En revanche,
-- OFF contient souvent un même produit saisi sous plusieurs codes.
-- Le nom est mis en minuscules et sans espaces au bord, pour que « Nutella » et
-- « nutella  » soient vus comme le même nom.
-- Un produit à plusieurs marques peut apparaître dans plusieurs groupes.
-- ---------------------------------------------------------------------------------------

-- 5a. Nombre de groupes de doublons et nombre de produits concernés.
SELECT
    COUNT(*) AS nb_groupes_doublons,
    SUM(nb_codes) AS nb_produits_concernes
FROM (
    SELECT LOWER(TRIM(p.nom)) AS nom_normalise, pm.marque_id, COUNT(*) AS nb_codes
    FROM produits AS p
    JOIN produits_marques AS pm ON pm.code_produit = p.code
    GROUP BY LOWER(TRIM(p.nom)), pm.marque_id
    HAVING COUNT(*) > 1
) AS doublons;

-- 5b. Les 20 groupes les plus gros, avec la liste de leurs codes.
SELECT
    LOWER(TRIM(p.nom)) AS nom_normalise,
    m.libelle AS marque,
    COUNT(*) AS nb_codes,
    STRING_AGG(p.code, ', ' ORDER BY p.code) AS codes
FROM produits AS p
JOIN produits_marques AS pm ON pm.code_produit = p.code
JOIN marques AS m ON m.id = pm.marque_id
GROUP BY LOWER(TRIM(p.nom)), m.libelle
HAVING COUNT(*) > 1
ORDER BY nb_codes DESC, nom_normalise
LIMIT 20;
