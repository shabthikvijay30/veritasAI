import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AppLayout from '../components/layout/AppLayout'
import { ThemeProvider } from '../hooks/useTheme'
import Investigation from '../pages/Investigation'
import NewInvestigation from '../pages/NewInvestigation'
import * as api from '../services/investigationApi'

vi.mock('../services/investigationApi', () => ({
  getHistory: vi.fn(),
  getInvestigation: vi.fn(),
  createInvestigation: vi.fn(),
  deleteInvestigation: vi.fn(),
  getHealth: vi.fn(),
}))

describe('NewInvestigation form & validation', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  function setup() {
    return render(
      <ThemeProvider>
        <MemoryRouter initialEntries={['/new-investigation']}>
          <Routes>
            <Route path="/" element={<AppLayout />}>
              <Route path="new-investigation" element={<NewInvestigation />} />
              <Route path="investigation/:id" element={<Investigation />} />
            </Route>
          </Routes>
        </MemoryRouter>
      </ThemeProvider>,
    )
  }

  it('updates character counter and blocks short or empty claims', async () => {
    const user = userEvent.setup()
    setup()

    const submitBtn = screen.getByRole('button', { name: /Start Investigation/i })
    await user.click(submitBtn)
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Please enter a claim to investigate.',
    )

    const textarea = screen.getByLabelText('Claim to Verify')
    await user.type(textarea, 'Too short')
    expect(screen.getByText('9 / 600')).toBeInTheDocument()

    await user.click(submitBtn)
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Claim must be at least 10 characters',
    )
    expect(api.createInvestigation).not.toHaveBeenCalled()
  })

  it('submits valid claim, shows loading state, and navigates to /investigation/:id', async () => {
    const user = userEvent.setup()
    let resolveCreate!: (val: {
      investigation_id: string
      status: string
      claim: string
      started_at: string
    }) => void
    vi.mocked(api.createInvestigation).mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveCreate = resolve
        }),
    )
    vi.mocked(api.getInvestigation).mockResolvedValue({
      investigation_id: '22222222-2222-2222-2222-222222222222',
      claim: 'Regular aerobic exercise lowers resting blood pressure.',
      normalized_claim: 'Regular aerobic exercise lowers resting blood pressure.',
      status: 'COMPLETED',
      verdict: 'SUPPORTED',
      confidence: 0.9,
      summary: 'Supported by peer-reviewed trials.',
      started_at: '2026-12-22T05:00:00Z',
      completed_at: '2026-12-22T05:00:04Z',
      duration_ms: 4000,
      error_message: null,
      evidence: [],
      agent_logs: [],
      report: null,
    })

    setup()
    const textarea = screen.getByLabelText('Claim to Verify')
    await user.type(
      textarea,
      'Regular aerobic exercise lowers resting blood pressure.',
    )

    const submitBtn = screen.getByRole('button', { name: /Start Investigation/i })
    await user.click(submitBtn)

    expect(screen.getByText('Starting Investigation...')).toBeInTheDocument()

    resolveCreate({
      investigation_id: '22222222-2222-2222-2222-222222222222',
      status: 'PENDING',
      claim: 'Regular aerobic exercise lowers resting blood pressure.',
      started_at: '2026-12-22T05:00:00Z',
    })

    await waitFor(() => {
      expect(
        screen.getByText('Supported by peer-reviewed trials.'),
      ).toBeInTheDocument()
    })
  })
})
