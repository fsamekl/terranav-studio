#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCENE="${1:-warehouse}"

case "$SCENE" in
  warehouse|library|terrain_test) ;;
  *)
    echo "用法: $0 [warehouse|library|terrain_test]" >&2
    echo "  warehouse    工厂仓储场景（默认）" >&2
    echo "  library      图书馆场景" >&2
    echo "  terrain_test 原有基础测试场景" >&2
    exit 2
    ;;
esac

source /opt/ros/humble/setup.bash
cd "$ROOT/ros2_ws"
source install/setup.bash
exec ros2 launch terrain_nav_bringup m1_simulation.launch.py "world:=$SCENE"
