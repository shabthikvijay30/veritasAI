import { useCallback, useEffect, useState } from 'react'
import { getSystemStatus } from '../services/settingsApi'
import type { SystemStatusResponse } from '../types/settings'

export interface UseSystemStatusResult {
  status: SystemStatusResponse | null
  loading: boolean
  lastChecked: string | null
  refreshStatus: () => Promise<void>
}

export function useSystemStatus(): UseSystemStatusResult {
  const [status, setStatus] = useState<SystemStatusResponse | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [lastChecked, setLastChecked] = useState<string | null>(null)

  const refreshStatus = useCallback(async () => {
    setLoading(true)
    try {
      const data = await getSystemStatus()
      setStatus(data)
      setLastChecked(data.server_time || new Date().toISOString())
    } catch {
      // Gracefully keep status null so UI displays Unknown without faking data.
      setStatus(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshStatus()
  }, [refreshStatus])

  return {
    status,
    loading,
    lastChecked,
    refreshStatus,
  }
}
