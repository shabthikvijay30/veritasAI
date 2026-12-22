export type ClaimCategoryName =
  | 'Medical & Health'
  | 'Food & Nutrition'
  | 'Science'
  | 'Space & Astronomy'
  | 'Technology & AI'
  | 'Cybersecurity & Privacy'
  | 'Politics'
  | 'Geopolitics & Defense'
  | 'Economics & Finance'
  | 'Business'
  | 'Consumer & Product Claims'
  | 'Environment & Climate'
  | 'Energy & Transportation'
  | 'Education'
  | 'Crime & Law'
  | 'Sports'
  | 'Entertainment'
  | 'History'
  | 'Social Media / Viral Rumor'
  | 'General'
  | 'Unknown'

export const CLAIM_CATEGORIES: ClaimCategoryName[] = [
  'Medical & Health',
  'Food & Nutrition',
  'Science',
  'Space & Astronomy',
  'Technology & AI',
  'Cybersecurity & Privacy',
  'Politics',
  'Geopolitics & Defense',
  'Economics & Finance',
  'Business',
  'Consumer & Product Claims',
  'Environment & Climate',
  'Energy & Transportation',
  'Education',
  'Crime & Law',
  'Sports',
  'Entertainment',
  'History',
  'Social Media / Viral Rumor',
  'General',
  'Unknown',
]

export interface ClaimCategory {
  category: ClaimCategoryName | string
  confidence: number
  reason: string
}

export type VerdictType = 'SUPPORTED' | 'REFUTED' | 'MIXED'

export type WorkflowStatus = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED'

export type ConfidenceLevel = 'HIGH' | 'MODERATE' | 'LOW' | 'VERY_LOW'

export type EvidenceStance = 'SUPPORTING' | 'OPPOSING' | 'NEUTRAL' | 'UNKNOWN'

export type IssueSeverity = 'HIGH' | 'MODERATE' | 'LOW'

export interface EvidenceReference {
  evidence_id: string
  relevance_explanation: string
  source_url: string | null
}

export interface DebateArgument {
  argument_id: string
  agent_role: string
  stance: EvidenceStance | string
  claim_text: string
  reasoning: string
  evidence_references: EvidenceReference[]
  limitations: string | null
  target_argument_id: string | null
}

export interface ResearchOutput {
  agent_role: string
  stance: EvidenceStance | string
  supporting_arguments: DebateArgument[]
  opposing_arguments: DebateArgument[]
  evidence_ids: string[]
  findings_summary: string
  limitations: string[]
  confidence: number
  confidence_level: ConfidenceLevel | string
  insufficient_evidence: boolean
  queries_used: string[]
  duplicate_count: number
}

export interface AnalystIssue {
  issue_type: string
  severity: IssueSeverity | string
  description: string
  related_evidence_ids: string[]
  related_argument_ids: string[]
}

export interface SourceAuditItem {
  evidence_id: string
  domain: string
  credibility_score: number
  is_duplicate: boolean
  is_outdated: boolean
  quality_assessment: string
  notes: string | null
}

export interface AnalystReport {
  overall_assessment: string
  source_quality_summary: string
  source_audits: SourceAuditItem[]
  duplicate_evidence_ids: string[]
  duplicate_domains: Record<string, string[]>
  outdated_evidence_ids: string[]
  weak_evidence_ids: string[]
  logical_fallacies: AnalystIssue[]
  unsupported_conclusions: AnalystIssue[]
  citation_mismatches: AnalystIssue[]
  uncertainty_notes: string[]
  asymmetry_assessment: string
  needs_followup_research: boolean
  followup_queries: string[]
  limitations: string[]
}

export interface JudgeVerdict {
  verdict: VerdictType
  summary: string
  reasoning: string
  confidence: number
  confidence_level: ConfidenceLevel | string
  limitations: string[]
  evidence_references: EvidenceReference[]
  supporting_evidence_ids: string[]
  opposing_evidence_ids: string[]
  decisive_factors: string[]
  override_applied: boolean
  override_reason: string | null
}

export interface NodeErrorRecord {
  node_name: string
  error_type: string
  message: string
  timestamp: string
  recoverable: boolean
  attempt: number
}

export interface WorkflowMetadata {
  duration_ms: number | null
  follow_up_max_rounds: number
  node_retry_limit: number
  total_sources_raw: number
  total_sources_unique: number
  duplicate_count: number
  pro_duration_ms: number | null
  con_duration_ms: number | null
  targeted_queries_run: string[]
  judge_override_applied: boolean
  model_name: string | null
}

export interface EvidenceRecordDTO {
  id: number
  investigation_id: string
  evidence_id: string
  stance: EvidenceStance | string
  title: string
  url: string
  canonical_url: string | null
  publisher: string
  publication_date: string | null
  retrieved_date: string
  source_type: string | null
  credibility_level: string | null
  credibility_score: number
  summary: string
  is_duplicate: boolean
  duplicate_of: string | null
}

export interface AgentLogDTO {
  id: number
  investigation_id: string
  agent_name: string
  status: string
  message: string
  timestamp: string
  duration_ms: number | null
  attempt: number
  detail: string | null
}

export interface InvestigationReportPayload {
  classification?: ClaimCategory | null
  support_research: ResearchOutput | null
  opposition_research: ResearchOutput | null
  analyst_report: AnalystReport | null
  judge_result: JudgeVerdict | null
  errors: NodeErrorRecord[]
  metadata: WorkflowMetadata
}

export interface InvestigationSummaryDTO {
  investigation_id: string
  claim: string
  normalized_claim: string | null
  status: WorkflowStatus | string
  verdict: VerdictType | null
  confidence: number | null
  summary: string | null
  category?: string | null
  category_confidence?: number | null
  category_reason?: string | null
  started_at: string
  completed_at: string | null
  duration_ms: number | null
  evidence_count: number
}

export interface InvestigationDetailDTO {
  investigation_id: string
  claim: string
  normalized_claim: string | null
  status: WorkflowStatus | string
  verdict: VerdictType | null
  confidence: number | null
  summary: string | null
  category?: string | null
  category_confidence?: number | null
  category_reason?: string | null
  started_at: string
  completed_at: string | null
  duration_ms: number | null
  error_message: string | null
  evidence: EvidenceRecordDTO[]
  agent_logs: AgentLogDTO[]
  report: InvestigationReportPayload | null
}

export interface CreateInvestigationRequest {
  claim: string
}

export interface CreateInvestigationResponse {
  investigation_id: string
  status: string
  claim: string
  category?: string | null
  category_confidence?: number | null
  category_reason?: string | null
  classification?: ClaimCategory | null
  started_at: string
}

export interface InvestigationHistoryResponse {
  items: InvestigationSummaryDTO[]
  total: number
  limit: number
  offset: number
}

export interface DeleteInvestigationResponse {
  investigation_id: string
  deleted: boolean
}

export interface HealthResponse {
  status: string
  application: string
  version: string
  database: string
  gemini_configured: boolean
  tavily_configured: boolean
  timestamp: string
}
