"""Launch the elevation mapper against the configured ROS 2 TF/SLAM backend."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("cloud_topic", default_value="/terranav/lidar/points/points"),
        DeclareLaunchArgument("odom_topic", default_value="/terranav/odom"),
        DeclareLaunchArgument("map_frame", default_value="odom"),
        DeclareLaunchArgument("resolution", default_value="0.10"),
        DeclareLaunchArgument("map_width", default_value="40.0"),
        DeclareLaunchArgument("map_height", default_value="30.0"),
        DeclareLaunchArgument("origin_x", default_value="-20.0"),
        DeclareLaunchArgument("origin_y", default_value="-15.0"),
        DeclareLaunchArgument("map_height", default_value="30.0"),
        Node(
            package="terrain_nav_mapping",
            executable="elevation_mapper",
            name="elevation_mapper",
            output="screen",
            parameters=[{
                "cloud_topic": LaunchConfiguration("cloud_topic"),
                "odom_topic": LaunchConfiguration("odom_topic"),
                "map_frame": LaunchConfiguration("map_frame"),
                "resolution": LaunchConfiguration("resolution"),
                "map_width": LaunchConfiguration("map_width"),
                "map_height": LaunchConfiguration("map_height"),
                "origin_x": LaunchConfiguration("origin_x"),
                "origin_y": LaunchConfiguration("origin_y"),
            }],
        ),
    ])
