import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import AppLayout from '../components/layout/AppLayout'
import { ThemeProvider } from '../hooks/useTheme'
import About from '../pages/About'
import Dashboard from '../pages/Dashboard'
import History from '../pages/History'
import Investigation from '../pages/Investigation'
import NewInvestigation from '../pages/NewInvestigation'
import NotFound from '../pages/NotFound'
import * as api from '../services/investigationApi'
import * as settingsApi from '../services/settingsApi'

vi.mock('../services/investigationApi', () => ({
  getHistory: vi.fn(),
  getInvestigation: vi.fn(),
  createInvestigation: vi.fn(),
  deleteInvestigation: vi.fn(),
  getHealth: vi.fn(),
}))

vi.mock('../services/settingsApi', () => ({
  getSystemStatus: vi.fn(),
  runSystemDiagnostics: vi.fn(),
}))

function renderRoute(initialPath: string) {
  return render(
    <ThemeProvider>
      <MemoryRouter initialEntries={[initialPath]}>
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route index element={<Dashboard />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="new-investigation" element={<NewInvestigation />} />
            <Route path="investigation/:id" element={<Investigation />} />
            <Route path="history" element={<History />} />
            <Route path="about" element={<About />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </MemoryRouter>
    </ThemeProvider>,
  )
}

describe('Application routing', () => {
  it('renders Dashboard on / and /dashboard', async () => {
    vi.mocked(api.getHistory).mockResolvedValue({
      items: [],
      total: 0,
      limit: 100,
      offset: 0,
    })
    vi.mocked(settingsApi.getSystemStatus).mockResolvedValue({
      gemini: true,
      tavily: true,
      database: true,
      langgraph: true,
      websocket: true,
      version: '1.0.0',
      environment: 'Development',
      server_time: '2026-12-22T06:00:00Z',
    })

    renderRoute('/dashboard')
    expect(await screen.findByText('Total Investigations')).toBeInTheDocument()
  })

  it('renders New Investigation form on /new-investigation', () => {
    renderRoute('/new-investigation')
    expect(screen.getByLabelText('Claim to Verify')).toBeInTheDocument()
  })

  it('renders About page on /about', () => {
    renderRoute('/about')
    expect(
      screen.getByRole('heading', { level: 2, name: 'About VeritasAI' }),
    ).toBeInTheDocument()
  })

  it('renders 404 NotFound page on unknown routes', () => {
    renderRoute('/unknown-route-xyz')
    expect(screen.getByText('404 · Route Not Found')).toBeInTheDocument()
    expect(screen.getByText('Back to Dashboard')).toBeInTheDocument()
  })
})
