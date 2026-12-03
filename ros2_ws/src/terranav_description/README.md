# TerraNav Description — M1.1

Initial configurable quadruped description and Gazebo Fortress test world.

## Included
- 12 revolute leg joints: ab/adduction, hip pitch and knee pitch per leg.
- Fixed `lidar_link` and `imu_link` mounting frames.
- Basic visual, collision and inertial geometry.
- Flat test world with one static obstacle.
- Launch entry for Gazebo, robot_state_publisher and model spawning.

## Limitations — read before treating as a robot model
- Placeholder engineering model, not a validated production robot.
- Dimensions, masses, inertias, joint limits and spawn height need calibration.
- No ros2_control interface or locomotion controller yet.
- LiDAR/IMU links are mounting frames only; sensor simulation and ROS bridges are M1.2.
- This model does not simulate Livox Mid-360's non-repetitive scan pattern.

## Build and validate
```bash
cd ~/Desktop/terranav-studio
source /opt/ros/humble/setup.bash
sudo apt install -y ros-humble-xacro ros-humble-robot-state-publisher ros-humble-ros-gz-sim
cd ros2_ws
colcon build --symlink-install --packages-up-to terranav_description
source install/setup.bash
ros2 run xacro xacro src/terranav_description/urdf/quadruped.urdf.xacro > /tmp/terranav_quad.urdf
sudo apt install -y liburdfdom-tools
check_urdf /tmp/terranav_quad.urdf
ros2 launch terranav_description simulation.launch.py
```

At this milestone `/joint_states` is not expected: Gazebo joint-state and control integration is not yet implemented. Acceptance is successful Xacro expansion, valid URDF, world startup and model spawning.
