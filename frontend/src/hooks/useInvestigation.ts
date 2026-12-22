import { useCallback, useEffect, useState } from 'react'
import { extractApiErrorMessage } from '../services/apiClient'
import { getInvestigation } from '../services/investigationApi'
import type { InvestigationDetailDTO } from '../types/investigation'

export interface UseInvestigationResult {
  data: InvestigationDetailDTO | null
  loading: boolean
  error: string | null
  refresh: () => Promise<void>
}

export function useInvestigation(id: string | undefined): UseInvestigationResult {
  const [data, setData] = useState<InvestigationDetailDTO | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    if (!id) {
      setError('Investigation ID is missing.')
      setLoading(false)
      return
    }
    setLoading(true)
    setError(null)
    try {
      const result = await getInvestigation(id)
      setData(result)
    } catch (err) {
      setError(extractApiErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    void refresh()
  }, [refresh])

  return { data, loading, error, refresh }
}
