"""Règles de nettoyage des produits Open Food Facts (TP 9).

Chaque fonction reçoit un DataFrame, ne le modifie pas et renvoie un nouveau DataFrame.
Les colonnes de nutriments doivent déjà être des nombres (float).
La fonction clean applique toutes les règles dans le bon ordre.

Données : © Open Food Facts contributors, licence ODbL.
"""

import pandas as pd

KJ_PER_KCAL = 4.184
SALT_PER_SODIUM = 2.5

# Bornes de plausibilité pour 100 g : 900 kcal correspond à de la graisse pure (9 kcal/g)
KCAL_MAX = 900
KJ_MAX = 3800
NUTRIENT_MAX = 100

# Plage du rapport kJ / kcal jugée cohérente (cours 3.2) ; la valeur théorique est 4,184
KJ_KCAL_RATIO_MIN = 3.9
KJ_KCAL_RATIO_MAX = 4.5

# Tolérance pour « sucres <= glucides » et « saturés <= lipides » (arrondis d'étiquette)
SUB_NUTRIENT_TOLERANCE = 0.5

NUTRIENT_COLUMNS = [
    "fat_100g",
    "saturated-fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "fiber_100g",
    "proteins_100g",
    "salt_100g",
    "sodium_100g",
]
# Un produit sans aucune de ces valeurs est hors périmètre : il est retiré
KEY_NUTRIENT_COLUMNS = ["energy-kcal_100g", "energy-kj_100g"] + NUTRIENT_COLUMNS

VALID_GRADES = ["a", "b", "c", "d", "e"]

CATEGORY_COLUMNS = ["pnns_groups_1", "pnns_groups_2"]
# Valeurs qui veulent dire « pas de catégorie » (comparées en minuscules)
EMPTY_CATEGORY_VALUES = ["", "unknown", "nan", "none"]


def deduplicate_barcodes(products: pd.DataFrame) -> pd.DataFrame:
    """Garde une seule ligne par code-barres : la plus complète.

    Une ligne est plus complète qu'une autre si elle a plus de valeurs renseignées.
    En cas d'égalité, on garde celle qui apparaît en premier.
    Les lignes sans code-barres sont toutes gardées : rien ne permet de dire
    que ce sont des doublons.

    Paramètre : products, un DataFrame avec une colonne "code".
    Retour : un nouveau DataFrame sans code en double, dans l'ordre d'origine.
    Erreurs : KeyError si la colonne "code" est absente.
    """
    result = products.copy()

    result["code"] = result["code"].astype("string").str.strip()

    # Nombre de valeurs renseignées sur chaque ligne (calculé avant d'ajouter la colonne)
    result["filled_count"] = result.notna().sum(axis=1)

    result = result.sort_values("filled_count", ascending=False, kind="stable")

    is_duplicate = result["code"].duplicated(keep="first")

    has_code = result["code"].notna()
    result = result[~(is_duplicate & has_code)]

    result = result.drop(columns="filled_count")

    return result.sort_index()


def normalize_grade(products: pd.DataFrame) -> pd.DataFrame:
    """Garde seulement les notes a à e : tout le reste devient NA.

    "unknown" et "not-applicable" ne sont pas des notes. Les garder fausserait
    les comptages et l'entraînement du modèle (bug 3 de l'audit V1).

    Paramètre : products, un DataFrame avec une colonne "nutriscore_grade".
    Retour : un nouveau DataFrame, notes en minuscules.
    Erreurs : KeyError si la colonne "nutriscore_grade" est absente.
    """
    result = products.copy()
    grade = result["nutriscore_grade"].astype("string").str.strip().str.lower()

    is_valid = grade.isin(VALID_GRADES)
    result["nutriscore_grade"] = grade.where(is_valid)
    return result


def normalize_empty_categories(products: pd.DataFrame) -> pd.DataFrame:
    """Remplace les catégories vides ou « unknown » par NA.

    Open Food Facts écrit "unknown" quand le rayon n'est pas connu. Sans cette règle,
    "unknown" deviendrait un vrai rayon dans la base et fausserait les comptages par rayon.

    Paramètre : products, un DataFrame ; les colonnes de CATEGORY_COLUMNS
    absentes sont ignorées.
    Retour : un nouveau DataFrame. Les vraies catégories gardent leur écriture d'origine.
    """
    result = products.copy()
    for column in CATEGORY_COLUMNS:
        if column not in result.columns:
            continue
        text = result[column].astype("string").str.strip()
        # On compare en minuscules pour attraper "Unknown" comme "unknown"
        is_empty = text.str.lower().isin(EMPTY_CATEGORY_VALUES)
        result[column] = text.mask(is_empty)
    return result


def remove_energy_mismatch(products: pd.DataFrame) -> pd.DataFrame:
    """Quand kJ et kcal ne sont pas d'accord, les kJ font foi : les kcal passent à NA.

    Règle du cours 3.2 : arbitrés par les macronutriments, les kJ sont justes
    dans 90 % des conflits. Les kcal mises à NA sont ensuite recalculées depuis
    les kJ par impute_energy (kcal = kJ / 4,184).
    - rapport kJ / kcal hors de [3,9 ; 4,5] : kcal à NA. Cela couvre 0 kcal avec
      des kJ positifs (bug 2 de l'audit V1) ;
    - 0 kJ avec des kcal positives : ce sont les kJ qui sont à NA (un 0 veut dire
      « non saisi »). Deux zéros sont gardés : c'est plausible pour l'eau.

    Paramètre : products, un DataFrame avec "energy-kcal_100g" et "energy-kj_100g".
    Retour : un nouveau DataFrame.
    Erreurs : KeyError si une des deux colonnes est absente.
    """
    result = products.copy()
    kcal = result["energy-kcal_100g"]
    kj = result["energy-kj_100g"]

    # Avec 0 kcal, la division donne l'infini : hors plage, donc détecté.
    # Avec une valeur manquante, le rapport vaut NA et les comparaisons valent False.
    ratio = kj / kcal
    ratio_out_of_range = (ratio < KJ_KCAL_RATIO_MIN) | (ratio > KJ_KCAL_RATIO_MAX)
    # kj > 0 : sinon 0 kJ donnerait un rapport de 0 et ferait passer les kcal à NA
    kcal_is_wrong = (kj > 0) & ratio_out_of_range
    kj_is_false_zero = (kj == 0) & (kcal > 0)

    result["energy-kcal_100g"] = kcal.mask(kcal_is_wrong)
    result["energy-kj_100g"] = kj.mask(kj_is_false_zero)
    return result


def remove_inconsistent_sub_nutrients(products: pd.DataFrame) -> pd.DataFrame:
    """Met à NA les sucres supérieurs aux glucides, et les saturés supérieurs aux lipides.

    Les sucres font partie des glucides, les graisses saturées font partie des lipides :
    la partie ne peut pas dépasser le tout. On tolère 0,5 g pour les arrondis d'étiquette.
    C'est la partie (sucres ou saturés) qui est mise à NA.

    Paramètre : products, un DataFrame avec "sugars_100g", "carbohydrates_100g",
    "saturated-fat_100g" et "fat_100g".
    Retour : un nouveau DataFrame.
    Erreurs : KeyError si une des colonnes est absente.
    """
    result = products.copy()
    sugars = result["sugars_100g"]
    saturated = result["saturated-fat_100g"]

    sugars_too_high = sugars > result["carbohydrates_100g"] + SUB_NUTRIENT_TOLERANCE
    saturated_too_high = saturated > result["fat_100g"] + SUB_NUTRIENT_TOLERANCE

    result["sugars_100g"] = sugars.mask(sugars_too_high)
    result["saturated-fat_100g"] = saturated.mask(saturated_too_high)
    return result


def impute_energy(products: pd.DataFrame) -> pd.DataFrame:
    """Complète les kcal manquantes depuis les kJ (kcal = kJ / 4,184), et inversement.

    Paramètre : products, un DataFrame avec "energy-kcal_100g" et "energy-kj_100g".
    Retour : un nouveau DataFrame. Une valeur déjà renseignée n'est jamais remplacée.
    Erreurs : KeyError si une des deux colonnes est absente.
    """
    result = products.copy()
    kcal = result["energy-kcal_100g"]
    kj = result["energy-kj_100g"]

    kcal_missing = kcal.isna() & kj.notna()
    kj_missing = kj.isna() & kcal.notna()

    result["energy-kcal_100g"] = kcal.mask(kcal_missing, kj / KJ_PER_KCAL)
    result["energy-kj_100g"] = kj.mask(kj_missing, kcal * KJ_PER_KCAL)
    return result


def impute_kcal_from_macros(products: pd.DataFrame) -> pd.DataFrame:
    """Estime les kcal avec 4 x glucides + 4 x protéines + 9 x lipides, si aucune énergie n'est connue.

    C'est une estimation (elle ignore fibres, alcool et polyols) : elle ne sert
    qu'en dernier recours, quand ni les kcal ni les kJ ne sont renseignées.
    Si un des trois macronutriments manque, la somme vaut NA et rien n'est complété.

    Paramètre : products, un DataFrame avec "energy-kcal_100g", "energy-kj_100g",
    "carbohydrates_100g", "proteins_100g" et "fat_100g".
    Retour : un nouveau DataFrame. Une valeur déjà renseignée n'est jamais remplacée.
    Erreurs : KeyError si une des colonnes est absente.
    """
    result = products.copy()
    kcal = result["energy-kcal_100g"]
    kj = result["energy-kj_100g"]

    kcal_from_macros = (
        4 * result["carbohydrates_100g"]
        + 4 * result["proteins_100g"]
        + 9 * result["fat_100g"]
    )
    no_energy_at_all = kcal.isna() & kj.isna()
    can_fill = no_energy_at_all & kcal_from_macros.notna()

    result["energy-kcal_100g"] = kcal.mask(can_fill, kcal_from_macros)
    return result


def impute_salt_sodium(products: pd.DataFrame) -> pd.DataFrame:
    """Complète le sel manquant depuis le sodium (sel = 2,5 x sodium), et inversement.

    Paramètre : products, un DataFrame avec "salt_100g" et "sodium_100g".
    Retour : un nouveau DataFrame. Une valeur déjà renseignée n'est jamais remplacée.
    Erreurs : KeyError si une des deux colonnes est absente.
    """
    result = products.copy()
    salt = result["salt_100g"]
    sodium = result["sodium_100g"]

    salt_missing = salt.isna() & sodium.notna()
    sodium_missing = sodium.isna() & salt.notna()

    result["salt_100g"] = salt.mask(salt_missing, sodium * SALT_PER_SODIUM)
    result["sodium_100g"] = sodium.mask(sodium_missing, salt / SALT_PER_SODIUM)
    return result


def bound_nutrients(products: pd.DataFrame) -> pd.DataFrame:
    """Met à NA les nutriments hors de [0, 100] g pour 100 g.

    On met NA au lieu de ramener la valeur à 100 : ramener 5 000 à 100
    reviendrait à inventer une donnée.

    Paramètre : products, un DataFrame ; les colonnes de NUTRIENT_COLUMNS
    absentes sont ignorées.
    Retour : un nouveau DataFrame.
    """
    result = products.copy()
    for column in NUTRIENT_COLUMNS:
        if column not in result.columns:
            continue
        values = result[column]
        out_of_range = (values < 0) | (values > NUTRIENT_MAX)
        result[column] = values.mask(out_of_range)
    return result


def bound_energy(products: pd.DataFrame) -> pd.DataFrame:
    """Met à NA les énergies impossibles : kcal hors de [0, 900], kJ hors de [0, 3 800].

    Paramètre : products, un DataFrame avec "energy-kcal_100g" et "energy-kj_100g".
    Retour : un nouveau DataFrame.
    Erreurs : KeyError si une des deux colonnes est absente.
    """
    result = products.copy()
    kcal = result["energy-kcal_100g"]
    kj = result["energy-kj_100g"]

    kcal_out_of_range = (kcal < 0) | (kcal > KCAL_MAX)
    kj_out_of_range = (kj < 0) | (kj > KJ_MAX)

    result["energy-kcal_100g"] = kcal.mask(kcal_out_of_range)
    result["energy-kj_100g"] = kj.mask(kj_out_of_range)
    return result


def drop_rows_without_nutrients(products: pd.DataFrame) -> pd.DataFrame:
    """Retire les produits qui n'ont aucune valeur nutritionnelle (énergie ou nutriment).

    Sans nutriment, un produit ne peut servir ni au score, ni à la substitution :
    il est hors périmètre NutriScope (cours 3.2).

    Paramètre : products, un DataFrame avec toutes les colonnes de KEY_NUTRIENT_COLUMNS.
    Retour : un nouveau DataFrame, sans ces produits.
    Erreurs : KeyError si une des colonnes est absente.
    """
    result = products.copy()
    nutrients = result[KEY_NUTRIENT_COLUMNS]

    # all(axis=1) : True pour une ligne si toutes ses valeurs sont manquantes
    has_no_nutrient = nutrients.isna().all(axis=1)
    return result[~has_no_nutrient]


def count_touched_rows(before: pd.DataFrame, after: pd.DataFrame) -> int:
    """Compte les lignes où au moins une valeur a été mise à NA ou complétée.

    Toutes les règles (sauf le dédoublonnage) font l'un ou l'autre : il suffit donc
    de comparer, case par case, si la valeur était manquante avant et après.

    Paramètres : before et after, le DataFrame avant et après une règle
    (mêmes lignes, mêmes colonnes).
    Retour : le nombre de lignes touchées.
    Erreurs : ValueError si les deux DataFrames n'ont pas les mêmes lignes et colonnes.
    """
    missing_before = before.isna()
    missing_after = after.isna()

    changed_cells = missing_before != missing_after
    # any(axis=1) : True pour une ligne dès qu'une de ses cases a changé
    changed_rows = changed_cells.any(axis=1)
    return int(changed_rows.sum())


def clean(products: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Applique toutes les règles de nettoyage, dans l'ordre, et compte leurs effets.

    Ordre : d'abord invalider (NA) ce qui est impossible ou incohérent,
    ensuite compléter ce qui se déduit, enfin revérifier et retirer l'inutilisable.

    Le bornage est fait deux fois :
    - avant l'imputation, pour ne pas calculer à partir d'une valeur absurde ;
    - après, pour vérifier les valeurs calculées. Exemple : 50 g de sodium est
      dans les bornes, mais donne 125 g de sel (bug 1 de l'audit V1).

    Les kcal estimées depuis les macronutriments ne servent que si aucune
    énergie n'est déclarée ; impute_energy en déduit ensuite les kJ.

    Paramètre : products, le DataFrame des produits, nutriments en float.
    Retour : (DataFrame nettoyé, rapport). Le rapport associe à chaque étape
    un nombre de lignes, dans l'ordre d'application ; il sert à écrire
    le rapport de nettoyage (voir report_to_markdown).
    Erreurs : KeyError si une colonne attendue par une règle est absente.
    """
    report = {}
    report["Lignes avant nettoyage"] = len(products)

    # Le dédoublonnage retire des lignes : on compte les lignes en moins
    result = deduplicate_barcodes(products)
    report["Doublons de code-barres retirés"] = len(products) - len(result)

    before = result
    result = normalize_grade(result)
    report["Note Nutri-Score invalide mise à NA"] = count_touched_rows(before, result)

    before = result
    result = normalize_empty_categories(result)
    report["Rayon vide ou « unknown » mis à NA"] = count_touched_rows(before, result)

    before = result
    result = bound_nutrients(result)
    report["Nutriments hors bornes mis à NA (avant imputation)"] = count_touched_rows(before, result)

    before = result
    result = bound_energy(result)
    report["Énergie hors bornes mise à NA (avant imputation)"] = count_touched_rows(before, result)

    before = result
    result = remove_energy_mismatch(result)
    report["Énergie incohérente mise à NA (les kJ font foi)"] = count_touched_rows(before, result)

    before = result
    result = remove_inconsistent_sub_nutrients(result)
    report["Sucres ou saturés supérieurs au total mis à NA"] = count_touched_rows(before, result)

    before = result
    result = impute_kcal_from_macros(result)
    report["kcal estimées depuis les macronutriments"] = count_touched_rows(before, result)

    before = result
    result = impute_energy(result)
    report["Énergie complétée (kcal depuis kJ ou inversement)"] = count_touched_rows(before, result)

    before = result
    result = impute_salt_sodium(result)
    report["Sel ou sodium complété"] = count_touched_rows(before, result)

    before = result
    result = bound_nutrients(result)
    report["Nutriments hors bornes mis à NA (après imputation)"] = count_touched_rows(before, result)

    before = result
    result = bound_energy(result)
    report["Énergie hors bornes mise à NA (après imputation)"] = count_touched_rows(before, result)

    # Comme le dédoublonnage, cette règle retire des lignes : on compte les lignes en moins
    before = result
    result = drop_rows_without_nutrients(result)
    report["Produits sans aucun nutriment retirés"] = len(before) - len(result)

    report["Lignes après nettoyage"] = len(result)
    return result, report


def report_to_markdown(report: dict[str, int]) -> str:
    """Met le rapport renvoyé par clean sous forme d'un tableau Markdown.

    Paramètre : report, le dictionnaire étape -> nombre de lignes.
    Retour : le texte Markdown, prêt à écrire dans docs/data/rapport_nettoyage.md.
    """
    lines = [
        "# Rapport de nettoyage",
        "",
        "Généré automatiquement par `nutriscope.data.cleaning` : ne pas modifier à la main.",
        "",
        "| Étape | Nombre de lignes |",
        "|---|---|",
    ]
    for step, row_count in report.items():
        lines.append(f"| {step} | {row_count} |")

    lines.append("")
    lines.append("Données : © Open Food Facts contributors, licence ODbL.")
    return "\n".join(lines) + "\n"
