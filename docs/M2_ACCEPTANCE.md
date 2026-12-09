# M2 mapping acceptance

## Included in this milestone

- ROS-independent fixed-extent elevation accumulator with per-cell count, mean
  elevation, height variance/roughness and surface normal.
- ROS 2 adapter that transforms each PointCloud2 scan into a configured map
  frame through TF at the scan timestamp.
- Elevation-cell and layered surface point clouds (XYZ, variance, normal XYZ, point count), map-frame trajectory and JSON status topics.
- NPZ save/load with geometry and frame metadata.
- Configurable topic names, map geometry, resolution and map frame.

## Build and run on Ubuntu 22.04 / ROS 2 Humble

```bash
cd ~/Desktop/terranav-studio
source /opt/ros/humble/setup.bash
cd ros2_ws
colcon build --symlink-install --packages-up-to terrain_nav_mapping
source install/setup.bash
```

Start one selectable sample world in a terminal (see [scene guide](simulation_scenes_and_mid360.md)), then start mapping in another:
```bash
source /opt/ros/humble/setup.bash
source ~/Desktop/terranav-studio/ros2_ws/install/setup.bash
ros2 launch terrain_nav_mapping mapping.launch.py
```

Check output:
```bash
ros2 topic hz /terranav/mapping/elevation_points
ros2 topic echo /terranav/mapping/surface_cloud --once
ros2 topic echo /terranav/mapping/status
ros2 topic echo /terranav/mapping/trajectory --once
```

Save and reload:
```bash
ros2 service call /elevation_mapper/save_map std_srvs/srv/Trigger {}
ros2 service call /elevation_mapper/load_map std_srvs/srv/Trigger {}
```

Expected: status reaches MAPPING; the layered surface cloud exposes x/y/z, variance, normal_x/y/z and count; observed elevation cells increase as the robot
moves; elevation points use the configured map frame; trajectory grows with
odometry movement; save/load returns success and preserves grid geometry/counts.

## What remains a hardware/backend acceptance gate

M1's kinematic adapter publishes simulated odometry. It is suitable for exercising
the mapper but is not LiDAR-inertial SLAM. M2 is not considered fully accepted on
the real robot until a FAST-LIO2 or GLIM backend is built and run with the target
LiDAR/IMU, calibrated time offset and extrinsics, deskewed scans, stable map-frame
trajectory, and repeatable loop/route map evaluation. No FAST-LIO2 result is
claimed by CI or by the Gazebo kinematic simulation.


## PointCloud2 compatibility regression

The mapper normalizes both Humble's NumPy structured-array output from `sensor_msgs_py.point_cloud2.read_points` and iterable XYZ tuples. A regression test covers the structured `x/y/z` layout seen in the runtime error.
