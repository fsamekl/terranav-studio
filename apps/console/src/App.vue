<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import {
  Activity, ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Bot, Cable, CircleHelp,
  Compass, Database, Gauge, Layers3, MapPinned, Radio, Route, ShieldAlert,
  ShieldCheck, Square, Waypoints, Wifi, WifiOff, Zap,
} from 'lucide-vue-next'
import TerrainViewport from './components/TerrainViewport.vue'
import {
  decodePointCloud2, RosBridgeClient,
  type PointCloud2Message, type RosConnectionState,
} from './services/rosBridge'

const rosUrl = import.meta.env.VITE_ROSBRIDGE_URL || 'ws://127.0.0.1:9090'
const connection = ref<RosConnectionState>('disconnected')
const pointData = shallowRef(new Float32Array())
const mapPointData = shallowRef(new Float32Array())
const mapFrame = ref('odom')
const mapState = ref('等待ING_FOR_MAPPER')
const mapObservedCells = ref(0)
const mapUnknownCells = ref(0)
const mapTotalPoints = ref(0)
const mapScans = ref(0)
const cloudFrame = ref('—')
const pointCount = ref(0)
const lidarRate = ref(0)
const imuRate = ref(0)
const odomPosition = ref({ x: 0, y: 0, yaw: 0 })
const imuOrientation = ref({ roll: 0, pitch: 0, yaw: 0 })
const imuAcceleration = ref({ x: 0, y: 0, z: 0 })
const adapterStatus = ref('NO_ADAPTER_DATA')
const lastCloud = ref('—')
const lastImu = ref('—')
const emergencyStop = ref(false)
const now = ref(new Date())
let client: RosBridgeClient | null = null
let clockTimer: ReturnType<typeof setInterval> | null = null
let commandTimer: ReturnType<typeof setInterval> | null = null
let lastCloudAt = 0
let lastImuAt = 0

const connectionLabel = computed(() => ({
  connecting: '正在连接',
  connected: 'ROS 已连接',
  disconnected: 'ROS 未连接',
}[connection.value]))
const connectionColor = computed(() => connection.value === 'connected'
  ? 'online' : connection.value === 'connecting' ? 'pending' : 'offline')
const adapterReady = computed(() => adapterStatus.value === 'KINEMATIC_SIMULATION_READY')
const adapterStatusLabels: Record<string, string> = {
  KINEMATIC_SIMULATION_READY: '运动仿真适配器已就绪',
  WAITING_FOR_GAZEBO_SET_POSE: '等待 Gazebo 位姿服务',
  NO_ADAPTER_DATA: '尚未收到适配器状态',
}
const adapterStatusLabel = computed(() => adapterStatusLabels[adapterStatus.value] || adapterStatus.value)
const mapStateLabels: Record<string, string> = {
  WAITING_FOR_MAPPER: '等待启动建图节点',
  WAITING_FOR_POINT_CLOUD: '等待激光点云',
  WAITING_FOR_TF: '等待坐标变换',
  MAPPING: '正在生成高程地图',
  ERROR: '建图发生错误',
  MAP_SAVED: '地图已保存',
  MAP_LOADED: '地图已载入',
  INVALID_STATUS: '建图状态数据异常',
}
const mapStateLabel = computed(() => mapStateLabels[mapState.value] || mapState.value)
const yawDegrees = computed(() => (odomPosition.value.yaw * 180 / Math.PI).toFixed(1))
const timeLabel = computed(() => now.value.toLocaleTimeString('zh-CN', { hour12: false }))

function measuredRate(previous: number): number {
  const current = performance.now()
  return previous > 0 ? Math.round(1000 / Math.max(1, current - previous)) : 0
}

function handleRosMessage(topic: string, message: Record<string, any>): void {
  if (topic === '/terranav/mapping/surface_cloud') {
    const cloud = message as unknown as PointCloud2Message
    mapPointData.value = decodePointCloud2(cloud)
    mapFrame.value = cloud.header?.frame_id || 'unknown'
  } else if (topic === '/terranav/mapping/status') {
    try {
      const status = JSON.parse(String(message.data || '{}')) as Record<string, unknown>
      mapState.value = String(status.state || 'UNKNOWN')
      mapObservedCells.value = Number(status.observed_cells || 0)
      mapUnknownCells.value = Number(status.unknown_cells || 0)
      mapTotalPoints.value = Number(status.total_points || 0)
      mapScans.value = Number(status.scans || 0)
    } catch { mapState.value = 'INVALID_STATUS' }
  } else if (topic === '/terranav/lidar/points/points') {
    const cloud = message as unknown as PointCloud2Message
    pointData.value = decodePointCloud2(cloud)
    pointCount.value = cloud.width * cloud.height
    cloudFrame.value = cloud.header?.frame_id || 'unknown'
    lidarRate.value = measuredRate(lastCloudAt)
    lastCloudAt = performance.now()
    lastCloud.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  } else if (topic === '/terranav/imu') {
    const orientation = message.orientation || {}
    const x = Number(orientation.x || 0)
    const y = Number(orientation.y || 0)
    const z = Number(orientation.z || 0)
    const w = Number(orientation.w ?? 1)
    imuOrientation.value = {
      roll: Math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)),
      pitch: Math.asin(Math.max(-1, Math.min(1, 2 * (w * y - z * x)))),
      yaw: Math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)),
    }
    const a = message.linear_acceleration || {}
    imuAcceleration.value = { x: Number(a.x || 0), y: Number(a.y || 0), z: Number(a.z || 0) }
    imuRate.value = measuredRate(lastImuAt)
    lastImuAt = performance.now()
    lastImu.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  } else if (topic === '/terranav/odom') {
    const p = message.pose?.pose?.position || {}
    const q = message.pose?.pose?.orientation || {}
    const yaw = Math.atan2(
      2 * (Number(q.w || 1) * Number(q.z || 0) + Number(q.x || 0) * Number(q.y || 0)),
      1 - 2 * (Number(q.y || 0) ** 2 + Number(q.z || 0) ** 2),
    )
    odomPosition.value = { x: Number(p.x || 0), y: Number(p.y || 0), yaw }
  } else if (topic === '/terranav/robot/status') {
    adapterStatus.value = String(message.data || 'UNKNOWN')
  }
}

function connectRos(): void {
  if (client) client.dispose()
  client = new RosBridgeClient(handleRosMessage, (state) => { connection.value = state })
  client.subscribe('/terranav/lidar/points/points', 'sensor_msgs/msg/PointCloud2', 100)
  client.subscribe('/terranav/mapping/surface_cloud', 'sensor_msgs/msg/PointCloud2', 500)
  client.subscribe('/terranav/mapping/status', 'std_msgs/msg/String', 500)
  client.subscribe('/terranav/imu', 'sensor_msgs/msg/Imu', 100)
  client.subscribe('/terranav/odom', 'nav_msgs/msg/Odometry', 100)
  client.subscribe('/terranav/robot/status', 'std_msgs/msg/String', 500)
  client.connect(rosUrl)
}

function sendVelocity(vx: number, wz: number): void {
  client?.publish('/terranav/cmd_vel', 'geometry_msgs/msg/Twist', {
    linear: { x: vx, y: 0, z: 0 },
    angular: { x: 0, y: 0, z: wz },
  })
}

function holdMotion(vx: number, wz: number): void {
  if (connection.value !== 'connected' || !adapterReady.value || emergencyStop.value) return
  stopMotion()
  sendVelocity(vx, wz)
  commandTimer = setInterval(() => sendVelocity(vx, wz), 100)
}

function stopMotion(): void {
  if (commandTimer) clearInterval(commandTimer)
  commandTimer = null
  sendVelocity(0, 0)
}

function toggleEmergencyStop(): void {
  emergencyStop.value = !emergencyStop.value
  stopMotion()
  client?.publish('/terranav/emergency_stop', 'std_msgs/msg/Bool', { data: emergencyStop.value })
}

onMounted(() => {
  connectRos()
  clockTimer = setInterval(() => { now.value = new Date() }, 1000)
  window.addEventListener('pointerup', stopMotion)
  window.addEventListener('blur', stopMotion)
})

onBeforeUnmount(() => {
  stopMotion()
  if (clockTimer) clearInterval(clockTimer)
  window.removeEventListener('pointerup', stopMotion)
  window.removeEventListener('blur', stopMotion)
  client?.dispose()
})
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand-lockup">
        <div class="brand-mark"><Waypoints :size="22" /></div>
        <div class="brand-copy"><strong>TERRA<span>NAV</span></strong><small>机器人开发平台 <b>0.2</b></small></div>
      </div>
      <div class="workspace-switcher">
        <div class="workspace-avatar">TN</div>
        <div class="workspace-meta"><strong>TerraNav 开发环境</strong><small>ROS 2 Humble · Gazebo Fortress</small></div>
      </div>
      <nav class="side-nav">
        <div class="nav-label">工作区</div>
        <a class="nav-item active"><Activity :size="17" /> 总览</a>
        <a class="nav-item"><Compass :size="17" /> 三维传感器视图</a>
        <a class="nav-item"><Layers3 :size="17" /> SLAM 与建图</a>
        <a class="nav-item"><MapPinned :size="17" /> 地形模型</a>
        <a class="nav-item"><Route :size="17" /> 三维导航</a>
        <div class="nav-label nav-gap">工程工具</div>
        <a class="nav-item planned"><Database :size="17" /> 数据与数据包 <small class="planned-tag">预留</small></a>
        <a class="nav-item"><Bot :size="17" /> 机器人适配器</a>
      </nav>
      <div class="sidebar-bottom">
        <div class="system-health-card">
          <div class="health-heading"><i :class="['pulse-dot', connectionColor]"></i><span>ROS 通信桥</span><b>{{ connectionLabel }}</b></div>
          <div class="health-row"><span>运动适配器</span><strong>{{ adapterReady ? '仿真已就绪' : '等待中' }}</strong></div>
          <div class="health-row"><span>激光点云</span><strong>{{ pointData.length ? '数据流正常' : '暂无数据' }}</strong></div>
          <div class="health-row"><span>IMU</span><strong>{{ lastImu !== '—' ? '数据流正常' : '暂无数据' }}</strong></div>
          <div class="health-foot">WebSocket · {{ rosUrl }}</div>
        </div>
        <div class="user-card"><div class="user-avatar">TN</div><div><strong>本地工作区</strong><small>本地开发环境</small></div></div>
      </div>
    </aside>

    <main class="main-panel">
      <header class="topbar">
        <div class="breadcrumbs"><span>TerraNav</span><b>/</b><strong>运行状态总览</strong></div>
        <div class="topbar-right">
          <div class="environment-pill"><i :class="connectionColor"></i> Gazebo 仿真</div>
          <span class="topbar-time">{{ timeLabel }} <small>本地时间</small></span>
          <button class="connect-button" @click="connectRos"><Wifi :size="15" /> 重新连接 ROS</button>
        </div>
      </header>

      <div class="content-area">
        <section class="page-heading">
          <div>
            <div class="eyebrow"><span class="eyebrow-line"></span> 机器人三维感知与导航</div>
            <h1>看见地形。<span>规划安全路径。</span></h1>
            <p class="heading-subtitle">实时查看传感器、建图结果和机器人运行状态。</p><div class="scenario-hint"><strong>仿真场景</strong><span>启动时可选：工厂仓储 / 图书馆；数据包导入功能后续接入。</span></div>
          </div>
          <div class="heading-version">当前阶段 <b>M2</b><span>·</span> ROS 2 HUMBLE</div>
        </section>

        <section class="status-strip">
          <div class="status-item">
            <span class="status-icon" :class="connectionColor"><Wifi v-if="connection==='connected'" :size="17"/><WifiOff v-else :size="17"/></span>
            <div><small>ROS 连接状态</small><strong>{{ connectionLabel }}</strong></div>
            <span class="status-badge" :class="connectionColor">{{ ({ connected: '已连接', connecting: '连接中', disconnected: '未连接' }[connection] || '未知') }}</span>
          </div>
          <div class="status-item">
            <span class="status-icon teal"><Radio :size="17"/></span>
            <div><small>三维激光雷达</small><strong>{{ lidarRate || '—' }} Hz · {{ pointCount.toLocaleString() }} pts</strong></div>
            <span class="status-badge" :class="pointData.length ? 'online' : 'offline'">{{ pointData.length ? '实时' : '空闲' }}</span>
          </div>
          <div class="status-item">
            <span class="status-icon blue"><Activity :size="17"/></span>
            <div><small>IMU</small><strong>{{ imuRate || '—' }} Hz</strong></div>
            <span class="status-badge" :class="lastImu !== '—' ? 'online' : 'offline'">{{ lastImu !== '—' ? '实时' : '空闲' }}</span>
          </div>
          <div class="status-item">
            <span class="status-icon violet"><Bot :size="17"/></span>
            <div><small>运动适配器</small><strong>{{ adapterReady ? '运动学仿真' : '等待 Gazebo' }}</strong></div>
            <span class="status-badge" :class="adapterReady ? 'online' : 'pending'">{{ adapterReady ? '就绪' : '等待' }}</span>
          </div>
        </section>

        <section class="main-grid">
          <article class="panel scene-panel">
            <div class="panel-header">
              <div><div class="panel-kicker">实时点云 <span class="live-tag" :class="{ active: pointData.length }"><i></i>{{ pointData.length ? '接收中' : '等待数据' }}</span></div><h2>激光雷达视角</h2></div>
              <div class="scene-meta"><span>坐标系 <b>{{ cloudFrame }}</b></span><span>显示参考 <b>机身坐标系</b></span></div>
            </div>
            <div class="scene-stage">
              <TerrainViewport :points="pointData" :frame-id="cloudFrame" :connected="connection==='connected'"/>
              <div class="scene-overlay"><span class="overlay-dot"></span> {{ pointData.length ? '正在接收 ROS 数据' : '尚未收到点云数据' }}</div>
            </div>
            <div class="scene-footer">
              <div class="scene-legend"><span><i class="legend-points"></i> 雷达回波点</span><span><i class="legend-body"></i> 机器人机身参考</span><span><i class="legend-ground"></i> 局部地面网格</span></div>
              <div class="scene-coords">局部坐标系 · <b>{{ cloudFrame }}</b></div>
            </div>
          </article>

          <aside class="right-column">
            <article class="panel telemetry-panel">
              <div class="panel-header"><div><div class="panel-kicker">传感器数据</div><h2>姿态与位置</h2></div><span class="panel-symbol"><Gauge :size="17"/></span></div>
              <div class="telemetry-block">
                <div class="telemetry-title"><span>姿态角</span><b>{{ imuRate || '—' }} Hz</b></div>
                <div class="telemetry-values">
                  <div><small>ROLL</small><strong>{{ (imuOrientation.roll*180/Math.PI).toFixed(1) }}°</strong></div>
                  <div><small>PITCH</small><strong>{{ (imuOrientation.pitch*180/Math.PI).toFixed(1) }}°</strong></div>
                  <div><small>YAW</small><strong>{{ (imuOrientation.yaw*180/Math.PI).toFixed(1) }}°</strong></div>
                </div>
              </div>
              <div class="telemetry-block">
                <div class="telemetry-title"><span>线性加速度</span><b>m/s²</b></div>
                <div class="telemetry-values">
                  <div><small>X</small><strong>{{ imuAcceleration.x.toFixed(2) }}</strong></div>
                  <div><small>Y</small><strong>{{ imuAcceleration.y.toFixed(2) }}</strong></div>
                  <div><small>Z</small><strong>{{ imuAcceleration.z.toFixed(2) }}</strong></div>
                </div>
              </div>
              <div class="telemetry-block pose-block">
                <div class="telemetry-title"><span>里程计 · ODOM</span><b>目标频率 20 Hz</b></div>
                <div class="pose-line"><span>X</span><strong>{{ odomPosition.x.toFixed(3) }} m</strong><span>Y</span><strong>{{ odomPosition.y.toFixed(3) }} m</strong></div>
                <div class="pose-line"><span>YAW</span><strong>{{ yawDegrees }}°</strong><span>坐标系</span><strong>base_link</strong></div>
              </div>
            </article>

            <article class="panel command-panel">
              <div class="panel-header"><div><div class="panel-kicker">仅用于仿真测试</div><h2>高层运动指令测试</h2></div><span class="panel-symbol"><Bot :size="17"/></span></div>
              <p class="command-note">速度指令发送给 Gazebo 运动学适配器；本功能不控制关节，也不生成步态。</p>
              <div class="motion-pad">
                <button class="motion-key forward" :disabled="!adapterReady || emergencyStop" aria-label="前进" @pointerdown.prevent="holdMotion(0.18,0)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowUp :size="20"/></button>
                <button class="motion-key turn-left" :disabled="!adapterReady || emergencyStop" aria-label="左转" @pointerdown.prevent="holdMotion(0,0.35)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowLeft :size="20"/></button>
                <button class="motion-key stop-key" @click="stopMotion"><Square :size="14" fill="currentColor"/></button>
                <button class="motion-key turn-right" :disabled="!adapterReady || emergencyStop" aria-label="右转" @pointerdown.prevent="holdMotion(0,-0.35)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowRight :size="20"/></button>
                <button class="motion-key backward" :disabled="!adapterReady || emergencyStop" aria-label="后退" @pointerdown.prevent="holdMotion(-0.18,0)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowDown :size="20"/></button>
              </div>
              <button class="estop-button" :class="{ active: emergencyStop }" @click="toggleEmergencyStop"><ShieldAlert :size="15"/>{{ emergencyStop ? '解除软件急停' : '触发软件急停' }}</button>
            </article>
          </aside>
        </section>

        <section class="mapping-grid">
          <article class="panel mapping-panel">
            <div class="panel-header"><div><div class="panel-kicker">M2 · 高程建图 <span class="live-tag" :class="{ active: mapPointData.length }"><i></i>{{ mapStateLabel }}</span></div><h2>世界坐标系高程表面</h2></div><div class="scene-meta"><span>坐标系 <b>{{ mapFrame }}</b></span><span>已处理扫描 <b>{{ mapScans }}</b></span></div></div>
            <div class="mapping-stage"><TerrainViewport :points="mapPointData" :frame-id="mapFrame" :connected="mapPointData.length > 0" view-label="地图坐标系高程栅格" map-frame-view /></div>
            <div class="scene-footer"><div class="scene-legend"><span><i class="legend-points"></i> 已观测高程栅格</span><span><i class="legend-ground"></i> 地图网格</span></div><div class="scene-coords">地图坐标系 · <b>{{ mapFrame }}</b></div></div>
          </article>
          <aside class="panel map-stats-panel">
            <div class="panel-header"><div><div class="panel-kicker">建图状态</div><h2>地图覆盖情况</h2></div><span class="panel-symbol"><Layers3 :size="17"/></span></div>
            <div class="map-stat"><span>已观测栅格</span><strong>{{ mapObservedCells.toLocaleString() }}</strong></div>
            <div class="map-stat"><span>未知栅格</span><strong>{{ mapUnknownCells.toLocaleString() }}</strong></div>
            <div class="map-stat"><span>累计融合点数</span><strong>{{ mapTotalPoints.toLocaleString() }}</strong></div>
            <div class="map-stat"><span>已处理扫描数</span><strong>{{ mapScans.toLocaleString() }}</strong></div>
            <div class="map-status-note">{{ mapPointData.length ? '正在接收 ROS 2 建图节点发布的高程地图。' : '请先启动 M2 高程建图节点，再开始生成地图。' }}</div>
            <div class="map-status-foot">当前为仿真里程计辅助建图，并非真实激光惯性 SLAM 结果。</div>
          </aside>
        </section>

        <section class="bottom-grid">
          <article class="panel pipeline-panel">
            <div class="panel-header"><div><div class="panel-kicker">M1 / M2 数据链路</div><h2>传感器到控制台的数据状态</h2></div><span class="panel-symbol"><Cable :size="17"/></span></div>
            <div class="pipeline-list">
              <div class="pipeline-row"><span class="pipeline-icon"><Radio :size="15"/></span><div><strong>Gazebo 激光雷达桥接</strong><small>/terranav/lidar/points/points · sensor_msgs/PointCloud2</small></div><b :class="{ good: pointData.length }">{{ pointData.length ? '接收中' : '等待数据' }}</b></div>
              <div class="pipeline-row"><span class="pipeline-icon"><Activity :size="15"/></span><div><strong>Gazebo 惯性测量单元桥接</strong><small>/terranav/imu · sensor_msgs/Imu</small></div><b :class="{ good: lastImu !== '—' }">{{ lastImu !== '—' ? '接收中' : '等待数据' }}</b></div>
              <div class="pipeline-row"><span class="pipeline-icon"><Route :size="15"/></span><div><strong>里程计与 TF 坐标变换</strong><small>/terranav/odom · odom → base_link</small></div><b :class="{ good: adapterReady }">{{ adapterReady ? '运行中' : '等待中' }}</b></div>
              <div class="pipeline-row"><span class="pipeline-icon"><Wifi :size="15"/></span><div><strong>浏览器 WebSocket 连接</strong><small>{{ rosUrl }}</small></div><b :class="{ good: connection==='connected' }">{{ ({ connected: '已连接', connecting: '连接中', disconnected: '未连接' }[connection] || '未知') }}</b></div>
            </div>
          </article>
          <article class="panel runtime-panel">
            <div class="panel-header"><div><div class="panel-kicker">运行诊断</div><h2>运动适配器与安全</h2></div><span class="panel-symbol"><ShieldCheck :size="17"/></span></div>
            <div class="runtime-status"><span class="runtime-led" :class="{ ready: adapterReady }"></span><div><strong>{{ adapterStatusLabel }}</strong><small>运动适配器上报的运行状态</small></div></div>
            <div class="runtime-info"><span>最近一次雷达数据</span><b>{{ lastCloud }}</b></div>
            <div class="runtime-info"><span>最近一次 IMU 数据</span><b>{{ lastImu }}</b></div>
            <div class="runtime-info"><span>软件急停</span><b :class="{ danger: emergencyStop }">{{ emergencyStop ? '已触发' : '未触发' }}</b></div>
            <p class="runtime-warning"><ShieldCheck :size="14"/> 运动学适配器仅用于验证导航接口，不能用于证明真实机器狗的步态稳定性或上下台阶能力。</p>
          </article>
        </section>

        <footer class="page-footer"><span>© 2026 TERRANAV STUDIO <i></i> M2 开发版本</span><span><span class="footer-led" :class="{ online: connection==='connected' }"></span>{{ connection==='connected' ? 'ROS 通信桥已连接' : '等待 ROS 通信桥连接' }} <b>·</b> {{ timeLabel }}</span></footer>
      </div>
    </main>
  </div>
</template>

