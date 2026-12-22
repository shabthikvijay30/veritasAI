import type {
  EvidenceRecordDTO,
  VerdictType,
} from '../../types/investigation'
import type { AgentMonitorStatus } from '../../types/websocket'

export type ArenaNodeId =
  | 'normalize_claim'
  | 'pro_researcher'
  | 'con_researcher'
  | 'merge_evidence'
  | 'critical_analyst'
  | 'targeted_research'
  | 'judge'
  | 'final_verdict'

export type ArenaEdgeId =
  | 'normalize_claim->pro_researcher'
  | 'normalize_claim->con_researcher'
  | 'pro_researcher->merge_evidence'
  | 'con_researcher->merge_evidence'
  | 'merge_evidence->critical_analyst'
  | 'critical_analyst->targeted_research'
  | 'targeted_research->critical_analyst'
  | 'critical_analyst->judge'
  | 'judge->final_verdict'

export interface ArenaNodeConfig {
  id: ArenaNodeId
  label: string
  shortLabel: string
  role: string
  position: [number, number, number]
  accentColor: string
  secondaryColor: string
}

export interface ArenaNodeState {
  id: ArenaNodeId
  status: AgentMonitorStatus
  activity: string
  startedAt: string | null
  completedAt: string | null
  durationMs: number | null
  inputsSummary: string | null
  outputsSummary: string | null
  evidenceIds: string[]
  errors: string[]
  visible: boolean
}

export interface ArenaTransferEvent {
  transferId: string
  edgeId: ArenaEdgeId
  fromNode: ArenaNodeId
  toNode: ArenaNodeId
  timestamp: string
  dataType: string
  summary: string
  itemCount: number
  evidenceIds: string[]
  publishers: string[]
  queries: string[]
  verdict: VerdictType | string | null
  confidence: number | null
  overrideApplied: boolean
}

export interface ArenaGraphState {
  nodes: Record<ArenaNodeId, ArenaNodeState>
  transfers: ArenaTransferEvent[]
  activeEdges: Set<ArenaEdgeId>
  triggeredTargetedResearch: boolean
  verdict: VerdictType | null
  confidence: number | null
  evidenceById: Record<string, EvidenceRecordDTO>
}

export const ARENA_NODE_CONFIGS: Record<ArenaNodeId, ArenaNodeConfig> = {
  normalize_claim: {
    id: 'normalize_claim',
    label: 'Claim Normalization',
    shortLabel: 'Normalize',
    role: 'SYSTEM',
    position: [0, 12.6, 0],
    accentColor: '#3b82f6',
    secondaryColor: '#38bdf8',
  },
  pro_researcher: {
    id: 'pro_researcher',
    label: 'PRO Researcher',
    shortLabel: 'PRO',
    role: 'PRO_RESEARCHER',
    position: [-6.8, 8.2, 0.8],
    accentColor: '#10b981',
    secondaryColor: '#22d3ee',
  },
  con_researcher: {
    id: 'con_researcher',
    label: 'CON Researcher',
    shortLabel: 'CON',
    role: 'CON_RESEARCHER',
    position: [6.8, 8.2, 0.8],
    accentColor: '#f43f5e',
    secondaryColor: '#fb923c',
  },
  merge_evidence: {
    id: 'merge_evidence',
    label: 'Evidence Merging',
    shortLabel: 'Merge',
    role: 'SYSTEM',
    position: [0, 3.6, 0],
    accentColor: '#06b6d4',
    secondaryColor: '#38bdf8',
  },
  critical_analyst: {
    id: 'critical_analyst',
    label: 'Critical Analyst',
    shortLabel: 'Analyst',
    role: 'CRITICAL_ANALYST',
    position: [0, -1.0, 0],
    accentColor: '#a855f7',
    secondaryColor: '#c084fc',
  },
  targeted_research: {
    id: 'targeted_research',
    label: 'Targeted Research',
    shortLabel: 'Targeted',
    role: 'TARGETED_SEARCH',
    position: [7.2, -1.0, 0.8],
    accentColor: '#f59e0b',
    secondaryColor: '#14b8a6',
  },
  judge: {
    id: 'judge',
    label: 'Judge',
    shortLabel: 'Judge',
    role: 'JUDGE',
    position: [0, -5.8, 0],
    accentColor: '#eab308',
    secondaryColor: '#fde047',
  },
  final_verdict: {
    id: 'final_verdict',
    label: 'Final Verdict',
    shortLabel: 'Verdict',
    role: 'VERDICT',
    position: [0, -10.4, 0],
    accentColor: '#10b981',
    secondaryColor: '#22d3ee',
  },
}

export const ARENA_EDGE_PAIRS: Array<{
  id: ArenaEdgeId
  from: ArenaNodeId
  to: ArenaNodeId
  conditional?: boolean
}> = [
  {
    id: 'normalize_claim->pro_researcher',
    from: 'normalize_claim',
    to: 'pro_researcher',
  },
  {
    id: 'normalize_claim->con_researcher',
    from: 'normalize_claim',
    to: 'con_researcher',
  },
  {
    id: 'pro_researcher->merge_evidence',
    from: 'pro_researcher',
    to: 'merge_evidence',
  },
  {
    id: 'con_researcher->merge_evidence',
    from: 'con_researcher',
    to: 'merge_evidence',
  },
  {
    id: 'merge_evidence->critical_analyst',
    from: 'merge_evidence',
    to: 'critical_analyst',
  },
  {
    id: 'critical_analyst->targeted_research',
    from: 'critical_analyst',
    to: 'targeted_research',
    conditional: true,
  },
  {
    id: 'targeted_research->critical_analyst',
    from: 'targeted_research',
    to: 'critical_analyst',
    conditional: true,
  },
  {
    id: 'critical_analyst->judge',
    from: 'critical_analyst',
    to: 'judge',
  },
  {
    id: 'judge->final_verdict',
    from: 'judge',
    to: 'final_verdict',
  },
]

export function verdictAccentColor(verdict: VerdictType | null): string {
  switch (verdict) {
    case 'SUPPORTED':
      return '#10b981'
    case 'REFUTED':
      return '#f43f5e'
    case 'MIXED':
      return '#f59e0b'
    default:
      return '#06b6d4'
  }
}
