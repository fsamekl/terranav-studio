from glob import glob
import os
from setuptools import setup

package_name = "terrain_nav_mapping"

setup(
    name=package_name,
    version="0.2.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (os.path.join("share", package_name), ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools", "numpy"],
    zip_safe=True,
    maintainer="TerraNav Studio maintainers",
    maintainer_email="maintainers@example.com",
    description="ROS 2 point-cloud elevation mapping and SLAM backend integration.",
    license="MIT",
    entry_points={"console_scripts": [
        "elevation_mapper = terrain_nav_mapping.elevation_mapper:main",
    ]},
)
