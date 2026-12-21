#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCENE="${1:-warehouse}"
case "$SCENE" in
  warehouse|library|terrain_test|urban_circuit_02) ;;
  *)
    echo "用法: $0 [warehouse|library|terrain_test|urban_circuit_02]" >&2
    exit 2
    ;;
esac
source /opt/ros/humble/setup.bash
cd "$ROOT/ros2_ws"
source install/setup.bash

WORLD_FILE=""
if [[ "$SCENE" == "urban_circuit_02" ]]; then
  if [[ "${TERRANAV_SKIP_FUEL_DOWNLOAD:-0}" != "1" ]]; then
    bash "$ROOT/scripts/prepare_urban_circuit_02.sh"
  else
    echo "跳过 Fuel 资源准备（TERRANAV_SKIP_FUEL_DOWNLOAD=1）。"
    test -f "$ROOT/assets/fuel_worlds/urban_circuit_02.sdf" || {
      echo "缺少 assets/fuel_worlds/urban_circuit_02.sdf；请先运行 scripts/prepare_urban_circuit_02.sh" >&2
      exit 1
    }
  fi
  WORLD_FILE="$ROOT/assets/fuel_worlds/urban_circuit_02.sdf"
  export IGN_GAZEBO_RESOURCE_PATH="$ROOT/assets/fuel_models${IGN_GAZEBO_RESOURCE_PATH:+:$IGN_GAZEBO_RESOURCE_PATH}"
elif [[ "$SCENE" != "terrain_test" ]]; then
  if [[ "${TERRANAV_SKIP_FUEL_DOWNLOAD:-0}" != "1" ]]; then
    bash "$ROOT/scripts/ensure_fuel_models.sh" "$SCENE"
  else
    echo "跳过 Fuel 模型下载（TERRANAV_SKIP_FUEL_DOWNLOAD=1）。"
  fi
  export IGN_GAZEBO_RESOURCE_PATH="$ROOT/assets/fuel_models${IGN_GAZEBO_RESOURCE_PATH:+:$IGN_GAZEBO_RESOURCE_PATH}"
fi

if [[ -n "$WORLD_FILE" ]]; then
  exec ros2 launch terrain_nav_bringup m1_simulation.launch.py "world:=$SCENE" "world_file:=$WORLD_FILE"
fi
exec ros2 launch terrain_nav_bringup m1_simulation.launch.py "world:=$SCENE"
