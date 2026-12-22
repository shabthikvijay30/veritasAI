import apiClient from './apiClient'
import type {
  CreateInvestigationRequest,
  CreateInvestigationResponse,
  DeleteInvestigationResponse,
  HealthResponse,
  InvestigationDetailDTO,
  InvestigationHistoryResponse,
} from '../types/investigation'

export interface HistoryQueryParams {
  limit?: number
  offset?: number
  status?: string
  verdict?: string
  category?: string
  q?: string
}

/**
 * Fetch paginated investigation history from Phase 5 REST API.
 */
export async function getHistory(
  params: HistoryQueryParams = {},
): Promise<InvestigationHistoryResponse> {
  const cleanParams: Record<string, string | number> = {}
  if (params.limit !== undefined) cleanParams.limit = params.limit
  if (params.offset !== undefined) cleanParams.offset = params.offset
  if (params.status) cleanParams.status = params.status
  if (params.verdict) cleanParams.verdict = params.verdict
  if (params.category) cleanParams.category = params.category
  if (params.q && params.q.trim()) cleanParams.q = params.q.trim()

  const response = await apiClient.get<InvestigationHistoryResponse>(
    '/api/investigations',
    { params: cleanParams },
  )
  return response.data
}

/**
 * Fetch a full investigation report by UUID.
 */
export async function getInvestigation(
  id: string,
): Promise<InvestigationDetailDTO> {
  const response = await apiClient.get<InvestigationDetailDTO>(
    `/api/investigations/${encodeURIComponent(id)}`,
  )
  return response.data
}

/**
 * Submit a new claim for multi-agent fact-checking.
 */
export async function createInvestigation(
  payload: CreateInvestigationRequest,
): Promise<CreateInvestigationResponse> {
  const response = await apiClient.post<CreateInvestigationResponse>(
    '/api/investigations',
    payload,
  )
  return response.data
}

/**
 * Delete an investigation and its linked evidence/logs.
 */
export async function deleteInvestigation(
  id: string,
): Promise<DeleteInvestigationResponse> {
  const response = await apiClient.delete<DeleteInvestigationResponse>(
    `/api/investigations/${encodeURIComponent(id)}`,
  )
  return response.data
}

/**
 * Check backend health and readiness flags.
 */
export async function getHealth(): Promise<HealthResponse> {
  const response = await apiClient.get<HealthResponse>('/api/health')
  return response.data
}
