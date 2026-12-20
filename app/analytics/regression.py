"""Linear regression analytics."""

import numpy as np


def linear_regression(x_values: list[float], y_values: list[float]) -> dict[str, float | list[float]]:
    if len(x_values) != len(y_values) or len(x_values) < 2:
        return {"slope": 0.0, "intercept": 0.0, "r_squared": 0.0, "fitted": []}
    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    if np.unique(x).size < 2:
        return {"slope": 0.0, "intercept": float(np.mean(y)), "r_squared": 0.0, "fitted": y.tolist()}
    slope, intercept = np.polyfit(x, y, 1)
    fitted = slope * x + intercept
    residual = y - fitted
    denominator = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = 1.0 - float(np.sum(residual**2)) / denominator if denominator else 1.0
    return {
        "slope": float(slope),
        "intercept": float(intercept),
        "r_squared": float(r_squared),
        "fitted": fitted.tolist(),
    }