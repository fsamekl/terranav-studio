# TerraNav Studio

**3D SLAM · Terrain Understanding · 3D Surface Navigation · Robotics Console**

TerraNav Studio is a modular robotics engineering platform for building, visualizing, testing and evaluating terrain-aware navigation for legged ground robots. The simulator baseline is a replaceable quadruped model in Ubuntu 22.04 + ROS 2 Humble + Gazebo Fortress, with warehouse, library and (pending local acceptance) Urban Circuit 02 sample worlds.

> Current development state: M1.1 and M1.2 have been exercised locally. M1.3–M1.5 passed repository CI; local end-to-end acceptance is tracked in docs/M1_ACCEPTANCE.md. M2 adds an odometry/SLAM-backend-agnostic elevation mapper; true LiDAR-inertial SLAM still requires a hardware/backend acceptance run.

## Project boundary

TerraNav owns perception, mapping, terrain interpretation, route planning and high-level behaviour decisions. It does **not** own joint-level motor control, gait generation or body balance. A robot-specific adapter translates the internal high-level motion contract to the selected vendor SDK; the onboard locomotion controller executes it.

The first navigation representation is a terrain-following 2.5D elevation/traversability map whose route points carry real `(x, y, z, heading)`. Full volumetric planning (voxel/TSDF/ESDF) is a later extension for overhangs, tunnels and multi-level space.

## Repository layout

```text
apps/console/                         Vue + Three.js console
configs/                              platform and robot profiles
docs/                                 architecture, decisions and roadmap
ros2_ws/src/terrain_nav_core/         ROS-independent terrain/elevation data structures
ros2_ws/src/terrain_nav_mapping/     ROS 2 TF-based elevation mapping adapter
ros2_ws/src/terrain_nav_control/      high-level motion contract + sim adapter
ros2_ws/src/terrain_nav_bringup/      combined M1 simulation launch
ros2_ws/src/terranav_description/     quadruped URDF/Xacro + Gazebo world
scripts/                              environment, build and validation helpers
services/api/                         future authenticated orchestration API
```

## M1: one-command simulator and live console

Install the ROS 2 and Gazebo dependencies (ROS 2 Humble + Fortress are the project's selected pairing):

```bash
sudo apt update
sudo apt install -y ros-humble-ros-gz ros-humble-xacro \
  ros-humble-robot-state-publisher ros-humble-rosbridge-server \
  ros-humble-tf2-ros ros-humble-geometry-msgs ros-humble-nav-msgs \
  ros-humble-std-msgs ros-humble-rosgraph-msgs python3-colcon-common-extensions
```

Build the workspace:

```bash
cd ~/Desktop/terranav-studio
source /opt/ros/humble/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

Start Gazebo, bridges, high-level kinematic simulation adapter and rosbridge:

```bash
cd ~/Desktop/terranav-studio
./scripts/start_m1_simulation.sh warehouse  # 工厂仓储场景（默认）
# 或：./scripts/start_m1_simulation.sh library  # 图书馆场景
```

The kinematic adapter consumes `/terranav/cmd_vel` and applies body pose updates through Gazebo `SetEntityPose`. It has a speed limit, command timeout and software stop input. **It is not a physical locomotion simulation:** no gait, joint actuation, foothold contact or stair-climbing physics is modelled.

In another terminal, start the web console:

```bash
cd ~/Desktop/terranav-studio/apps/console
npm install
npm run dev
```

Open the Vite URL printed by the command (normally `http://127.0.0.1:5173`). The console connects to `ws://127.0.0.1:9090` by default. Override the endpoint by copying `apps/console/.env.example` to `.env.local` and changing `VITE_ROSBRIDGE_URL`.

## M2 elevation mapping

Build the mapping package after starting the M1 simulation (or a SLAM backend that provides the configured TF tree):

```bash
source /opt/ros/humble/setup.bash
cd ~/Desktop/terranav-studio/ros2_ws
colcon build --symlink-install --packages-up-to terrain_nav_mapping
source install/setup.bash
ros2 launch terrain_nav_mapping mapping.launch.py
```

The mapper consumes the LiDAR cloud, transforms it into `odom` by timestamped TF, accumulates a 2.5D elevation grid and publishes `/terranav/mapping/elevation_points`, `/terranav/mapping/surface_cloud`, `/terranav/mapping/trajectory` and `/terranav/mapping/status`. Save/load services are documented in [M2 acceptance](docs/M2_ACCEPTANCE.md). This M1 odometry-assisted simulation is not a LiDAR-inertial SLAM result.

## M1 verification

In another terminal:

```bash
cd ~/Desktop/terranav-studio
./scripts/verify_m1.sh
```

Key expected interfaces:

| Topic | Type | Expected |
|---|---|---|
| `/terranav/lidar/points/points` | PointCloud2 | about 10 Hz; `frame_id=lidar_link` |
| `/terranav/imu` | Imu | about 200 Hz; `frame_id=imu_link` |
| `/terranav/odom` | Odometry | 20 Hz adapter estimate |
| `/terranav/robot/status` | String | `KINEMATIC_SIMULATION_READY` |
| `/tf` | TFMessage | `odom → base_link` plus robot_state_publisher sensor transforms |

The front-end viewport shows the sensor-local PointCloud2 scan in `lidar_link`, transformed to the base-link display convention using the fixed sensor mount. It is not yet a global SLAM map.

## Development checks

```bash
# Frontend build/type check
cd apps/console
npm run build

# ROS-independent core tests
cd ../../ros2_ws
source /opt/ros/humble/setup.bash
colcon test --packages-select terrain_nav_core
```

The CI pipeline performs the frontend build and ROS-independent core tests. ROS/Gazebo runtime acceptance must be run on the development machine.

## Safety and deployment

rosbridge is a local development bridge, not an authenticated production API. Do not expose port 9090 to an untrusted LAN or the Internet. Do not launch the kinematic simulator adapter on a real robot. A hardware adapter must be based on the actual vendor SDK documentation, verified command units/modes, watchdog and hardware E-stop.

## Roadmap

See [docs/roadmap.md](docs/roadmap.md). M2 is LiDAR-inertial SLAM and elevation mapping; M3 is terrain traversability and XYZ surface planning.


## Sample scenes and Mid-360 simulation

Choose `./scripts/start_m1_simulation.sh warehouse` or `./scripts/start_m1_simulation.sh library` to start a mapping environment. The original small world remains available as `terrain_test`. See [scene and Mid-360 guide](docs/simulation_scenes_and_mid360.md) for details and limitations.

The console is Chinese-first. The Data & Bags item is a reserved roadmap entry; rosbag2 import/replay is not implemented in this milestone.


## Gazebo Fuel assets and rosbag2

The warehouse and library worlds use Gazebo Fuel model references. The launcher downloads missing assets into the local Fuel cache and configures IGN_GAZEBO_RESOURCE_PATH; details: [Fuel assets and rosbag2 workflow](docs/fuel_models_and_bags.md). Use scripts/record_m1_bag.sh and scripts/play_m1_bag.sh for rosbag2 recording and replay.


## Codex handoff

Before continuing development with Codex, read [Codex project handoff](docs/CODEX_HANDOFF.md). It records the verified repository state, open PR #7, local acceptance steps, simulation limitations and prioritized next tasks. Repository-wide coding-agent guardrails are in [AGENTS.md](AGENTS.md).

### Urban Circuit 02 (PR #7 — pending local acceptance)

The Urban Circuit 02 integration is currently on the open PR #7 branch, not yet part of the default branch. After checking out that branch, prepare and launch it with:

```bash
bash scripts/prepare_urban_circuit_02.sh
./scripts/start_m1_simulation.sh urban_circuit_02
```

Do not treat the scene as accepted until Gazebo rendering, robot spawn, local Fuel model resolution, ROS topics, TF and console have been checked on the target Fortress machine.
