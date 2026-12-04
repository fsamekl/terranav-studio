from glob import glob
from setuptools import setup

package_name = "terrain_nav_bringup"
setup(
    name=package_name, version="0.1.0", packages=[],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (f"share/{package_name}/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"], zip_safe=True,
    maintainer="TerraNav Studio maintainers",
    maintainer_email="maintainers@example.com",
    description="Gazebo Fortress + ROS 2 + rosbridge simulation bringup.",
    license="MIT",
)