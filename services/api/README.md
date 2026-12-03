# API service (planned)

Planned stack: FastAPI + Pydantic + a job/process supervisor + a ROS 2 adapter boundary.

The API will expose typed resources for robot profiles, sensor health, mapping sessions, map artifacts, planner jobs, and experiment runs. Long-running tasks must be asynchronous and cancellable. Do not add arbitrary command execution endpoints.
