import numpy as np
import pytest

from terrain_nav_core import TerrainGrid, TerrainGridError


def test_world_to_cell_and_center_round_trip():
    grid = TerrainGrid(
        elevation=np.zeros((4, 5), dtype=np.float32),
        resolution=0.5,
        origin_x=-1.0,
        origin_y=2.0,
    )
    x, y = grid.cell_center(2, 3)
    assert grid.world_to_cell(x, y) == (2, 3)


def test_out_of_bounds_returns_none():
    grid = TerrainGrid(np.zeros((2, 2)), resolution=1.0)
    assert grid.world_to_cell(-0.01, 0.5) is None
    assert grid.sample_height(2.0, 0.5) is None


def test_unknown_cell_is_not_free_or_zero_height():
    heights = np.array([[1.0, np.nan], [2.0, 3.0]], dtype=np.float32)
    grid = TerrainGrid(heights, resolution=1.0)
    assert grid.sample_height(1.5, 0.5) is None
    assert grid.sample_height(0.5, 0.5) == pytest.approx(1.0)


def test_mask_shape_must_match():
    with pytest.raises(TerrainGridError):
        TerrainGrid(np.zeros((2, 2)), resolution=1.0, observed=np.ones((3, 3)))


def test_invalid_resolution_is_rejected():
    with pytest.raises(TerrainGridError):
        TerrainGrid(np.zeros((2, 2)), resolution=0.0)
