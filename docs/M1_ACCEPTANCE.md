# M1 local acceptance checklist

Run on Ubuntu 22.04 + ROS 2 Humble + Gazebo Fortress.

## 1. Dependencies and build

```bash
sudo apt update
sudo apt install -y ros-humble-ros-gz ros-humble-xacro \
  ros-humble-robot-state-publisher ros-humble-rosbridge-server \
  ros-humble-tf2-ros ros-humble-geometry-msgs ros-humble-nav-msgs \
  ros-humble-std-msgs ros-humble-rosgraph-msgs python3-colcon-common-extensions

cd ~/Desktop/terranav-studio
source /opt/ros/humble/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

## 2. Start the complete M1 runtime

```bash
cd ~/Desktop/terranav-studio
./scripts/start_m1_simulation.sh
```

Expected processes: Gazebo Fortress, robot_state_publisher, LiDAR/IMU/clock bridge processes, SetEntityPose service bridge, kinematic_sim_adapter and rosbridge_server.

## 3. Check ROS graph

In a second terminal:

```bash
source /opt/ros/humble/setup.bash
source ~/Desktop/terranav-studio/ros2_ws/install/setup.bash
ros2 topic list | grep terranav
ros2 service list | grep set_pose
ros2 topic echo /terranav/robot/status
```

Expected topics:
- `/terranav/lidar/points/points`
- `/terranav/imu`
- `/terranav/odom`
- `/terranav/robot/status`
- `/terranav/cmd_vel` appears after the browser advertises it or another publisher creates it.

Expected status: `KINEMATIC_SIMULATION_READY`.

## 4. Confirm rate, frame and TF

```bash
ros2 topic hz /terranav/lidar/points/points
ros2 topic hz /terranav/imu
ros2 topic hz /terranav/odom
ros2 topic echo /terranav/lidar/points/points --once
ros2 run tf2_ros tf2_echo odom lidar_link
```

Targets:
- LiDAR near 10 Hz and PointCloud2 `frame_id: lidar_link`.
- IMU near 200 Hz and `frame_id: imu_link`.
- Adapter odometry near 20 Hz.
- TF chain: `odom → base_link → lidar_link` and `base_link → imu_link`.

## 5. Start and verify the console

```bash
cd ~/Desktop/terranav-studio/apps/console
npm install
npm run build
npm run dev
```

Open `http://127.0.0.1:5173`. The ROS badge should become connected; point cloud, IMU, odometry and adapter status should update. The scene is the live sensor-local scan, not a global map.

Hold a directional control briefly. The Gazebo model should move through the kinematic SetEntityPose adapter. Release; the watchdog forces requested velocity to zero after 0.5 s. Test software emergency stop and clear it again.

## 6. What this does not prove

The kinematic adapter sets model pose. It does not simulate gait, foothold contact, balance, impact, falling, stair climbing or physical obstacle negotiation. M1 validates navigation interfaces and live data flow only. Real locomotion requires the selected robot's SDK and controlled hardware tests.
