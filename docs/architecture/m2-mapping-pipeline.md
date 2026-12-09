# M2 mapping pipeline

## Separation of responsibilities

- SLAM backend (FAST-LIO2 or GLIM): LiDAR/IMU synchronization, deskew, state
  estimation, map-frame pose/TF and loop/trajectory correction where supported.
- TerraNav elevation mapper: consume a map-frame transform, project registered
  points into a bounded 2.5D grid, maintain cell statistics and publish/persist
  elevation products.
- Console: display sensor and map products, status, trajectory and map coverage.

The mapper intentionally does not duplicate an external SLAM estimator. The
active backend is selected through ROS topic/frame parameters; this keeps the
mapping layer independent of a particular LiDAR vendor.

## Frames and timing

The incoming PointCloud2 header timestamp is used for TF lookup. The source
frame must be connected to the selected map frame at that exact timestamp.
A missing transform is reported as WAITING_FOR_TF and the scan is not silently
treated as if the robot were stationary. For M1 simulation, `odom → base_link →
lidar_link` is provided by the kinematic adapter and robot_state_publisher.
For hardware, the SLAM backend must publish the corrected map/odom transform
and calibrated sensor extrinsics.

## Elevation products

Each XY cell stores point count, mean height and height variance. The first
surface-normal estimate is derived from the finite-difference height gradient.
Unknown cells remain NaN and are never interpreted as zero-height free space.
The current fixed extent avoids unbounded memory growth; re-centering/submaps
and loop-closure map correction are future enhancements.

## Persisted artifact

The compressed NPZ artifact stores format version, frame, resolution, extent,
origin, height limits and sufficient statistics (count, sum, sum of squares,
minimum and maximum). Storing sufficient statistics allows continued insertion
after loading without losing the accumulated mean/variance.
