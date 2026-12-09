"""Transform LiDAR scans into a fixed frame and build a layered 2.5D elevation map.

This node is a mapping adapter, not a LiDAR-inertial odometry estimator. It consumes
a timestamped TF tree supplied by the active odometry/SLAM backend.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry, Path as PathMessage
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.time import Time
from sensor_msgs.msg import PointCloud2, PointField
from sensor_msgs_py import point_cloud2
from std_msgs.msg import Header, String
from std_srvs.srv import Trigger
from tf2_ros import Buffer, TransformException, TransformListener

from terrain_nav_core import ElevationMapAccumulator


def transform_xyz(points: np.ndarray, translation: np.ndarray, quaternion: np.ndarray) -> np.ndarray:
    """Apply a TF translation and quaternion rotation to Nx3 points."""
    x, y, z, w = quaternion
    rotation = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)
    return points @ rotation.T + translation


class ElevationMapper(Node):
    def __init__(self) -> None:
        super().__init__("elevation_mapper")
        self.declare_parameter("cloud_topic", "/terranav/lidar/points/points")
        self.declare_parameter("odom_topic", "/terranav/odom")
        self.declare_parameter("map_frame", "odom")
        self.declare_parameter("resolution", 0.10)
        self.declare_parameter("map_width", 20.0)
        self.declare_parameter("map_height", 20.0)
        self.declare_parameter("origin_x", -10.0)
        self.declare_parameter("origin_y", -10.0)
        self.declare_parameter("min_z", -3.0)
        self.declare_parameter("max_z", 3.0)
        self.declare_parameter("publish_every_n_scans", 1)
        self.declare_parameter("map_path", str(Path.home() / ".ros/terranav/maps/latest_map.npz"))
        self.declare_parameter("max_publish_points", 100000)

        self.map_frame = str(self.get_parameter("map_frame").value)
        self.map_path = str(self.get_parameter("map_path").value)
        self.max_publish_points = max(1, int(self.get_parameter("max_publish_points").value))
        self.publish_every = max(1, int(self.get_parameter("publish_every_n_scans").value))
        self.mapper = self._new_mapper()
        self.scans = 0
        self.trajectory = PathMessage()
        self.trajectory.header.frame_id = self.map_frame

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.map_pub = self.create_publisher(PointCloud2, "/terranav/mapping/elevation_points", 5)
        self.cloud_pub = self.create_publisher(PointCloud2, "/terranav/mapping/map_points", 5)
        self.surface_pub = self.create_publisher(PointCloud2, "/terranav/mapping/surface_cloud", 5)
        self.path_pub = self.create_publisher(PathMessage, "/terranav/mapping/trajectory", 5)
        self.status_pub = self.create_publisher(String, "/terranav/mapping/status", 10)
        self.create_subscription(
            PointCloud2, str(self.get_parameter("cloud_topic").value),
            self.cloud_callback, 5,
        )
        self.create_subscription(
            Odometry, str(self.get_parameter("odom_topic").value),
            self.odom_callback, 20,
        )
        self.create_service(Trigger, "~/save_map", self.save_map)
        self.create_service(Trigger, "~/load_map", self.load_map)
        self._publish_status("WAITING_FOR_POINT_CLOUD")
        self.get_logger().info(
            f"Elevation mapper ready: map_frame={self.map_frame} "
            f"resolution={self.get_parameter('resolution').value} m/cell"
        )

    def _new_mapper(self) -> ElevationMapAccumulator:
        return ElevationMapAccumulator(
            resolution=float(self.get_parameter("resolution").value),
            width=float(self.get_parameter("map_width").value),
            height=float(self.get_parameter("map_height").value),
            origin_x=float(self.get_parameter("origin_x").value),
            origin_y=float(self.get_parameter("origin_y").value),
            frame_id=self.map_frame,
            min_z=float(self.get_parameter("min_z").value),
            max_z=float(self.get_parameter("max_z").value),
        )

    def _publish_status(self, state: str, **extra: object) -> None:
        payload = {"state": state, "frame_id": self.map_frame, "scans": self.scans}
        payload.update(extra)
        message = String()
        message.data = json.dumps(payload, ensure_ascii=False)
        self.status_pub.publish(message)

    def cloud_callback(self, message: PointCloud2) -> None:
        source_frame = message.header.frame_id
        if not source_frame:
            self._publish_status("ERROR", reason="point cloud frame_id is empty")
            return
        try:
            # read_points is available in the ROS 2 Humble sensor_msgs_py package.
            raw_points = point_cloud2.read_points(
                message, field_names=("x", "y", "z"), skip_nans=True
            )
            points = np.asarray(list(raw_points), dtype=np.float64).reshape((-1, 3))
            if points.size == 0:
                return
            stamp = Time.from_msg(message.header.stamp)
            transform = self.tf_buffer.lookup_transform(
                self.map_frame, source_frame, stamp, timeout=Duration(seconds=0.15)
            )
            t = transform.transform.translation
            q = transform.transform.rotation
            world_points = transform_xyz(
                points,
                np.array([t.x, t.y, t.z], dtype=np.float64),
                np.array([q.x, q.y, q.z, q.w], dtype=np.float64),
            )
            accepted = self.mapper.insert_points(world_points)
            self.scans += 1
            if self.scans % self.publish_every == 0:
                self._publish_map(message.header.stamp)
            snapshot = self.mapper.snapshot()
            self._publish_status(
                "MAPPING",
                input_points=int(points.shape[0]),
                accepted_points=accepted,
                observed_cells=snapshot.observed_cells,
                unknown_cells=int(snapshot.count.size - snapshot.observed_cells),
                total_points=snapshot.total_points,
            )
        except TransformException as exc:
            self._publish_status("WAITING_FOR_TF", reason=str(exc))
        except (ValueError, TypeError, RuntimeError) as exc:
            self.get_logger().warning(f"Could not process point cloud: {exc}")
            self._publish_status("ERROR", reason=str(exc))

    def _publish_map(self, stamp) -> None:
        snapshot = self.mapper.snapshot()
        cells = snapshot.cell_centers()
        if cells.shape[0] > self.max_publish_points:
            stride = int(np.ceil(cells.shape[0] / self.max_publish_points))
            cells = cells[::stride]
        header = Header()
        header.stamp = stamp
        header.frame_id = self.map_frame
        elevation_msg = point_cloud2.create_cloud_xyz32(header, cells.tolist())
        self.map_pub.publish(elevation_msg)
        self.cloud_pub.publish(elevation_msg)

        rows, cols = np.nonzero(snapshot.count)
        x = snapshot.origin_x + (cols + 0.5) * snapshot.resolution
        y = snapshot.origin_y + (rows + 0.5) * snapshot.resolution
        layers = np.column_stack((
            x, y, snapshot.elevation[rows, cols], snapshot.variance[rows, cols],
            snapshot.normal_x[rows, cols], snapshot.normal_y[rows, cols],
            snapshot.normal_z[rows, cols], snapshot.count[rows, cols],
        ))
        if layers.shape[0] > self.max_publish_points:
            stride = int(np.ceil(layers.shape[0] / self.max_publish_points))
            layers = layers[::stride]
        fields = [
            PointField(name="x", offset=0, datatype=PointField.FLOAT32, count=1),
            PointField(name="y", offset=4, datatype=PointField.FLOAT32, count=1),
            PointField(name="z", offset=8, datatype=PointField.FLOAT32, count=1),
            PointField(name="variance", offset=12, datatype=PointField.FLOAT32, count=1),
            PointField(name="normal_x", offset=16, datatype=PointField.FLOAT32, count=1),
            PointField(name="normal_y", offset=20, datatype=PointField.FLOAT32, count=1),
            PointField(name="normal_z", offset=24, datatype=PointField.FLOAT32, count=1),
            PointField(name="count", offset=28, datatype=PointField.UINT32, count=1),
        ]
        surface_points = [tuple(float(value) for value in row[:7]) + (int(row[7]),) for row in layers]
        self.surface_pub.publish(point_cloud2.create_cloud(header, fields, surface_points))

    def odom_callback(self, message: Odometry) -> None:
        if message.header.frame_id != self.map_frame:
            self._publish_status(
                "WAITING_FOR_TF",
                reason=f"odometry frame {message.header.frame_id} does not match map frame {self.map_frame}",
            )
            return
        pose = PoseStamped()
        pose.header = message.header
        pose.pose = message.pose.pose
        if not self.trajectory.poses or (
            (pose.pose.position.x - self.trajectory.poses[-1].pose.position.x) ** 2 +
            (pose.pose.position.y - self.trajectory.poses[-1].pose.position.y) ** 2 > 0.01
        ):
            self.trajectory.poses.append(pose)
            if len(self.trajectory.poses) > 5000:
                self.trajectory.poses = self.trajectory.poses[-5000:]
        self.trajectory.header.stamp = message.header.stamp
        self.path_pub.publish(self.trajectory)

    def save_map(self, _request, response):
        try:
            path = self.mapper.save(self.map_path)
            response.success = True
            response.message = f"Saved {self.mapper.snapshot().observed_cells} cells to {path}"
            self._publish_status("MAP_SAVED", path=str(path))
        except (OSError, ValueError) as exc:
            response.success = False
            response.message = str(exc)
        return response

    def load_map(self, _request, response):
        try:
            self.mapper = ElevationMapAccumulator.load(self.map_path)
            if self.mapper.frame_id != self.map_frame:
                raise ValueError(
                    f"map frame is {self.mapper.frame_id}, expected {self.map_frame}"
                )
            self._publish_map(self.get_clock().now().to_msg())
            response.success = True
            response.message = f"Loaded {self.mapper.snapshot().observed_cells} cells from {self.map_path}"
            self._publish_status("MAP_LOADED", path=self.map_path)
        except (OSError, ValueError) as exc:
            response.success = False
            response.message = str(exc)
        return response


def main(args=None) -> None:
    rclpy.init(args=args)
    node = ElevationMapper()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
