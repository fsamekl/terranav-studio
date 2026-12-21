# Roadmap

## M0 — Repository and UI foundation

- [x] Define product boundary and surface-constrained 3D navigation semantics.
- [x] Create repository skeleton, documentation, GitHub templates and CI.
- [x] Build Vue + Three.js console foundation.
- [x] Add the initial ROS-independent terrain grid.
- [x] Establish Ubuntu 22.04 + ROS 2 Humble + Gazebo Fortress baseline.

**Acceptance:** repository, frontend and core foundation exist. Local CI and preflight are checked separately.

## M1 — Simulator, high-level motion contract and live console

### M1.1 Robot description
- [x] Create a replaceable quadruped URDF/Xacro with sensor mounting frames.
- [x] Spawn it in Gazebo Fortress.
- [x] Keep joint topology for model geometry and TF; do not require active joint controllers for the navigation milestones.

**Observed on development PC:** the model and test world spawned successfully.

### M1.2 Simulated sensors and ROS bridge
- [x] Add Gazebo Fortress GPU LiDAR and IMU sensors.
- [x] Bridge PointCloud2 and Imu to ROS 2.
- [x] Validate LiDAR frame `lidar_link` and IMU frame `imu_link`.
- [x] Validate fixed transforms from `base_link` to both sensor links.
- [x] Verify measured rates: LiDAR approximately 10 Hz; IMU approximately 200 Hz.
- [x] Add warehouse and library Gazebo Fortress sample worlds.
- [x] Replace the main warehouse racks/pallet stacks and library bookcases with locally cached Gazebo Fuel model references.
- [ ] Validate downloaded model assets, collision geometry and rendering on the target Fortress machine.
- [x] Add a Mid-360-like GPU LiDAR profile (field-of-view/range/rate approximation only).
- [x] Add repeatable rosbag2 record/replay helper scripts and documented topic set.
- [ ] Run record/replay acceptance on the target Ubuntu 22.04 + Humble machine.

**Simulation profile:** the Mid-360-like sensor uses a 500 × 40 angular raster, 360° × 59° FOV, 10 Hz and 40 m range. It is not a Livox non-repetitive scan emulator; see [simulation guide](simulation_scenes_and_mid360.md).

### M1.3 Robot-neutral high-level motion interface
- [x] Define `/terranav/cmd_vel` using `geometry_msgs/msg/Twist`.
- [x] Define software E-stop, odometry and adapter-status topics.
- [x] Add a kinematic-only Gazebo adapter with speed limits and command timeout.
- [ ] Run and validate the SetEntityPose service bridge on the local machine.
- [ ] Verify watchdog and software E-stop behaviour.

**Boundary:** TerraNav does not control joints or implement gait/balance. A future hardware adapter translates the internal contract to the chosen vendor SDK. The simulator adapter sets model pose and does not validate physical locomotion.

### M1.4 Runtime data and TF integration
- [x] Add a combined simulation launch entry for Gazebo, sensor bridges, clock and motion adapter.
- [x] Publish an adapter odometry estimate and `odom → base_link` TF.
- [ ] Verify end-to-end TF tree and timestamps after combined launch.
- [x] Add repeatable record/replay scripts for sensor/odometry topics.
- [ ] Record and replay a short sensor/odometry rosbag on the target machine.

### M1.5 Web console connection
- [x] Add rosbridge WebSocket client to the Vue console.
- [x] Decode PointCloud2 using field offsets, point step, row step and endianness.
- [x] Render a bounded live sensor-local point cloud.
- [x] Display IMU, odometry, connection and adapter telemetry.
- [x] Add simulation-only high-level command controls.
- [ ] Build/typecheck on the development PC and verify live visual output.

**M1 acceptance:** a single launch starts the simulator, bridges, odometry/motion shim and local rosbridge; the console displays live point cloud, IMU, odometry and connection state. Acceptance is not complete until the local end-to-end run succeeds.

### M1.6 Urban Circuit 02 environment (PR #7; pending local acceptance)
- [x] Add Fuel world preparation and local model URI rewrite scripts.
- [x] Add external SDF path support to simulation launch.
- [ ] Validate local Fuel resource resolution, Fortress rendering, robot spawn pose, ROS bridges, TF and console on the target machine.
- [ ] Record/replay a rosbag2 session in this world.

**Status:** code is in the open PR #7 branch. Do not mark this scene as runtime-accepted until the local checklist passes.

## M2 — LiDAR-inertial SLAM and elevation map

- [x] Add a ROS-independent bounded 2.5D elevation accumulator with per-cell point count, mean height, variance/roughness proxy and surface normals.
- [x] Add a ROS 2 mapper that transforms timestamped PointCloud2 scans into a configurable map frame through TF.
- [x] Publish elevation-cell cloud, layered surface cloud (XYZ, variance, normal XYZ, count), trajectory and JSON status.
- [x] Save/load compressed map artifacts with frame and geometry metadata.
- [x] Add the light console map-coverage panel and live map-frame surface visualization.
- [ ] Integrate and validate FAST-LIO2 or GLIM on the target LiDAR/IMU; verify extrinsics, clock alignment, deskew and loop/route consistency.
- [ ] Evaluate a Fortress-compatible Livox non-repetitive beam-pattern simulator and driver-compatible point-time output.

**Software acceptance:** the mapper can be exercised with M1 odometry and produces persistent map-frame elevation products. **Hardware SLAM acceptance remains open** until a real LiDAR-inertial backend is calibrated and validated. See [M2 acceptance](M2_ACCEPTANCE.md).

## M3 — Terrain understanding and 3D surface planning

- Define robot terrain capability profiles from verified specifications and tests.
- Estimate slope, roughness, step geometry, clearance, gaps and confidence.
- Apply hard feasibility constraints and risk-aware traversability costs.
- Implement surface-constrained A* with XYZ + heading waypoints.
- Add terrain behaviour annotations (normal walking, special vendor mode, reject/stop).
- Test ramps, stairs, gaps, obstacles, unknown regions and noisy maps.

**Acceptance:** unsafe terrain is rejected; feasible goals receive XYZ routes and explicit behaviour annotations. A geometrically feasible route is not a proof of gait execution.

## M4 — Closed-loop navigation and vendor SDK adapters

- Track the global route with local obstacle updates and replanning.
- Translate motion behaviours to vendor high-level SDK capabilities.
- Add hardware adapter health, command lease, watchdog and E-stop integration.
- Validate on the target robot under controlled safety procedures.

## M5 — Data, experiments and evaluation

- [ ] rosbag2 import, browser and replay controls (reserved interface; not implemented yet).
- Repeatable experiment definitions and configuration snapshots.
- Metrics: route success, path length, planning latency, risk exposure, tracking error, stop/replan events.
- Export reports and compare runs.

## M6 — Volumetric 3D extension

- Evaluate voxel / TSDF / ESDF representations for overhangs, tunnels and multi-level environments.
- Add 3D body-envelope collision checking and volumetric path search where required.
- Keep low-level gait and joint control outside TerraNav unless a later research objective explicitly requires it.
