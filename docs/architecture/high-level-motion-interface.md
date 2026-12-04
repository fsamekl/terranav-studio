# High-level robot motion interface

## Responsibility boundary

TerraNav Studio owns perception, localization, terrain interpretation, route planning, behaviour selection and command supervision. The robot vendor/onboard motion controller owns gait generation, foothold execution, joint control, balance and motor loops.

The initial internal ROS contract:

| Interface | ROS type | Meaning |
|---|---|---|
| `/terranav/cmd_vel` | `geometry_msgs/msg/Twist` | planar base-frame velocity request: linear x/y and angular z |
| `/terranav/emergency_stop` | `std_msgs/msg/Bool` | software stop request; not a hardware E-stop replacement |
| `/terranav/odom` | `nav_msgs/msg/Odometry` | adapter-provided body state estimate |
| `/terranav/robot/status` | `std_msgs/msg/String` | adapter lifecycle/health summary |

This is an internal contract, not a claim that every vendor SDK accepts Twist directly. A vendor adapter must validate SDK units, coordinate conventions, gait/mode API, command lease, deadman/watchdog, state feedback and E-stop behaviour. It translates the internal contract to vendor calls and maps vendor feedback back to ROS.

## Simulator policy

The current simulator adapter integrates bounded velocity commands and sets the Gazebo model pose through `ros_gz_interfaces/srv/SetEntityPose`. This makes the robot and attached sensors move for navigation/UI pipeline tests. It does not prove physical locomotion.

No `ros2_control` joint controllers are required for the M1 navigation milestones. The URDF joint topology remains for visualization and TF. Actual gait and balance simulation is outside this project's current scope.

## Safety baseline

- Clamp planar speed and yaw rate.
- Force a zero command after a short timeout.
- Provide a software E-stop input.
- Hardware E-stop and vendor watchdog remain mandatory for real deployment.
- Do not enable a real-robot adapter until vendor command semantics and failure behaviour are reviewed.
