# M1 simulation bringup

`m1_simulation.launch.py` starts Gazebo Fortress, the quadruped description, robot_state_publisher, /clock + LiDAR + IMU bridges, Gazebo SetEntityPose service bridge, kinematic simulation adapter, and rosbridge WebSocket on port 9090.

Install rosbridge once:

```bash
sudo apt update
sudo apt install -y ros-humble-rosbridge-server
```

Build and launch from repository root:

```bash
source /opt/ros/humble/setup.bash
cd ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 launch terrain_nav_bringup m1_simulation.launch.py
```

Disable browser bridge with `start_rosbridge:=false`. The console connects to `ws://127.0.0.1:9090`. Keep it bound to localhost for development; do not expose rosbridge to an untrusted network.
