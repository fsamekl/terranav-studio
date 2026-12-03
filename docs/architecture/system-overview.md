# System architecture

## Design principles

1. **Algorithms are replaceable.** FAST-LIO2, GLIM, an elevation mapper, and a planner are adapters behind stable internal contracts.
2. **Robot hardware is replaceable.** Sensor topics, TF frames, kinematics, and locomotion commands are declared in a robot profile.
3. **The console orchestrates; it does not reimplement robotics.** The browser configures tasks and visualizes state. ROS 2 nodes perform real-time robotics computation.
4. **3D is first-class.** The canonical terrain product includes elevation, surface normal, roughness, traversability, confidence, and timestamps. A 2D projection may be exported for compatibility, but it is not the source of truth.
5. **Long-running work is asynchronous.** SLAM, bag processing, map derivation, and experiments are jobs with IDs, status, logs, cancellation, and artifacts.
6. **Safety is layered.** Browser controls are not a safety system. Hardware E-stop, low-level watchdog, motion controller limits, and software interlocks remain independent.

## Runtime components

```text
┌──────────────────────────────────────────────────────────────────┐
│                         Web Console                               │
│ Vue 3 · TypeScript · Three.js · Pinia · ECharts                  │
│ Dashboard | 3D Scene | Mapping | Terrain | Navigation | Runs      │
└──────────────────────────────┬───────────────────────────────────┘
                               │ HTTPS / WebSocket
┌──────────────────────────────▼───────────────────────────────────┐
│                         API / Orchestrator                        │
│ FastAPI · Auth · Job Manager · Config Registry · Artifact Index   │
└──────────────┬────────────────────┬──────────────────────────────┘
               │                    │
       ┌───────▼─────────┐   ┌────────▼─────────┐
       │ Process / Job   │   │ ROS 2 Adapter   │
       │ Supervisor      │   │ rclpy / Actions │
       └───────┬─────────┘   └────────┬─────────┘
               └──────────────┬───────┘
                              │ ROS 2 DDS
┌─────────────────────────────▼────────────────────────────────────┐
│                           ROS 2                                   │
│ Sensors → SLAM → Elevation Map → Traversability → Planner         │
│                                          ↓                         │
│                             Foothold / Local Planner → Locomotion  │
│                                                                  │
│ Gazebo simulator / real robot adapter / rosbag replay             │
└──────────────────────────────────────────────────────────────────┘
```

## ROS data contracts (initial proposal)

| Data | Suggested ROS interface | Notes |
|---|---|---|
| LiDAR cloud | `sensor_msgs/PointCloud2` | Preserve sensor frame and timestamp. |
| IMU | `sensor_msgs/Imu` | Calibrate axes, noise, and time offset. |
| Robot state | `nav_msgs/Odometry` + `tf2` | Explicit `map`, `odom`, `base_link`, sensor frames. |
| Elevation map | `grid_map_msgs/GridMap` | Layers: elevation, variance, roughness, slope, traversability, observation confidence. |
| Planned route | Custom `TerrainPath` message/action (design later) | Each waypoint must contain x/y/z and orientation; include cost/risk metadata separately. |
| Local motion command | Robot-specific adapter | Do not assume every quadruped accepts `cmd_vel` with the same semantics. |
| Job status | API model + WebSocket events | Job lifecycle is independent from ROS node lifecycle. |

## Data lifecycle

- Raw sensor streams are recorded to rosbag2.
- SLAM outputs trajectory and point-cloud artifacts.
- Mapping derives a versioned elevation map from point cloud/odometry.
- Traversability is stored as layers with parameters and source-map lineage.
- Planner runs reference immutable map/config versions.
- Every experiment stores software revision, robot profile, sensor profile, parameter snapshot, input bag/map IDs, metrics, and logs.

## Frontend view model

The console should make these states obvious without opening a terminal:

- Robot connection and lifecycle state.
- Active map and map frame.
- Sensor health, rate, timestamp age, and TF status.
- SLAM state and localization confidence.
- Elevation map freshness and unknown cells.
- Planner state, route in XYZ, terrain risk, and local motion status.
- CPU/GPU/RAM, ROS node/process health, and log tail.

## Security and safety

- Bind the development API to localhost by default.
- Use an allow-listed process registry; never expose arbitrary shell execution to the browser.
- Validate every robot profile and launch configuration.
- Require authentication and TLS before remote/LAN deployment.
- Hardware E-stop and low-level watchdog must remain effective if the browser, API, Wi-Fi, or ROS graph fails.
