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
const mapState = ref('WAITING_FOR_MAPPER')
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
  connecting: 'CONNECTING',
  connected: 'ROS CONNECTED',
  disconnected: 'ROS OFFLINE',
}[connection.value]))
const connectionColor = computed(() => connection.value === 'connected'
  ? 'online' : connection.value === 'connecting' ? 'pending' : 'offline')
const adapterReady = computed(() => adapterStatus.value === 'KINEMATIC_SIMULATION_READY')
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
        <div class="brand-copy"><strong>TERRA<span>NAV</span></strong><small>ROBOTICS STUDIO <b>0.2</b></small></div>
      </div>
      <div class="workspace-switcher">
        <div class="workspace-avatar">TN</div>
        <div class="workspace-meta"><strong>TerraNav Development</strong><small>ROS 2 Humble · Gazebo Fortress</small></div>
      </div>
      <nav class="side-nav">
        <div class="nav-label">WORKSPACE</div>
        <a class="nav-item active"><Activity :size="17" /> Overview</a>
        <a class="nav-item"><Compass :size="17" /> 3D Sensor Scene</a>
        <a class="nav-item"><Layers3 :size="17" /> SLAM & Mapping</a>
        <a class="nav-item"><MapPinned :size="17" /> Terrain Model</a>
        <a class="nav-item"><Route :size="17" /> 3D Navigation</a>
        <div class="nav-label nav-gap">ENGINEERING</div>
        <a class="nav-item"><Database :size="17" /> Data & Bags</a>
        <a class="nav-item"><Bot :size="17" /> Robot Adapters</a>
      </nav>
      <div class="sidebar-bottom">
        <div class="system-health-card">
          <div class="health-heading"><i :class="['pulse-dot', connectionColor]"></i><span>ROS BRIDGE</span><b>{{ connectionLabel }}</b></div>
          <div class="health-row"><span>ADAPTER</span><strong>{{ adapterReady ? 'Simulation ready' : 'Waiting' }}</strong></div>
          <div class="health-row"><span>POINT CLOUD</span><strong>{{ pointData.length ? 'Streaming' : 'No data' }}</strong></div>
          <div class="health-row"><span>IMU</span><strong>{{ lastImu !== '—' ? 'Streaming' : 'No data' }}</strong></div>
          <div class="health-foot">WebSocket · {{ rosUrl }}</div>
        </div>
        <div class="user-card"><div class="user-avatar">TN</div><div><strong>Local workspace</strong><small>Development runtime</small></div></div>
      </div>
    </aside>

    <main class="main-panel">
      <header class="topbar">
        <div class="breadcrumbs"><span>TerraNav</span><b>/</b><strong>Runtime Overview</strong></div>
        <div class="topbar-right">
          <div class="environment-pill"><i :class="connectionColor"></i> GAZEBO SIMULATION</div>
          <span class="topbar-time">{{ timeLabel }} <small>LOCAL</small></span>
          <button class="connect-button" @click="connectRos"><Wifi :size="15" /> Reconnect ROS</button>
        </div>
      </header>

      <div class="content-area">
        <section class="page-heading">
          <div>
            <div class="eyebrow"><span class="eyebrow-line"></span> 3D ROBOT PERCEPTION & NAVIGATION</div>
            <h1>See the terrain.<span> Choose the way.</span></h1>
            <p class="heading-subtitle">Live sensor visualization and runtime diagnostics for terrain-aware autonomy.</p>
          </div>
          <div class="heading-version">MILESTONE <b>M2</b><span>·</span> ROS 2 HUMBLE</div>
        </section>

        <section class="status-strip">
          <div class="status-item">
            <span class="status-icon" :class="connectionColor"><Wifi v-if="connection==='connected'" :size="17"/><WifiOff v-else :size="17"/></span>
            <div><small>ROS CONNECTION</small><strong>{{ connectionLabel }}</strong></div>
            <span class="status-badge" :class="connectionColor">{{ connection.toUpperCase() }}</span>
          </div>
          <div class="status-item">
            <span class="status-icon teal"><Radio :size="17"/></span>
            <div><small>3D LIDAR</small><strong>{{ lidarRate || '—' }} Hz · {{ pointCount.toLocaleString() }} pts</strong></div>
            <span class="status-badge" :class="pointData.length ? 'online' : 'offline'">{{ pointData.length ? 'LIVE' : 'IDLE' }}</span>
          </div>
          <div class="status-item">
            <span class="status-icon blue"><Activity :size="17"/></span>
            <div><small>IMU</small><strong>{{ imuRate || '—' }} Hz</strong></div>
            <span class="status-badge" :class="lastImu !== '—' ? 'online' : 'offline'">{{ lastImu !== '—' ? 'LIVE' : 'IDLE' }}</span>
          </div>
          <div class="status-item">
            <span class="status-icon violet"><Bot :size="17"/></span>
            <div><small>MOTION ADAPTER</small><strong>{{ adapterReady ? 'Kinematic simulation' : 'Waiting for Gazebo' }}</strong></div>
            <span class="status-badge" :class="adapterReady ? 'online' : 'pending'">{{ adapterReady ? 'READY' : 'WAIT' }}</span>
          </div>
        </section>

        <section class="main-grid">
          <article class="panel scene-panel">
            <div class="panel-header">
              <div><div class="panel-kicker">LIVE POINT CLOUD <span class="live-tag" :class="{ active: pointData.length }"><i></i>{{ pointData.length ? 'STREAMING' : 'WAITING' }}</span></div><h2>LiDAR sensor view</h2></div>
              <div class="scene-meta"><span>FRAME <b>{{ cloudFrame }}</b></span><span>DISPLAY <b>BASE LINK</b></span></div>
            </div>
            <div class="scene-stage">
              <TerrainViewport :points="pointData" :frame-id="cloudFrame" :connected="connection==='connected'"/>
              <div class="scene-overlay"><span class="overlay-dot"></span> {{ pointData.length ? 'LIVE ROS DATA' : 'NO POINT CLOUD RECEIVED' }}</div>
            </div>
            <div class="scene-footer">
              <div class="scene-legend"><span><i class="legend-points"></i> LiDAR returns</span><span><i class="legend-body"></i> Robot body reference</span><span><i class="legend-ground"></i> Local ground grid</span></div>
              <div class="scene-coords">LOCAL FRAME · <b>{{ cloudFrame }}</b></div>
            </div>
          </article>

          <aside class="right-column">
            <article class="panel telemetry-panel">
              <div class="panel-header"><div><div class="panel-kicker">SENSOR TELEMETRY</div><h2>IMU & pose</h2></div><span class="panel-symbol"><Gauge :size="17"/></span></div>
              <div class="telemetry-block">
                <div class="telemetry-title"><span>ORIENTATION</span><b>{{ imuRate || '—' }} Hz</b></div>
                <div class="telemetry-values">
                  <div><small>ROLL</small><strong>{{ (imuOrientation.roll*180/Math.PI).toFixed(1) }}°</strong></div>
                  <div><small>PITCH</small><strong>{{ (imuOrientation.pitch*180/Math.PI).toFixed(1) }}°</strong></div>
                  <div><small>YAW</small><strong>{{ (imuOrientation.yaw*180/Math.PI).toFixed(1) }}°</strong></div>
                </div>
              </div>
              <div class="telemetry-block">
                <div class="telemetry-title"><span>LINEAR ACCELERATION</span><b>m/s²</b></div>
                <div class="telemetry-values">
                  <div><small>X</small><strong>{{ imuAcceleration.x.toFixed(2) }}</strong></div>
                  <div><small>Y</small><strong>{{ imuAcceleration.y.toFixed(2) }}</strong></div>
                  <div><small>Z</small><strong>{{ imuAcceleration.z.toFixed(2) }}</strong></div>
                </div>
              </div>
              <div class="telemetry-block pose-block">
                <div class="telemetry-title"><span>ODOMETRY · ODOM</span><b>20 Hz target</b></div>
                <div class="pose-line"><span>X</span><strong>{{ odomPosition.x.toFixed(3) }} m</strong><span>Y</span><strong>{{ odomPosition.y.toFixed(3) }} m</strong></div>
                <div class="pose-line"><span>YAW</span><strong>{{ yawDegrees }}°</strong><span>FRAME</span><strong>base_link</strong></div>
              </div>
            </article>

            <article class="panel command-panel">
              <div class="panel-header"><div><div class="panel-kicker">SIMULATION ONLY</div><h2>High-level motion test</h2></div><span class="panel-symbol"><Bot :size="17"/></span></div>
              <p class="command-note">Velocity commands are sent to the kinematic Gazebo adapter. No joint or gait control is involved.</p>
              <div class="motion-pad">
                <button class="motion-key forward" :disabled="!adapterReady || emergencyStop" aria-label="Forward" @pointerdown.prevent="holdMotion(0.18,0)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowUp :size="20"/></button>
                <button class="motion-key turn-left" :disabled="!adapterReady || emergencyStop" aria-label="Turn left" @pointerdown.prevent="holdMotion(0,0.35)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowLeft :size="20"/></button>
                <button class="motion-key stop-key" @click="stopMotion"><Square :size="14" fill="currentColor"/></button>
                <button class="motion-key turn-right" :disabled="!adapterReady || emergencyStop" aria-label="Turn right" @pointerdown.prevent="holdMotion(0,-0.35)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowRight :size="20"/></button>
                <button class="motion-key backward" :disabled="!adapterReady || emergencyStop" aria-label="Backward" @pointerdown.prevent="holdMotion(-0.18,0)" @pointerup="stopMotion" @pointerleave="stopMotion" @pointercancel="stopMotion"><ArrowDown :size="20"/></button>
              </div>
              <button class="estop-button" :class="{ active: emergencyStop }" @click="toggleEmergencyStop"><ShieldAlert :size="15"/>{{ emergencyStop ? 'CLEAR SOFTWARE STOP' : 'SOFTWARE EMERGENCY STOP' }}</button>
            </article>
          </aside>
        </section>

        <section class="mapping-grid">
          <article class="panel mapping-panel">
            <div class="panel-header"><div><div class="panel-kicker">M2 · ELEVATION MAPPING <span class="live-tag" :class="{ active: mapPointData.length }"><i></i>{{ mapState }}</span></div><h2>World-frame terrain surface</h2></div><div class="scene-meta"><span>FRAME <b>{{ mapFrame }}</b></span><span>SCANS <b>{{ mapScans }}</b></span></div></div>
            <div class="mapping-stage"><TerrainViewport :points="mapPointData" :frame-id="mapFrame" :connected="mapPointData.length > 0" view-label="MAP-FRAME ELEVATION CELLS" map-frame-view /></div>
            <div class="scene-footer"><div class="scene-legend"><span><i class="legend-points"></i> Observed elevation cells</span><span><i class="legend-ground"></i> Map grid</span></div><div class="scene-coords">MAP FRAME · <b>{{ mapFrame }}</b></div></div>
          </article>
          <aside class="panel map-stats-panel">
            <div class="panel-header"><div><div class="panel-kicker">MAPPING STATUS</div><h2>Map coverage</h2></div><span class="panel-symbol"><Layers3 :size="17"/></span></div>
            <div class="map-stat"><span>Observed cells</span><strong>{{ mapObservedCells.toLocaleString() }}</strong></div>
            <div class="map-stat"><span>Unknown cells</span><strong>{{ mapUnknownCells.toLocaleString() }}</strong></div>
            <div class="map-stat"><span>Integrated points</span><strong>{{ mapTotalPoints.toLocaleString() }}</strong></div>
            <div class="map-stat"><span>Processed scans</span><strong>{{ mapScans.toLocaleString() }}</strong></div>
            <div class="map-status-note">{{ mapPointData.length ? 'Elevation map is being received from the ROS 2 mapper.' : 'Start the M2 elevation mapper to build a world-frame surface.' }}</div>
            <div class="map-status-foot">Odometry-assisted mapping in simulation · not a LiDAR-inertial SLAM estimate</div>
          </aside>
        </section>

        <section class="bottom-grid">
          <article class="panel pipeline-panel">
            <div class="panel-header"><div><div class="panel-kicker">M1 / M2 DATA PATH</div><h2>Sensor-to-console status</h2></div><span class="panel-symbol"><Cable :size="17"/></span></div>
            <div class="pipeline-list">
              <div class="pipeline-row"><span class="pipeline-icon"><Radio :size="15"/></span><div><strong>Gazebo LiDAR bridge</strong><small>/terranav/lidar/points/points · sensor_msgs/PointCloud2</small></div><b :class="{ good: pointData.length }">{{ pointData.length ? 'RECEIVING' : 'WAITING' }}</b></div>
              <div class="pipeline-row"><span class="pipeline-icon"><Activity :size="15"/></span><div><strong>Gazebo IMU bridge</strong><small>/terranav/imu · sensor_msgs/Imu</small></div><b :class="{ good: lastImu !== '—' }">{{ lastImu !== '—' ? 'RECEIVING' : 'WAITING' }}</b></div>
              <div class="pipeline-row"><span class="pipeline-icon"><Route :size="15"/></span><div><strong>Odometry & TF</strong><small>/terranav/odom · odom → base_link</small></div><b :class="{ good: adapterReady }">{{ adapterReady ? 'ACTIVE' : 'WAITING' }}</b></div>
              <div class="pipeline-row"><span class="pipeline-icon"><Wifi :size="15"/></span><div><strong>Browser WebSocket</strong><small>{{ rosUrl }}</small></div><b :class="{ good: connection==='connected' }">{{ connection.toUpperCase() }}</b></div>
            </div>
          </article>
          <article class="panel runtime-panel">
            <div class="panel-header"><div><div class="panel-kicker">RUNTIME DIAGNOSTICS</div><h2>Adapter & safety</h2></div><span class="panel-symbol"><ShieldCheck :size="17"/></span></div>
            <div class="runtime-status"><span class="runtime-led" :class="{ ready: adapterReady }"></span><div><strong>{{ adapterStatus }}</strong><small>Motion adapter reported status</small></div></div>
            <div class="runtime-info"><span>Last LiDAR frame</span><b>{{ lastCloud }}</b></div>
            <div class="runtime-info"><span>Last IMU sample</span><b>{{ lastImu }}</b></div>
            <div class="runtime-info"><span>Software stop</span><b :class="{ danger: emergencyStop }">{{ emergencyStop ? 'ACTIVE' : 'CLEAR' }}</b></div>
            <p class="runtime-warning"><ShieldCheck :size="14"/> The kinematic adapter is for navigation integration only; it does not validate physical stair climbing or gait stability.</p>
          </article>
        </section>

        <footer class="page-footer"><span>© 2026 TERRANAV STUDIO <i></i> M2 DEVELOPMENT BUILD</span><span><span class="footer-led" :class="{ online: connection==='connected' }"></span>{{ connection==='connected' ? 'ROS BRIDGE CONNECTED' : 'WAITING FOR ROS BRIDGE' }} <b>·</b> {{ timeLabel }}</span></footer>
      </div>
    </main>
  </div>
</template>

