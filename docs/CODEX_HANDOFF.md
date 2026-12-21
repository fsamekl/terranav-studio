# TerraNav Studio — Codex 项目交接与下一步任务

> 更新日期：2026-12-21  
> 仓库：https://github.com/fsamekl/terranav-studio  
> 当前工作基线：`feat/urban-circuit-02`（PR #7 分支）  
> 重要：本文件描述的是代码与开发状态，不代表所有功能均已在本地硬件环境验收。

## 0. Codex 接手时先做什么

**先审查，再修改。不要直接重构。**

1. 执行 `git status --short --branch`、`git branch -vv`、`git log --oneline --decorate -12`，确认工作区、当前分支和提交历史。
2. 确认是否在 `feat/urban-circuit-02`，并检查 PR #7 的实际差异。若用户已有未提交修改，必须保留；不要 reset、clean、checkout 覆盖或强制推送。
3. 阅读本文件、`README.md`、`docs/roadmap.md`、`docs/M1_ACCEPTANCE.md`、`docs/M2_ACCEPTANCE.md`、`docs/simulation_scenes_and_mid360.md`、`docs/fuel_models_and_bags.md`。
4. 对照代码验证文档，不要仅凭本文件推断功能已实现。
5. 先完成 P0 的场景验收与缺陷修复，再提出后续架构改动。每次改动保持小步、可测试、独立提交。

## 1. 项目定位与边界

TerraNav Studio 是面向四足/机器狗的 3D 感知、建图、地形理解和导航研发平台。核心职责：

- 多传感器数据接入与时间/坐标系管理；
- SLAM/里程计输入、地图构建和地图持久化；
- 地形几何理解与可通行性估计；
- 带有真实 `x/y/z/heading` 的地表约束路径规划；
- 局部避障、路径跟踪和高层行为决策；
- Web 可视化、实验数据记录与评估。

明确不负责：关节级控制、步态生成、落足点控制、机身平衡。这些由机器人本体控制器/厂商 SDK 执行。TerraNav 的高层运动接口需要通过独立的机器人适配器接入真实 SDK。

**安全边界：** 当前 `kinematic_sim_adapter` 是 Gazebo 专用运动学适配器，通过 SetEntityPose 改变模型位姿。绝不能在真实机器狗上启动或将其当作真实运动控制器。rosbridge 仅用于本地开发，不可直接暴露到不可信网络。

## 2. 开发环境基线

用户开发机已报告环境：

- Ubuntu 22.04.5 LTS，Jammy；
- ROS 2 Humble；
- Gazebo Fortress / Ignition Gazebo 6.18.0，使用 `ign gazebo`，不是 `gz sim`；
- NVIDIA RTX 4060 Laptop GPU，约 8 GB 显存；
- 工作目录：`~/Desktop/terranav-studio`；
- ROS 工作空间：`ros2_ws/`。

不要未经验证把项目迁移到 ROS 2 Jazzy、Gazebo Harmonic 或 Gazebo Classic。若要升级，先做兼容性评估和独立迁移方案。

## 3. 当前代码与 Git 状态（2026-12-21）

### 已合并 PR

- #1：M1 高层运动接口、Gazebo 运动学适配器、ROS 2 数据桥接和实时 Web 控制台。
- #2：M2 2.5D 高程地图基础、ROS 2 Mapper、地图可视化和保存/加载。
- #3：中文控制台、Mid-360-like GPU LiDAR 配置、仓库/图书馆场景和 PointCloud2 兼容修复。
- #4：Gazebo Fuel 模型与 rosbag2 录制/回放脚本。
- #5：Ignition Fuel CLI 检测修复。
- #6：Fuel 缓存目录大小写不敏感查找修复。

### 尚未合并

- PR #7：[#7 Add Urban Circuit 02 Gazebo simulation scene](https://github.com/fsamekl/terranav-studio/pull/7)
- 分支：`feat/urban-circuit-02`
- 增加 `scripts/prepare_urban_circuit_02.sh`，从 Fuel 缓存取得 Urban Circuit 02 世界和模型依赖，将远端模型 URI 改写为本地 `model://` 引用。
- 扩展 `scripts/ensure_fuel_models.sh`，增加该场景所需模型。
- 启动脚本支持 `urban_circuit_02`，launch 文件支持外部 SDF 路径。
- PR #7 仍是开放状态。不要在没有审查和本地验收的情况下声称它已合并或已通过运行验证。

用户此前已在本机下载 Urban Circuit 02 世界及其依赖模型，Fuel 缓存包含世界和对应模型目录。资源不应直接提交到 Git；应由脚本利用 Fuel 缓存并在本地生成资源链接/SDF。

## 4. 已实现功能与不能夸大的地方

### M1 仿真与控制台

已实现代码：
- 四足机器人 URDF/Xacro 和传感器坐标系；
- Gazebo Fortress GPU LiDAR、IMU；
- ROS 2 bridge、时钟和 SetEntityPose 服务桥；
- `/terranav/cmd_vel`、`/terranav/odom`、状态与软件急停接口；
- Gazebo 专用运动学适配器；
- Vue + Three.js 控制台，显示点云、IMU、里程计和连接状态。

已知限制：
- 仿真适配器通过设置模型位姿，不模拟步态、关节力矩、足端接触、跌倒、平衡或爬楼梯。
- 当前控制台点云显示主要是传感器局部扫描，不等于 SLAM 全局地图。
- M1 完整运行仍需要在用户开发机完成端到端验收。

### Mid-360 仿真

当前为 Fortress 原生 GPU LiDAR 近似配置：360° 水平视场、垂直 -7° 至 +52°、10 Hz、40 m、500×40 角度栅格，IMU 约 200 Hz。

它不是 Livox Mid-360 的真实非重复扫描仿真，不包含真实逐点时间偏移、官方 CustomMsg、完整噪声/反射率行为，也不能据此声称 FAST-LIO2 已验证。真实设备的安装外参、时钟偏移、驱动消息和点云去畸变仍需实测。

### M2 高程地图

已实现：
- ROS 无关的有界 2.5D 高程累积器；
- 每格点数、均值高程、方差/粗糙度代理量、表面法向；
- ROS 2 Mapper 通过带时间戳 TF 将 PointCloud2 转到配置地图坐标系；
- 高程点云、分层表面点云、轨迹、状态，以及 NPZ 保存/加载。

尚未实现/验收：
- 未证明真实 Mid-360 + IMU 的 LiDAR-Inertial SLAM；
- FAST-LIO2/GLIM 尚需在目标设备上集成和验收；
- 真实时间同步、外参标定、逐点去畸变、闭环和重复路线地图一致性仍未通过硬件验收。

## 5. P0：先完成 Urban Circuit 02 与 M1 本地验收

### 5.1 保护工作区并切换分支

在用户机器执行：

```bash
cd ~/Desktop/terranav-studio
git status --short --branch
git fetch origin pull/7/head:refs/heads/feat/urban-circuit-02
git switch feat/urban-circuit-02
```

若本地分支已存在，先检查其与远端差异；若工作区不干净，先安全提交或备份用户修改，不能覆盖。

### 5.2 静态检查与场景准备

```bash
bash -n scripts/ensure_fuel_models.sh
bash -n scripts/prepare_urban_circuit_02.sh
bash -n scripts/start_m1_simulation.sh
bash scripts/prepare_urban_circuit_02.sh
```

检查生成文件 `assets/fuel_worlds/urban_circuit_02.sdf`：
- XML 可解析；
- 所有模型 URI 已转成本地 URI；
- 每个 `model://...` 都能在 `assets/fuel_models/` 找到；
- 模型内部引用的 mesh/material/texture/子模型也能解析；
- 不要仅凭脚本输出“准备完成”就认定 Gazebo 能加载。

若发现资源引用转换不完整，修复脚本并增加自动化测试，尤其覆盖 URI URL 解码、大小写、空格和嵌套依赖。

### 5.3 编译和启动

```bash
source /opt/ros/humble/setup.bash
cd ~/Desktop/terranav-studio/ros2_ws
colcon build --symlink-install
source install/setup.bash

cd ~/Desktop/terranav-studio
./scripts/start_m1_simulation.sh urban_circuit_02
```

注意：机器人当前默认出生位姿可能仍是旧场景的 `(0, 0, 0.62)`。先检查 Urban Circuit 起始区域是否有碰撞、悬空或被墙体遮挡，再决定是否增加可配置 spawn pose。不要未经观察就随意改出生点。

### 5.4 验收项目

另开终端：

```bash
source /opt/ros/humble/setup.bash
source ~/Desktop/terranav-studio/ros2_ws/install/setup.bash
ros2 topic list | grep -E 'terranav|clock'
ros2 topic hz /terranav/lidar/points/points
ros2 topic hz /terranav/imu
ros2 topic hz /terranav/odom
ros2 topic echo /terranav/robot/status
ros2 service list | grep set_pose
ros2 run tf2_ros tf2_echo odom lidar_link
```

至少确认：
- Gazebo 加载正确的 Urban Circuit 02，而不是旧 world 或空场景；
- 机器人出生位置合理，无明显穿模/碰撞；
- LiDAR PointCloud2 持续发布，frame 为 `lidar_link`，目标约 10 Hz；
- IMU 持续发布，frame 为 `imu_link`，目标约 200 Hz；
- `/clock` 正常；
- `/world/urban_circuit_02/set_pose` 服务存在；
- `odom → base_link → lidar_link` 和 IMU TF 链有效；
- rosbridge 与 Vue 控制台可连接，点云/状态实时更新；
- 运动学适配器 watchdog 和软件急停行为符合文档。

保存终端日志、关键截图和验收结果。未运行的项目标为“待验证”，不要标为通过。

### 5.5 rosbag 与 Mapper 验收

Urban Circuit 场景稳定后：
- 录制包含 `/clock`、`/tf`、`/tf_static`、LiDAR、IMU、里程计和状态的 rosbag2；
- 停止 Gazebo 后回放，确认 use_sim_time、TF 时间戳和数据频率；
- 启动 `terrain_nav_mapping`，确认高程格子、表面点云、轨迹和状态增长；
- 测试 NPZ 保存/加载，检查地图几何和 frame 元数据一致；
- 记录任何时间戳、QoS、TF extrapolation 或内存/性能问题。

## 6. P1：真实 LiDAR-Inertial SLAM 方案调研与集成

P0 稳定后，进入 M2 真正的 SLAM 工作。先调研，不要直接把仓库拉进来就改：

1. 审查当前 ROS 2 Humble、Mid-360 驱动和消息类型；确认点云是否含逐点时间、ring/line、reflectivity 等字段。
2. 评估 FAST-LIO2 与 GLIM 在 Humble、目标 CPU/ARM 或 x86 平台、Mid-360 驱动消息和依赖版本上的兼容性。
3. 选定一个后端作为首个集成目标，写出输入 topic、IMU topic、点云消息、frame、外参、时间同步、输出 odom/map TF 的接口表。
4. 先用 rosbag 离线跑通，再接在线传感器；保留现有 Mapper 的后端无关接口。
5. 设计并执行标定和验收：LiDAR-IMU 时间偏移、外参、IMU 噪声参数、点云去畸变、轨迹漂移、回环/重复路线一致性。
6. 在结果可复现之前，README/roadmap 只能写“集成中”或“待验收”。

## 7. P2：M3 地形理解与 3D 地表路径规划

M2 有可靠地图与位姿后再做：
- 地形坡度、粗糙度、台阶高度、沟壑/空洞、净空和未知区域估计；
- 建立带置信度的可通行性栅格/地表图；
- 根据机器人经过验证的能力配置设置硬约束（不可通行）和软风险代价；
- 实现地表约束 A* 或同类规划，输出 `x,y,z,heading` 路点；
- 对坡道、台阶、窄道、低矮障碍、落差、动态障碍做测试；
- 规划结果与机器狗实际步态能力之间必须有安全适配层，不得把几何可行误当作步态可执行。

## 8. 建议 Codex 的工程规则

- 每次先读相关代码和测试，先解释问题与改动范围，再动手。
- 采用小 PR/小提交；避免无关文件格式化和大规模重构。
- 修改 ROS topic、frame、消息类型或参数时，同步更新 launch、配置、README 和验收文档。
- 新增算法必须有 ROS 无关单元测试；新增 launch/资源脚本必须有语法和资源检查。
- 不要把 Fuel 下载二进制、rosbag、模型权重、构建产物或用户数据提交到 Git。
- 不要把用户机器的绝对路径、私有 IP、密钥或令牌写入仓库。
- 不要把仿真近似描述为真实传感器模型或硬件验收。
- 对每个任务报告：改动文件、设计原因、运行过的命令、测试结果、未验证项和下一步。
- 若工具无法运行 Gazebo GUI 或真实硬件测试，明确写出“未执行”，给出用户可复制的验收命令。

## 9. Codex 第一轮任务（严格按顺序）

**任务 A：只审查，不修改。**
- 检查当前分支、工作区和 PR #7 变更；
- 阅读上述文档和 launch/script；
- 找出 PR #7 中可能导致 Gazebo Fortress 资源解析失败的点；
- 给出具体检查结果和风险清单。

**任务 B：执行可自动化的静态验证。**
- Bash 语法、Python 语法、SDF/XML 解析、Fuel URI/本地模型资源引用检查；
- ROS 工作空间构建、单元测试、前端构建；
- 修复发现的问题，补测试，避免修改无关功能。

**任务 C：准备本地运行验收。**
- 给用户一组有顺序、可复制的命令；
- 需要 GUI/真实设备的部分明确标记为人工验收；
- 根据用户回传的日志和截图修复场景加载、出生位姿、TF、QoS 或时间戳问题。

**任务 D：更新项目状态。**
- 仅在证据充分时勾选 roadmap；
- 更新 README、验收文档和本文件；
- 对已通过、部分通过、未验证三种状态明确区分；
- 不要自动合并 PR #7，先提供验收结果与合并建议，由项目维护者决定。

完成 A 之前不要开始 B；完成 P0 之前不要跳去开发复杂的 M3 规划器。
