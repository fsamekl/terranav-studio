# TerraNav Studio

**3D SLAM · Terrain Mapping · 3D Surface Navigation · Robotics Console**

TerraNav Studio is a modular robotics engineering platform for building, visualizing, testing, and evaluating 3D terrain-aware navigation systems. The first target is a legged ground robot (quadruped), with a simulator-first workflow and replaceable robot/sensor adapters.

> Project status: **Foundation / Milestone 0**. The console currently contains a front-end design preview and an initial terrain-map core skeleton. It is not yet connected to ROS 2, Gazebo, a real robot, or a production navigation stack.

## Product goals

- A high-quality web console for robot status, 3D scenes, mapping, navigation, data, experiments, and system configuration.
- 3D terrain understanding, not just a 2D occupancy grid generated from a point cloud.
- A surface-constrained 3D route represented by `(x, y, z, heading)` and scored for slope, roughness, step height, clearance, and uncertainty.
- A clean separation between algorithms, robot-specific control adapters, simulation, backend orchestration, and the web UI.
- Reproducible engineering through GitHub issues, pull requests, CI, ADRs, versioned configs, and experiment metadata.

## What “3D navigation” means in this project

The initial target is **terrain-following 3D navigation for a ground robot**. The robot moves over a terrain surface, so the first planning representation is a 2.5D elevation/traversability map whose path points carry real world height `z`. It is not a planar Nav2 route disguised as 3D.

The design keeps an extension point for full 3D volumetric planning (voxel/TSDF/ESDF) where multi-level spaces, overhangs, tunnels, or free-space motion require it. Footstep planning and gait execution are separate downstream stages.

## Initial technology baseline

| Layer | Initial choice | Notes |
|---|---|---|
| OS / ROS | Ubuntu 22.04 + ROS 2 Humble | Existing development baseline; record exact package versions in `docs/decisions/ADR-0001-platform-baseline.md`. |
| Simulator | Gazebo Fortress via the ROS Humble pairing | Keep simulator and ROS integration on the supported pairing. |
| Robot description | URDF / Xacro + `robot_state_publisher` | Robot model is replaceable. |
| LiDAR-inertial SLAM | FAST-LIO2, with GLIM as a later alternative | Isolated behind a mapping adapter. |
| Elevation representation | `grid_map`-style layered map; custom CPU prototype first | GPU elevation mapping can be evaluated after dependency compatibility checks. |
| Navigation | Terrain cost layers + surface-constrained graph search; later local foothold planning | Do not treat Nav2 2D as the 3D planner. Nav2 may remain an optional planar baseline. |
| Backend | Python + FastAPI; ROS 2 integration in dedicated adapters | Do not block web requests on long-running ROS processes. |
| Frontend | Vue 3 + TypeScript + Vite + Three.js + Pinia | Dark, high-density engineering UI; 3D viewport is a first-class workspace. |
| Engineering | Git + GitHub Actions + pytest + ESLint | CI should not require a full ROS installation for basic checks. |

## Repository layout

```text
terranav-studio/
├── apps/console/                 # Vue 3 + Three.js web console
├── services/api/                 # FastAPI service (next milestone)
├── ros2_ws/src/
│   ├── terrain_nav_core/         # ROS-independent terrain data and algorithms
│   ├── terrain_nav_bringup/      # Launch/config entry points
│   ├── terrain_nav_description/  # URDF/Xacro and robot model adapters
│   ├── terrain_nav_sim/          # Gazebo worlds and simulated sensors
│   ├── terrain_nav_perception/   # Point cloud / terrain perception
│   ├── terrain_nav_mapping/      # SLAM and elevation-map adapters
│   ├── terrain_nav_planning/     # Global 3D-surface and local planning
│   └── terrain_nav_control/      # Robot-specific velocity/locomotion adapters
├── configs/                      # Versioned platform and robot profiles
├── datasets/                     # .gitkeep only; large bags/maps stay out of Git
├── docs/                         # Architecture, ADRs, roadmap, operations
├── scripts/                      # Environment checks and developer helpers
└── .github/                      # CI, issue templates, PR template
```

## Quick start: inspect the environment

```bash
chmod +x scripts/check_environment.sh
./scripts/check_environment.sh
```

The script is read-only. It reports OS, ROS, Gazebo, Python, Node.js, colcon, and GPU visibility; it does not install or modify packages.

## Start the web console preview

```bash
cd apps/console
npm install
npm run dev
```

The first screen is a **design/visualization preview** using a procedurally generated terrain mesh. It is not live sensor data. ROS 2 and backend integration are planned for subsequent milestones.

## Build the ROS 2 workspace

After sourcing ROS 2 Humble:

```bash
cd ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

At this milestone, `terrain_nav_core` is intentionally ROS-independent and minimal. Other ROS packages are architecture placeholders; they will become buildable packages as their milestones begin.

## GitHub project workflow

Use small, reviewable milestones:

1. Create an Issue before starting a feature or fix.
2. Create a branch such as `feat/elevation-map-core` or `fix/terrain-grid-validation`.
3. Keep a pull request focused on one deliverable.
4. Require CI checks before merge.
5. Record architecture-affecting decisions in `docs/decisions/`.
6. Keep datasets, rosbag files, PCD maps, model weights, build outputs, and secrets out of Git.

GitHub CLI publish commands:

```bash
git init
git add .
git commit -m "chore: bootstrap TerraNav Studio"
gh auth login
gh repo create terranav-studio --private --source=. --remote=origin --push
```

Change `--private` to `--public` only when you are ready to publish the code and have checked third-party licenses and assets.

## Milestones

See [`docs/roadmap.md`](docs/roadmap.md). The first acceptance target is: **a reproducible simulator robot + LiDAR/IMU data + SLAM output + elevation map + a visible 3D terrain viewport**. Then implement the terrain-aware 3D route planner and locomotion interface.

## License

Project scaffolding is provided under the MIT License. Third-party algorithms, models, maps, and assets retain their own licenses; see `docs/THIRD_PARTY_NOTICES.md` as dependencies are added.
