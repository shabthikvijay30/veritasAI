export type MaxSearchResultsOption = 5 | 10 | 15 | 20

export interface UserPreferences {
  maxSearchResults: MaxSearchResultsOption
  researchTimeoutSeconds: number
  enableFollowUpResearch: boolean
  retryFailedSearches: boolean
  minCredibilityScore: number
  deduplicateSources: boolean
  allowLowCredibilitySources: boolean
  showDuplicateEvidence: boolean
}

export interface SystemStatusResponse {
  gemini: boolean
  tavily: boolean
  database: boolean
  langgraph: boolean
  websocket: boolean
  version: string
  environment: string
  server_time: string
}

export interface DiagnosticCheckItem {
  key: string
  label: string
  passed: boolean
  status_text: string
  explanation: string
}

export interface DiagnosticsResponse {
  healthy: boolean
  environment: string
  version: string
  checked_at: string
  checks: DiagnosticCheckItem[]
}
