"""Streaming fixed-extent 2.5D elevation-map accumulator (ROS independent)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np


class ElevationMapError(ValueError):
    """Invalid elevation-map geometry, data or persisted artifact."""


class ElevationMap:
    """Immutable map snapshot. Unknown cells are NaN and count == 0."""

    def __init__(self, elevation, variance, normal_x, normal_y, normal_z, count,
                 resolution, origin_x, origin_y, frame_id):
        self.elevation = elevation
        self.variance = variance
        self.roughness = variance
        self.normal_x = normal_x
        self.normal_y = normal_y
        self.normal_z = normal_z
        self.count = count
        self.resolution = float(resolution)
        self.origin_x = float(origin_x)
        self.origin_y = float(origin_y)
        self.frame_id = str(frame_id)

    @property
    def observed(self):
        return self.count > 0

    @property
    def observed_cells(self):
        return int(np.count_nonzero(self.count))

    @property
    def total_points(self):
        return int(np.sum(self.count))

    def cell_centers(self):
        rows, cols = np.nonzero(self.observed)
        x = self.origin_x + (cols + 0.5) * self.resolution
        y = self.origin_y + (rows + 0.5) * self.resolution
        return np.column_stack((x, y, self.elevation[rows, cols])).astype(np.float32)


class ElevationMapAccumulator:
    """Online per-cell point count, height mean and height variance."""

    def __init__(self, resolution=0.10, width=20.0, height=20.0,
                 origin_x=-10.0, origin_y=-10.0, frame_id="map",
                 min_z=-3.0, max_z=3.0):
        values = (resolution, width, height, origin_x, origin_y, min_z, max_z)
        if not all(np.isfinite(v) for v in values):
            raise ElevationMapError("map geometry and height limits must be finite")
        if resolution <= 0 or width <= 0 or height <= 0 or min_z >= max_z:
            raise ElevationMapError("invalid map dimensions, resolution or height limits")
        self.resolution = float(resolution)
        self.width = float(width)
        self.height = float(height)
        self.cols = int(np.ceil(width / resolution))
        self.rows = int(np.ceil(height / resolution))
        self.origin_x = float(origin_x)
        self.origin_y = float(origin_y)
        self.frame_id = str(frame_id)
        self.min_z = float(min_z)
        self.max_z = float(max_z)
        shape = (self.rows, self.cols)
        self._count = np.zeros(shape, dtype=np.uint32)
        self._sum = np.zeros(shape, dtype=np.float64)
        self._sum_sq = np.zeros(shape, dtype=np.float64)

    def insert_points(self, points):
        """Insert Nx3 map-frame XYZ points; return accepted point count."""
        data = np.asarray(points, dtype=np.float64)
        if data.ndim != 2 or data.shape[1] < 3:
            raise ElevationMapError("points must be an Nx3-or-wider array")
        xyz = data[:, :3]
        valid = np.isfinite(xyz).all(axis=1)
        valid &= (xyz[:, 2] >= self.min_z) & (xyz[:, 2] <= self.max_z)
        safe_x = np.where(np.isfinite(xyz[:, 0]), xyz[:, 0], self.origin_x)
        safe_y = np.where(np.isfinite(xyz[:, 1]), xyz[:, 1], self.origin_y)
        cols = np.floor((safe_x - self.origin_x) / self.resolution).astype(np.int64)
        rows = np.floor((safe_y - self.origin_y) / self.resolution).astype(np.int64)
        valid &= (rows >= 0) & (rows < self.rows) & (cols >= 0) & (cols < self.cols)
        if not np.any(valid):
            return 0
        rows, cols, z = rows[valid], cols[valid], xyz[valid, 2]
        np.add.at(self._count, (rows, cols), 1)
        np.add.at(self._sum, (rows, cols), z)
        np.add.at(self._sum_sq, (rows, cols), z * z)
        return int(z.size)

    def snapshot(self):
        observed = self._count > 0
        elevation = np.full(self._count.shape, np.nan, dtype=np.float32)
        variance = np.full(self._count.shape, np.nan, dtype=np.float32)
        mean = np.zeros(self._count.shape, dtype=np.float64)
        mean[observed] = self._sum[observed] / self._count[observed]
        elevation[observed] = mean[observed]
        variance[observed] = np.maximum(
            self._sum_sq[observed] / self._count[observed] - mean[observed] ** 2, 0.0
        )
        filled = np.where(observed, elevation, 0.0)
        if self.rows > 1 and self.cols > 1:
            grad_y, grad_x = np.gradient(filled, self.resolution)
        else:
            grad_x = np.zeros_like(filled)
            grad_y = np.zeros_like(filled)
        nx, ny, nz = -grad_x, -grad_y, np.ones_like(filled)
        norm = np.sqrt(nx * nx + ny * ny + nz * nz)
        normal_valid = observed.copy()
        if self.rows > 2 and self.cols > 2:
            normal_valid[1:-1, 1:-1] &= (
                observed[:-2, 1:-1] & observed[2:, 1:-1] &
                observed[1:-1, :-2] & observed[1:-1, 2:]
            )
        else:
            normal_valid[:] = False
        normals = [
            np.where(normal_valid, component / norm, np.nan).astype(np.float32)
            for component in (nx, ny, nz)
        ]
        arrays = [elevation, variance, *normals, self._count.copy()]
        for array in arrays:
            array.setflags(write=False)
        return ElevationMap(
            arrays[0], arrays[1], arrays[2], arrays[3], arrays[4], arrays[5],
            self.resolution, self.origin_x, self.origin_y, self.frame_id,
        )

    def save(self, path):
        destination = Path(path).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + ".tmp.npz")
        metadata = {
            "format": "terranav-elevation-map-v1", "resolution": self.resolution,
            "width": self.width, "height": self.height, "origin_x": self.origin_x,
            "origin_y": self.origin_y, "frame_id": self.frame_id,
            "min_z": self.min_z, "max_z": self.max_z,
        }
        np.savez_compressed(
            temporary, metadata=np.asarray(json.dumps(metadata)),
            count=self._count, sum=self._sum, sum_sq=self._sum_sq,
        )
        temporary.replace(destination)
        return destination

    @classmethod
    def load(cls, path):
        source = Path(path).expanduser()
        try:
            with np.load(source, allow_pickle=False) as archive:
                metadata = json.loads(str(archive["metadata"].item()))
                if metadata.get("format") != "terranav-elevation-map-v1":
                    raise ElevationMapError("unsupported elevation map format")
                result = cls(
                    resolution=metadata["resolution"], width=metadata["width"],
                    height=metadata["height"], origin_x=metadata["origin_x"],
                    origin_y=metadata["origin_y"], frame_id=metadata["frame_id"],
                    min_z=metadata["min_z"], max_z=metadata["max_z"],
                )
                for key in ("count", "sum", "sum_sq"):
                    value = archive[key]
                    if value.shape != result._count.shape:
                        raise ElevationMapError("stored map dimensions are inconsistent")
                    setattr(result, f"_{key}", np.array(value, copy=True))
                return result
        except (OSError, KeyError, ValueError) as exc:
            if isinstance(exc, ElevationMapError):
                raise
            raise ElevationMapError(f"could not load elevation map: {exc}") from exc
