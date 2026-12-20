"""FFT analysis with a clearly documented regular-sampling assumption."""

import numpy as np


def fft_spectrum(values: list[float], sample_interval_seconds: float) -> dict[str, list[float] | str]:
    if sample_interval_seconds <= 0:
        return {"frequencies": [], "magnitudes": [], "warning": "Sample interval must be positive"}
    if len(values) < 2:
        return {"frequencies": [], "magnitudes": [], "warning": "At least two samples are required"}
    data = np.asarray(values, dtype=float)
    centered = data - np.mean(data)
    spectrum = np.abs(np.fft.rfft(centered))
    frequencies = np.fft.rfftfreq(len(centered), d=sample_interval_seconds)
    return {
        "frequencies": frequencies.tolist(),
        "magnitudes": spectrum.tolist(),
        "warning": "FFT assumes regularly sampled, evenly spaced values.",
    }