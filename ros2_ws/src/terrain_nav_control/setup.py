from setuptools import setup

package_name = "terrain_nav_control"
setup(
    name=package_name, version="0.1.0", packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
    ],
    install_requires=["setuptools"], zip_safe=True,
    maintainer="TerraNav Studio maintainers",
    maintainer_email="maintainers@example.com",
    description="High-level robot motion contract and kinematic simulation adapter.",
    license="MIT",
    entry_points={"console_scripts": [
        "kinematic_sim_adapter = terrain_nav_control.kinematic_sim_adapter:main",
    ]},
)