import type {
  WebSocketConnectionState,
  WebSocketEvent,
} from '../types/websocket'

export interface WebSocketClientOptions {
  investigationId: string
  baseUrl?: string
  connectTimeoutMs?: number
  maxReconnectAttempts?: number
  baseReconnectDelayMs?: number
  onEvent?: (event: WebSocketEvent) => void
  onStateChange?: (state: WebSocketConnectionState, detail?: string) => void
}

/**
 * Derive WebSocket base URL from HTTP base URL (e.g. http://localhost:8000 -> ws://localhost:8000).
 */
export function buildWebSocketUrl(
  investigationId: string,
  baseUrl?: string,
): string {
  const rawBase = (
    baseUrl ||
    import.meta.env.VITE_API_BASE_URL ||
    'http://localhost:8000'
  ).replace(/\/+$/, '')

  const wsBase = rawBase.startsWith('https://')
    ? `wss://${rawBase.slice('https://'.length)}`
    : rawBase.startsWith('http://')
      ? `ws://${rawBase.slice('http://'.length)}`
      : rawBase

  return `${wsBase}/ws/investigations/${encodeURIComponent(investigationId)}`
}

/**
 * Native WebSocket client with connection timeout, automatic exponential-backoff
 * reconnection, heartbeat awareness, and clean disposal.
 */
export class InvestigationWebSocketClient {
  private readonly url: string
  private readonly connectTimeoutMs: number
  private readonly maxReconnectAttempts: number
  private readonly baseReconnectDelayMs: number
  private readonly onEvent?: (event: WebSocketEvent) => void
  private readonly onStateChange?: (
    state: WebSocketConnectionState,
    detail?: string,
  ) => void

  private socket: WebSocket | null = null
  private connectTimer: ReturnType<typeof setTimeout> | null = null
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private reconnectAttempts = 0
  private manuallyClosed = false
  private terminalReceived = false

  constructor(options: WebSocketClientOptions) {
    this.url = buildWebSocketUrl(options.investigationId, options.baseUrl)
    this.connectTimeoutMs = options.connectTimeoutMs ?? 10000
    this.maxReconnectAttempts = options.maxReconnectAttempts ?? 5
    this.baseReconnectDelayMs = options.baseReconnectDelayMs ?? 1000
    this.onEvent = options.onEvent
    this.onStateChange = options.onStateChange
  }

  connect(): void {
    if (this.manuallyClosed) {
      this.manuallyClosed = false
    }
    this.clearTimers()

    if (typeof WebSocket === 'undefined') {
      this.onStateChange?.('error', 'WebSocket is unavailable in this environment.')
      return
    }

    this.onStateChange?.(
      this.reconnectAttempts > 0 ? 'reconnecting' : 'connecting',
    )

    try {
      const ws = new WebSocket(this.url)
      this.socket = ws

      this.connectTimer = setTimeout(() => {
        if (ws.readyState !== WebSocket.OPEN) {
          this.onStateChange?.('error', 'WebSocket connection timed out.')
          ws.close()
        }
      }, this.connectTimeoutMs)

      ws.onopen = () => {
        if (this.connectTimer) {
          clearTimeout(this.connectTimer)
          this.connectTimer = null
        }
        this.reconnectAttempts = 0
        this.onStateChange?.('connected')
      }

      ws.onmessage = (msgEvent) => {
        try {
          const parsed = JSON.parse(String(msgEvent.data)) as WebSocketEvent
          if (parsed.event_type === 'investigation_completed') {
            this.terminalReceived = true
          }
          this.onEvent?.(parsed)
        } catch {
          // Ignore malformed frames without crashing the stream.
        }
      }

      ws.onerror = () => {
        this.onStateChange?.('error', 'WebSocket transport error.')
      }

      ws.onclose = () => {
        if (this.connectTimer) {
          clearTimeout(this.connectTimer)
          this.connectTimer = null
        }
        this.socket = null

        if (this.manuallyClosed || this.terminalReceived) {
          this.onStateChange?.('disconnected')
          return
        }

        this.scheduleReconnect()
      }
    } catch {
      this.onStateChange?.('error', 'Unable to open WebSocket connection.')
      this.scheduleReconnect()
    }
  }

  reconnect(): void {
    this.disconnect()
    this.reconnectAttempts = 0
    this.terminalReceived = false
    this.manuallyClosed = false
    this.connect()
  }

  disconnect(): void {
    this.manuallyClosed = true
    this.clearTimers()
    if (this.socket) {
      try {
        this.socket.close(1000, 'Client disconnected')
      } catch {
        // Ignore close errors.
      }
      this.socket = null
    }
    this.onStateChange?.('disconnected')
  }

  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      this.onStateChange?.(
        'error',
        'Live server unavailable after multiple reconnect attempts.',
      )
      return
    }

    this.reconnectAttempts += 1
    const delay = Math.min(
      12000,
      this.baseReconnectDelayMs * 2 ** (this.reconnectAttempts - 1),
    )
    this.onStateChange?.(
      'reconnecting',
      `Reconnecting (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})...`,
    )
    this.reconnectTimer = setTimeout(() => {
      this.connect()
    }, delay)
  }

  private clearTimers(): void {
    if (this.connectTimer) {
      clearTimeout(this.connectTimer)
      this.connectTimer = null
    }
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
  }
}
