# Roadmap

## M0 — Repository and UI foundation (current)

- [x] Define the product boundary and 3D navigation semantics.
- [x] Create repository skeleton, docs, GitHub templates, and CI.
- [x] Build an interactive visual console preview with a procedural 3D terrain viewport.
- [ ] Run environment preflight on the development PC.
- [ ] Create the GitHub remote and push the initial commit.

**Acceptance:** repository builds locally; UI starts; GitHub CI passes; platform assumptions are documented.

## M1 — Simulator and robot sensor baseline

- [ ] Select/create a simple quadruped robot model with a known URDF/Xacro and inertial properties.
- [ ] Spawn robot in Gazebo Fortress.
- [ ] Add 3D LiDAR and IMU plugins with correct frames and timestamps.
- [ ] Publish `/tf`, `/tf_static`, `/imu/data`, `/points` (names configurable).
- [ ] Record a reproducible rosbag2 dataset.

**Acceptance:** sensor rates and TF are validated; rosbag can be recorded and replayed; robot can move in simulation.

## M2 — SLAM and elevation map

- [ ] Integrate FAST-LIO2 behind a mapping adapter.
- [ ] Verify deskew, extrinsics, time synchronization, and map frame.
- [ ] Generate a layered elevation map from point cloud + pose.
- [ ] Visualize elevation, uncertainty, normals, and unknown cells in the console.
- [ ] Save/load immutable map artifacts with metadata.

**Acceptance:** a repeatable simulation route produces a coherent point cloud and elevation map.

## M3 — First terrain-aware 3D surface planner

- [ ] Define robot terrain capability profile (slope, step, roughness, clearance, width).
- [ ] Implement traversability layers and hard feasibility constraints.
- [ ] Implement A* over the elevation surface with XYZ waypoints.
- [ ] Display route height profile, risk profile, and rejected areas.
- [ ] Add a planner test suite with synthetic ramps, steps, gaps, and noisy maps.

**Acceptance:** planner returns valid XYZ routes around unsafe terrain and rejects infeasible goals.

## M4 — Local planner and locomotion adapter

- [ ] Define a robot-neutral motion command contract.
- [ ] Add quadruped simulator control adapter.
- [ ] Track route and replan from updated terrain observations.
- [ ] Add watchdog and software safety interlocks; verify hardware E-stop integration plan.

**Acceptance:** robot can execute a short safe route in simulation with closed-loop replanning.

## M5 — Data, experiments, and evaluation

- [ ] rosbag browser and replay controls.
- [ ] Experiment definitions and repeatable parameter snapshots.
- [ ] Metrics: route success, path length, planning latency, risk exposure, tracking error.
- [ ] Export experiment reports and compare runs.

## M6 — Volumetric 3D navigation and advanced capabilities

- [ ] Evaluate voxel / TSDF / ESDF representations for multi-level and overhang environments.
- [ ] Evaluate full 3D graph/search and body-envelope collision checking.
- [ ] Add footstep optimization and richer local motion planning.
- [ ] Add plugin SDK and remote fleet management only after core workflows stabilize.
