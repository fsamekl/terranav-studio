from pathlib import Path
import xml.etree.ElementTree as ET


def test_warehouse_and_library_worlds_are_valid_and_populated():
    repository_root = Path(__file__).resolve().parents[4]
    world_dir = repository_root / "ros2_ws/src/terranav_description/worlds"
    for name in ("warehouse", "library"):
        root = ET.parse(world_dir / f"{name}.sdf").getroot()
        world = root.find("world")
        assert world is not None
        assert world.attrib["name"] == name
        models = world.findall("model")
        assert len(models) >= 25
        assert sum(len(model.findall("link/collision")) for model in models) >= 40
        assert sum(len(model.findall("link/visual")) for model in models) >= 40


def test_mid360_sim_profile_is_declared_in_xacro():
    repository_root = Path(__file__).resolve().parents[4]
    xacro = ET.parse(
        repository_root / "ros2_ws/src/terranav_description/urdf/quadruped.urdf.xacro"
    ).getroot()
    sensor = xacro.find(".//sensor[@type='gpu_lidar']")
    assert sensor is not None
    assert sensor.findtext("update_rate") == "10"
    assert sensor.findtext("lidar/scan/horizontal/samples") == "500"
    assert sensor.findtext("lidar/scan/vertical/samples") == "40"
    assert float(sensor.findtext("lidar/range/max")) == 40.0
