#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 1 ]]; then echo "用法: $0 <rosbag2目录>" >&2; exit 2; fi
BAG="$(realpath "$1")"
if [[ ! -d "$BAG" || ! -f "$BAG/metadata.yaml" ]]; then echo "不是有效的 rosbag2 目录：$BAG" >&2; exit 2; fi
source /opt/ros/humble/setup.bash
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
[[ ! -f "$ROOT/ros2_ws/install/setup.bash" ]] || source "$ROOT/ros2_ws/install/setup.bash"
echo "回放 rosbag2：$BAG；依赖回放时间的节点应设置 use_sim_time:=true。"
exec ros2 bag play "$BAG" --clock
