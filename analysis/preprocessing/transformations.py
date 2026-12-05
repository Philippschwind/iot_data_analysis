
import numpy as np
from numpy.typing import ArrayLike, NDArray


def acceleration_magnitude(
    x: ArrayLike,
    y: ArrayLike,
    z: ArrayLike,
) -> NDArray[np.float64]:
    """Calculate the magnitude of 3D acceleration."""

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    z = np.asarray(z, dtype=float)

    if not (x.shape == y.shape == z.shape):
        raise ValueError("Acceleration axes must have equal shapes")

    return np.sqrt(x**2 + y**2 + z**2)


def remove_gravity_offset(
    magnitude: ArrayLike,
    gravity: float = 9.81,
) -> NDArray[np.float64]:
    """Remove the nominal gravitational offset."""

    magnitude = np.asarray(magnitude, dtype=float)

    return magnitude - gravity


def remove_dc_component(
    signal: ArrayLike,
) -> NDArray[np.float64]:
    """Remove the mean value of a signal."""

    signal = np.asarray(signal, dtype=float)

    if signal.size == 0:
        raise ValueError("Signal must not be empty")

    return signal - np.mean(signal)
