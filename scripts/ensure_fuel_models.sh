#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ASSET_ROOT="$ROOT/assets/fuel_models"
mkdir -p "$ASSET_ROOT"
SCENE="${1:-all}"
case "$SCENE" in
  warehouse) MODELS=(Forklift aws_robomaker_warehouse_ShelfF_01 Pallet_Standard) ;;
  library) MODELS=(Bookshelf) ;;
  urban_circuit_02)
    MODELS=(
      "Urban Starting Area" "Base Station" "Fiducial"
      "Urban Large Room Split Lights" "Tunnel Tile Blocker"
      "Urban 2 Story Lights" "Urban Service Room Centered" "Gas"
      "JanSport Backpack Red" "Urban Service Room Centered Lights"
      "Rescue Randy Sitting" "Urban Service Room Straight Lights"
      "Vent" "Urban Stairwell Platform Centered Lights"
      "Samsung J8 Black" "Urban Service Room Straight" "Tunnel Tile 1"
    )
    ;;
  all) MODELS=(Forklift aws_robomaker_warehouse_ShelfF_01 Pallet_Standard Bookshelf) ;;
  *) echo "Usage: $0 [warehouse|library|urban_circuit_02|all]" >&2; exit 2 ;;
esac

FUEL=()
if command -v ign >/dev/null 2>&1; then
  FUEL=(ign fuel)
elif command -v gz >/dev/null 2>&1; then
  FUEL=(gz fuel)
fi

find_cached_model() {
  local name="$1" root candidate model_dir cached_name wanted
  wanted="${name,,}"
  for root in "$HOME/.ignition/fuel" "$HOME/.gz/fuel" "$HOME/.cache/ignition/fuel" "$HOME/.cache/gz/fuel"; do
    [[ -d "$root" ]] || continue
    while IFS= read -r candidate; do
      model_dir="$(dirname "$(dirname "$candidate")")"
      cached_name="$(basename "$model_dir")"
      if [[ "${cached_name,,}" == "$wanted" ]]; then
        dirname "$candidate"
        return 0
      fi
    done < <(find "$root" -type f -path "*/models/*/*/model.sdf" -print 2>/dev/null)
  done
  return 1
}

for model in "${MODELS[@]}"; do
  target="$ASSET_ROOT/$model"
  if [[ -f "$target/model.sdf" ]]; then
    echo "[Fuel] 已缓存：$model"
    continue
  fi
  cached="$(find_cached_model "$model" || true)"
  if [[ -n "$cached" && -f "$cached/model.sdf" ]]; then
    downloaded="$cached"
  else
    if [[ ${#FUEL[@]} -eq 0 ]]; then
      echo "缺少 $model，系统中未找到 ign 或 gz 命令。" >&2
      exit 1
    fi
    url="https://fuel.gazebosim.org/1.0/OpenRobotics/models/$model"
    echo "[Fuel] 下载 $url"
    "${FUEL[@]}" download -u "$url"
    downloaded="$(find_cached_model "$model" || true)"
  fi
  if [[ -z "$downloaded" || ! -f "$downloaded/model.sdf" ]]; then
    echo "未在 Fuel 缓存中找到模型 $model 的 model.sdf。" >&2
    exit 1
  fi
  if [[ -e "$target" && ! -L "$target" ]]; then
    echo "目标路径已存在且不是脚本创建的模型链接：$target。请先检查。" >&2
    exit 1
  fi
  [[ ! -L "$target" ]] || rm -f "$target"
  ln -s "$downloaded" "$target"
  echo "[Fuel] 已链接：$target -> $downloaded"
done
echo "Fuel 模型目录已准备：$ASSET_ROOT"
