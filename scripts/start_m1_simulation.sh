#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCENE="${1:-warehouse}"
case "$SCENE" in
  warehouse|library|terrain_test) ;;
  *)
    echo "用法: $0 [warehouse|library|terrain_test]" >&2
    exit 2
    ;;
esac
source /opt/ros/humble/setup.bash
cd "$ROOT/ros2_ws"
source install/setup.bash
if [[ "$SCENE" != "terrain_test" ]]; then
  if [[ "${TERRANAV_SKIP_FUEL_DOWNLOAD:-0}" != "1" ]]; then
    bash "$ROOT/scripts/ensure_fuel_models.sh" "$SCENE"
  else
    echo "跳过 Fuel 模型下载（TERRANAV_SKIP_FUEL_DOWNLOAD=1）。"
  fi
  export IGN_GAZEBO_RESOURCE_PATH="$ROOT/assets/fuel_models${IGN_GAZEBO_RESOURCE_PATH:+:$IGN_GAZEBO_RESOURCE_PATH}"
fi
exec ros2 launch terrain_nav_bringup m1_simulation.launch.py "world:=$SCENE"
