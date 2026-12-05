import numpy as np
import pytest

from analysis.preprocessing.transformations import (
    acceleration_magnitude,
    remove_gravity_offset,
    remove_dc_component,
)


def test_acceleration_magnitude():
    result = acceleration_magnitude(
        [3.0],
        [4.0],
        [0.0],
    )

    np.testing.assert_allclose(result, [5.0])


def test_magnitude_orientation_independent():
    result = acceleration_magnitude(
        [9.81, 0, 0],
        [0, 9.81, 0],
        [0, 0, 9.81],
    )

    np.testing.assert_allclose(
        result,
        [9.81, 9.81, 9.81],
    )


def test_invalid_axis_shapes():
    with pytest.raises(ValueError):
        acceleration_magnitude(
            [1, 2],
            [1],
            [1, 2],
        )


def test_remove_gravity_offset():
    result = remove_gravity_offset(
        [9.81, 10.81, 8.81]
    )

    np.testing.assert_allclose(
        result,
        [0, 1, -1],
        atol=1e-10,
    )


def test_remove_dc_component():
    result = remove_dc_component(
        [9.0, 10.0, 11.0]
    )

    np.testing.assert_allclose(
        result,
        [-1, 0, 1],
    )
