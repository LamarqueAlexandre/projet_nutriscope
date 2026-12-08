"""Tests unitaires des calculs de l'EDA (``nutriscope.analysis.eda``).

Chaque fonction est testée sur un petit DataFrame dont le résultat se calcule à la main.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_eda.py -v
"""

import pandas as pd
import pytest

from nutriscope.analysis.eda import (
    cohens_d,
    completeness_by_group,
    cramers_v,
    grade_to_number,
    keep_known_rayon,
    profile_by_group,
    redundant_pairs,
    spearman_by_group,
    spearman_with_target,
)

NAN = float("nan")


def test_keep_known_rayon_removes_products_without_rayon() -> None:
    """Seuls les produits avec un rayon renseigné restent."""
    products = pd.DataFrame({"pnns_groups_1": ["Beverages", None, "Sugary snacks"]})

    result = keep_known_rayon(products)

    assert list(result["pnns_groups_1"]) == ["Beverages", "Sugary snacks"]


def test_grade_to_number_codes_a_to_e_from_1_to_5() -> None:
    """a devient 1, e devient 5 ; une note absente ou inconnue devient NA."""
    grades = pd.Series(["a", "e", None, "x"])

    numbers = grade_to_number(grades)

    assert numbers[0] == 1
    assert numbers[1] == 5
    assert pd.isna(numbers[2])
    assert pd.isna(numbers[3])


def test_profile_by_group_gives_n_missing_and_median_and_skips_small_groups() -> None:
    """Groupe A : n = 2, 33,3 % manquant, médiane 2 ; groupe B (1 produit) écarté."""
    products = pd.DataFrame({
        "rayon": ["A", "A", "A", "B"],
        "sugars_100g": [1.0, 3.0, NAN, 10.0],
    })

    profile = profile_by_group(products, "rayon", ["sugars_100g"], min_count=2)

    assert list(profile["groupe"]) == ["A"]
    row = profile.iloc[0]
    assert row["n"] == 2
    assert row["pct_manquant"] == pytest.approx(33.3)
    assert row["mediane"] == pytest.approx(2.0)


def test_completeness_by_group_counts_rows_with_all_columns_filled() -> None:
    """X : une fiche complète sur deux (50 %) ; Y : 100 % ; trié du moins complet au plus complet."""
    products = pd.DataFrame({
        "rayon": ["X", "X", "Y"],
        "fat_100g": [1.0, NAN, 2.0],
        "salt_100g": [1.0, 1.0, 1.0],
    })

    summary = completeness_by_group(products, "rayon", ["fat_100g", "salt_100g"])

    assert list(summary.index) == ["X", "Y"]
    assert summary.loc["X", "n"] == 2
    assert summary.loc["X", "pct_complet"] == 50.0
    assert summary.loc["Y", "pct_complet"] == 100.0


def test_spearman_with_target_measures_order_not_straight_line() -> None:
    """Relation monotone mais pas linéaire (cube) : Spearman vaut 1 ; ordre inversé : -1."""
    products = pd.DataFrame({
        "croissant": [1.0, 2.0, 3.0, 4.0, 5.0],
        "decroissant": [5.0, 4.0, 3.0, 2.0, 1.0],
        "score": [1.0, 8.0, 27.0, 64.0, 125.0],
    })

    coefficients = spearman_with_target(products, ["croissant", "decroissant"], "score")

    assert list(coefficients.index) == ["croissant", "decroissant"]
    assert coefficients["croissant"] == pytest.approx(1.0)
    assert coefficients["decroissant"] == pytest.approx(-1.0)


def test_spearman_by_group_computes_one_coefficient_per_group() -> None:
    """Lien positif dans G1, négatif dans G2 ; G3 (2 paires, sous le minimum) est écarté."""
    products = pd.DataFrame({
        "rayon": ["G1"] * 4 + ["G2"] * 4 + ["G3"] * 2,
        "salt_100g": [1.0, 2.0, 3.0, 4.0, 1.0, 2.0, 3.0, 4.0, 1.0, 2.0],
        "score": [1.0, 2.0, 3.0, 4.0, 4.0, 3.0, 2.0, 1.0, 1.0, 2.0],
    })

    result = spearman_by_group(products, "rayon", "salt_100g", "score", min_count=3)

    assert list(result.index) == ["G1", "G2"]
    assert result.loc["G1", "spearman"] == pytest.approx(1.0)
    assert result.loc["G2", "spearman"] == pytest.approx(-1.0)
    assert result.loc["G1", "n"] == 4


def test_cramers_v_is_1_for_total_link_and_0_for_independence() -> None:
    """Rayon qui fixe la note : V = 1. Note répartie pareil dans chaque rayon : V = 0."""
    rayon = pd.Series(["x", "x", "y", "y"])
    linked_grade = pd.Series(["a", "a", "b", "b"])
    independent_grade = pd.Series(["a", "b", "a", "b"])

    assert cramers_v(rayon, linked_grade) == pytest.approx(1.0)
    assert cramers_v(rayon, independent_grade) == pytest.approx(0.0)


def test_cramers_v_refuses_a_single_category() -> None:
    """Avec une seule modalité, le V de Cramér n'est pas défini : erreur claire."""
    with pytest.raises(ValueError):
        cramers_v(pd.Series(["x", "x"]), pd.Series(["a", "b"]))


def test_redundant_pairs_lists_each_strong_pair_once() -> None:
    """a-b (0,9) et b-c (-0,85) dépassent 0,8 en valeur absolue ; a-c (0,1) non."""
    names = ["a", "b", "c"]
    matrix = pd.DataFrame(
        [[1.0, 0.9, 0.1], [0.9, 1.0, -0.85], [0.1, -0.85, 1.0]],
        index=names,
        columns=names,
    )

    pairs = redundant_pairs(matrix, threshold=0.8)

    assert pairs == [("a", "b", 0.9), ("b", "c", -0.85)]


def test_cohens_d_expresses_gap_in_standard_deviations() -> None:
    """Moyennes 2 et 5, écart-type poolé 1 : d = -3."""
    first = pd.Series([1.0, 2.0, 3.0])
    second = pd.Series([4.0, 5.0, 6.0])

    assert cohens_d(first, second) == pytest.approx(-3.0)


def test_cohens_d_refuses_groups_without_spread_or_too_small() -> None:
    """Un groupe d'une seule valeur, ou aucune dispersion : erreur claire."""
    with pytest.raises(ValueError):
        cohens_d(pd.Series([1.0]), pd.Series([1.0, 2.0]))
    with pytest.raises(ValueError):
        cohens_d(pd.Series([1.0, 1.0]), pd.Series([1.0, 1.0]))
