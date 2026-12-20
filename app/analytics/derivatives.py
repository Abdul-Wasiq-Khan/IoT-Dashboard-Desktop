"""Time-based rate-of-change calculations."""


def rate_of_change(timestamps: list[float], values: list[float]) -> list[float]:
    if len(timestamps) != len(values) or len(values) < 2:
        return []
    return [
        (values[index] - values[index - 1]) / (timestamps[index] - timestamps[index - 1])
        if timestamps[index] > timestamps[index - 1]
        else 0.0
        for index in range(1, len(values))
    ]