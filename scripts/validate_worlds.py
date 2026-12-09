#!/usr/bin/env python3
"""Validate SDF world XML and required Fuel references."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
WORLD_DIR = ROOT / "ros2_ws/src/terranav_description/worlds"
EXPECTED = {
    "warehouse.sdf": {"Forklift", "aws_robomaker_warehouse_ShelfF_01", "Pallet_Standard"},
    "library.sdf": {"Bookshelf"},
    "terrain_test.sdf": set(),
}
failed = False
for filename, expected in EXPECTED.items():
    path = WORLD_DIR / filename
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        print(f"FAIL {path}: {exc}")
        failed = True
        continue
    world = root.find("world")
    if world is None:
        print(f"FAIL {filename}: missing <world>")
        failed = True
        continue
    actual = {(node.findtext("uri") or "").removeprefix("model://") for node in world.findall("include")}
    missing = expected - actual
    if missing:
        print(f"FAIL {filename}: missing Fuel includes: {sorted(missing)}")
        failed = True
    else:
        print(f"OK   {filename}: world={world.get('name')} Fuel includes={sorted(actual)}")
if failed:
    sys.exit(1)
