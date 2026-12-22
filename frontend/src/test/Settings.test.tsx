import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AppLayout from '../components/layout/AppLayout'
import { ThemeProvider } from '../hooks/useTheme'
import { PREFERENCES_STORAGE_KEY } from '../hooks/useUserSettings'
import Settings from '../pages/Settings'
import * as settingsApi from '../services/settingsApi'

vi.mock('../services/settingsApi', () => ({
  getSystemStatus: vi.fn(),
  runSystemDiagnostics: vi.fn(),
}))

function renderSettings() {
  return render(
    <ThemeProvider>
      <MemoryRouter initialEntries={['/settings']}>
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route path="settings" element={<Settings />} />
          </Route>
        </Routes>
      </MemoryRouter>
    </ThemeProvider>,
  )
}

describe('Settings page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    window.localStorage.clear()
    document.documentElement.classList.remove('dark')

    vi.mocked(settingsApi.getSystemStatus).mockResolvedValue({
      gemini: true,
      tavily: true,
      database: true,
      langgraph: true,
      websocket: true,
      version: '1.0.0',
      environment: 'Development',
      server_time: '2026-12-22T06:00:00+00:00',
    })
  })

  it('switches themes (Light, Dark, System) immediately and persists to localStorage', async () => {
    const user = userEvent.setup()
    renderSettings()

    await screen.findByText('Gemini API')

    await user.click(screen.getByRole('radio', { name: /Light/i }))
    expect(window.localStorage.getItem('veritasai.theme')).toBe('light')
    expect(document.documentElement.classList.contains('dark')).toBe(false)

    await user.click(screen.getByRole('radio', { name: /Dark/i }))
    expect(window.localStorage.getItem('veritasai.theme')).toBe('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)

    await user.click(screen.getByRole('radio', { name: /System/i }))
    expect(window.localStorage.getItem('veritasai.theme')).toBe('system')
  })

  it('persists investigation and evidence preferences in localStorage', async () => {
    const user = userEvent.setup()
    renderSettings()

    await screen.findByText('Maximum Search Results')

    await user.selectOptions(
      screen.getByLabelText('Maximum Search Results'),
      '15',
    )

    const timeoutSlider = screen.getByLabelText('Research Timeout')
    fireEvent.change(timeoutSlider, { target: { value: '45' } })

    const credSlider = screen.getByLabelText('Minimum Credibility Score')
    fireEvent.change(credSlider, { target: { value: '70' } })

    await user.click(
      screen.getByRole('switch', { name: 'Show Duplicate Evidence' }),
    )

    const saved = JSON.parse(
      window.localStorage.getItem(PREFERENCES_STORAGE_KEY) || '{}',
    )
    expect(saved.maxSearchResults).toBe(15)
    expect(saved.researchTimeoutSeconds).toBe(45)
    expect(saved.minCredibilityScore).toBe(70)
    expect(saved.showDuplicateEvidence).toBe(true)
  })

  it('renders AI Services Status cards, About, Environment info, and runs Diagnostics', async () => {
    const user = userEvent.setup()
    vi.mocked(settingsApi.runSystemDiagnostics).mockResolvedValue({
      healthy: true,
      environment: 'Development',
      version: '1.0.0',
      checked_at: '2026-12-22T06:01:00+00:00',
      checks: [
        {
          key: 'gemini',
          label: 'Gemini configured',
          passed: true,
          status_text: '✓ Gemini configured',
          explanation: 'Google Gemini client is configured.',
        },
        {
          key: 'tavily',
          label: 'Tavily configured',
          passed: true,
          status_text: '✓ Tavily configured',
          explanation: 'Tavily Search API credentials passed format validation.',
        },
      ],
    })

    renderSettings()

    expect(await screen.findByText('Gemini API')).toBeInTheDocument()
    expect(screen.getByText('Tavily API')).toBeInTheDocument()
    expect(screen.getAllByText('LangGraph').length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText('SQLite').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('WebSocket')).toBeInTheDocument()

    expect(screen.getByText('VERITASAI')).toBeInTheDocument()
    expect(screen.getByText('Environment Information')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /Run System Check/i }))

    await waitFor(() => {
      expect(settingsApi.runSystemDiagnostics).toHaveBeenCalledTimes(1)
      expect(screen.getByText('✓ Gemini configured')).toBeInTheDocument()
      expect(screen.getByText('✓ Tavily configured')).toBeInTheDocument()
    })
  })
})
