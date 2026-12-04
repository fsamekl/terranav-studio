#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source /opt/ros/humble/setup.bash
cd "$ROOT/ros2_ws"
source install/setup.bash
exec ros2 launch terrain_nav_bringup m1_simulation.launch.py
