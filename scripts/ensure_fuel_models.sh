#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ASSET_ROOT="$ROOT/assets/fuel_models"
mkdir -p "$ASSET_ROOT"
SCENE="${1:-all}"
case "$SCENE" in
  warehouse) MODELS=(Forklift aws_robomaker_warehouse_ShelfF_01 Pallet_Standard) ;;
  library) MODELS=(Bookshelf) ;;
  all) MODELS=(Forklift aws_robomaker_warehouse_ShelfF_01 Pallet_Standard Bookshelf) ;;
  *) echo "Usage: $0 [warehouse|library|all]" >&2; exit 2 ;;
esac
if command -v ign >/dev/null 2>&1 && ign fuel --help >/dev/null 2>&1; then
  FUEL=(ign fuel)
elif command -v gz >/dev/null 2>&1 && gz fuel --help >/dev/null 2>&1; then
  FUEL=(gz fuel)
else
  echo "未找到 Fuel CLI。请安装与 Gazebo Fortress 配套的 ign-fuel-tools。" >&2
  exit 1
fi
find_cached_model() {
  local name="$1" root candidate
  for root in "$HOME/.ignition/fuel" "$HOME/.gz/fuel" "$HOME/.cache/ignition/fuel" "$HOME/.cache/gz/fuel"; do
    [[ -d "$root" ]] || continue
    candidate="$(find "$root" -type f -path "*/models/$name/*/model.sdf" -print -quit 2>/dev/null || true)"
    if [[ -n "$candidate" ]]; then dirname "$candidate"; return 0; fi
  done
  return 1
}
for model in "${MODELS[@]}"; do
  target="$ASSET_ROOT/$model"
  if [[ -f "$target/model.sdf" ]]; then echo "[Fuel] 已缓存：$model"; continue; fi
  url="https://fuel.gazebosim.org/1.0/OpenRobotics/models/$model"
  echo "[Fuel] 下载 $url"
  "${FUEL[@]}" download -u "$url" -v 4
  downloaded="$(find_cached_model "$model" || true)"
  if [[ -z "$downloaded" || ! -f "$downloaded/model.sdf" ]]; then
    echo "下载结束，但未在标准 Fuel 缓存目录找到 $model/model.sdf。" >&2
    exit 1
  fi
  rm -rf "$target"
  ln -s "$downloaded" "$target"
  echo "[Fuel] 已链接：$target -> $downloaded"
done
echo "Fuel 模型目录已准备：$ASSET_ROOT"
