#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ROOT/ros2_ws/src"
if [[ -z "${ROS_DISTRO:-}" ]]; then
  echo "ROS 2 is not sourced. Try: source /opt/ros/humble/setup.bash" >&2
  exit 1
fi
cd "$ROOT/ros2_ws"
rosdep install --from-paths src --ignore-src -r -y --rosdistro "$ROS_DISTRO"
colcon build --symlink-install
 echo "Workspace built. Run: source $ROOT/ros2_ws/install/setup.bash"
