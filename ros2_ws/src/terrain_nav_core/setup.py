from setuptools import setup

package_name = "terrain_nav_core"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
    ],
    install_requires=["setuptools", "numpy"],
    zip_safe=True,
    maintainer="TerraNav Studio maintainers",
    maintainer_email="maintainers@example.com",
    description="ROS-independent core data structures for 3D terrain navigation.",
    license="MIT",
    tests_require=["pytest"],
)
