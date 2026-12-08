"""Calculs de l'analyse exploratoire (TP 10), réutilisés par le notebook et le TP 11.

Toutes les fonctions sont pures : elles lisent un DataFrame et renvoient un résultat,
sans le modifier. Statistiques robustes par défaut (médiane, quartiles, Spearman),
toujours accompagnées de l'effectif n.

Données : © Open Food Facts contributors, licence ODbL.
"""

import pandas as pd

RAYON_COLUMN = "pnns_groups_1"

# Ordre des notes : a = 1 (meilleure) ... e = 5 (moins bonne)
GRADE_TO_NUMBER = {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5}


def keep_known_rayon(products: pd.DataFrame) -> pd.DataFrame:
    """Garde les produits dont le rayon (pnns_groups_1) est connu : c'est le périmètre de l'EDA.

    Paramètre : products, les produits nettoyés.
    Retour : un nouveau DataFrame, sans les produits à rayon manquant.
    Erreurs : KeyError si la colonne pnns_groups_1 est absente.
    """
    has_rayon = products[RAYON_COLUMN].notna()
    return products[has_rayon].copy()


def grade_to_number(grades: pd.Series) -> pd.Series:
    """Code la note Nutri-Score de 1 (a) à 5 (e), pour calculer des corrélations de rang.

    Paramètre : grades, une série de notes "a" à "e" (NA possible).
    Retour : une série de nombres ; NA pour une note absente ou inconnue.
    """
    return grades.map(GRADE_TO_NUMBER).astype("Float64")


def profile_by_group(
    products: pd.DataFrame,
    group_column: str,
    value_columns: list[str],
    min_count: int = 30,
) -> pd.DataFrame:
    """Décrit chaque colonne numérique, groupe par groupe : n, % manquant, médiane, quartiles.

    Les groupes de moins de min_count produits sont écartés : leur médiane
    bougerait avec deux fiches (cours 3.3, « groupe trop petit »).

    Paramètres : products ; group_column, par exemple "pnns_groups_1" ;
    value_columns, les colonnes à décrire ; min_count, la taille minimale d'un groupe.
    Retour : un DataFrame, une ligne par couple (groupe, colonne).
    Erreurs : KeyError si une colonne est absente.
    """
    rows = []
    for group_name, group in products.groupby(group_column):
        if len(group) < min_count:
            continue
        for column in value_columns:
            values = group[column]
            rows.append({
                "groupe": group_name,
                "colonne": column,
                "n": int(values.notna().sum()),
                "pct_manquant": round(values.isna().mean() * 100, 1),
                "q1": values.quantile(0.25),
                "mediane": values.median(),
                "q3": values.quantile(0.75),
            })
    return pd.DataFrame(rows)


def completeness_by_group(
    products: pd.DataFrame,
    group_column: str,
    columns: list[str],
) -> pd.DataFrame:
    """Part des fiches complètes (toutes les colonnes renseignées), groupe par groupe.

    Paramètres : products ; group_column, par exemple "pnns_groups_1" ou "brands" ;
    columns, les colonnes qui doivent toutes être renseignées.
    Retour : un DataFrame indexé par groupe, avec n (produits) et pct_complet,
    trié du moins complet au plus complet.
    Erreurs : KeyError si une colonne est absente.
    """
    is_complete = products[columns].notna().all(axis=1)
    table = pd.DataFrame({"groupe": products[group_column], "complet": is_complete})

    grouped = table.groupby("groupe")["complet"]
    summary = pd.DataFrame({
        "n": grouped.size(),
        "pct_complet": (grouped.mean() * 100).round(1),
    })
    return summary.sort_values("pct_complet")


def spearman_with_target(
    products: pd.DataFrame,
    columns: list[str],
    target: str,
) -> pd.Series:
    """Corrélation de Spearman de chaque colonne avec la cible, triée de la plus forte à la plus faible.

    Spearman compare des rangs : il mesure une relation monotone et résiste aux
    extrêmes (les huiles). Les paires avec une valeur manquante sont ignorées.

    Paramètres : products ; columns, les colonnes numériques ; target, une colonne numérique
    (le score, ou la note codée par grade_to_number).
    Retour : une série colonne -> coefficient, entre -1 et 1.
    Erreurs : KeyError si une colonne est absente.
    """
    matrix = products[columns + [target]].corr(method="spearman")
    coefficients = matrix[target].drop(target)
    return coefficients.sort_values(ascending=False)


def spearman_by_group(
    products: pd.DataFrame,
    group_column: str,
    column: str,
    target: str,
    min_count: int = 30,
) -> pd.DataFrame:
    """Corrélation de Spearman entre une colonne et la cible, recalculée dans chaque groupe.

    Sert à repérer un facteur de confusion : si le lien change beaucoup d'un rayon
    à l'autre, une corrélation globale seule serait trompeuse (cours 3.3).

    Paramètres : products ; group_column ; column et target, deux colonnes numériques ;
    min_count, le nombre minimal de paires complètes dans un groupe.
    Retour : un DataFrame indexé par groupe, avec n (paires) et spearman, trié par spearman.
    Erreurs : KeyError si une colonne est absente.
    """
    rows = []
    for group_name, group in products.groupby(group_column):
        pairs = group[[column, target]].dropna()
        if len(pairs) < min_count:
            continue
        coefficient = pairs.corr(method="spearman").loc[column, target]
        rows.append({"groupe": group_name, "n": len(pairs), "spearman": round(coefficient, 2)})

    result = pd.DataFrame(rows).set_index("groupe")
    return result.sort_values("spearman", ascending=False)


def cramers_v(first: pd.Series, second: pd.Series) -> float:
    """V de Cramér entre deux variables catégorielles : 0 = aucun lien, 1 = lien total.

    Calcul : khi-deux d'indépendance sur le tableau croisé, puis
    V = racine(khi2 / (n x (k - 1))), k étant le plus petit nombre de modalités.
    Les couples avec une valeur manquante sont ignorés par crosstab.

    Paramètres : first et second, deux séries de même index (par exemple rayon et note).
    Retour : le V de Cramér, un nombre entre 0 et 1.
    Erreurs : ValueError si une des variables n'a qu'une seule modalité (V non défini).
    """
    observed = pd.crosstab(first, second)
    smallest_dimension = min(observed.shape)
    if smallest_dimension < 2:
        raise ValueError("Le V de Cramér demande au moins deux modalités par variable.")

    total = observed.to_numpy().sum()
    row_totals = observed.sum(axis=1)
    column_totals = observed.sum(axis=0)

    # Effectif attendu si les deux variables étaient indépendantes :
    # total de la ligne x total de la colonne / total général (tableau petit : boucles simples)
    expected = observed.astype(float)
    for row_name in observed.index:
        for column_name in observed.columns:
            expected.loc[row_name, column_name] = (
                row_totals[row_name] * column_totals[column_name] / total
            )

    chi2 = (((observed - expected) ** 2) / expected).to_numpy().sum()
    return (chi2 / (total * (smallest_dimension - 1))) ** 0.5


def redundant_pairs(matrix: pd.DataFrame, threshold: float = 0.8) -> list[tuple[str, str, float]]:
    """Liste les paires de variables dont la corrélation dépasse le seuil (en valeur absolue).

    Une paire redondante ne gêne pas la description, mais gêne les modèles linéaires :
    on n'en garde qu'une au TP 14 (cours 3.3, multicolinéarité).

    Paramètres : matrix, une matrice de corrélation carrée ; threshold, le seuil (0,8 par défaut).
    Retour : une liste de (variable_a, variable_b, coefficient), chaque paire une seule fois.
    """
    pairs = []
    names = list(matrix.columns)
    for position, first_name in enumerate(names):
        # On ne regarde qu'au-dessus de la diagonale : chaque paire une seule fois
        for second_name in names[position + 1:]:
            coefficient = matrix.loc[first_name, second_name]
            if abs(coefficient) >= threshold:
                pairs.append((first_name, second_name, round(coefficient, 2)))
    return pairs


def cohens_d(first: pd.Series, second: pd.Series) -> float:
    """d de Cohen : écart entre deux moyennes, exprimé en écarts-types (taille d'effet).

    Repères du cours : 0,2 petit, 0,5 moyen, 0,8 grand. Un ordre de grandeur, pas un test.

    Paramètres : first et second, les valeurs des deux groupes (NA ignorées).
    Retour : (moyenne de first - moyenne de second) / écart-type poolé.
    Erreurs : ValueError si un groupe a moins de deux valeurs, ou si aucun n'a de dispersion.
    """
    first = first.dropna()
    second = second.dropna()
    n_first = len(first)
    n_second = len(second)
    if n_first < 2 or n_second < 2:
        raise ValueError("Le d de Cohen demande au moins deux valeurs par groupe.")

    # Écart-type « poolé » : moyenne des deux variances, pondérée par les effectifs
    pooled_variance = (
        (n_first - 1) * first.var() + (n_second - 1) * second.var()
    ) / (n_first + n_second - 2)
    pooled_std = pooled_variance ** 0.5
    if pooled_std == 0:
        raise ValueError("Le d de Cohen n'est pas défini : aucune dispersion dans les deux groupes.")

    return (first.mean() - second.mean()) / pooled_std
