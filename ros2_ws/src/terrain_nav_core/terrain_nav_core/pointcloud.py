"""PointCloud conversion helpers that do not depend on ROS imports."""
from __future__ import annotations

import numpy as np


def xyz_from_read_points(raw_points) -> np.ndarray:
    """Convert sensor_msgs_py.read_points output to a float64 (N, 3) XYZ array.

    ROS 2 Humble may return a NumPy structured array with named x/y/z fields.
    Iterable tuples are also accepted for compatibility with other versions.
    """
    if isinstance(raw_points, np.ndarray):
        values = raw_points
    else:
        values = np.asarray(raw_points)
        if values.ndim == 0 and values.dtype.names is None:
            values = np.asarray(list(raw_points))

    if values.size == 0:
        return np.empty((0, 3), dtype=np.float64)

    names = values.dtype.names
    if names is not None:
        missing = [field for field in ("x", "y", "z") if field not in names]
        if missing:
            raise ValueError(f"PointCloud is missing XYZ fields: {', '.join(missing)}")
        xyz = np.column_stack((values["x"], values["y"], values["z"]))
    else:
        try:
            xyz = np.asarray(values, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise ValueError("PointCloud points must contain numeric XYZ values") from exc
        if xyz.ndim == 1:
            if xyz.size % 3:
                raise ValueError("Flat PointCloud values must contain XYZ triplets")
            xyz = xyz.reshape((-1, 3))
        elif xyz.ndim == 2 and xyz.shape[1] >= 3:
            xyz = xyz[:, :3]
        else:
            raise ValueError("PointCloud points must be an Nx3-or-wider array")

    if xyz.ndim != 2 or xyz.shape[1] != 3:
        raise ValueError("PointCloud XYZ fields must form an Nx3 array")
    return np.asarray(xyz, dtype=np.float64)
