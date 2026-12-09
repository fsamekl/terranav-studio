import numpy as np
import pytest

from terrain_nav_core import ElevationMapAccumulator, ElevationMapError


def test_points_accumulate_to_cell_mean_and_variance():
    mapper = ElevationMapAccumulator(resolution=1.0, width=2.0, height=2.0,
                                     origin_x=0.0, origin_y=0.0)
    accepted = mapper.insert_points(np.array([
        [0.1, 0.1, 1.0], [0.2, 0.2, 3.0], [1.2, 0.2, 2.0],
        [4.0, 0.0, 0.0], [0.0, 0.0, np.nan],
    ]))
    result = mapper.snapshot()
    assert accepted == 3
    assert result.elevation[0, 0] == pytest.approx(2.0)
    assert result.variance[0, 0] == pytest.approx(1.0)
    assert result.count[0, 0] == 2
    assert result.observed_cells == 2


def test_unknown_cells_remain_nan_not_zero():
    mapper = ElevationMapAccumulator(resolution=1.0, width=2.0, height=2.0)
    result = mapper.snapshot()
    assert not result.observed.any()
    assert np.isnan(result.elevation).all()


def test_invalid_geometry_and_points_are_rejected():
    with pytest.raises(ElevationMapError):
        ElevationMapAccumulator(resolution=0)
    mapper = ElevationMapAccumulator()
    with pytest.raises(ElevationMapError):
        mapper.insert_points(np.zeros((4, 2)))


def test_map_save_and_load_round_trip(tmp_path):
    mapper = ElevationMapAccumulator(resolution=0.5, width=2.0, height=2.0,
                                     origin_x=-1.0, origin_y=-1.0, frame_id="odom")
    mapper.insert_points(np.array([[0.1, 0.1, 0.8], [0.2, 0.2, 1.0]]))
    path = mapper.save(tmp_path / "map.npz")
    loaded = ElevationMapAccumulator.load(path)
    assert loaded.frame_id == "odom"
    assert loaded.snapshot().elevation[2, 2] == pytest.approx(0.9)
    assert loaded.snapshot().count[2, 2] == 2


def test_map_cell_centres_are_world_coordinates():
    mapper = ElevationMapAccumulator(resolution=1.0, width=2.0, height=2.0,
                                     origin_x=-1.0, origin_y=-1.0)
    mapper.insert_points(np.array([[0.1, 0.1, 0.5]]))
    point = mapper.snapshot().cell_centers()[0]
    assert point[0] == pytest.approx(0.5)
    assert point[1] == pytest.approx(0.5)
    assert point[2] == pytest.approx(0.5)
