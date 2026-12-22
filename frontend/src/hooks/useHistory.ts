import { useCallback, useEffect, useState } from 'react'
import { extractApiErrorMessage } from '../services/apiClient'
import {
  deleteInvestigation,
  getHistory,
  type HistoryQueryParams,
} from '../services/investigationApi'
import type { InvestigationSummaryDTO } from '../types/investigation'

export interface UseHistoryResult {
  items: InvestigationSummaryDTO[]
  total: number
  loading: boolean
  error: string | null
  deletingId: string | null
  refresh: () => Promise<void>
  remove: (id: string) => Promise<boolean>
}

export function useHistory(params: HistoryQueryParams = {}): UseHistoryResult {
  const [items, setItems] = useState<InvestigationSummaryDTO[]>([])
  const [total, setTotal] = useState<number>(0)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<string | null>(null)

  const { limit = 50, offset = 0, status, verdict, category, q } = params

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await getHistory({ limit, offset, status, verdict, category, q })
      setItems(data.items)
      setTotal(data.total)
    } catch (err) {
      setError(extractApiErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [limit, offset, status, verdict, category, q])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const remove = useCallback(async (id: string): Promise<boolean> => {
    setDeletingId(id)
    setError(null)
    try {
      await deleteInvestigation(id)
      setItems((prev) => prev.filter((item) => item.investigation_id !== id))
      setTotal((prev) => Math.max(0, prev - 1))
      return true
    } catch (err) {
      setError(extractApiErrorMessage(err))
      return false
    } finally {
      setDeletingId(null)
    }
  }, [])

  return {
    items,
    total,
    loading,
    error,
    deletingId,
    refresh,
    remove,
  }
}
