import { beforeEach, describe, expect, it, vi } from 'vitest'
import apiClient from '../services/apiClient'
import {
  createInvestigation,
  deleteInvestigation,
  getHistory,
  getInvestigation,
} from '../services/investigationApi'

vi.mock('../services/apiClient', async () => {
  const actual = await vi.importActual<typeof import('../services/apiClient')>(
    '../services/apiClient',
  )
  return {
    ...actual,
    default: {
      get: vi.fn(),
      post: vi.fn(),
      delete: vi.fn(),
    },
  }
})

const mockedClient = apiClient as unknown as {
  get: ReturnType<typeof vi.fn>
  post: ReturnType<typeof vi.fn>
  delete: ReturnType<typeof vi.fn>
}

describe('investigationApi service layer', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('calls GET /api/investigations with clean query params', async () => {
    mockedClient.get.mockResolvedValueOnce({
      data: { items: [], total: 0, limit: 20, offset: 0 },
    })

    const res = await getHistory({ limit: 20, verdict: 'SUPPORTED', q: '  coffee  ' })
    expect(mockedClient.get).toHaveBeenCalledWith('/api/investigations', {
      params: { limit: 20, verdict: 'SUPPORTED', q: 'coffee' },
    })
    expect(res.total).toBe(0)
  })

  it('calls POST /api/investigations to create a new investigation', async () => {
    mockedClient.post.mockResolvedValueOnce({
      data: {
        investigation_id: '11111111-1111-1111-1111-111111111111',
        status: 'PENDING',
        claim: 'Regular exercise lowers blood pressure.',
        started_at: '2026-12-22T05:00:00Z',
      },
    })

    const res = await createInvestigation({
      claim: 'Regular exercise lowers blood pressure.',
    })
    expect(mockedClient.post).toHaveBeenCalledWith('/api/investigations', {
      claim: 'Regular exercise lowers blood pressure.',
    })
    expect(res.investigation_id).toBe('11111111-1111-1111-1111-111111111111')
  })

  it('calls GET /api/investigations/{id} and DELETE /api/investigations/{id}', async () => {
    mockedClient.get.mockResolvedValueOnce({
      data: { investigation_id: 'abc-123', status: 'COMPLETED', evidence: [], agent_logs: [] },
    })
    const detail = await getInvestigation('abc-123')
    expect(mockedClient.get).toHaveBeenCalledWith('/api/investigations/abc-123')
    expect(detail.status).toBe('COMPLETED')

    mockedClient.delete.mockResolvedValueOnce({
      data: { investigation_id: 'abc-123', deleted: true },
    })
    const deleted = await deleteInvestigation('abc-123')
    expect(mockedClient.delete).toHaveBeenCalledWith('/api/investigations/abc-123')
    expect(deleted.deleted).toBe(true)
  })
})
