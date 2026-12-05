
import numpy as np
from numpy.typing import ArrayLike, NDArray


def compute_fft(
    signal: ArrayLike,
    sample_rate_hz: float,
    remove_mean: bool = True,
    apply_window: bool = True,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Calculate the one-sided amplitude spectrum."""

    signal = np.asarray(signal, dtype=float)

    if signal.ndim != 1 or len(signal) < 4:
        raise ValueError("Expected a 1D signal with at least 4 samples")

    if sample_rate_hz <= 0:
        raise ValueError("Sample rate must be positive")

    if not np.all(np.isfinite(signal)):
        raise ValueError("Signal contains invalid values")

    if remove_mean:
        signal = signal - np.mean(signal)

    n = len(signal)

    if apply_window:
        window = np.hanning(n)
    else:
        window = np.ones(n)

    windowed_signal = signal * window

    fft_values = np.fft.rfft(windowed_signal)

    frequencies = np.fft.rfftfreq(
        n,
        d=1.0 / sample_rate_hz,
    )

    amplitudes = np.abs(fft_values) / np.sum(window)

    # Convert to a one-sided amplitude spectrum.
    if n % 2 == 0:
        amplitudes[1:-1] *= 2
    else:
        amplitudes[1:] *= 2

    return frequencies, amplitudes


def dominant_frequency(
    signal: ArrayLike,
    sample_rate_hz: float,
    min_frequency: float = 0.5,
    max_frequency: float = 5.0,
) -> float:
    """Find the dominant frequency in a given range."""

    if not 0 <= min_frequency < max_frequency <= sample_rate_hz / 2:
        raise ValueError("Invalid frequency range")

    frequencies, amplitudes = compute_fft(
        signal,
        sample_rate_hz,
    )

    mask = (
        (frequencies >= min_frequency)
        & (frequencies <= max_frequency)
    )

    if not np.any(mask):
        raise ValueError("No frequency bins in selected range")

    selected_frequencies = frequencies[mask]
    selected_amplitudes = amplitudes[mask]

    if np.max(selected_amplitudes) <= 1e-12:
        raise ValueError("No measurable frequency component")

    index = np.argmax(selected_amplitudes)

    return float(selected_frequencies[index])
