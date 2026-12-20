"""Threshold alert evaluation."""

from typing import Iterable


def threshold_alerts(values: Iterable[float], threshold: float, above: bool = True) -> list[int]:
    """Return indexes whose values cross the configured threshold."""
    if above:
        return [index for index, value in enumerate(values) if value >= threshold]
    return [index for index, value in enumerate(values) if value <= threshold]