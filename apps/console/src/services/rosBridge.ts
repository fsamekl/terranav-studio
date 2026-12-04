export type RosConnectionState = 'connecting' | 'connected' | 'disconnected'

export interface PointField {
  name: string
  offset: number
  datatype: number
  count: number
}

export interface PointCloud2Message {
  header?: { frame_id?: string; stamp?: { sec?: number; nanosec?: number } }
  height: number
  width: number
  fields: PointField[]
  is_bigendian: boolean
  point_step: number
  row_step: number
  data: number[] | string
}

type RosMessage = Record<string, any>
type MessageHandler = (topic: string, message: RosMessage) => void

interface Subscription {
  topic: string
  type: string
  throttleRate: number
}

export class RosBridgeClient {
  private socket: WebSocket | null = null
  private subscriptions: Subscription[] = []
  private advertised = new Set<string>()
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private disposed = false

  constructor(
    private readonly onMessage: MessageHandler,
    private readonly onState: (state: RosConnectionState) => void,
  ) {}

  connect(url: string): void {
    if (this.disposed || this.socket?.readyState === WebSocket.OPEN ||
        this.socket?.readyState === WebSocket.CONNECTING) return
    this.onState('connecting')
    try {
      const socket = new WebSocket(url)
      this.socket = socket
      socket.onopen = () => {
        if (this.socket !== socket) return
        this.advertised.clear()
        this.onState('connected')
        this.subscriptions.forEach((subscription) => this.sendSubscription(subscription))
      }
      socket.onmessage = (event: MessageEvent<string>) => {
        try {
          const packet = JSON.parse(event.data) as {
            op?: string; topic?: string; msg?: RosMessage
          }
          if (packet.op === 'publish' && packet.topic && packet.msg) {
            this.onMessage(packet.topic, packet.msg)
          }
        } catch {
          // Ignore malformed or non-JSON rosbridge frames.
        }
      }
      socket.onerror = () => this.onState('disconnected')
      socket.onclose = () => {
        if (this.socket === socket) this.socket = null
        this.advertised.clear()
        this.onState('disconnected')
        if (!this.disposed) {
          this.reconnectTimer = setTimeout(() => this.connect(url), 2000)
        }
      }
    } catch {
      this.onState('disconnected')
      this.reconnectTimer = setTimeout(() => this.connect(url), 2000)
    }
  }

  subscribe(topic: string, type: string, throttleRate = 0): void {
    const exists = this.subscriptions.some((item) => item.topic === topic)
    if (!exists) {
      const subscription = { topic, type, throttleRate }
      this.subscriptions.push(subscription)
      if (this.socket?.readyState === WebSocket.OPEN) this.sendSubscription(subscription)
    }
  }

  publish(topic: string, type: string, message: RosMessage): boolean {
    if (this.socket?.readyState !== WebSocket.OPEN) return false
    if (!this.advertised.has(topic)) {
      this.send({ op: 'advertise', topic, type })
      this.advertised.add(topic)
    }
    this.send({ op: 'publish', topic, msg: message })
    return true
  }

  dispose(): void {
    this.disposed = true
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer)
    this.reconnectTimer = null
    this.socket?.close()
    this.socket = null
  }

  private sendSubscription(subscription: Subscription): void {
    this.send({
      op: 'subscribe',
      topic: subscription.topic,
      type: subscription.type,
      throttle_rate: subscription.throttleRate,
      queue_length: 1,
      qos: {
        history: 'keep_last',
        depth: 1,
        reliability: 'best_effort',
        durability: 'volatile',
      },
    })
  }

  private send(payload: Record<string, unknown>): void {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(payload))
    }
  }
}

function messageBytes(data: number[] | string): Uint8Array {
  if (Array.isArray(data)) return Uint8Array.from(data)
  const binary = atob(data)
  const bytes = new Uint8Array(binary.length)
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index)
  }
  return bytes
}

/** Decode an organized or unorganized PointCloud2 into a bounded XYZ float array. */
export function decodePointCloud2(message: PointCloud2Message, maxPoints = 6000): Float32Array {
  const xField = message.fields.find((field) => field.name === 'x')
  const yField = message.fields.find((field) => field.name === 'y')
  const zField = message.fields.find((field) => field.name === 'z')
  if (!xField || !yField || !zField ||
      xField.datatype !== 7 || yField.datatype !== 7 || zField.datatype !== 7 ||
      message.point_step <= 0 || message.width <= 0 || message.height <= 0) {
    return new Float32Array()
  }

  let bytes: Uint8Array
  try {
    bytes = messageBytes(message.data)
  } catch {
    return new Float32Array()
  }
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
  const pointCount = message.width * message.height
  const stride = Math.max(1, Math.ceil(pointCount / maxPoints))
  const rowStep = message.row_step || message.width * message.point_step
  const points: number[] = []
  const littleEndian = !message.is_bigendian

  for (let index = 0; index < pointCount; index += stride) {
    const row = Math.floor(index / message.width)
    const column = index % message.width
    const offset = row * rowStep + column * message.point_step
    if (offset + message.point_step > bytes.byteLength) continue
    const x = view.getFloat32(offset + xField.offset, littleEndian)
    const y = view.getFloat32(offset + yField.offset, littleEndian)
    const z = view.getFloat32(offset + zField.offset, littleEndian)
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) continue
    if (Math.hypot(x, y, z) > 35) continue
    points.push(x, y, z)
  }
  return Float32Array.from(points)
}
