# 3D navigation design

## Surface-constrained 3D vs volumetric 3D

The initial target is surface-constrained 3D navigation for a ground robot. Route points carry real world `x, y, z` and heading/orientation; the first representation is a layered elevation/traversability map. This is not a 2D occupancy route rendered as a 3D line.

A 2.5D elevation grid stores one surface height per horizontal cell. It cannot represent multiple surfaces at the same `(x, y)`, overhangs or tunnels. Keep an extension path to voxel, TSDF or ESDF mapping and volumetric planning for those environments.

## Navigation pipeline

```text
LiDAR + IMU + optional camera + robot odometry
                    |
                    v
            LiDAR-inertial SLAM
          pose / trajectory / point cloud
                    |
                    v
              Elevation mapper
    elevation / variance / normal / roughness
                    |
                    v
       Terrain geometry and traversability
 slope / step / clearance / gap / confidence
                    |
                    v
       Global surface-constrained planner
       XYZ route + heading + terrain risk
                    |
                    v
         Behaviour and motion supervisor
 normal walking / vendor-supported special mode / reject
                    |
                    v
       Robot-neutral high-level motion contract
                    |
                    v
         Vendor SDK adapter or sim adapter
                    |
                    v
       Vendor onboard locomotion controller
       gait / foothold / balance / joint motors
```

## Terrain feasibility is more than obstacle height

The planner must consider geometry and the robot's verified capability profile. Relevant features include:

- Stairs: individual riser height, tread depth, width, continuity, approach angle, landing area and overhead clearance.
- Slopes: gradient, length, surface roughness and confidence in traction.
- Gaps: span, depth, opposite-side landing geometry and body clearance.
- Obstacles: height, width, shape, edge profile and whether a vendor-supported mode can handle them.
- Narrow passages: body envelope, turning room and sensor uncertainty.
- Unknown terrain: penalize or forbid it according to operating mode; never silently treat unobserved space as safe.

Published maximum values are not routine operating limits. Apply safety margins and calibrate the profile through controlled tests. If the SDK does not document or expose a required behaviour, the planner must reject that behaviour rather than invent a command.

## Robot capability profile

Store limits and supported behaviours per robot adapter, not as global constants. Example values below are placeholders only:

```yaml
robot:
  profile: example_quadruped
  limits:
    max_slope_deg: 25.0
    max_step_height_m: 0.15
    max_gap_width_m: 0.20
    body_width_m: 0.35
    body_length_m: 0.60
  behaviours:
    normal_walk: true
    stairs: false   # Enable only after vendor SDK capability is confirmed.
    crawl: false
```

## Robot motion boundary

TerraNav does not directly command joints, generate a gait, select foot contacts or balance the body. It produces a safe route and a high-level motion/behaviour request. A robot-specific adapter translates that request to the vendor SDK. The onboard robot controller remains responsible for gait, footholds, balance and motor loops.

The initial internal ROS contract is `/terranav/cmd_vel` (`geometry_msgs/msg/Twist`), with adapter-specific state and status topics. It is not assumed that all vendor SDKs natively accept Twist; the adapter handles unit conversion, coordinate conventions, modes, command leases and safety semantics.

## Simulator interpretation

The M1 kinematic simulator adapter moves the Gazebo model by setting its pose from integrated velocity commands. It validates route following, sensor motion, odometry/TF and console integration. It does **not** simulate dynamic gait, physical stair climbing, foot-ground contact, balance, impacts or fall recovery. Do not use it as evidence that a real robot can traverse a terrain feature.

## First global planner

Use an 8-connected graph over valid terrain cells as the deterministic baseline. A node maps to the cell centre and elevation. A possible edge cost is:

`cost = distance * (1 + w_s*slope + w_r*roughness + w_h*step + w_u*uncertainty + w_c*clearance_risk)`

Hard constraints reject cells or edges beyond verified robot limits. Unknown cells are penalized or forbidden. A* is the first baseline; compare Theta*, Hybrid A*, state-lattice or sampling-based methods only when their motion assumptions fit the chosen high-level interface.

## Evaluation criteria

- Route validity: all samples satisfy robot-specific geometry and capability constraints.
- Height consistency: route z follows the observed surface.
- Clearance: robot body envelope avoids obstacles.
- Risk: route-integrated traversability and uncertainty.
- Efficiency: route length, planning time and replanning frequency.
- Robustness: noise, missing data, map shifts and dynamic obstacles.
- Execution: command tracking error, stop events, vendor-reported mode/health and route completion.
