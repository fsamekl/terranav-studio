# System architecture

## Design principles

1. Algorithms are replaceable. FAST-LIO2, GLIM, elevation mapping and planners sit behind stable interfaces.
2. Robot hardware is replaceable. URDF, sensor topics/frames, capability profiles and vendor SDK adapters are robot-specific.
3. The console configures and visualizes; ROS 2 nodes perform robotics computation. Browser commands are never a safety system.
4. 3D is first-class. Terrain products include elevation, normal, roughness, traversability, confidence and timestamps. A 2D projection is an export, not the source of truth.
5. Long-running work is asynchronous. SLAM, bag processing, maps and experiments have lifecycle, logs and artifacts.
6. Safety is layered. Hardware E-stop, vendor watchdog and software interlocks remain independent.

## Runtime components

```text
┌──────────────────────────────────────────────────────────────────┐
│ Web Console: Vue 3 · TypeScript · Three.js                       │
│ Overview | Sensor Scene | Mapping | Terrain | Navigation          │
└──────────────────────────────┬───────────────────────────────────┘
                               │ WebSocket (local dev: rosbridge)
┌──────────────────────────────▼───────────────────────────────────┐
│ ROS 2 Humble                                                     │
│ Sensors → SLAM → Elevation Map → Traversability → Planner         │
│                                           ↓                       │
│                              Behaviour / Motion Supervisor       │
│                                           ↓                       │
│                    Robot-neutral high-level command contract      │
│                                           ↓                       │
│                       Vendor SDK adapter / sim adapter            │
└──────────────────────────────┬───────────────────────────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│ Robot onboard controller                                         │
│ gait · foothold execution · balance · joint/motor loops          │
└──────────────────────────────────────────────────────────────────┘
```

The browser's direct rosbridge connection is a localhost development integration. A future deployed console should connect through an authenticated backend/API rather than exposing rosbridge directly.

## ROS data contracts (initial)

| Data | Suggested interface | Notes |
|---|---|---|
| LiDAR cloud | `sensor_msgs/msg/PointCloud2` | Preserve frame and timestamp. |
| IMU | `sensor_msgs/msg/Imu` | Calibrate axes, noise and time offset. |
| Robot state | `nav_msgs/msg/Odometry` + TF | Explicit `map`, `odom`, `base_link`, sensor frames. |
| Elevation map | `sensor_msgs/msg/PointCloud2` + mapper status | M2 publishes elevation-cell XYZ and a layered surface cloud with variance, normal XYZ and point count; full per-cell statistics are persisted in NPZ. A typed GridMap interface can be added when grid_map_msgs is adopted. |
| Planned route | typed route interface (design in M3) | XYZ + heading and terrain/behaviour annotation. |
| Motion request | `geometry_msgs/msg/Twist` internal baseline | Vendor adapter translates; SDK semantics are not assumed. |
| Adapter state | odometry + status/diagnostics | Report source and freshness. |

## Safety

Keep API and rosbridge bound to localhost during development. Never expose arbitrary shell execution to the browser. Validate robot profiles and launch configurations. Require authentication/TLS before remote deployment. Hardware E-stop and vendor watchdog must remain effective if the browser, API, Wi-Fi or ROS graph fails.
