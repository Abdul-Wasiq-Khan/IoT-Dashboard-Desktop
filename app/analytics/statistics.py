"""Pure numerical statistics for numeric sensor readings."""

from statistics import mean, median
from typing import Iterable

import numpy as np


def numeric_values(values: Iterable[float | int]) -> list[float]:
    return [float(value) for value in values if isinstance(value, (int, float)) and not isinstance(value, bool)]


def calculate_statistics(values: Iterable[float | int]) -> dict[str, float | int | None]:
    data = np.asarray(numeric_values(values), dtype=float)
    if data.size == 0:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "minimum": None,
            "maximum": None,
            "variance": None,
            "standard_deviation": None,
            "sample_variance": None,
            "sample_standard_deviation": None,
        }
    return {
        "count": int(data.size),
        "mean": float(mean(data)),
        "median": float(median(data)),
        "minimum": float(np.min(data)),
        "maximum": float(np.max(data)),
        "variance": float(np.var(data, ddof=0)),
        "standard_deviation": float(np.std(data, ddof=0)),
        "sample_variance": float(np.var(data, ddof=1)) if data.size > 1 else None,
        "sample_standard_deviation": float(np.std(data, ddof=1)) if data.size > 1 else None,
    }