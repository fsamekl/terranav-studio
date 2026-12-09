import numpy as np
import pytest

from terrain_nav_core import xyz_from_read_points


def test_humble_structured_array_is_converted_to_xyz():
    points = np.array(
        [(1.0, 2.0, 3.0, 100), (4.0, 5.0, 6.0, 200)],
        dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("intensity", "<f4")],
    )
    result = xyz_from_read_points(points)
    assert result.dtype == np.float64
    np.testing.assert_allclose(result, [[1, 2, 3], [4, 5, 6]])


def test_tuple_iterable_is_converted_to_xyz():
    result = xyz_from_read_points([(1, 2, 3), (4, 5, 6)])
    np.testing.assert_allclose(result, [[1, 2, 3], [4, 5, 6]])


def test_empty_and_missing_fields_are_handled():
    assert xyz_from_read_points(np.empty(
        0, dtype=[("x", "f4"), ("y", "f4"), ("z", "f4")]
    )).shape == (0, 3)
    with pytest.raises(ValueError, match="missing XYZ"):
        xyz_from_read_points(np.array([(1, 2)], dtype=[("x", "f4"), ("y", "f4")]))


def test_non_triplet_data_is_rejected():
    with pytest.raises(ValueError, match="triplets"):
        xyz_from_read_points([1, 2, 3, 4])
