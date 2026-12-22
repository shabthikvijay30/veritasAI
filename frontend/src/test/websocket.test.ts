import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  buildWebSocketUrl,
  InvestigationWebSocketClient,
} from '../services/websocket'
import type { WebSocketConnectionState, WebSocketEvent } from '../types/websocket'

class MockSocket {
  static instances: MockSocket[] = []
  static CONNECTING = 0
  static OPEN = 1
  static CLOSING = 2
  static CLOSED = 3

  readonly url: string
  readyState = MockSocket.CONNECTING
  onopen: ((ev: Event) => void) | null = null
  onmessage: ((ev: MessageEvent) => void) | null = null
  onerror: ((ev: Event) => void) | null = null
  onclose: ((ev: CloseEvent) => void) | null = null
  close = vi.fn(() => {
    this.readyState = MockSocket.CLOSED
    this.onclose?.({} as CloseEvent)
  })

  constructor(url: string) {
    this.url = url
    MockSocket.instances.push(this)
  }

  triggerOpen() {
    this.readyState = MockSocket.OPEN
    this.onopen?.(new Event('open'))
  }

  triggerMessage(data: WebSocketEvent) {
    this.onmessage?.({ data: JSON.stringify(data) } as MessageEvent)
  }

  triggerUnexpectedClose() {
    this.readyState = MockSocket.CLOSED
    this.onclose?.({} as CloseEvent)
  }
}

describe('WebSocket client service', () => {
  const originalWebSocket = globalThis.WebSocket

  beforeEach(() => {
    vi.useFakeTimers()
    MockSocket.instances = []
    globalThis.WebSocket = MockSocket as unknown as typeof WebSocket
  })

  afterEach(() => {
    vi.useRealTimers()
    globalThis.WebSocket = originalWebSocket
  })

  it('derives ws:// and wss:// URLs cleanly', () => {
    expect(buildWebSocketUrl('abc-123', 'http://localhost:8000')).toBe(
      'ws://localhost:8000/ws/investigations/abc-123',
    )
    expect(buildWebSocketUrl('abc-123', 'https://api.veritas.ai/')).toBe(
      'wss://api.veritas.ai/ws/investigations/abc-123',
    )
  })

  it('connects, receives events, and stops reconnecting after investigation_completed', () => {
    const received: WebSocketEvent[] = []
    const states: WebSocketConnectionState[] = []

    const client = new InvestigationWebSocketClient({
      investigationId: 'inv-1',
      baseUrl: 'http://localhost:8000',
      onEvent: (ev) => received.push(ev),
      onStateChange: (s) => states.push(s),
    })

    client.connect()
    expect(MockSocket.instances).toHaveLength(1)
    const ws = MockSocket.instances[0]
    ws.triggerOpen()
    expect(states).toContain('connected')

    ws.triggerMessage({
      event_type: 'investigation_completed',
      investigation_id: 'inv-1',
      timestamp: '2026-12-22T05:00:00Z',
      agent: 'SYSTEM',
      status: 'COMPLETED',
      message: 'Done',
      progress: 100,
      payload: {},
    })
    expect(received).toHaveLength(1)

    ws.triggerUnexpectedClose()
    vi.advanceTimersByTime(5000)
    expect(MockSocket.instances).toHaveLength(1)
  })

  it('reconnects automatically with backoff on unexpected disconnect and handles timeout', () => {
    const states: WebSocketConnectionState[] = []

    const client = new InvestigationWebSocketClient({
      investigationId: 'inv-2',
      baseUrl: 'http://localhost:8000',
      connectTimeoutMs: 500,
      baseReconnectDelayMs: 200,
      maxReconnectAttempts: 2,
      onStateChange: (s) => states.push(s),
    })

    client.connect()
    expect(MockSocket.instances).toHaveLength(1)

    // Connection times out before opening -> closes -> schedules reconnect
    vi.advanceTimersByTime(500)
    expect(states).toContain('error')
    expect(states).toContain('reconnecting')

    vi.advanceTimersByTime(200)
    expect(MockSocket.instances).toHaveLength(2)

    client.disconnect()
    expect(states[states.length - 1]).toBe('disconnected')
  })
})
