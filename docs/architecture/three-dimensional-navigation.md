# 3D navigation design

## Terminology: surface-constrained 3D vs volumetric 3D

For a quadruped or wheeled ground robot, the first useful form of 3D navigation is usually **surface-constrained 3D navigation**: the robot follows a terrain surface, and each route point contains real world `x, y, z` (plus heading/orientation). The map is layered and elevation-aware.

This is different from a 2D occupancy map whose display happens to be rendered in 3D. A 2.5D elevation grid is still a surface model, however; it cannot represent multiple surfaces at the same `(x, y)` or arbitrary overhangs. The architecture therefore keeps a later **volumetric 3D** track based on voxel, TSDF, or ESDF representations.

## Proposed pipeline

```text
LiDAR + IMU + optional cameras + joint/odometry state
                         │
                         ▼
               LiDAR-Inertial SLAM
            pose / trajectory / point cloud
                         │
                         ▼
                  Elevation Mapper
       height · variance · normal · roughness
                         │
                         ▼
                Traversability Layers
     slope · step · roughness · clearance · confidence
                         │
                         ▼
             Global Surface-Constrained Planner
          route in XYZ + heading + terrain risk/cost
                         │
                         ▼
               Local Terrain / Foothold Planner
                         │
                         ▼
             Robot Locomotion / Motion Adapter
                         │
                         ▼
                   Robot feedback
```

## Map representation

Initial data structure: a regular grid over the horizontal plane. Each cell stores at least:

- `elevation`: estimated terrain height in meters.
- `elevation_variance`: uncertainty of the height estimate.
- `normal_x/y/z`: estimated surface normal, or a derived slope representation.
- `roughness`: local height residual statistic.
- `step_height`: local height discontinuity indicator.
- `clearance`: available body/leg clearance where measurable.
- `traversability`: normalized cost or risk in `[0, 1]`.
- `observed`: whether the cell has enough recent observations.
- `timestamp`: observation/update time.

Use a rolling local map for real-time perception and a persistent global map for route planning. Unknown is not free: unknown cells receive a configurable penalty or are forbidden depending on the operating mode.

## First global planner

Start with an 8-connected (or 16-connected after testing) graph over valid terrain cells. A grid node maps to a 3D world point using the cell center and elevation value. Edge cost can include:

`cost = distance * (1 + w_s*slope + w_r*roughness + w_h*step + w_u*uncertainty + w_c*clearance_risk)`

Hard constraints reject cells/edges beyond robot-specific limits, such as maximum traversable slope, step height, body clearance, or unsupported/unknown terrain. These limits belong to a robot capability profile, not global constants.

A* is appropriate for the first deterministic baseline. Later compare Theta*, Hybrid A*, state-lattice, sampling-based planning, or learned/local planners where their state and dynamics assumptions fit the robot.

## Important limitation of 2.5D

A single elevation value per `(x, y)` cannot faithfully represent:

- bridges or walkways over lower terrain;
- caves, tunnels, or overhangs;
- stacked floors occupying the same horizontal coordinate;
- arbitrary vertical passages.

For these cases, add a voxel/TSDF/ESDF map and a true 3D free-space planner. Do not silently flatten these environments into one elevation layer.

## Footstep and motion planning boundary

A global terrain route is not a sequence of guaranteed footholds. Separate stages are required:

1. Global route chooses a safe corridor over terrain.
2. Local planner selects foothold candidates and body motion.
3. Locomotion controller executes gait and balance control.
4. State estimator and perception update the map and replan.

The initial project can test global terrain routing in simulation before implementing advanced foothold optimization. Real robot actuation must use the vendor or robot-specific low-level SDK behind an adapter.

## Evaluation criteria

- Route validity: all route samples satisfy robot capability constraints.
- Height consistency: route `z` follows the estimated surface.
- Clearance: body and leg envelopes avoid obstacles.
- Risk: route-integrated traversability and uncertainty.
- Efficiency: route length, planning time, replan frequency.
- Robustness: success under noise, missing data, map shifts, and dynamic obstacles.
- Execution: tracking error, foothold success, body stability, fall/stop events.
