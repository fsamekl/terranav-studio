<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

const host = ref<HTMLDivElement | null>(null)
let renderer: THREE.WebGLRenderer | undefined
let scene: THREE.Scene | undefined
let camera: THREE.PerspectiveCamera | undefined
let controls: OrbitControls | undefined
let resizeObserver: ResizeObserver | undefined
let frame = 0

function heightAt(x: number, z: number): number {
  return 0.38 * Math.sin(x * 0.48) * Math.cos(z * 0.36)
    + 0.16 * Math.sin((x + z) * 0.82)
    + 0.12 * Math.exp(-((x - 2.8) ** 2 + (z + 1.6) ** 2) / 5)
}

function createTerrain(): THREE.Mesh {
  const width = 22
  const depth = 18
  const segmentsX = 100
  const segmentsZ = 84
  const geometry = new THREE.PlaneGeometry(width, depth, segmentsX, segmentsZ)
  geometry.rotateX(-Math.PI / 2)
  const positions = geometry.attributes.position as THREE.BufferAttribute
  const colors: number[] = []
  const low = new THREE.Color('#19394a')
  const mid = new THREE.Color('#2b796d')
  const high = new THREE.Color('#b7aa75')

  for (let i = 0; i < positions.count; i += 1) {
    const x = positions.getX(i)
    const z = positions.getZ(i)
    const y = heightAt(x, z)
    positions.setY(i, y)
    const t = THREE.MathUtils.clamp((y + 0.52) / 1.05, 0, 1)
    const color = t < 0.58
      ? low.clone().lerp(mid, t / 0.58)
      : mid.clone().lerp(high, (t - 0.58) / 0.42)
    colors.push(color.r, color.g, color.b)
  }
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3))
  geometry.computeVertexNormals()
  const material = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.94,
    metalness: 0.02,
    side: THREE.DoubleSide,
  })
  return new THREE.Mesh(geometry, material)
}

function createRobotMarker(): THREE.Group {
  const robot = new THREE.Group()
  const body = new THREE.Mesh(
    new THREE.BoxGeometry(0.9, 0.3, 0.56),
    new THREE.MeshStandardMaterial({ color: '#d7e6ec', metalness: 0.55, roughness: 0.38 }),
  )
  body.position.y = 0.52
  robot.add(body)
  const top = new THREE.Mesh(
    new THREE.BoxGeometry(0.28, 0.12, 0.24),
    new THREE.MeshStandardMaterial({ color: '#f0a45e', emissive: '#4d2410', emissiveIntensity: 0.28 }),
  )
  top.position.set(0.06, 0.75, 0)
  robot.add(top)
  const legMaterial = new THREE.MeshStandardMaterial({ color: '#91aab4', metalness: 0.5, roughness: 0.42 })
  for (const x of [-0.32, 0.32]) {
    for (const z of [-0.2, 0.2]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 0.42, 10), legMaterial)
      leg.position.set(x, 0.25, z)
      robot.add(leg)
    }
  }
  const halo = new THREE.Mesh(
    new THREE.TorusGeometry(0.72, 0.012, 8, 64),
    new THREE.MeshBasicMaterial({ color: '#f4b36b', transparent: true, opacity: 0.85 }),
  )
  halo.rotation.x = Math.PI / 2
  halo.position.y = 0.04
  robot.add(halo)
  robot.position.set(-2.4, heightAt(-2.4, 0.9), 0.9)
  return robot
}

function render() {
  if (!renderer || !scene || !camera || !controls) return
  controls.update()
  renderer.render(scene, camera)
  frame = requestAnimationFrame(render)
}

onMounted(() => {
  if (!host.value) return
  scene = new THREE.Scene()
  scene.background = new THREE.Color('#0b1420')
  scene.fog = new THREE.Fog('#0b1420', 18, 46)
  camera = new THREE.PerspectiveCamera(48, 1, 0.1, 120)
  camera.position.set(13, 11, 15)
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.15
  host.value.appendChild(renderer.domElement)

  const ambient = new THREE.HemisphereLight('#d5e8ef', '#1a2932', 2.0)
  scene.add(ambient)
  const key = new THREE.DirectionalLight('#fff0d7', 2.3)
  key.position.set(-7, 13, 8)
  scene.add(key)
  const fill = new THREE.DirectionalLight('#56a7c5', 0.8)
  fill.position.set(8, 5, -8)
  scene.add(fill)

  const terrain = createTerrain()
  terrain.position.y = -0.12
  scene.add(terrain)
  const grid = new THREE.GridHelper(24, 48, '#477080', '#263f4d')
  grid.position.y = -0.42
  const gridMaterials = Array.isArray(grid.material) ? grid.material : [grid.material]
  gridMaterials.forEach((mat) => { mat.transparent = true; mat.opacity = 0.28 })
  scene.add(grid)
  scene.add(createRobotMarker())

  // Route preview: a surface-following XYZ polyline, deliberately labeled as simulated preview.
  const routePoints: THREE.Vector3[] = []
  for (let i = 0; i <= 80; i += 1) {
    const t = i / 80
    const x = -8 + t * 15
    const z = 5.8 - t * 10.6 + Math.sin(t * Math.PI * 2) * 0.7
    routePoints.push(new THREE.Vector3(x, heightAt(x, z) + 0.08, z))
  }
  const routeGeometry = new THREE.BufferGeometry().setFromPoints(routePoints)
  const route = new THREE.Line(routeGeometry, new THREE.LineBasicMaterial({ color: '#f3b66f', linewidth: 2 }))
  scene.add(route)

  const goal = new THREE.Mesh(
    new THREE.SphereGeometry(0.14, 16, 16),
    new THREE.MeshBasicMaterial({ color: '#75d8bb' }),
  )
  goal.position.copy(routePoints[routePoints.length - 1])
  scene.add(goal)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.06
  controls.target.set(0, 0, 0)
  controls.maxPolarAngle = Math.PI * 0.49
  controls.minDistance = 7
  controls.maxDistance = 36

  const resize = () => {
    if (!host.value || !renderer || !camera) return
    const { clientWidth, clientHeight } = host.value
    renderer.setSize(clientWidth, clientHeight, false)
    camera.aspect = clientWidth / Math.max(clientHeight, 1)
    camera.updateProjectionMatrix()
  }
  resizeObserver = new ResizeObserver(resize)
  resizeObserver.observe(host.value)
  resize()
  render()
})

onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  resizeObserver?.disconnect()
  controls?.dispose()
  renderer?.dispose()
  if (renderer?.domElement.parentElement) renderer.domElement.parentElement.removeChild(renderer.domElement)
  scene?.traverse((object) => {
    if (object instanceof THREE.Mesh || object instanceof THREE.Line) {
      object.geometry.dispose()
      const materials = Array.isArray(object.material) ? object.material : [object.material]
      materials.forEach((material) => material.dispose())
    }
  })
})
</script>

<template>
  <div ref="host" class="terrain-canvas" aria-label="Procedural 3D terrain preview">
    <div class="viewport-watermark">SIMULATION PREVIEW · SYNTHETIC TERRAIN</div>
    <div class="axis-legend"><span><i class="axis-x"></i>X</span><span><i class="axis-y"></i>Y</span><span><i class="axis-z"></i>Z</span></div>
  </div>
</template>
