"""Kinematic-only Gazebo adapter for high-level navigation integration.

This is not a gait, foothold, balance, actuator, or joint controller. It
integrates bounded base velocity commands and applies model poses through
Gazebo SetEntityPose, solely to test navigation, sensor, TF, and UI plumbing.
"""
from __future__ import annotations

import math
import time
from typing import Optional

import rclpy
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from ros_gz_interfaces.srv import SetEntityPose
from std_msgs.msg import Bool, String
from tf2_ros import TransformBroadcaster


class KinematicSimAdapter(Node):
    def __init__(self) -> None:
        super().__init__("terranav_kinematic_sim_adapter")
        self.declare_parameter("world_name", "terranav_test")
        self.declare_parameter("entity_name", "terranav_quad")
        self.declare_parameter("initial_z", 0.62)
        self.declare_parameter("max_linear_speed", 0.35)
        self.declare_parameter("max_yaw_rate", 0.60)
        self.declare_parameter("command_timeout_sec", 0.50)
        self.declare_parameter("publish_rate_hz", 20.0)

        world = str(self.get_parameter("world_name").value)
        self.entity_name = str(self.get_parameter("entity_name").value)
        self.z = float(self.get_parameter("initial_z").value)
        self.max_linear = float(self.get_parameter("max_linear_speed").value)
        self.max_yaw = float(self.get_parameter("max_yaw_rate").value)
        self.command_timeout = float(self.get_parameter("command_timeout_sec").value)
        rate = max(1.0, float(self.get_parameter("publish_rate_hz").value))

        self.x = self.y = self.yaw = 0.0
        self.vx = self.vy = self.wz = 0.0
        self.estop = False
        self.last_command_wall = 0.0
        self.last_tick_wall = time.monotonic()
        self.pose_request_pending = False

        self.pose_client = self.create_client(
            SetEntityPose, f"/world/{world}/set_pose"
        )
        self.odom_pub = self.create_publisher(Odometry, "/terranav/odom", 10)
        self.status_pub = self.create_publisher(String, "/terranav/robot/status", 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        self.create_subscription(Twist, "/terranav/cmd_vel", self.on_command, 10)
        self.create_subscription(Bool, "/terranav/emergency_stop", self.on_estop, 10)
        self.timer = self.create_timer(1.0 / rate, self.on_timer)

        self.get_logger().info(
            f"Kinematic-only adapter started; waiting for /world/{world}/set_pose. "
            "No gait or joint control is performed."
        )

    def on_command(self, msg: Twist) -> None:
        if self.estop:
            self.vx = self.vy = self.wz = 0.0
            return
        vx, vy = float(msg.linear.x), float(msg.linear.y)
        magnitude = math.hypot(vx, vy)
        if magnitude > self.max_linear:
            scale = self.max_linear / magnitude
            vx, vy = vx * scale, vy * scale
        self.vx, self.vy = vx, vy
        self.wz = max(-self.max_yaw, min(self.max_yaw, float(msg.angular.z)))
        self.last_command_wall = time.monotonic()

    def on_estop(self, msg: Bool) -> None:
        self.estop = bool(msg.data)
        if self.estop:
            self.vx = self.vy = self.wz = 0.0
            self.get_logger().warning("Emergency-stop input active; command forced to zero.")

    def on_timer(self) -> None:
        wall_now = time.monotonic()
        dt = max(0.0, min(wall_now - self.last_tick_wall, 0.1))
        self.last_tick_wall = wall_now
        stale = (
            self.last_command_wall == 0.0
            or wall_now - self.last_command_wall > self.command_timeout
        )
        if self.estop or stale:
            self.vx = self.vy = self.wz = 0.0

        ready = self.pose_client.service_is_ready()
        if ready and not self.pose_request_pending:
            c, s = math.cos(self.yaw), math.sin(self.yaw)
            self.x += (self.vx * c - self.vy * s) * dt
            self.y += (self.vx * s + self.vy * c) * dt
            self.yaw = math.atan2(
                math.sin(self.yaw + self.wz * dt),
                math.cos(self.yaw + self.wz * dt),
            )
            if abs(self.vx) + abs(self.vy) + abs(self.wz) > 1e-5:
                self.send_model_pose()

        self.publish_odom()
        status = String()
        status.data = "KINEMATIC_SIMULATION_READY" if ready else "WAITING_FOR_GAZEBO_SET_POSE"
        self.status_pub.publish(status)

    def send_model_pose(self) -> None:
        request = SetEntityPose.Request()
        request.entity.name = self.entity_name
        request.entity.type = 2  # ros_gz_interfaces/Entity.MODEL
        request.pose.position.x = self.x
        request.pose.position.y = self.y
        request.pose.position.z = self.z
        request.pose.orientation.z = math.sin(self.yaw / 2.0)
        request.pose.orientation.w = math.cos(self.yaw / 2.0)
        self.pose_request_pending = True
        future = self.pose_client.call_async(request)
        future.add_done_callback(self.on_pose_result)

    def on_pose_result(self, future) -> None:
        self.pose_request_pending = False
        try:
            result = future.result()
            if result is None or not result.success:
                self.get_logger().warning("Gazebo rejected SetEntityPose request.")
        except Exception as exc:
            self.get_logger().warning(f"SetEntityPose failed: {exc}")

    def publish_odom(self) -> None:
        stamp = self.get_clock().now().to_msg()
        qz, qw = math.sin(self.yaw / 2.0), math.cos(self.yaw / 2.0)
        odom = Odometry()
        odom.header.stamp, odom.header.frame_id = stamp, "odom"
        odom.child_frame_id = "base_link"
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = self.z
        odom.pose.pose.orientation.z, odom.pose.pose.orientation.w = qz, qw
        odom.twist.twist.linear.x, odom.twist.twist.linear.y = self.vx, self.vy
        odom.twist.twist.angular.z = self.wz
        self.odom_pub.publish(odom)

        tf = TransformStamped()
        tf.header.stamp, tf.header.frame_id = stamp, "odom"
        tf.child_frame_id = "base_link"
        tf.transform.translation.x = self.x
        tf.transform.translation.y = self.y
        tf.transform.translation.z = self.z
        tf.transform.rotation.z, tf.transform.rotation.w = qz, qw
        self.tf_broadcaster.sendTransform(tf)


def main(args: Optional[list[str]] = None) -> None:
    rclpy.init(args=args)
    node = KinematicSimAdapter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
