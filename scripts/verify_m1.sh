#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source /opt/ros/humble/setup.bash
if [[ -f "$ROOT/ros2_ws/install/setup.bash" ]]; then
  source "$ROOT/ros2_ws/install/setup.bash"
fi
echo "== ROS topics =="
ros2 topic list | grep -E '^(/clock|/tf|/tf_static|/terranav/)'
echo
echo "== Message types =="
ros2 topic type /terranav/lidar/points/points
ros2 topic type /terranav/imu
ros2 topic type /terranav/odom
ros2 topic type /terranav/robot/status
echo
echo "== Additional checks (run in separate terminals) =="
echo "ros2 topic hz /terranav/lidar/points/points"
echo "ros2 topic hz /terranav/imu"
echo "ros2 run tf2_ros tf2_echo odom lidar_link"
echo "ros2 topic echo /terranav/robot/status"
echo "curl -I http://127.0.0.1:9090"
