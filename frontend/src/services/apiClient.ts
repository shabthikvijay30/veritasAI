import axios, { AxiosError } from 'axios'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

/**
 * Shared Axios HTTP client configured from VITE_API_BASE_URL.
 */
export const apiClient = axios.create({
  baseURL,
  timeout: 20000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
})

interface BackendErrorEnvelope {
  error?: {
    code?: string
    message?: string
    details?: unknown
  }
}

/**
 * Extract a clean, user-friendly error message from Axios or unknown errors.
 */
export function extractApiErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<BackendErrorEnvelope>
    const backendMessage = axiosErr.response?.data?.error?.message
    if (backendMessage) {
      return backendMessage
    }
    if (axiosErr.code === 'ECONNABORTED') {
      return 'Request timed out while communicating with VeritasAI backend.'
    }
    if (!axiosErr.response) {
      return 'Unable to reach the VeritasAI backend server. Verify the API is running.'
    }
    return `Server returned HTTP ${axiosErr.response.status}.`
  }
  if (err instanceof Error && err.message) {
    return err.message
  }
  return 'An unexpected error occurred.'
}

export default apiClient
