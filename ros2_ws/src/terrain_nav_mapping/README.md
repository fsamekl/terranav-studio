# M2 mapping package

This package provides a ROS 2 adapter that transforms incoming LiDAR PointCloud2
messages into a fixed map frame using TF, accumulates a bounded 2.5D elevation
grid, publishes map products and persists the map.

## Interfaces

Subscriptions:
- `/terranav/lidar/points/points` — sensor_msgs/PointCloud2
- `/terranav/odom` — nav_msgs/Odometry, used for the trajectory trace

Publications:
- `/terranav/mapping/elevation_points` — one XYZ point per observed elevation cell
- `/terranav/mapping/surface_cloud` — XYZ, variance, normal XYZ and point-count fields
- `/terranav/mapping/map_points` — current elevation-cell cloud (same reduced product)
- `/terranav/mapping/surface_cloud` — XYZ + variance + normal XYZ + point count fields
- `/terranav/mapping/trajectory` — nav_msgs/Path
- `/terranav/mapping/status` — JSON status in std_msgs/String

Services:
- `/elevation_mapper/save_map` — std_srvs/Trigger
- `/elevation_mapper/load_map` — std_srvs/Trigger

## Build and run

```bash
cd ~/Desktop/terranav-studio
source /opt/ros/humble/setup.bash
cd ros2_ws
colcon build --symlink-install --packages-up-to terrain_nav_mapping
source install/setup.bash
ros2 run terrain_nav_mapping elevation_mapper
```

The default map frame is `odom`, with a 20 m × 20 m extent and 0.10 m cells.
The mapper requires a valid TF transform from the incoming cloud frame (normally
`lidar_link`) to the configured map frame at the cloud timestamp.

Save/load:
```bash
ros2 service call /elevation_mapper/save_map std_srvs/srv/Trigger {}
ros2 service call /elevation_mapper/load_map std_srvs/srv/Trigger {}
```

Set `map_frame:=map` and remap the cloud/odometry topics when using a SLAM
backend that publishes a map-frame TF. FAST-LIO2/GLIM remains a replaceable
external pose-estimation backend; this package does not estimate LiDAR-inertial
odometry, deskew scans, calibrate IMU biases or perform loop closure.

## Important M2 boundary

With the M1 Gazebo adapter, the map is odometry-assisted and validates the
point-cloud → TF → elevation-map pipeline. It is not a SLAM result. For hardware,
connect a verified LiDAR-inertial backend (e.g. FAST-LIO2 or GLIM), confirm the
sensor's timestamp/extrinsic calibration, and feed its map-frame TF/odometry
before claiming LiDAR-inertial SLAM acceptance.
