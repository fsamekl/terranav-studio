#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORLD_CACHE_ROOTS=("$HOME/.ignition/fuel" "$HOME/.gz/fuel" "$HOME/.cache/ignition/fuel" "$HOME/.cache/gz/fuel")
WORLD_URL="https://fuel.gazebosim.org/1.0/OpenRobotics/worlds/Urban%20Circuit%2002"
DEST_DIR="$ROOT/assets/fuel_worlds"
DEST="$DEST_DIR/urban_circuit_02.sdf"
mkdir -p "$DEST_DIR"

find_world() {
  local root candidate
  for root in "${WORLD_CACHE_ROOTS[@]}"; do
    [[ -d "$root" ]] || continue
    candidate="$(find "$root" -type f -iname "urban_circuit_02.sdf" -print -quit 2>/dev/null || true)"
    if [[ -n "$candidate" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

cached_world="$(find_world || true)"
if [[ -z "$cached_world" ]]; then
  if ! command -v ign >/dev/null 2>&1; then
    echo "未找到 ign 命令，无法下载 Urban Circuit 02。" >&2
    exit 1
  fi
  echo "[Fuel] 下载世界：$WORLD_URL"
  ign fuel download -u "$WORLD_URL"
  cached_world="$(find_world || true)"
fi
if [[ -z "$cached_world" || ! -f "$cached_world" ]]; then
  echo "Fuel 下载结束，但未找到 urban_circuit_02.sdf。" >&2
  exit 1
fi

bash "$ROOT/scripts/ensure_fuel_models.sh" urban_circuit_02

python3 - "$cached_world" "$DEST" <<'PY'
import sys
import xml.etree.ElementTree as ET
from urllib.parse import unquote

source, destination = sys.argv[1:3]
tree = ET.parse(source)
root = tree.getroot()
rewritten = 0

for include in root.findall(".//include"):
    uri = include.find("uri")
    if uri is None or not uri.text:
        continue
    value = uri.text.strip()
    marker = "/models/"
    if marker in value:
        model_name = unquote(value.split(marker, 1)[1]).strip("/")
        uri.text = "model://" + model_name
        rewritten += 1

tree.write(destination, encoding="utf-8", xml_declaration=True)
print(f"[Fuel] 已生成本地世界：{destination}")
print(f"[Fuel] 已将 {rewritten} 个 Fuel 模型引用转换为 model:// 本地引用")
PY

echo "[TerraNav] Urban Circuit 02 资源准备完成。"
