import type {
  EvidenceRecordDTO,
  InvestigationDetailDTO,
  VerdictType,
} from '../../types/investigation'
import type { WebSocketEvent } from '../../types/websocket'
import {
  type ArenaEdgeId,
  type ArenaGraphState,
  type ArenaNodeId,
  type ArenaNodeState,
  type ArenaTransferEvent,
  ARENA_NODE_CONFIGS,
} from './arenaTypes'

function createInitialNodeStates(): Record<ArenaNodeId, ArenaNodeState> {
  const entries = (Object.keys(ARENA_NODE_CONFIGS) as ArenaNodeId[]).map(
    (id) => [
      id,
      {
        id,
        status: 'IDLE' as const,
        activity: 'Waiting in pipeline',
        startedAt: null,
        completedAt: null,
        durationMs: null,
        inputsSummary: null,
        outputsSummary: null,
        evidenceIds: [],
        errors: [],
        visible: id !== 'targeted_research',
      },
    ],
  )
  return Object.fromEntries(entries) as Record<ArenaNodeId, ArenaNodeState>
}

function buildEvidenceIndex(
  evidence: EvidenceRecordDTO[],
): Record<string, EvidenceRecordDTO> {
  const map: Record<string, EvidenceRecordDTO> = {}
  for (const item of evidence) {
    map[item.evidence_id] = item
  }
  return map
}

function isValidNodeId(value: unknown): value is ArenaNodeId {
  return typeof value === 'string' && value in ARENA_NODE_CONFIGS
}

export function buildArenaStateFromInvestigation(
  investigation: InvestigationDetailDTO,
  liveEvents: WebSocketEvent[] = [],
  replayLimit?: number,
): ArenaGraphState {
  const nodes = createInitialNodeStates()
  const transfers: ArenaTransferEvent[] = []
  const activeEdges = new Set<ArenaEdgeId>()
  let triggeredTargetedResearch = false
  let verdict: VerdictType | null = investigation.verdict
  let confidence: number | null = investigation.confidence

  const evidenceById = buildEvidenceIndex(investigation.evidence)

  // If we have live/chronological WebSocket events, derive state from them
  if (liveEvents.length > 0) {
    const eventsToProcess =
      replayLimit !== undefined ? liveEvents.slice(0, replayLimit) : liveEvents

    for (const ev of eventsToProcess) {
      if (ev.event_type === 'heartbeat') continue

      switch (ev.event_type) {
        case 'investigation_started':
          nodes.normalize_claim.status = 'RUNNING'
          nodes.normalize_claim.startedAt = ev.timestamp
          nodes.normalize_claim.activity = ev.message
          nodes.normalize_claim.inputsSummary = investigation.claim
          break
        case 'claim_normalized':
          nodes.normalize_claim.status = 'COMPLETED'
          nodes.normalize_claim.completedAt = ev.timestamp
          nodes.normalize_claim.activity = ev.message
          nodes.normalize_claim.outputsSummary =
            typeof ev.payload.normalized_claim === 'string'
              ? ev.payload.normalized_claim
              : investigation.normalized_claim || investigation.claim
          break
        case 'agent_started':
          if (ev.agent === 'PRO_RESEARCHER') {
            nodes.pro_researcher.status = 'RUNNING'
            nodes.pro_researcher.startedAt = ev.timestamp
            nodes.pro_researcher.activity = ev.message
          } else if (ev.agent === 'CON_RESEARCHER') {
            nodes.con_researcher.status = 'RUNNING'
            nodes.con_researcher.startedAt = ev.timestamp
            nodes.con_researcher.activity = ev.message
          }
          break
        case 'evidence_found':
          if (ev.agent === 'PRO_RESEARCHER') {
            nodes.pro_researcher.activity = ev.message
          } else if (ev.agent === 'CON_RESEARCHER') {
            nodes.con_researcher.activity = ev.message
          }
          break
        case 'agent_completed':
          if (ev.agent === 'PRO_RESEARCHER') {
            nodes.pro_researcher.status = 'COMPLETED'
            nodes.pro_researcher.completedAt = ev.timestamp
            nodes.pro_researcher.activity = ev.message
            if (typeof ev.payload.duration_ms === 'number') {
              nodes.pro_researcher.durationMs = ev.payload.duration_ms
            }
          } else if (ev.agent === 'CON_RESEARCHER') {
            nodes.con_researcher.status = 'COMPLETED'
            nodes.con_researcher.completedAt = ev.timestamp
            nodes.con_researcher.activity = ev.message
            if (typeof ev.payload.duration_ms === 'number') {
              nodes.con_researcher.durationMs = ev.payload.duration_ms
            }
          }
          break
        case 'evidence_processed':
          nodes.merge_evidence.status = 'RUNNING'
          nodes.merge_evidence.startedAt = ev.timestamp
          nodes.merge_evidence.activity = ev.message
          break
        case 'evidence_deduplicated':
          nodes.merge_evidence.status = 'COMPLETED'
          nodes.merge_evidence.completedAt = ev.timestamp
          nodes.merge_evidence.activity = ev.message
          break
        case 'analyst_started':
          nodes.critical_analyst.status = 'RUNNING'
          nodes.critical_analyst.startedAt = ev.timestamp
          nodes.critical_analyst.activity = ev.message
          break
        case 'analyst_completed':
          nodes.critical_analyst.status = 'COMPLETED'
          nodes.critical_analyst.completedAt = ev.timestamp
          nodes.critical_analyst.activity = ev.message
          if (typeof ev.payload.duration_ms === 'number') {
            nodes.critical_analyst.durationMs = ev.payload.duration_ms
          }
          break
        case 'follow_up_started':
          triggeredTargetedResearch = true
          nodes.targeted_research.visible = true
          nodes.targeted_research.status = 'RUNNING'
          nodes.targeted_research.startedAt = ev.timestamp
          nodes.targeted_research.activity = ev.message
          break
        case 'follow_up_completed':
          triggeredTargetedResearch = true
          nodes.targeted_research.visible = true
          nodes.targeted_research.status = 'COMPLETED'
          nodes.targeted_research.completedAt = ev.timestamp
          nodes.targeted_research.activity = ev.message
          break
        case 'judge_started':
          nodes.judge.status = 'RUNNING'
          nodes.judge.startedAt = ev.timestamp
          nodes.judge.activity = ev.message
          break
        case 'judge_completed':
          nodes.judge.status = 'COMPLETED'
          nodes.judge.completedAt = ev.timestamp
          nodes.judge.activity = ev.message
          if (typeof ev.payload.duration_ms === 'number') {
            nodes.judge.durationMs = ev.payload.duration_ms
          }
          if (typeof ev.payload.verdict === 'string') {
            verdict = ev.payload.verdict as VerdictType
          }
          if (typeof ev.payload.confidence === 'number') {
            confidence = ev.payload.confidence
          }
          nodes.final_verdict.status = 'COMPLETED'
          nodes.final_verdict.completedAt = ev.timestamp
          nodes.final_verdict.activity = ev.message
          break
        case 'investigation_completed':
          nodes.final_verdict.status = 'COMPLETED'
          nodes.final_verdict.completedAt = ev.timestamp
          break
        case 'warning':
          if (ev.agent === 'PRO_RESEARCHER') {
            nodes.pro_researcher.status = 'WARNING'
            nodes.pro_researcher.errors.push(ev.message)
          } else if (ev.agent === 'CON_RESEARCHER') {
            nodes.con_researcher.status = 'WARNING'
            nodes.con_researcher.errors.push(ev.message)
          }
          break
        case 'error':
          if (ev.agent === 'PRO_RESEARCHER') {
            nodes.pro_researcher.status = 'FAILED'
            nodes.pro_researcher.errors.push(ev.message)
          } else if (ev.agent === 'CON_RESEARCHER') {
            nodes.con_researcher.status = 'FAILED'
            nodes.con_researcher.errors.push(ev.message)
          } else if (ev.agent === 'CRITICAL_ANALYST') {
            nodes.critical_analyst.status = 'FAILED'
            nodes.critical_analyst.errors.push(ev.message)
          } else if (ev.agent === 'JUDGE') {
            nodes.judge.status = 'FAILED'
            nodes.judge.errors.push(ev.message)
          }
          break
        case 'node_transfer': {
          const fromNode = ev.payload.from_node
          const toNode = ev.payload.to_node
          if (isValidNodeId(fromNode) && isValidNodeId(toNode)) {
            const edgeId = `${fromNode}->${toNode}` as ArenaEdgeId
            activeEdges.add(edgeId)
            const evidenceIds = Array.isArray(ev.payload.evidence_ids)
              ? ev.payload.evidence_ids.filter(
                  (x): x is string => typeof x === 'string',
                )
              : []
            const publishers = Array.isArray(ev.payload.publishers)
              ? ev.payload.publishers.filter(
                  (x): x is string => typeof x === 'string',
                )
              : []
            const queries = Array.isArray(ev.payload.queries)
              ? ev.payload.queries.filter(
                  (x): x is string => typeof x === 'string',
                )
              : []
            if (evidenceIds.length > 0) {
              nodes[fromNode].evidenceIds = Array.from(
                new Set([...nodes[fromNode].evidenceIds, ...evidenceIds]),
              )
            }
            transfers.push({
              transferId:
                typeof ev.payload.transfer_id === 'string'
                  ? ev.payload.transfer_id
                  : `${edgeId}-${ev.timestamp}`,
              edgeId,
              fromNode,
              toNode,
              timestamp: ev.timestamp,
              dataType:
                typeof ev.payload.data_type === 'string'
                  ? ev.payload.data_type
                  : 'payload',
              summary: ev.message,
              itemCount:
                typeof ev.payload.item_count === 'number'
                  ? ev.payload.item_count
                  : 0,
              evidenceIds,
              publishers,
              queries,
              verdict:
                typeof ev.payload.verdict === 'string'
                  ? ev.payload.verdict
                  : null,
              confidence:
                typeof ev.payload.confidence === 'number'
                  ? ev.payload.confidence
                  : null,
              overrideApplied: Boolean(ev.payload.override_applied),
            })
          }
          break
        }
        default:
          break
      }
    }

    return {
      nodes,
      transfers,
      activeEdges,
      triggeredTargetedResearch,
      verdict,
      confidence,
      evidenceById,
    }
  }

  // Reconstruct from persisted InvestigationDetailDTO (after refresh/restart)
  const report = investigation.report
  const meta = report?.metadata
  const isDone =
    investigation.status === 'COMPLETED' || investigation.status === 'FAILED'

  if (isDone || investigation.normalized_claim) {
    nodes.normalize_claim.status = 'COMPLETED'
    nodes.normalize_claim.startedAt = investigation.started_at
    nodes.normalize_claim.completedAt = investigation.started_at
    nodes.normalize_claim.inputsSummary = investigation.claim
    nodes.normalize_claim.outputsSummary =
      investigation.normalized_claim || investigation.claim
    nodes.normalize_claim.activity = 'Normalized claim dispatched to researchers.'
    activeEdges.add('normalize_claim->pro_researcher')
    activeEdges.add('normalize_claim->con_researcher')
    transfers.push({
      transferId: 'recon-norm-pro',
      edgeId: 'normalize_claim->pro_researcher',
      fromNode: 'normalize_claim',
      toNode: 'pro_researcher',
      timestamp: investigation.started_at,
      dataType: 'normalized_claim',
      summary: 'Dispatched normalized claim to PRO & CON Researchers.',
      itemCount: 1,
      evidenceIds: [],
      publishers: [],
      queries: [],
      verdict: null,
      confidence: null,
      overrideApplied: false,
    })
  }

  if (report?.support_research) {
    const pro = report.support_research
    nodes.pro_researcher.status = pro.insufficient_evidence
      ? 'WARNING'
      : 'COMPLETED'
    nodes.pro_researcher.durationMs = meta?.pro_duration_ms ?? null
    nodes.pro_researcher.evidenceIds = pro.evidence_ids
    nodes.pro_researcher.activity = pro.findings_summary
    nodes.pro_researcher.outputsSummary = `${pro.supporting_arguments.length} supporting argument(s)`
    activeEdges.add('pro_researcher->merge_evidence')
    transfers.push({
      transferId: 'recon-pro-merge',
      edgeId: 'pro_researcher->merge_evidence',
      fromNode: 'pro_researcher',
      toNode: 'merge_evidence',
      timestamp: investigation.started_at,
      dataType: 'evidence_batch',
      summary: `PRO Researcher dispatched ${pro.evidence_ids.length} source(s) to Evidence Merging.`,
      itemCount: pro.evidence_ids.length,
      evidenceIds: pro.evidence_ids,
      publishers: [],
      queries: pro.queries_used,
      verdict: null,
      confidence: pro.confidence,
      overrideApplied: false,
    })
  }

  if (report?.opposition_research) {
    const con = report.opposition_research
    nodes.con_researcher.status = con.insufficient_evidence
      ? 'WARNING'
      : 'COMPLETED'
    nodes.con_researcher.durationMs = meta?.con_duration_ms ?? null
    nodes.con_researcher.evidenceIds = con.evidence_ids
    nodes.con_researcher.activity = con.findings_summary
    nodes.con_researcher.outputsSummary = `${con.opposing_arguments.length} opposing argument(s)`
    activeEdges.add('con_researcher->merge_evidence')
    transfers.push({
      transferId: 'recon-con-merge',
      edgeId: 'con_researcher->merge_evidence',
      fromNode: 'con_researcher',
      toNode: 'merge_evidence',
      timestamp: investigation.started_at,
      dataType: 'evidence_batch',
      summary: `CON Researcher dispatched ${con.evidence_ids.length} source(s) to Evidence Merging.`,
      itemCount: con.evidence_ids.length,
      evidenceIds: con.evidence_ids,
      publishers: [],
      queries: con.queries_used,
      verdict: null,
      confidence: con.confidence,
      overrideApplied: false,
    })
  }

  const uniqueEvidenceIds = investigation.evidence
    .filter((e) => !e.is_duplicate)
    .map((e) => e.evidence_id)

  if (isDone || uniqueEvidenceIds.length > 0) {
    nodes.merge_evidence.status = 'COMPLETED'
    nodes.merge_evidence.evidenceIds = uniqueEvidenceIds
    nodes.merge_evidence.activity = `Merged ${meta?.total_sources_unique ?? uniqueEvidenceIds.length} unique source(s).`
    activeEdges.add('merge_evidence->critical_analyst')
    transfers.push({
      transferId: 'recon-merge-analyst',
      edgeId: 'merge_evidence->critical_analyst',
      fromNode: 'merge_evidence',
      toNode: 'critical_analyst',
      timestamp: investigation.completed_at || investigation.started_at,
      dataType: 'merged_evidence',
      summary: `Merged ${uniqueEvidenceIds.length} unique source(s) for Critical Analyst.`,
      itemCount: uniqueEvidenceIds.length,
      evidenceIds: uniqueEvidenceIds,
      publishers: [],
      queries: [],
      verdict: null,
      confidence: null,
      overrideApplied: false,
    })
  }

  if (report?.analyst_report) {
    const analyst = report.analyst_report
    nodes.critical_analyst.status = 'COMPLETED'
    nodes.critical_analyst.activity = analyst.overall_assessment
    nodes.critical_analyst.outputsSummary = analyst.source_quality_summary

    if (meta && meta.targeted_queries_run.length > 0) {
      triggeredTargetedResearch = true
      nodes.targeted_research.visible = true
      nodes.targeted_research.status = 'COMPLETED'
      nodes.targeted_research.activity = `Executed ${meta.targeted_queries_run.length} targeted follow-up query(ies).`
      activeEdges.add('critical_analyst->targeted_research')
      activeEdges.add('targeted_research->critical_analyst')
      transfers.push({
        transferId: 'recon-analyst-targeted',
        edgeId: 'critical_analyst->targeted_research',
        fromNode: 'critical_analyst',
        toNode: 'targeted_research',
        timestamp: investigation.completed_at || investigation.started_at,
        dataType: 'followup_queries',
        summary: `Triggered ${meta.targeted_queries_run.length} targeted follow-up query(ies).`,
        itemCount: meta.targeted_queries_run.length,
        evidenceIds: [],
        publishers: [],
        queries: meta.targeted_queries_run,
        verdict: null,
        confidence: null,
        overrideApplied: false,
      })
    }

    activeEdges.add('critical_analyst->judge')
    transfers.push({
      transferId: 'recon-analyst-judge',
      edgeId: 'critical_analyst->judge',
      fromNode: 'critical_analyst',
      toNode: 'judge',
      timestamp: investigation.completed_at || investigation.started_at,
      dataType: 'analyst_audit',
      summary: 'Critical Analyst forwarded audited evidence to Judge.',
      itemCount: analyst.source_audits.length,
      evidenceIds: analyst.source_audits.map((a) => a.evidence_id),
      publishers: [],
      queries: [],
      verdict: null,
      confidence: null,
      overrideApplied: false,
    })
  }

  if (report?.judge_result || investigation.verdict) {
    nodes.judge.status = 'COMPLETED'
    nodes.judge.completedAt = investigation.completed_at
    nodes.judge.activity =
      report?.judge_result?.summary ||
      investigation.summary ||
      'Final verdict rendered.'
    nodes.judge.evidenceIds =
      report?.judge_result?.evidence_references.map((r) => r.evidence_id) ?? []

    nodes.final_verdict.status = 'COMPLETED'
    nodes.final_verdict.completedAt = investigation.completed_at
    nodes.final_verdict.activity = `Verdict: ${verdict ?? 'COMPLETED'}`
    activeEdges.add('judge->final_verdict')
    transfers.push({
      transferId: 'recon-judge-verdict',
      edgeId: 'judge->final_verdict',
      fromNode: 'judge',
      toNode: 'final_verdict',
      timestamp: investigation.completed_at || investigation.started_at,
      dataType: 'final_verdict',
      summary: `Judge delivered ${verdict ?? 'FINAL'} verdict.`,
      itemCount: nodes.judge.evidenceIds.length,
      evidenceIds: nodes.judge.evidenceIds,
      publishers: [],
      queries: [],
      verdict,
      confidence,
      overrideApplied: Boolean(report?.judge_result?.override_applied),
    })
  }

  if (replayLimit !== undefined && transfers.length > 0) {
    const sliced = transfers.slice(0, replayLimit)
    return {
      nodes,
      transfers: sliced,
      activeEdges: new Set(sliced.map((t) => t.edgeId)),
      triggeredTargetedResearch,
      verdict,
      confidence,
      evidenceById,
    }
  }

  return {
    nodes,
    transfers,
    activeEdges,
    triggeredTargetedResearch,
    verdict,
    confidence,
    evidenceById,
  }
}
