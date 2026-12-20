"""Moving-average analytics."""

from collections import deque
from typing import Iterable


def moving_average(values: Iterable[float | int], window: int) -> list[float]:
    if window < 1:
        raise ValueError("window must be at least 1")
    buffer: deque[float] = deque(maxlen=window)
    result: list[float] = []
    for value in values:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            buffer.append(float(value))
            result.append(sum(buffer) / len(buffer))
    return result