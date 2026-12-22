import { act, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import LiveAgentMonitor from '../components/monitor/LiveAgentMonitor'
import { useInvestigationStream } from '../hooks/useInvestigationStream'
import type { WebSocketEvent } from '../types/websocket'

class StreamMockSocket {
  static instances: StreamMockSocket[] = []
  static OPEN = 1

  readyState = 0
  onopen: (() => void) | null = null
  onmessage: ((ev: MessageEvent) => void) | null = null
  onerror: (() => void) | null = null
  onclose: (() => void) | null = null
  close = vi.fn()

  constructor(public readonly url: string) {
    StreamMockSocket.instances.push(this)
  }

  emit(event: WebSocketEvent) {
    this.onmessage?.({ data: JSON.stringify(event) } as MessageEvent)
  }
}

function MonitorHarness({ onCompleted }: { onCompleted: () => void }) {
  const stream = useInvestigationStream('11111111-1111-1111-1111-111111111111', {
    enabled: true,
    onCompleted,
  })
  return <LiveAgentMonitor stream={stream} />
}

describe('LiveAgentMonitor & useInvestigationStream', () => {
  const originalWebSocket = globalThis.WebSocket

  beforeEach(() => {
    StreamMockSocket.instances = []
    globalThis.WebSocket = StreamMockSocket as unknown as typeof WebSocket
  })

  afterEach(() => {
    globalThis.WebSocket = originalWebSocket
  })

  it('updates agent cards, timeline, progress, and newest-first activity feed from live WS events', () => {
    const onCompleted = vi.fn()
    render(<MonitorHarness onCompleted={onCompleted} />)

    expect(StreamMockSocket.instances).toHaveLength(1)
    const ws = StreamMockSocket.instances[0]

    act(() => {
      ws.readyState = StreamMockSocket.OPEN
      ws.onopen?.()
      ws.emit({
        event_type: 'agent_started',
        investigation_id: '11111111-1111-1111-1111-111111111111',
        timestamp: '2026-12-22T05:00:01Z',
        agent: 'PRO_RESEARCHER',
        status: 'RUNNING',
        message: 'PRO Researcher started.',
        progress: 15,
        payload: {},
      })
      ws.emit({
        event_type: 'evidence_found',
        investigation_id: '11111111-1111-1111-1111-111111111111',
        timestamp: '2026-12-22T05:00:02Z',
        agent: 'PRO_RESEARCHER',
        status: 'INFO',
        message: 'Found evidence from WHO',
        progress: 22,
        payload: { sources_count: 3 },
      })
      ws.emit({
        event_type: 'agent_completed',
        investigation_id: '11111111-1111-1111-1111-111111111111',
        timestamp: '2026-12-22T05:00:03Z',
        agent: 'PRO_RESEARCHER',
        status: 'COMPLETED',
        message: 'PRO Researcher completed (3 unique sources in 1400 ms).',
        progress: 25,
        payload: { duration_ms: 1400, sources_count: 3 },
      })
    })

    expect(screen.getByText('Live Connected')).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 3, name: 'PRO Researcher' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 3, name: 'CON Researcher' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 3, name: 'Critical Analyst' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 3, name: 'Judge' })).toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '25')
    expect(screen.getByText('3 sources')).toBeInTheDocument()
    expect(screen.getByText('Found evidence from WHO')).toBeInTheDocument()

    act(() => {
      ws.emit({
        event_type: 'investigation_completed',
        investigation_id: '11111111-1111-1111-1111-111111111111',
        timestamp: '2026-12-22T05:00:05Z',
        agent: 'SYSTEM',
        status: 'COMPLETED',
        message: 'Investigation completed with verdict: SUPPORTED.',
        progress: 100,
        payload: { verdict: 'SUPPORTED' },
      })
    })

    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100')
    expect(onCompleted).toHaveBeenCalledTimes(1)
  })
})
