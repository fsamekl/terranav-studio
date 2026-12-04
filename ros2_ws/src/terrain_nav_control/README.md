# High-level motion interface (M1.3)

Robot-neutral ROS contract:

- `/terranav/cmd_vel` — `geometry_msgs/msg/Twist`, planar base-frame velocity request (linear x/y, angular z).
- `/terranav/emergency_stop` — `std_msgs/msg/Bool`, software stop input; not a replacement for hardware E-stop.
- `/terranav/odom` — `nav_msgs/msg/Odometry`, adapter state estimate.
- `/terranav/robot/status` — `std_msgs/msg/String`, adapter lifecycle/health.

A future real-robot adapter translates this contract into the selected vendor SDK. It must validate SDK units, coordinate conventions, motion-mode API, command lease, watchdog, state feedback and E-stop behaviour. No vendor API is assumed here.

## Kinematic simulation adapter

`kinematic_sim_adapter` clamps planar speed to 0.35 m/s, yaw rate to 0.60 rad/s, and forces zero after a 0.50 s command timeout or emergency-stop input. It applies body poses via Gazebo `SetEntityPose`.

**This is a kinematic navigation shim, not a locomotion controller.** It does not simulate gait, footholds, balance, impacts, joint motion or stair-climbing capability. Use it only to validate navigation commands, sensor movement, TF and UI integration. For hardware, do not launch this adapter; use a vendor SDK adapter and validate hardware safety separately.
