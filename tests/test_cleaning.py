"""Tests unitaires des règles de nettoyage (``nutriscope.data.cleaning``).

Les fonctions sont testées sur de petits DataFrames écrits à la main.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_cleaning.py -v
"""

import pandas as pd
import pytest

from nutriscope.data.cleaning import (
    KEY_NUTRIENT_COLUMNS,
    bound_energy,
    bound_nutrients,
    clean,
    count_touched_rows,
    deduplicate_barcodes,
    drop_rows_without_nutrients,
    impute_energy,
    impute_kcal_from_macros,
    impute_salt_sodium,
    normalize_empty_categories,
    normalize_grade,
    remove_energy_mismatch,
    remove_inconsistent_sub_nutrients,
    report_to_markdown,
)

NAN = float("nan")


def test_deduplicate_barcodes_keeps_most_complete_row() -> None:
    """Pour un code en double, la ligne qui a le plus de valeurs renseignées est gardée."""
    products = pd.DataFrame({
        "code": ["001", "001", "002"],
        "product_name": ["incomplet", "complet", "autre"],
        "brands": [None, "marque", None],
    })

    result = deduplicate_barcodes(products)

    assert list(result["code"]) == ["001", "002"]
    assert list(result["product_name"]) == ["complet", "autre"]


def test_deduplicate_barcodes_keeps_first_row_when_equally_complete() -> None:
    """À complétude égale, la première ligne est gardée."""
    products = pd.DataFrame({
        "code": ["001", "001"],
        "product_name": ["premier", "second"],
    })

    result = deduplicate_barcodes(products)

    assert list(result["product_name"]) == ["premier"]


def test_deduplicate_barcodes_strips_spaces_and_keeps_leading_zeros() -> None:
    """ "0123 " et "0123" sont le même code, et les zéros de tête sont conservés."""
    products = pd.DataFrame({
        "code": ["0123 ", "0123"],
        "product_name": ["avec espace", "sans espace"],
    })

    result = deduplicate_barcodes(products)

    assert list(result["code"]) == ["0123"]


def test_deduplicate_barcodes_keeps_all_rows_without_code() -> None:
    """Les lignes sans code ne sont pas traitées comme des doublons entre elles."""
    products = pd.DataFrame({
        "code": [None, None, "001"],
        "product_name": ["sans code 1", "sans code 2", "avec code"],
    })

    result = deduplicate_barcodes(products)

    assert len(result) == 3


def test_deduplicate_barcodes_does_not_modify_input() -> None:
    """Le DataFrame reçu reste identique : la fonction travaille sur une copie."""
    products = pd.DataFrame({
        "code": ["001 ", "001"],
        "product_name": ["a", "b"],
    })
    before = products.copy()

    deduplicate_barcodes(products)

    pd.testing.assert_frame_equal(products, before)


def test_normalize_grade_keeps_only_a_to_e() -> None:
    """ "unknown" et "not-applicable" deviennent NA, les vraies notes passent en minuscules."""
    products = pd.DataFrame({"nutriscore_grade": ["A", " b", "unknown", "not-applicable", None]})

    result = normalize_grade(products)

    grades = result["nutriscore_grade"]
    assert grades[0] == "a"
    assert grades[1] == "b"
    assert pd.isna(grades[2])
    assert pd.isna(grades[3])
    assert pd.isna(grades[4])


def test_normalize_empty_categories_converts_empty_forms() -> None:
    """ "unknown" (toutes casses), "" et les espaces deviennent NA ; un vrai rayon est gardé."""
    products = pd.DataFrame({
        "pnns_groups_1": ["Beverages", "unknown", "Unknown ", "", "   ", None],
    })

    result = normalize_empty_categories(products)

    groups = result["pnns_groups_1"]
    assert groups[0] == "Beverages"
    for position in [1, 2, 3, 4, 5]:
        assert pd.isna(groups[position])


def test_normalize_empty_categories_ignores_missing_columns() -> None:
    """Une colonne de catégorie absente (ici pnns_groups_2) ne provoque pas d'erreur."""
    products = pd.DataFrame({"pnns_groups_1": ["unknown"]})

    result = normalize_empty_categories(products)

    assert pd.isna(result["pnns_groups_1"][0])
    assert "pnns_groups_2" not in result.columns


def test_remove_energy_mismatch_trusts_kj() -> None:
    """Rapport hors de [3,9 ; 4,5] : les kcal passent à NA, les kJ sont gardés."""
    products = pd.DataFrame({
        # truite fumée du notebook : 707 kcal pour 704,6 kJ (rapport proche de 1)
        "energy-kcal_100g": [707.0, 100.0],
        "energy-kj_100g": [704.6, 418.4],
    })

    result = remove_energy_mismatch(products)

    assert pd.isna(result["energy-kcal_100g"][0])
    assert result["energy-kj_100g"][0] == 704.6
    # rapport 4,184 : cohérent, rien ne change
    assert result["energy-kcal_100g"][1] == 100.0
    assert result["energy-kj_100g"][1] == 418.4


def test_remove_energy_mismatch_handles_zeros() -> None:
    """0 kcal avec des kJ : kcal à NA. 0 kJ avec des kcal : kJ à NA. Deux zéros : gardés."""
    products = pd.DataFrame({
        "energy-kcal_100g": [0.0, 200.0, 0.0],
        "energy-kj_100g": [1500.0, 0.0, 0.0],
    })

    result = remove_energy_mismatch(products)

    assert pd.isna(result["energy-kcal_100g"][0])
    assert result["energy-kj_100g"][0] == 1500.0
    assert result["energy-kcal_100g"][1] == 200.0
    assert pd.isna(result["energy-kj_100g"][1])
    assert result["energy-kcal_100g"][2] == 0.0
    assert result["energy-kj_100g"][2] == 0.0


def test_remove_energy_mismatch_ignores_missing_values() -> None:
    """Si une des deux énergies manque, il n'y a pas de rapport à calculer : rien ne change."""
    products = pd.DataFrame({
        "energy-kcal_100g": [NAN, 250.0],
        "energy-kj_100g": [500.0, NAN],
    })

    result = remove_energy_mismatch(products)

    assert pd.isna(result["energy-kcal_100g"][0])
    assert result["energy-kj_100g"][0] == 500.0
    assert result["energy-kcal_100g"][1] == 250.0
    assert pd.isna(result["energy-kj_100g"][1])


def test_remove_inconsistent_sub_nutrients() -> None:
    """Sucres > glucides + 0,5 g ou saturés > lipides + 0,5 g : la partie passe à NA."""
    products = pd.DataFrame({
        "sugars_100g": [12.0, 10.4, 5.0, 5.0],
        "carbohydrates_100g": [10.0, 10.0, 10.0, NAN],
        "saturated-fat_100g": [1.0, 1.0, 3.0, 1.0],
        "fat_100g": [2.0, 2.0, 2.0, 2.0],
    })

    result = remove_inconsistent_sub_nutrients(products)

    # ligne 0 : 12 g de sucres pour 10 g de glucides
    assert pd.isna(result["sugars_100g"][0])
    # ligne 1 : 10,4 g pour 10 g, dans la tolérance de 0,5 g
    assert result["sugars_100g"][1] == 10.4
    # ligne 2 : 3 g de saturés pour 2 g de lipides
    assert pd.isna(result["saturated-fat_100g"][2])
    # ligne 3 : glucides inconnus, on ne peut pas comparer, on garde
    assert result["sugars_100g"][3] == 5.0


def test_impute_energy_fills_both_directions_without_overwriting() -> None:
    """kcal calculées depuis les kJ et inversement ; une valeur existante n'est pas touchée."""
    products = pd.DataFrame({
        "energy-kcal_100g": [None, 100.0, 300.0],
        "energy-kj_100g": [418.4, None, 1000.0],
    })

    result = impute_energy(products)

    assert result["energy-kcal_100g"][0] == pytest.approx(100.0)
    assert result["energy-kj_100g"][1] == pytest.approx(418.4)
    assert result["energy-kcal_100g"][2] == 300.0
    assert result["energy-kj_100g"][2] == 1000.0


def test_impute_kcal_from_macros_fills_only_when_no_energy_at_all() -> None:
    """kcal = 4 x glucides + 4 x protéines + 9 x lipides, seulement si kcal et kJ manquent."""
    products = pd.DataFrame({
        "energy-kcal_100g": [NAN, 500.0, NAN],
        "energy-kj_100g": [NAN, NAN, 418.4],
        "carbohydrates_100g": [10.0, 10.0, 10.0],
        "proteins_100g": [5.0, 5.0, 5.0],
        "fat_100g": [2.0, 2.0, 2.0],
    })

    result = impute_kcal_from_macros(products)

    # 4 x 10 + 4 x 5 + 9 x 2 = 78
    assert result["energy-kcal_100g"][0] == pytest.approx(78.0)
    # kcal déjà renseignées : pas touchées
    assert result["energy-kcal_100g"][1] == 500.0
    # kJ connus : c'est impute_energy qui calculera les kcal, pas l'estimation
    assert pd.isna(result["energy-kcal_100g"][2])


def test_impute_kcal_from_macros_needs_all_three_macros() -> None:
    """Si un macronutriment manque, les kcal restent manquantes."""
    products = pd.DataFrame({
        "energy-kcal_100g": [NAN],
        "energy-kj_100g": [NAN],
        "carbohydrates_100g": [10.0],
        "proteins_100g": [float("nan")],
        "fat_100g": [2.0],
    })

    result = impute_kcal_from_macros(products)

    assert pd.isna(result["energy-kcal_100g"][0])


def test_impute_salt_sodium_fills_both_directions_without_overwriting() -> None:
    """Sel calculé depuis le sodium et inversement ; une valeur existante n'est pas touchée."""
    products = pd.DataFrame({
        "salt_100g": [None, 1.0, 2.0],
        "sodium_100g": [0.4, None, 0.1],
    })

    result = impute_salt_sodium(products)

    assert result["salt_100g"][0] == pytest.approx(1.0)
    assert result["sodium_100g"][1] == pytest.approx(0.4)
    assert result["salt_100g"][2] == 2.0
    assert result["sodium_100g"][2] == 0.1


def test_bound_nutrients_sets_out_of_range_values_to_na() -> None:
    """Les valeurs négatives ou supérieures à 100 g deviennent NA, les autres restent."""
    products = pd.DataFrame({"fat_100g": [-1.0, 0.0, 100.0, 150.0]})

    result = bound_nutrients(products)

    assert pd.isna(result["fat_100g"][0])
    assert result["fat_100g"][1] == 0.0
    assert result["fat_100g"][2] == 100.0
    assert pd.isna(result["fat_100g"][3])


def test_bound_energy_sets_impossible_values_to_na() -> None:
    """kcal au-delà de 900 et kJ au-delà de 3 800 deviennent NA."""
    products = pd.DataFrame({
        "energy-kcal_100g": [900.0, 901.0],
        "energy-kj_100g": [3800.0, 5000.0],
    })

    result = bound_energy(products)

    assert result["energy-kcal_100g"][0] == 900.0
    assert result["energy-kj_100g"][0] == 3800.0
    assert pd.isna(result["energy-kcal_100g"][1])
    assert pd.isna(result["energy-kj_100g"][1])


def test_drop_rows_without_nutrients() -> None:
    """Un produit sans aucune valeur nutritionnelle est retiré ; une seule valeur suffit pour rester."""
    products = pd.DataFrame({"code": ["001", "002"]})
    for column in KEY_NUTRIENT_COLUMNS:
        products[column] = NAN
    products.loc[1, "salt_100g"] = 1.0

    result = drop_rows_without_nutrients(products)

    assert list(result["code"]) == ["002"]


def make_clean_input(**columns: list) -> pd.DataFrame:
    """Crée un produit cohérent avec toutes les colonnes attendues par clean, modifiables par argument."""
    data = {
        "code": ["001"],
        "nutriscore_grade": ["a"],
        "energy-kcal_100g": [100.0],
        "energy-kj_100g": [418.4],
        "carbohydrates_100g": [10.0],
        "sugars_100g": [5.0],
        "proteins_100g": [5.0],
        "fat_100g": [2.0],
        "saturated-fat_100g": [1.0],
        "fiber_100g": [1.0],
        "salt_100g": [1.0],
        "sodium_100g": [0.4],
    }
    data.update(columns)
    return pd.DataFrame(data)


def test_clean_does_not_create_salt_above_100_g() -> None:
    """Bug 1 de la V1 : 50 g de sodium ne doit pas donner 125 g de sel."""
    # float("nan") et non None : avec une seule valeur None, la colonne ne serait pas numérique
    products = make_clean_input(salt_100g=[float("nan")], sodium_100g=[50.0])

    result, report = clean(products)

    assert pd.isna(result["salt_100g"][0])


def test_clean_recomputes_kcal_when_kcal_is_a_false_zero() -> None:
    """Bug 2 de la V1 : 0 kcal avec 418,4 kJ devient 100 kcal."""
    products = make_clean_input(**{"energy-kcal_100g": [0.0]})

    result, report = clean(products)

    assert result["energy-kcal_100g"][0] == pytest.approx(100.0)


def test_clean_removes_not_applicable_grade() -> None:
    """Bug 3 de la V1 : "not-applicable" ne reste pas une note."""
    products = make_clean_input(nutriscore_grade=["not-applicable"])

    result, report = clean(products)

    assert pd.isna(result["nutriscore_grade"][0])


# --- Idempotence : appliquer une règle deux fois donne le même résultat qu'une fois ---


def make_messy_products() -> pd.DataFrame:
    """Six produits avec un défaut chacun (doublon, note, rayon, énergie, sucres, sel, vide)."""
    return pd.DataFrame({
        "code": ["001", "001", "002", "003", "004", "005"],
        "nutriscore_grade": ["A", "a", "unknown", "not-applicable", "b", None],
        "pnns_groups_1": ["Beverages", "unknown", "", "Sugary snacks", None, "Beverages"],
        "energy-kcal_100g": [0.0, 100.0, 707.0, 200.0, NAN, NAN],
        "energy-kj_100g": [1500.0, 418.4, 704.6, 0.0, NAN, NAN],
        "fat_100g": [2.0, 2.0, 150.0, 2.0, 10.0, NAN],
        "saturated-fat_100g": [1.0, 1.0, 1.0, 5.0, 1.0, NAN],
        "carbohydrates_100g": [10.0, 10.0, 10.0, 10.0, 20.0, NAN],
        "sugars_100g": [5.0, 5.0, 12.0, 5.0, 5.0, NAN],
        "fiber_100g": [1.0, 1.0, 1.0, 1.0, NAN, NAN],
        "proteins_100g": [5.0, 5.0, 5.0, 5.0, 5.0, NAN],
        "salt_100g": [NAN, 1.0, 1.0, 1.0, 1.0, NAN],
        "sodium_100g": [50.0, 0.4, 0.4, 0.4, NAN, NAN],
    })


def test_every_rule_is_idempotent() -> None:
    """Chaque règle, appliquée une deuxième fois, ne change plus rien (cours 3.2)."""
    # En Python, une fonction est une valeur comme une autre : on peut la ranger dans une liste
    rules = [
        deduplicate_barcodes,
        normalize_grade,
        normalize_empty_categories,
        bound_nutrients,
        bound_energy,
        remove_energy_mismatch,
        remove_inconsistent_sub_nutrients,
        impute_kcal_from_macros,
        impute_energy,
        impute_salt_sodium,
        drop_rows_without_nutrients,
    ]
    products = make_messy_products()

    for rule in rules:
        once = rule(products)
        twice = rule(once)
        pd.testing.assert_frame_equal(once, twice)


def test_clean_is_idempotent() -> None:
    """Nettoyer des données déjà nettoyées ne change plus rien."""
    once, first_report = clean(make_messy_products())
    twice, second_report = clean(once)

    pd.testing.assert_frame_equal(once, twice)


# --- Rapport de nettoyage ------------------------------------------------------------


def test_count_touched_rows_counts_values_set_to_na_or_filled() -> None:
    """Une ligne compte une fois si une valeur passe à NA ou est complétée ; sinon elle ne compte pas."""
    before = pd.DataFrame({
        "a": [1.0, 2.0, float("nan"), 4.0],
        "b": [1.0, 2.0, 3.0, 4.0],
    })
    after = pd.DataFrame({
        "a": [float("nan"), 2.0, 3.0, 40.0],
        "b": [float("nan"), 2.0, 3.0, 4.0],
    })

    # Ligne 0 : deux valeurs mises à NA, comptée une fois. Ligne 2 : complétée.
    # Ligne 3 : valeur modifiée mais jamais manquante, non comptée.
    assert count_touched_rows(before, after) == 2


def test_clean_report_counts_rows_per_rule() -> None:
    """Le rapport donne les volumes avant/après et le nombre de lignes touchées par règle."""
    products = pd.concat([
        make_clean_input(),
        make_clean_input(),  # même code "001" : doublon
        make_clean_input(code=["002"], nutriscore_grade=["unknown"]),
    ], ignore_index=True)

    result, report = clean(products)

    assert report["Lignes avant nettoyage"] == 3
    assert report["Doublons de code-barres retirés"] == 1
    assert report["Note Nutri-Score invalide mise à NA"] == 1
    assert report["Sel ou sodium complété"] == 0
    assert report["Lignes après nettoyage"] == 2


def test_report_to_markdown_writes_one_table_row_per_step() -> None:
    """Chaque étape du rapport devient une ligne du tableau, avec le crédit Open Food Facts."""
    report = {"Lignes avant nettoyage": 10, "Lignes après nettoyage": 8}

    text = report_to_markdown(report)

    assert "| Lignes avant nettoyage | 10 |" in text
    assert "| Lignes après nettoyage | 8 |" in text
    assert "Open Food Facts" in text


# --- Cas tordus relevés au TP 2 (notebooks/notebook_profiling.ipynb) ---------------


def test_tp2_negative_energy_is_removed() -> None:
    """TP 2 : une énergie négative (-113,86 kcal) a été trouvée ; elle devient NA."""
    products = pd.DataFrame({
        "energy-kcal_100g": [-113.86],
        "energy-kj_100g": [float("nan")],
    })

    result = bound_energy(products)

    assert pd.isna(result["energy-kcal_100g"][0])


def test_tp2_absurd_energy_is_removed() -> None:
    """TP 2 : 1,42 x 10^16 kcal sur une bière ; la valeur devient NA."""
    products = pd.DataFrame({
        "energy-kcal_100g": [1.42e16],
        "energy-kj_100g": [float("nan")],
    })

    result = bound_energy(products)

    assert pd.isna(result["energy-kcal_100g"][0])


def test_tp2_absurd_sugar_is_removed() -> None:
    """TP 2 : 1,17 x 10^33 g de sucres ; la valeur devient NA."""
    products = pd.DataFrame({"sugars_100g": [1.17e33]})

    result = bound_nutrients(products)

    assert pd.isna(result["sugars_100g"][0])


def test_tp2_sugar_just_above_100_is_removed() -> None:
    """TP 2 : sirop d'agave à 101 g ; même proche de 100, la valeur devient NA (choix assumé)."""
    products = pd.DataFrame({"sugars_100g": [101.0]})

    result = bound_nutrients(products)

    assert pd.isna(result["sugars_100g"][0])


def test_tp2_duplicate_code_with_different_case_keeps_one_row() -> None:
    """TP 2 : même code avec des noms qui ne diffèrent que par la casse ; une seule ligne reste."""
    products = pd.DataFrame({
        "code": ["0011", "0011"],
        "product_name": ["Taste of Nature", "TASTE OF NATURE"],
    })

    result = deduplicate_barcodes(products)

    assert len(result) == 1
