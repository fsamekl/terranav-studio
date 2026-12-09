"""Start the M1 Gazebo robot, selected world, sensor bridges and rosbridge."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import AnyLaunchDescriptionSource, PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    start_rosbridge = LaunchConfiguration("start_rosbridge")
    world_name = LaunchConfiguration("world")
    world_file = LaunchConfiguration("world_file")
    default_world_file = PathJoinSubstitution([
        FindPackageShare("terranav_description"), "worlds", [world_name, ".sdf"]
    ])
    description_launch = PathJoinSubstitution([
        FindPackageShare("terranav_description"), "launch", "simulation.launch.py"
    ])
    rosbridge_launch = PathJoinSubstitution([
        FindPackageShare("rosbridge_server"), "launch", "rosbridge_websocket_launch.xml"
    ])

    return LaunchDescription([
        DeclareLaunchArgument(
            "world", default_value="warehouse",
            description="Simulation world: warehouse, library, terrain_test or urban_circuit_02.",
        ),
        DeclareLaunchArgument(
            "world_file", default_value=default_world_file,
            description="Optional absolute path to an external SDF world file.",
        ),
        DeclareLaunchArgument(
            "start_rosbridge", default_value="true",
            description="Start rosbridge WebSocket server on port 9090.",
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(description_launch),
            launch_arguments={"world": world_name, "world_file": world_file}.items(),
        ),
        Node(
            package="ros_gz_bridge", executable="parameter_bridge", name="clock_bridge",
            arguments=["/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock"],
            output="screen",
        ),
        Node(
            package="ros_gz_bridge", executable="parameter_bridge", name="lidar_bridge",
            arguments=[
                "/terranav/lidar/points/points@sensor_msgs/msg/PointCloud2[ignition.msgs.PointCloudPacked"
            ],
            parameters=[{"override_frame_id": "lidar_link"}], output="screen",
        ),
        Node(
            package="ros_gz_bridge", executable="parameter_bridge", name="imu_bridge",
            arguments=["/terranav/imu@sensor_msgs/msg/Imu[ignition.msgs.IMU"],
            parameters=[{"override_frame_id": "imu_link"}], output="screen",
        ),
        Node(
            package="ros_gz_bridge", executable="parameter_bridge", name="set_pose_bridge",
            arguments=[["/world/", world_name, "/set_pose@ros_gz_interfaces/srv/SetEntityPose"]],
            output="screen",
        ),
        Node(
            package="terrain_nav_control", executable="kinematic_sim_adapter",
            name="kinematic_sim_adapter",
            parameters=[{
                "use_sim_time": True, "world_name": world_name,
                "entity_name": "terranav_quad", "initial_z": 0.62,
                "max_linear_speed": 0.35, "max_yaw_rate": 0.60,
                "command_timeout_sec": 0.50, "publish_rate_hz": 20.0,
            }],
            output="screen",
        ),
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource(rosbridge_launch),
            launch_arguments={"port": "9090", "max_message_size": "10000000"}.items(),
            condition=IfCondition(start_rosbridge),
        ),
    ])
