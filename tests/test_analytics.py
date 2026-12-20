from app.analytics.statistics import calculate_statistics
from app.analytics.moving_average import moving_average
from app.analytics.custom_formulas import evaluate_formula


def test_statistics_empty():
    result = calculate_statistics([])
    assert result["count"] == 0
    assert result["mean"] is None


def test_statistics_and_moving_average():
    assert calculate_statistics([1, 2, 3])["mean"] == 2
    assert moving_average([1, 2, 3], 2) == [1.0, 1.5, 2.5]


def test_custom_formula_restrictions():
    assert evaluate_formula("value * 2 + 1", {"value": 3}) == 7


def test_sample_statistics_are_distinct_from_population_statistics():
    result = calculate_statistics([1, 2, 3])
    assert result["variance"] == 2 / 3
    assert result["sample_variance"] == 1.0