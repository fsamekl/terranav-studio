# Gazebo Fuel 模型与 rosbag2 工作流

## Fuel 模型

仓库和图书馆场景引用 Gazebo Fuel 模型。第三方模型二进制不直接提交到 Git；首次启动时由 scripts/ensure_fuel_models.sh 下载，并在 assets/fuel_models/ 建立本地链接。

手动下载：
- 仓库：bash scripts/ensure_fuel_models.sh warehouse
- 图书馆：bash scripts/ensure_fuel_models.sh library
- 全部：bash scripts/ensure_fuel_models.sh all

| 场景 | Fuel 模型 | URL |
|---|---|---|
| 仓库 | Forklift | https://fuel.gazebosim.org/1.0/OpenRobotics/models/Forklift |
| 仓库 | aws_robomaker_warehouse_ShelfF_01 | https://fuel.gazebosim.org/1.0/OpenRobotics/models/aws_robomaker_warehouse_ShelfF_01 |
| 仓库 | Pallet_Standard | https://fuel.gazebosim.org/1.0/OpenRobotics/models/Pallet_Standard |
| 图书馆 | Bookshelf | https://fuel.gazebosim.org/1.0/OpenRobotics/models/Bookshelf |

模型由 Fuel 发布者维护。下载后检查各自 model.config 中的许可证，以及 model.sdf 引用的网格、材质和其他依赖。不要将第三方模型许可证推断为 TerraNav 的 MIT 许可证；项目不重新分发这些二进制资源。

启动脚本会把 assets/fuel_models 加入 IGN_GAZEBO_RESOURCE_PATH。模型已缓存时可离线启动；缺失时默认尝试联网下载。设置 TERRANAV_SKIP_FUEL_DOWNLOAD=1 可跳过下载，但缺失模型时场景不会完整加载。

## rosbag2 录制与回放

启动仿真后，在另一个终端录制：
- bash scripts/record_m1_bag.sh
- 或指定输出目录：bash scripts/record_m1_bag.sh "$HOME/terranav_bags/warehouse_trial_01"

录制内容包括 /clock、/tf、/tf_static、LiDAR、IMU、里程计、适配器状态和速度命令。按 Ctrl+C 正常结束录制并写入 metadata。

回放：
- bash scripts/play_m1_bag.sh "$HOME/terranav_bags/warehouse_trial_01"
- 查看包信息：ros2 bag info "$HOME/terranav_bags/warehouse_trial_01"

回放使用 --clock。依赖回放时间的 ROS 节点应设置 use_sim_time:=true。建议先停止 Gazebo，避免同时存在两个 /clock 来源。

## 验证

python3 scripts/validate_worlds.py
bash -n scripts/ensure_fuel_models.sh scripts/record_m1_bag.sh scripts/play_m1_bag.sh scripts/start_m1_simulation.sh

上述静态检查只验证 SDF XML 与 Fuel 引用，不代表模型已成功下载、碰撞体有效或 Fortress 渲染通过。首次下载后仍需在 Ubuntu 22.04 / ROS 2 Humble / Gazebo Fortress 机器上启动场景验收。
