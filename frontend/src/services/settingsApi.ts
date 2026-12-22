import apiClient from './apiClient'
import type {
  DiagnosticsResponse,
  SystemStatusResponse,
} from '../types/settings'

/**
 * Fetch live backend readiness status for AI, search, database, LangGraph, and WebSocket services.
 */
export async function getSystemStatus(): Promise<SystemStatusResponse> {
  const response = await apiClient.get<SystemStatusResponse>(
    '/api/settings/system-status',
  )
  return response.data
}

/**
 * Trigger a safe backend configuration and connectivity diagnostic check.
 */
export async function runSystemDiagnostics(): Promise<DiagnosticsResponse> {
  const response = await apiClient.get<DiagnosticsResponse>(
    '/api/settings/diagnostics',
  )
  return response.data
}
