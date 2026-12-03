#!/usr/bin/env bash
set -u

section() { printf "\n\033[1;36m== %s ==\033[0m\n" "$1"; }
show_cmd() {
  local label="$1"; shift
  if command -v "$1" >/dev/null 2>&1; then
    printf "%-22s" "$label"
    "$@" 2>&1 | head -n 2
  else
    printf "%-22s%s\n" "$label" "NOT FOUND"
  fi
}

section "Operating system"
if [[ -r /etc/os-release ]]; then
  . /etc/os-release
  echo "OS: ${PRETTY_NAME:-unknown}"
  echo "Codename: ${VERSION_CODENAME:-unknown}"
else
  echo "/etc/os-release not found"
fi

echo "Kernel: $(uname -srmo)"

section "ROS 2"
echo "ROS_DISTRO: ${ROS_DISTRO:-not sourced}"
echo "AMENT_PREFIX_PATH: ${AMENT_PREFIX_PATH:-not set}"
show_cmd "ros2" ros2 --help
show_cmd "colcon" colcon version-check
show_cmd "rosdep" rosdep --version

section "Gazebo"
show_cmd "ign gazebo" ign gazebo --version
show_cmd "gz sim" gz sim --version

section "Python / Node"
show_cmd "Python" python3 --version
show_cmd "pip" python3 -m pip --version
show_cmd "Node.js" node --version
show_cmd "npm" npm --version

section "GPU (optional)"
show_cmd "nvidia-smi" nvidia-smi
if command -v nvcc >/dev/null 2>&1; then
  show_cmd "CUDA toolkit" nvcc --version
else
  echo "CUDA toolkit         NOT FOUND (driver may still be installed)"
fi

section "Disk and memory"
df -h "$HOME" | tail -n 1
free -h | head -n 2

echo
 echo "Preflight complete. This script is read-only; it did not install or modify anything."
