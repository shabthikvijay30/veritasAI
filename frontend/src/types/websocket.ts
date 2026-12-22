export type WebSocketEventType =
  | 'investigation_started'
  | 'claim_normalized'
  | 'agent_started'
  | 'agent_progress'
  | 'agent_completed'
  | 'evidence_found'
  | 'evidence_processed'
  | 'evidence_deduplicated'
  | 'analyst_started'
  | 'analyst_completed'
  | 'follow_up_started'
  | 'follow_up_completed'
  | 'judge_started'
  | 'judge_completed'
  | 'investigation_completed'
  | 'node_transfer'
  | 'warning'
  | 'error'
  | 'heartbeat'

export interface NodeTransferPayload {
  transfer_id: string
  from_node: string
  to_node: string
  data_type: string
  item_count: number
  evidence_ids: string[]
  publishers: string[]
  queries: string[]
  verdict: string | null
  confidence: number | null
  override_applied: boolean
}

export interface WebSocketEvent {
  event_type: WebSocketEventType
  investigation_id: string
  timestamp: string
  agent: string
  status: string
  message: string
  progress: number
  payload: Record<string, unknown>
}

export type WebSocketConnectionState =
  | 'idle'
  | 'connecting'
  | 'connected'
  | 'reconnecting'
  | 'disconnected'
  | 'error'

export type MonitoredAgentKey =
  | 'PRO_RESEARCHER'
  | 'CON_RESEARCHER'
  | 'CRITICAL_ANALYST'
  | 'JUDGE'

export type AgentMonitorStatus =
  | 'IDLE'
  | 'RUNNING'
  | 'COMPLETED'
  | 'WARNING'
  | 'FAILED'

export interface AgentRuntimeState {
  key: MonitoredAgentKey
  label: string
  status: AgentMonitorStatus
  activity: string
  durationMs: number | null
  evidenceCount: number | null
}

export type TimelineStageKey =
  | 'CLAIM_RECEIVED'
  | 'RESEARCH'
  | 'EVIDENCE_MERGE'
  | 'ANALYSIS'
  | 'JUDGE'
  | 'COMPLETED'
