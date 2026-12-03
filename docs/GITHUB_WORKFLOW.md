# GitHub engineering workflow

## Repository settings

- Start as **Private** until dependencies, robot models, maps, and licenses are reviewed.
- Protect `main`; require a pull request and passing checks before merging.
- Enable Issues and Discussions only if they are useful to the project.
- Add repository topics: `ros2`, `slam`, `robotics`, `terrain-mapping`, `3d-navigation`, `gazebo`, `quadruped`.
- Use GitHub Projects for milestone tracking; keep the roadmap in `docs/roadmap.md` as the source of truth for release acceptance.

## Branch names

- `feat/<short-name>` — feature
- `fix/<short-name>` — bug fix
- `docs/<short-name>` — documentation
- `refactor/<short-name>` — refactoring
- `test/<short-name>` — tests

## Commit convention

Use Conventional Commits:

- `feat(planner): add elevation-aware A* baseline`
- `fix(mapping): reject stale elevation updates`
- `docs(architecture): clarify 2.5D and volumetric 3D`
- `test(core): cover invalid elevation cells`
- `chore(ci): add frontend build check`

## Pull request rules

- One PR should solve one issue.
- Include a concise problem statement, design summary, test evidence, and screenshots/GIF for UI changes.
- State whether ROS interfaces, topics, frames, or config schemas changed.
- Add/update tests for algorithm or data-model changes.
- Never commit bag files, point-cloud maps, model checkpoints, credentials, or generated build artifacts.

## Suggested first issues

1. `M0-01`: Run environment preflight and record package versions.
2. `M1-01`: Choose a simulator quadruped model and verify URDF in Gazebo.
3. `M1-02`: Add LiDAR + IMU and validate TF/timestamps.
4. `M2-01`: Integrate FAST-LIO2 and save a first simulation map.
5. `M2-02`: Convert point cloud and pose into a layered elevation map.
6. `M3-01`: Implement terrain cost layers and XYZ A* prototype.
