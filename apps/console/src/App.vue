<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  Activity, ArrowDownRight, ArrowUpRight, Bot, Box, Cable, ChevronDown,
  CircleHelp, Command, Compass, Cpu, Database, Gauge, GitBranch, Layers3,
  MapPinned, Play, Radio, Route, Settings2, ShieldCheck, SlidersHorizontal,
  Sparkles, Waypoints, Wifi, Workflow, Zap,
} from 'lucide-vue-next'
import TerrainViewport from './components/TerrainViewport.vue'

const activeNav = ref('Overview')
const navGroups = [
  { label: 'WORKSPACE', items: [
    { name: 'Overview', icon: Command },
    { name: '3D Scene', icon: Box, badge: 'LIVE' },
    { name: 'SLAM & Mapping', icon: Layers3 },
    { name: 'Terrain Model', icon: MapPinned },
    { name: '3D Navigation', icon: Route },
  ] },
  { label: 'ENGINEERING', items: [
    { name: 'Data & Bags', icon: Database },
    { name: 'Experiments', icon: GitBranch },
    { name: 'Robot Profiles', icon: Bot },
  ] },
]
const currentTime = new Intl.DateTimeFormat('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date())
const systemState = computed(() => activeNav.value === 'Overview' ? 'Workspace overview' : `${activeNav.value} workspace`)
const notifications = ref(2)
const showSettings = ref(false)
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand-lockup">
        <div class="brand-mark"><Waypoints :size="22" :stroke-width="1.8" /></div>
        <div class="brand-copy"><strong>TERRA<span>NAV</span></strong><small>ROBOTICS STUDIO <b>0.1</b></small></div>
      </div>

      <div class="workspace-switcher">
        <div class="workspace-avatar">L</div>
        <div class="workspace-meta"><strong>Legged Robotics Lab</strong><small>Development workspace</small></div>
        <ChevronDown :size="14" class="muted-icon" />
      </div>

      <nav class="side-nav">
        <template v-for="group in navGroups" :key="group.label">
          <div class="nav-label">{{ group.label }}</div>
          <button
            v-for="item in group.items"
            :key="item.name"
            class="nav-item"
            :class="{ active: activeNav === item.name }"
            @click="activeNav = item.name"
          >
            <component :is="item.icon" :size="17" :stroke-width="1.8" />
            <span>{{ item.name }}</span>
            <em v-if="item.badge">{{ item.badge }}</em>
          </button>
        </template>
      </nav>

      <div class="sidebar-bottom">
        <div class="system-health-card">
          <div class="health-heading"><span class="pulse-dot"></span><span>LOCAL SYSTEM</span><b>STANDBY</b></div>
          <div class="health-row"><span>ROS GRAPH</span><strong>Not connected</strong></div>
          <div class="health-row"><span>SIMULATOR</span><strong>Not running</strong></div>
          <div class="health-row"><span>ROBOT LINK</span><strong>Offline</strong></div>
          <div class="health-track"><i></i></div>
          <small>Connect a runtime to enable live telemetry.</small>
        </div>
        <button class="nav-item utility" @click="showSettings = !showSettings"><Settings2 :size="17" /> <span>Settings</span></button>
        <button class="nav-item utility"><CircleHelp :size="17" /> <span>Documentation</span><ArrowUpRight :size="13" class="external" /></button>
        <div class="user-card"><div class="user-avatar">TN</div><div><strong>Developer</strong><small>Local administrator</small></div><SlidersHorizontal :size="15" class="muted-icon" /></div>
      </div>
    </aside>

    <main class="main-panel">
      <header class="topbar">
        <div class="breadcrumbs"><span>TerraNav</span><b>/</b><strong>{{ systemState }}</strong></div>
        <div class="topbar-right">
          <div class="environment-pill"><i></i> SIMULATION ENVIRONMENT <ChevronDown :size="13" /></div>
          <div class="topbar-divider"></div>
          <button class="icon-button" aria-label="Notifications" @click="notifications = 0"><span v-if="notifications" class="notification-dot"></span><Activity :size="17" /></button>
          <div class="topbar-time">{{ currentTime }} <span>LOCAL</span></div>
          <button class="avatar-small">TN</button>
        </div>
      </header>

      <div class="content-area">
        <section class="page-heading">
          <div>
            <div class="eyebrow"><span class="eyebrow-line"></span> ROBOTICS DEVELOPMENT ENVIRONMENT</div>
            <h1>Build beyond <span>the surface.</span></h1>
            <p class="heading-subtitle">A unified workspace for 3D SLAM, terrain intelligence and autonomous navigation.</p>
          </div>
          <div class="heading-actions">
            <button class="button-secondary" @click="showSettings = !showSettings"><Settings2 :size="15" /> Configure runtime</button>
            <button class="button-primary" disabled title="Runtime integration is planned for a later milestone"><Play :size="14" fill="currentColor" /> Launch session <span class="soon-label">SOON</span></button>
          </div>
        </section>

        <section class="status-strip">
          <div class="status-item"><span class="status-icon amber"><Radio :size="16" /></span><div><small>ROBOT CONNECTION</small><strong>Disconnected</strong></div><span class="status-badge neutral">OFFLINE</span></div>
          <div class="status-item"><span class="status-icon blue"><Layers3 :size="16" /></span><div><small>SLAM PIPELINE</small><strong>Not initialized</strong></div><span class="status-badge neutral">IDLE</span></div>
          <div class="status-item"><span class="status-icon teal"><Compass :size="16" /></span><div><small>TERRAIN MAPPING</small><strong>Awaiting sensor data</strong></div><span class="status-badge neutral">—</span></div>
          <div class="status-item"><span class="status-icon violet"><Route :size="16" /></span><div><small>3D NAVIGATION</small><strong>Planner unavailable</strong></div><span class="status-badge neutral">IDLE</span></div>
        </section>

        <section class="primary-grid">
          <article class="panel scene-panel">
            <div class="panel-header scene-header">
              <div><div class="panel-kicker">SPATIAL WORKSPACE <span class="live-tag"><i></i> PREVIEW</span></div><h2>Terrain overview</h2></div>
              <div class="scene-tools"><button class="tool-chip active"><Box :size="13" /> 3D surface</button><button class="tool-chip"><Layers3 :size="13" /> Layers</button><button class="square-tool" aria-label="Viewport settings"><SlidersHorizontal :size="15" /></button></div>
            </div>
            <div class="scene-stage"><TerrainViewport /></div>
            <div class="scene-footer">
              <div class="scene-legend"><span><i class="legend-terrain"></i> Elevation preview</span><span><i class="legend-route"></i> Candidate XYZ route</span><span><i class="legend-robot"></i> Robot pose</span></div>
              <div class="scene-coords">FRAME <b>map</b> <span>·</span> RES <b>0.10 m</b></div>
            </div>
          </article>

          <article class="panel route-panel">
            <div class="panel-header"><div><div class="panel-kicker">MISSION DESIGN</div><h2>3D route planning</h2></div><span class="panel-icon"><Route :size="17" /></span></div>
            <div class="route-empty-graphic"><div class="route-orbit orbit-one"></div><div class="route-orbit orbit-two"></div><div class="route-core"><Waypoints :size="28" /></div><span class="route-node node-a"></span><span class="route-node node-b"></span><span class="route-node node-c"></span></div>
            <div class="route-state"><span class="tiny-state-dot"></span> PLANNER NOT CONNECTED</div>
            <h3>Plan across real terrain.</h3>
            <p>Generate height-aware routes with slope, roughness, step and clearance constraints.</p>
            <button class="text-action" disabled>Open navigation workspace <ArrowUpRight :size="14" /></button>
            <div class="route-specs"><div><small>PATH DIMENSION</small><strong>XYZ + YAW</strong></div><div><small>MAP MODEL</small><strong>ELEVATION</strong></div><div><small>PLANNER</small><strong>SURFACE A*</strong></div></div>
          </article>
        </section>

        <section class="bottom-grid">
          <article class="panel pipeline-panel">
            <div class="panel-header"><div><div class="panel-kicker">AUTONOMY STACK</div><h2>Navigation pipeline</h2></div><button class="more-button">ARCHITECTURE <ArrowUpRight :size="13" /></button></div>
            <div class="pipeline-flow">
              <div class="pipeline-node"><span class="pipeline-symbol sensor"><Radio :size="16" /></span><div><strong>Sensor fusion</strong><small>LiDAR · IMU · Odometry</small></div><span class="node-state">PENDING</span></div>
              <div class="pipeline-connector"><i></i></div>
              <div class="pipeline-node"><span class="pipeline-symbol mapping"><Layers3 :size="16" /></span><div><strong>SLAM & elevation</strong><small>Pose · Height · Uncertainty</small></div><span class="node-state">PENDING</span></div>
              <div class="pipeline-connector"><i></i></div>
              <div class="pipeline-node"><span class="pipeline-symbol terrain"><MapPinned :size="16" /></span><div><strong>Traversability</strong><small>Slope · Roughness · Step</small></div><span class="node-state">PENDING</span></div>
              <div class="pipeline-connector"><i></i></div>
              <div class="pipeline-node"><span class="pipeline-symbol planning"><Route :size="16" /></span><div><strong>3D surface planner</strong><small>XYZ route · Terrain risk</small></div><span class="node-state">PENDING</span></div>
              <div class="pipeline-connector"><i></i></div>
              <div class="pipeline-node"><span class="pipeline-symbol control"><Bot :size="16" /></span><div><strong>Locomotion adapter</strong><small>Footstep · Gait · Motion</small></div><span class="node-state">PENDING</span></div>
            </div>
          </article>

          <article class="panel metrics-panel">
            <div class="panel-header"><div><div class="panel-kicker">RUNTIME TELEMETRY</div><h2>System resources</h2></div><span class="panel-icon"><Gauge :size="17" /></span></div>
            <div class="metric-list">
              <div class="metric-row"><div class="metric-label"><Cpu :size="15" /><span>CPU utilization</span><b>—</b></div><div class="metric-bar"><i style="width: 0%"></i></div></div>
              <div class="metric-row"><div class="metric-label"><Zap :size="15" /><span>GPU utilization</span><b>—</b></div><div class="metric-bar"><i style="width: 0%"></i></div></div>
              <div class="metric-row"><div class="metric-label"><Database :size="15" /><span>Memory usage</span><b>—</b></div><div class="metric-bar"><i style="width: 0%"></i></div></div>
            </div>
            <div class="runtime-note"><ShieldCheck :size="15" /><span>Telemetry will appear when the local agent is connected.</span></div>
            <div class="runtime-version"><span>CONSOLE VERSION</span><strong>0.1.0-dev</strong><span class="version-separator">·</span><span>ROS TARGET</span><strong>HUMBLE</strong></div>
          </article>
        </section>

        <footer class="page-footer"><span>© 2026 TERRANAV STUDIO <i></i> ENGINEERING PREVIEW</span><span><span class="footer-green"></span> ALL SYSTEMS NOMINAL <b>·</b> NO ROBOT CONNECTED</span></footer>
      </div>
      <div v-if="showSettings" class="toast-panel"><div class="toast-title"><Settings2 :size="16" /> Runtime configuration</div><p>Runtime setup is the next implementation milestone. The preview currently uses synthetic terrain only.</p><button @click="showSettings = false">Got it</button></div>
    </main>
  </div>
</template>
