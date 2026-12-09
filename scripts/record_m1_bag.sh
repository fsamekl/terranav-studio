#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source /opt/ros/humble/setup.bash
[[ ! -f "$ROOT/ros2_ws/install/setup.bash" ]] || source "$ROOT/ros2_ws/install/setup.bash"
OUT="${1:-$ROOT/data/bags/m1_$(date +%Y%m%d_%H%M%S)}"
mkdir -p "$(dirname "$OUT")"
echo "录制 rosbag2 到：$OUT（Ctrl+C 结束）"
exec ros2 bag record --storage sqlite3 -o "$OUT" /clock /tf /tf_static /terranav/lidar/points/points /terranav/imu /terranav/odom /terranav/robot/status /terranav/cmd_vel
