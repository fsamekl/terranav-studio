# ADR-0001: Initial platform baseline

- Status: Accepted for Milestone 0; review before hardware deployment
- Date: 2026-12-03

## Context

The project needs a reproducible simulation-first robotics stack and should reuse the existing development environment where practical. The initial development baseline is Ubuntu 22.04, ROS 2 Humble, and Gazebo Fortress.

## Decision

1. Keep ROS 2 Humble + Gazebo Fortress as the initial simulation baseline.
2. Keep all robotics algorithms in ROS 2 packages or standalone libraries; keep the web console separate.
3. Use Vue 3 + TypeScript + Three.js for the UI and 3D rendering.
4. Use a layered elevation/traversability map as the first ground-robot 3D navigation representation.
5. Keep an explicit extension path for voxel/TSDF/ESDF volumetric mapping and planning.
6. Keep GPU-specific elevation mapping optional until CUDA, Python, ROS, and package versions have been tested together.

## Rationale

The ROS/Gazebo compatibility matrix lists Gazebo Fortress as the pairing for ROS 2 Humble. Newer ROS/Gazebo lines are available, but changing the OS/ROS distribution at project start would add migration work before the first simulation milestone.

The current upstream `elevation_mapping_cupy` documentation targets Ubuntu 24.04 + ROS 2 Jazzy, while its GitHub releases include a v2.0.0 migration for ROS 2 Humble with a tested Ubuntu 22.04 / Humble / CUDA 11.x and 12.x configuration. Therefore the GPU mapper is not a hard first-day dependency; if used on Humble, pin and test the Humble release rather than following the current Jazzy installation guide.

## Consequences

- Humble-specific package versions and launch conventions must be pinned.
- A future move to Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic should be tracked as a deliberate migration ADR, not mixed into the initial workspace.
- The first elevation-map prototype should remain CPU-capable and independently testable.
- Check the actual installed CUDA toolkit/runtime rather than relying only on the NVIDIA driver version.

## References

- Gazebo / ROS compatibility: https://gazebosim.org/docs/fortress/ros_installation/
- `elevation_mapping_cupy` releases: https://github.com/leggedrobotics/elevation_mapping_cupy/releases
- Current `elevation_mapping_cupy` installation docs: https://leggedrobotics.github.io/elevation_mapping_cupy/getting_started/installation.html
