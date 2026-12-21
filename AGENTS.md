# Repository instructions for coding agents

Before making changes, read `docs/CODEX_HANDOFF.md` and the relevant acceptance/architecture documents.

- Start by inspecting `git status`, current branch and recent commits. Preserve all user changes; never run destructive Git commands without explicit approval.
- Work in small, reviewable increments. Do not refactor unrelated code.
- Run the narrowest relevant tests, then broader checks when practical. Report commands and actual results; never claim tests or hardware acceptance that were not run.
- Keep Ubuntu 22.04 + ROS 2 Humble + Gazebo Fortress compatibility unless an explicit migration task is approved.
- Keep the Gazebo kinematic adapter simulation-only. Never connect it to a physical robot.
- Do not commit Fuel cache assets, rosbag files, build outputs, model weights, secrets, private IPs or machine-specific absolute paths.
- Keep README, roadmap, launch/config files and acceptance docs synchronized when changing interfaces, topics, frames or parameters.
- Distinguish simulation approximations from real sensor behavior and hardware validation.
- Do not merge or force-push branches unless explicitly requested by the repository owner.
