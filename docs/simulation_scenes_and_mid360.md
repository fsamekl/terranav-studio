# 仿真场景与 Mid-360 接入说明

本项目当前固定采用 Ubuntu 22.04、ROS 2 Humble 和 Gazebo Fortress（Ignition Gazebo 6）。本次新增的场景与传感器配置按该组合编写。

## 1. 可选仿真场景

### 工厂仓储场景（默认）

包含多排分层货架、货箱、托盘、装卸口、输送线、包装工位、立柱和安全隔离桩。主要用于测试货架间通道、遮挡、窄路转弯、绕障和连续地图累积。

启动：

```bash
cd ~/Desktop/terranav-studio
./scripts/start_m1_simulation.sh warehouse
```

### 图书馆场景

包含多排书架和书本、阅览桌、座椅、电脑桌、显示器、服务台、休息区、立柱和入口通道。主要用于测试书架通道、桌椅组合障碍、低矮障碍物以及室内密集结构的点云覆盖。

启动：

```bash
cd ~/Desktop/terranav-studio
./scripts/start_m1_simulation.sh library
```

原有的基础小场景仍保留：

```bash
./scripts/start_m1_simulation.sh terrain_test
```

**切换场景前，请先关闭上一套 Gazebo、建图节点和 rosbridge。** 目前通过启动参数选择 world，不支持在已经运行的 Gazebo world 中热切换。

## 2. Mid-360 仿真方案

### 本次已加入：Gazebo Fortress 原生 GPU LiDAR 近似配置

| 参数 | 本次配置 |
|---|---:|
| 水平视场 | 360° |
| 垂直视场 | -7° 至 +52° |
| 扫描频率 | 10 Hz |
| 最大量程 | 40 m |
| 水平采样数 | 500 |
| 垂直采样数 | 40 |
| 名义采样规模 | 20,000 点/帧，约 200,000 点/秒 |
| ROS 点云 | `/terranav/lidar/points/points`，PointCloud2 |
| IMU | `/terranav/imu`，200 Hz |

雷达安装座在仿真模型中加入了约 22.5° 的俯仰角，目的是让视场更好地覆盖机器人前方和地面。真实设备装到机器狗上的角度必须重新测量和标定，不能直接把仿真角度当成硬件外参。

**重要：本次不是完整的 Livox Mid-360 扫描仿真。** Fortress 原生 `gpu_lidar` 生成固定角度栅格扫描，可近似视场、频率、量程和点数规模，但不具备 Livox 非重复扫描轨迹、真实逐点时间偏移、官方 CustomMsg 输出、回波/反射率行为和完整标定噪声模型。当前距离噪声配置仅是初步扰动，不等于真实 Mid-360 噪声模型。因此本次可以先用于场景感知和 PointCloud2 高程建图开发，不能宣称已通过 Livox 驱动级或 FAST-LIO2 实测验证。

### 你发的古月居文章能否直接用？

文章《通过gazebo对 livox mid360 激光雷达进行仿真》发表于 2023-11-24，使用 Livox 官方 `livox_laser_simulation` 插件，并按 Gazebo Classic / ROS1 的工程方式集成。文中修复 Ignition Math include 路径的做法对理解旧插件编译问题有帮助，但只修改 include 路径并不能解决 Gazebo 版本、插件 ABI、消息和 ROS 版本差异。

当前项目运行的是 Gazebo Fortress + ROS 2 Humble。直接引入 Gazebo Classic 插件会把另一套仿真接口和依赖混进现有工程，增加维护与编译风险，所以这次没有强行移植。后续如果确实需要还原 Livox 非重复扫描，需要独立做 Fortress 兼容的 beam-pattern 插件或扫描模式节点，并对消息格式、点时间、频率、TF、噪声和算法输入逐项验收。

## 3. 构建与运行

```bash
cd ~/Desktop/terranav-studio
source /opt/ros/humble/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

启动仓储场景后，在另一个终端启动建图节点：

```bash
source /opt/ros/humble/setup.bash
source ~/Desktop/terranav-studio/ros2_ws/install/setup.bash
ros2 launch terrain_nav_mapping mapping.launch.py
```

检查输入点云和建图输出：

```bash
ros2 topic hz /terranav/lidar/points/points
ros2 topic hz /terranav/mapping/elevation_points
ros2 topic echo /terranav/mapping/status
ros2 topic echo /terranav/mapping/surface_cloud --once
```

期望建图状态进入 `MAPPING`，且扫描数量、累计点数和已观测栅格持续增加。当前 M1 运动适配器提供的是 Gazebo 运动学里程计，所以这一步验证的是里程计辅助建图，不是激光惯性 SLAM 的闭环定位。

## 4. rosbag2 数据导入接口预留（本次未实现）

本次只预留产品入口和开发待办，不提供虚假的上传或回放按钮。后续建议增加独立的 `terrain_nav_data` 数据包/服务，负责：

- 输入 rosbag2 目录或压缩包，读取 `metadata.yaml` 和存储插件类型；
- 校验录制数据中的点云、IMU、TF、里程计 topic 和 QoS；
- 提供播放、暂停、继续、倍速、跳转和播放进度；
- 支持 topic remap，将不同设备录制的话题映射到 TerraNav 统一输入接口；
- 保存 frame 名称、时间基准、雷达外参和数据来源配置；
- 回放时复用现有 Mapper 输入接口，不再单独实现另一套建图流程。

当前网页中的“数据与数据包”只是一处预留说明，不代表 rosbag2 导入已可用。
