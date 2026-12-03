"""Validated 2.5D terrain grid with world-coordinate sampling.

This is a small, ROS-independent foundation. It is not yet a mapper or planner.
The z value is an elevation of the traversable surface at a given x/y cell.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np


class TerrainGridError(ValueError):
    """Raised when a terrain grid is inconsistent or queried incorrectly."""


@dataclass(frozen=True)
class TerrainGrid:
    """A regular XY grid carrying a single surface elevation per cell.

    Args:
        elevation: 2D float array (rows=y, columns=x), in meters.
        resolution: Cell width/height in meters.
        origin_x: World X coordinate of the lower-left grid corner.
        origin_y: World Y coordinate of the lower-left grid corner.
        observed: Optional boolean mask. False means unknown, not free space.
    """

    elevation: np.ndarray
    resolution: float
    origin_x: float = 0.0
    origin_y: float = 0.0
    observed: Optional[np.ndarray] = None

    def __post_init__(self) -> None:
        data = np.asarray(self.elevation, dtype=np.float32)
        if data.ndim != 2 or data.size == 0:
            raise TerrainGridError("elevation must be a non-empty 2D array")
        if not np.isfinite(self.resolution) or self.resolution <= 0:
            raise TerrainGridError("resolution must be a finite value greater than zero")
        if not np.isfinite(self.origin_x) or not np.isfinite(self.origin_y):
            raise TerrainGridError("grid origin must be finite")

        mask = self.observed
        if mask is None:
            mask_array = np.isfinite(data)
        else:
            mask_array = np.asarray(mask, dtype=bool)
            if mask_array.shape != data.shape:
                raise TerrainGridError("observed mask must have the same shape as elevation")
            mask_array = mask_array & np.isfinite(data)

        # Copy and mark arrays read-only so a frozen data object cannot be mutated indirectly.
        data = np.array(data, copy=True)
        mask_array = np.array(mask_array, copy=True)
        data.setflags(write=False)
        mask_array.setflags(write=False)
        object.__setattr__(self, "elevation", data)
        object.__setattr__(self, "observed", mask_array)

    @property
    def rows(self) -> int:
        return int(self.elevation.shape[0])

    @property
    def cols(self) -> int:
        return int(self.elevation.shape[1])

    @property
    def size_x(self) -> float:
        return self.cols * self.resolution

    @property
    def size_y(self) -> float:
        return self.rows * self.resolution

    def world_to_cell(self, x: float, y: float) -> Optional[Tuple[int, int]]:
        """Return (row, col) for a world coordinate, or None when out of bounds."""
        if not np.isfinite(x) or not np.isfinite(y):
            return None
        col = int(np.floor((x - self.origin_x) / self.resolution))
        row = int(np.floor((y - self.origin_y) / self.resolution))
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            return None
        return row, col

    def cell_center(self, row: int, col: int) -> Tuple[float, float]:
        """Return the world XY coordinate at the center of a cell."""
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            raise TerrainGridError("cell index is outside the grid")
        x = self.origin_x + (col + 0.5) * self.resolution
        y = self.origin_y + (row + 0.5) * self.resolution
        return float(x), float(y)

    def sample_height(self, x: float, y: float) -> Optional[float]:
        """Sample the containing cell's elevation; unknown cells return None."""
        index = self.world_to_cell(x, y)
        if index is None:
            return None
        row, col = index
        if not bool(self.observed[row, col]):
            return None
        value = float(self.elevation[row, col])
        return value if np.isfinite(value) else None
