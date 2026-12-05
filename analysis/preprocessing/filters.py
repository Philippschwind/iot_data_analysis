
import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.signal import butter, sosfiltfilt


def butterworth_filter(
    signal: ArrayLike,
    sample_rate_hz: float,
    cutoff: float | tuple[float, float],
    filter_type: str = "bandpass",
    order: int = 4,
) -> NDArray[np.float64]:
    """Apply an offline zero-phase Butterworth filter."""

    signal = np.asarray(signal, dtype=float)

    if signal.ndim != 1 or signal.size == 0:
        raise ValueError("Expected a non-empty 1D signal")

    if not np.all(np.isfinite(signal)):
        raise ValueError("Signal contains invalid values")

    if sample_rate_hz <= 0:
        raise ValueError("Sample rate must be positive")

    if not isinstance(order, int) or order < 1:
        raise ValueError("Filter order must be a positive integer")

    valid_types = {
        "lowpass",
        "highpass",
        "bandpass",
        "bandstop",
    }

    if filter_type not in valid_types:
        raise ValueError(f"Unknown filter type: {filter_type}")

    sos = butter(
        N=order,
        Wn=cutoff,
        btype=filter_type,
        fs=sample_rate_hz,
        output="sos",
    )

    return sosfiltfilt(sos, signal)


def filter_step_signal(
    signal: ArrayLike,
    sample_rate_hz: float = 50.0,
    lowcut: float = 0.5,
    highcut: float = 4.0,
    order: int = 4,
) -> NDArray[np.float64]:
    """Filter acceleration for step detection."""

    return butterworth_filter(
        signal=signal,
        sample_rate_hz=sample_rate_hz,
        cutoff=(lowcut, highcut),
        filter_type="bandpass",
        order=order,
    )
