<script setup lang="ts">
import { onBeforeUnmount, onMounted, watch, ref } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

const props = defineProps<{
  points: Float32Array
  frameId: string
  connected: boolean
  viewLabel?: string
  mapFrameView?: boolean
}>()

const host = ref<HTMLDivElement | null>(null)
let renderer: THREE.WebGLRenderer | undefined
let scene: THREE.Scene | undefined
let camera: THREE.PerspectiveCamera | undefined
let controls: OrbitControls | undefined
let resizeObserver: ResizeObserver | undefined
let cloudGeometry: THREE.BufferGeometry | undefined
let cloudPoints: THREE.Points | undefined
let animationFrame = 0

function buildRobotReference(): THREE.Group {
  const robot = new THREE.Group()
  const body = new THREE.Mesh(
    new THREE.BoxGeometry(0.62, 0.16, 0.34),
    new THREE.MeshStandardMaterial({ color: '#b9c7ce', metalness: 0.48, roughness: 0.4 }),
  )
  robot.add(body)
  const top = new THREE.Mesh(
    new THREE.BoxGeometry(0.25, 0.045, 0.22),
    new THREE.MeshStandardMaterial({ color: '#dd9a5c', emissive: '#4a2610', emissiveIntensity: 0.18 }),
  )
  top.position.set(0.04, 0.105, 0)
  robot.add(top)
  const legMaterial = new THREE.MeshStandardMaterial({ color: '#687d88', metalness: 0.35, roughness: 0.55 })
  for (const x of [-0.23, 0.23]) {
    for (const z of [-0.16, 0.16]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.021, 0.35, 10), legMaterial)
      leg.position.set(x, -0.245, z)
      robot.add(leg)
      const foot = new THREE.Mesh(
        new THREE.SphereGeometry(0.045, 12, 8),
        new THREE.MeshStandardMaterial({ color: '#303b42', roughness: 0.9 }),
      )
      foot.position.set(x, -0.44, z)
      robot.add(foot)
    }
  }
  const lidar = new THREE.Mesh(
    new THREE.CylinderGeometry(0.039, 0.039, 0.035, 24),
    new THREE.MeshStandardMaterial({ color: '#e3a16b', metalness: 0.4, roughness: 0.35 }),
  )
  lidar.position.set(0.04, 0.13, 0)
  robot.add(lidar)
  return robot
}

function updateCloud(points: Float32Array): void {
  if (!cloudGeometry || !cloudPoints) return
  if (points.length === 0) { cloudGeometry.setDrawRange(0, 0); return }
  const positions = new Float32Array(points.length)
  const colors = new Float32Array(points.length)
  const low = new THREE.Color('#397f9b')
  const mid = new THREE.Color('#5cc9b1')
  const high = new THREE.Color('#efbd79')

  for (let index = 0; index < points.length; index += 3) {
    // ROS lidar_link (x forward, y left, z up) -> Three display (x, y up, z right).
    const x = points[index] + (props.mapFrameView ? 0 : 0.04)
    const y = points[index + 2] + (props.mapFrameView ? 0 : 0.115)
    const z = -points[index + 1]
    positions[index] = x
    positions[index + 1] = y
    positions[index + 2] = z
    const t = THREE.MathUtils.clamp((y + 0.55) / 2.2, 0, 1)
    const color = t < 0.55 ? low.clone().lerp(mid, t / 0.55) : mid.clone().lerp(high, (t - 0.55) / 0.45)
    colors[index] = color.r
    colors[index + 1] = color.g
    colors[index + 2] = color.b
  }

  cloudGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  cloudGeometry.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  cloudGeometry.computeBoundingSphere()
  cloudGeometry.setDrawRange(0, points.length / 3)
}

function render(): void {
  if (!renderer || !scene || !camera || !controls) return
  controls.update()
  renderer.render(scene, camera)
  animationFrame = requestAnimationFrame(render)
}

onMounted(() => {
  if (!host.value) return
  scene = new THREE.Scene()
  scene.background = new THREE.Color('#f4f7fb')
  scene.fog = new THREE.Fog('#f4f7fb', 22, 60)
  camera = new THREE.PerspectiveCamera(48, 1, 0.05, 100)
  camera.position.set(7.5, 5.5, 8.5)

  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.1
  host.value.appendChild(renderer.domElement)

  scene.add(new THREE.HemisphereLight('#ffffff', '#dbe4ef', 2.1))
  const key = new THREE.DirectionalLight('#ffffff', 2.2)
  key.position.set(-6, 10, 7)
  scene.add(key)
  const fill = new THREE.DirectionalLight('#9bbce8', 0.7)
  fill.position.set(6, 4, -8)
  scene.add(fill)

  const grid = new THREE.GridHelper(40, 40, '#a8b8ca', '#dce4ed')
  grid.position.y = props.mapFrameView ? 0 : -0.49
  const gridMaterials = Array.isArray(grid.material) ? grid.material : [grid.material]
  gridMaterials.forEach((material) => { material.transparent = true; material.opacity = 0.38 })
  scene.add(grid)
  const axes = new THREE.AxesHelper(0.9)
  axes.position.set(0, props.mapFrameView ? 0.005 : -0.485, 0)
  scene.add(axes)
  scene.add(buildRobotReference())

  cloudGeometry = new THREE.BufferGeometry()
  const material = new THREE.PointsMaterial({ size: 0.035, vertexColors: true, sizeAttenuation: true })
  cloudPoints = new THREE.Points(cloudGeometry, material)
  scene.add(cloudPoints)
  updateCloud(props.points)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.065
  controls.target.set(1.8, -0.05, 0)
  controls.maxPolarAngle = Math.PI * 0.49
  controls.minDistance = 1.5
  controls.maxDistance = 42

  const resize = () => {
    if (!host.value || !renderer || !camera) return
    const width = host.value.clientWidth
    const height = host.value.clientHeight
    renderer.setSize(width, height, false)
    camera.aspect = width / Math.max(height, 1)
    camera.updateProjectionMatrix()
  }
  resizeObserver = new ResizeObserver(resize)
  resizeObserver.observe(host.value)
  resize()
  render()
})

watch(() => props.points, (points) => updateCloud(points))

onBeforeUnmount(() => {
  cancelAnimationFrame(animationFrame)
  resizeObserver?.disconnect()
  controls?.dispose()
  scene?.traverse((object) => {
    if (object instanceof THREE.Mesh || object instanceof THREE.Points ||
        object instanceof THREE.Line) {
      object.geometry.dispose()
      const materials = Array.isArray(object.material) ? object.material : [object.material]
      materials.forEach((material) => material.dispose())
    }
  })
  renderer?.dispose()
  if (renderer?.domElement.parentElement) {
    renderer.domElement.parentElement.removeChild(renderer.domElement)
  }
})
</script>

<template>
  <div ref="host" class="terrain-canvas" aria-label="Live ROS 2 LiDAR point cloud">
    <div class="viewport-label"><span class="axis-dot"></span> SENSOR-LOCAL POINT CLOUD · {{ viewLabel || 'SENSOR-LOCAL POINT CLOUD' }} · {{ frameId }}</div>
    <div v-if="!points.length" class="viewport-empty">
      <div class="empty-radar"><span></span><i></i></div>
      <strong>{{ connected ? 'WAITING FOR POINT CLOUD' : 'ROS BRIDGE DISCONNECTED' }}</strong>
      <small>Start M1 simulation bringup and publish PointCloud2.</small>
    </div>
    <div class="axis-legend"><span><i class="axis-x"></i>X · FORWARD</span><span><i class="axis-y"></i>Y · UP</span><span><i class="axis-z"></i>Z · LEFT</span></div>
  </div>
</template>
