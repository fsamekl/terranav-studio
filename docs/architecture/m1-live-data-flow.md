# M1 live data and console flow

## ROS graph

| Topic | Type | Source | Rate |
|---|---|---|---:|
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo bridge | simulation clock |
| `/tf`, `/tf_static` | TF messages | adapter + robot_state_publisher | dynamic/static |
| `/terranav/lidar/points/points` | `sensor_msgs/msg/PointCloud2` | Gazebo GPU LiDAR bridge | 10 Hz |
| `/terranav/imu` | `sensor_msgs/msg/Imu` | Gazebo IMU bridge | 200 Hz |
| `/terranav/odom` | `nav_msgs/msg/Odometry` | kinematic sim adapter | 20 Hz |
| `/terranav/cmd_vel` | `geometry_msgs/msg/Twist` | planner or local simulation controls | on demand |
| `/terranav/emergency_stop` | `std_msgs/msg/Bool` | safety supervisor | on demand |
| `/terranav/robot/status` | `std_msgs/msg/String` | motion adapter | 20 Hz |

## Browser data

The Vue console connects to rosbridge over WebSocket (default `ws://127.0.0.1:9090`) and subscribes to PointCloud2, IMU, odometry and adapter status. PointCloud2 is decoded using its field offsets, point step, row step and byte order; rendering is point-count limited.

The viewport displays a sensor-local scan in `lidar_link`, translated into the `base_link` display convention using the fixed mounting offset. It is not a global SLAM map. A map-frame scene comes in the mapping milestone.

rosbridge is for local development, not an authenticated production API. Keep it localhost-only.
