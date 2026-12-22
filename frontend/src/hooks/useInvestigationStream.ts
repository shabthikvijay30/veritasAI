import { useCallback, useEffect, useRef, useState } from 'react'
import { InvestigationWebSocketClient } from '../services/websocket'
import type {
  AgentRuntimeState,
  MonitoredAgentKey,
  TimelineStageKey,
  WebSocketConnectionState,
  WebSocketEvent,
} from '../types/websocket'

const INITIAL_AGENTS: Record<MonitoredAgentKey, AgentRuntimeState> = {
  PRO_RESEARCHER: {
    key: 'PRO_RESEARCHER',
    label: 'PRO Researcher',
    status: 'IDLE',
    activity: 'Waiting for normalized claim',
    durationMs: null,
    evidenceCount: null,
  },
  CON_RESEARCHER: {
    key: 'CON_RESEARCHER',
    label: 'CON Researcher',
    status: 'IDLE',
    activity: 'Waiting for normalized claim',
    durationMs: null,
    evidenceCount: null,
  },
  CRITICAL_ANALYST: {
    key: 'CRITICAL_ANALYST',
    label: 'Critical Analyst',
    status: 'IDLE',
    activity: 'Waiting for merged evidence',
    durationMs: null,
    evidenceCount: null,
  },
  JUDGE: {
    key: 'JUDGE',
    label: 'Judge',
    status: 'IDLE',
    activity: 'Waiting for analyst audit',
    durationMs: null,
    evidenceCount: null,
  },
}

function createInitialAgents(): Record<MonitoredAgentKey, AgentRuntimeState> {
  return {
    PRO_RESEARCHER: { ...INITIAL_AGENTS.PRO_RESEARCHER },
    CON_RESEARCHER: { ...INITIAL_AGENTS.CON_RESEARCHER },
    CRITICAL_ANALYST: { ...INITIAL_AGENTS.CRITICAL_ANALYST },
    JUDGE: { ...INITIAL_AGENTS.JUDGE },
  }
}

function isMonitoredAgent(agent: string): agent is MonitoredAgentKey {
  return (
    agent === 'PRO_RESEARCHER' ||
    agent === 'CON_RESEARCHER' ||
    agent === 'CRITICAL_ANALYST' ||
    agent === 'JUDGE'
  )
}

export interface UseInvestigationStreamResult {
  connectionState: WebSocketConnectionState
  connectionError: string | null
  progress: number
  currentStage: TimelineStageKey
  stageLabel: string
  agents: AgentRuntimeState[]
  activityFeed: WebSocketEvent[]
  eventLog: WebSocketEvent[]
  chronologicalEvents: WebSocketEvent[]
  isCompleted: boolean
  reconnect: () => void
}

export function useInvestigationStream(
  investigationId: string | undefined,
  options: {
    enabled?: boolean
    initialStatus?: string
    onCompleted?: () => void
  } = {},
): UseInvestigationStreamResult {
  const { enabled = true, initialStatus, onCompleted } = options

  const [connectionState, setConnectionState] =
    useState<WebSocketConnectionState>('idle')
  const [connectionError, setConnectionError] = useState<string | null>(null)
  const [progress, setProgress] = useState<number>(
    initialStatus === 'COMPLETED' ? 100 : 0,
  )
  const [currentStage, setCurrentStage] = useState<TimelineStageKey>(
    initialStatus === 'COMPLETED' ? 'COMPLETED' : 'CLAIM_RECEIVED',
  )
  const [stageLabel, setStageLabel] = useState<string>(
    initialStatus === 'COMPLETED'
      ? 'Completed'
      : 'Waiting for investigation events',
  )
  const [agentsMap, setAgentsMap] =
    useState<Record<MonitoredAgentKey, AgentRuntimeState>>(createInitialAgents)
  const [activityFeed, setActivityFeed] = useState<WebSocketEvent[]>([])
  const [eventLog, setEventLog] = useState<WebSocketEvent[]>([])
  const [chronologicalEvents, setChronologicalEvents] = useState<WebSocketEvent[]>([])
  const [isCompleted, setIsCompleted] = useState<boolean>(
    initialStatus === 'COMPLETED' || initialStatus === 'FAILED',
  )

  const clientRef = useRef<InvestigationWebSocketClient | null>(null)
  const seenEventKeysRef = useRef<Set<string>>(new Set())
  const onCompletedRef = useRef(onCompleted)
  onCompletedRef.current = onCompleted

  const handleEvent = useCallback((event: WebSocketEvent) => {
    const transferId =
      typeof event.payload.transfer_id === 'string'
        ? event.payload.transfer_id
        : ''
    const dedupeKey = `${event.event_type}:${event.timestamp}:${event.agent}:${event.message}:${transferId}`
    if (event.event_type !== 'heartbeat') {
      if (seenEventKeysRef.current.has(dedupeKey)) {
        return
      }
      seenEventKeysRef.current.add(dedupeKey)
      setChronologicalEvents((prev) => [...prev, event].slice(-200))
    }

    setEventLog((prev) => [event, ...prev].slice(0, 150))

    if (event.event_type === 'heartbeat') {
      return
    }

    setActivityFeed((prev) => [event, ...prev].slice(0, 100))
    setProgress((prev) => Math.max(prev, event.progress))
    setStageLabel(event.message)

    switch (event.event_type) {
      case 'investigation_started':
      case 'claim_normalized':
        setCurrentStage('CLAIM_RECEIVED')
        break
      case 'agent_started':
      case 'agent_progress':
      case 'agent_completed':
      case 'evidence_found':
        setCurrentStage('RESEARCH')
        break
      case 'evidence_processed':
      case 'evidence_deduplicated':
        setCurrentStage('EVIDENCE_MERGE')
        break
      case 'analyst_started':
      case 'analyst_completed':
      case 'follow_up_started':
      case 'follow_up_completed':
        setCurrentStage('ANALYSIS')
        break
      case 'judge_started':
      case 'judge_completed':
        setCurrentStage('JUDGE')
        break
      case 'investigation_completed':
        setCurrentStage('COMPLETED')
        setProgress(100)
        setIsCompleted(true)
        onCompletedRef.current?.()
        break
      case 'error':
        if (event.progress >= 100) {
          setIsCompleted(true)
          onCompletedRef.current?.()
        }
        break
      default:
        break
    }

    if (isMonitoredAgent(event.agent)) {
      const agentKey = event.agent
      const payloadDuration =
        typeof event.payload.duration_ms === 'number'
          ? event.payload.duration_ms
          : null
      const payloadSources =
        typeof event.payload.sources_count === 'number'
          ? event.payload.sources_count
          : null

      setAgentsMap((prev) => {
        const current = prev[agentKey]
        let nextStatus = current.status
        if (
          event.event_type === 'agent_started' ||
          event.event_type === 'analyst_started' ||
          event.event_type === 'judge_started'
        ) {
          nextStatus = 'RUNNING'
        } else if (
          event.event_type === 'agent_completed' ||
          event.event_type === 'analyst_completed' ||
          event.event_type === 'judge_completed'
        ) {
          nextStatus = 'COMPLETED'
        } else if (event.event_type === 'warning') {
          nextStatus = 'WARNING'
        } else if (event.event_type === 'error') {
          nextStatus = 'FAILED'
        }

        return {
          ...prev,
          [agentKey]: {
            ...current,
            status: nextStatus,
            activity: event.message,
            durationMs: payloadDuration ?? current.durationMs,
            evidenceCount: payloadSources ?? current.evidenceCount,
          },
        }
      })
    }
  }, [])

  useEffect(() => {
    if (!investigationId || !enabled) {
      return
    }

    setAgentsMap(createInitialAgents())
    setActivityFeed([])
    setEventLog([])
    setConnectionError(null)

    const client = new InvestigationWebSocketClient({
      investigationId,
      onEvent: handleEvent,
      onStateChange: (state, detail) => {
        setConnectionState(state)
        if (state === 'connected') {
          setConnectionError(null)
        } else if (detail) {
          setConnectionError(detail)
        }
      },
    })

    clientRef.current = client
    client.connect()

    return () => {
      client.disconnect()
      clientRef.current = null
    }
  }, [enabled, handleEvent, investigationId])

  const reconnect = useCallback(() => {
    clientRef.current?.reconnect()
  }, [])

  return {
    connectionState,
    connectionError,
    progress,
    currentStage,
    stageLabel,
    agents: [
      agentsMap.PRO_RESEARCHER,
      agentsMap.CON_RESEARCHER,
      agentsMap.CRITICAL_ANALYST,
      agentsMap.JUDGE,
    ],
    activityFeed,
    eventLog,
    chronologicalEvents,
    isCompleted,
    reconnect,
  }
}
