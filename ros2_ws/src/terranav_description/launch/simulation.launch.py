from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare("terranav_description")
    xacro_file = PathJoinSubstitution([share, "urdf", "quadruped.urdf.xacro"])
    world_name = LaunchConfiguration("world")
    world_file = LaunchConfiguration("world_file")
    default_world_file = PathJoinSubstitution([share, "worlds", [world_name, ".sdf"]])
    gazebo_launch = PathJoinSubstitution(
        [FindPackageShare("ros_gz_sim"), "launch", "gz_sim.launch.py"]
    )
    description = {
        "robot_description": ParameterValue(
            Command(["xacro ", xacro_file]),
            value_type=str,
        )
    }
    return LaunchDescription([
        DeclareLaunchArgument(
            "world", default_value="warehouse",
            description="Simulation world: warehouse, library, terrain_test or urban_circuit_02.",
        ),
        DeclareLaunchArgument(
            "world_file", default_value=default_world_file,
            description="Optional absolute path to an external SDF world file.",
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gazebo_launch),
            launch_arguments={"gz_args": ["-r ", world_file]}.items(),
        ),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             name="robot_state_publisher", output="screen",
             parameters=[description, {"use_sim_time": True}]),
        Node(package="ros_gz_sim", executable="create",
             arguments=["-topic", "robot_description", "-name", "terranav_quad", "-z", "0.62"],
             output="screen"),
    ])
