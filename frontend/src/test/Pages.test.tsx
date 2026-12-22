import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AppLayout from '../components/layout/AppLayout'
import { ThemeProvider } from '../hooks/useTheme'
import Dashboard from '../pages/Dashboard'
import History from '../pages/History'
import Investigation from '../pages/Investigation'
import * as api from '../services/investigationApi'
import * as settingsApi from '../services/settingsApi'
import type {
  InvestigationDetailDTO,
  InvestigationSummaryDTO,
} from '../types/investigation'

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

const SAMPLE_ITEMS: InvestigationSummaryDTO[] = [
  {
    investigation_id: 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    claim: 'Regular exercise lowers blood pressure.',
    normalized_claim: 'Regular exercise lowers blood pressure.',
    status: 'COMPLETED',
    verdict: 'SUPPORTED',
    confidence: 0.91,
    summary: 'Supported by RCTs.',
    started_at: '2026-12-22T04:00:00Z',
    completed_at: '2026-12-22T04:00:05Z',
    duration_ms: 5000,
    evidence_count: 2,
  },
  {
    investigation_id: 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
    claim: '5G towers spread biological viruses.',
    normalized_claim: '5G towers spread biological viruses.',
    status: 'COMPLETED',
    verdict: 'REFUTED',
    confidence: 0.95,
    summary: 'Refuted by WHO.',
    started_at: '2026-12-21T04:00:00Z',
    completed_at: '2026-12-21T04:00:04Z',
    duration_ms: 4000,
    evidence_count: 1,
  },
]

const SAMPLE_DETAIL: InvestigationDetailDTO = {
  investigation_id: 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
  claim: 'Regular exercise lowers blood pressure.',
  normalized_claim: 'Regular exercise lowers blood pressure.',
  status: 'COMPLETED',
  verdict: 'SUPPORTED',
  confidence: 0.91,
  summary: 'Consistent peer-reviewed evidence supports this claim.',
  started_at: '2026-12-22T04:00:00Z',
  completed_at: '2026-12-22T04:00:05Z',
  duration_ms: 5000,
  error_message: null,
  evidence: [
    {
      id: 1,
      investigation_id: 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
      evidence_id: 'EVID-001',
      stance: 'SUPPORTING',
      title: 'Nature Cardiovascular Trial',
      url: 'https://nature.com/trial-1',
      canonical_url: 'https://nature.com/trial-1',
      publisher: 'Nature',
      publication_date: '2026-06-01',
      retrieved_date: '2026-12-22T04:00:02Z',
      source_type: 'Peer-reviewed',
      credibility_level: 'HIGH',
      credibility_score: 94,
      summary: 'Aerobic exercise significantly lowered resting systolic pressure.',
      is_duplicate: false,
      duplicate_of: null,
    },
    {
      id: 2,
      investigation_id: 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
      evidence_id: 'EVID-002',
      stance: 'OPPOSING',
      title: 'Editorial Caveat Note',
      url: 'https://reuters.com/caveat-2',
      canonical_url: 'https://reuters.com/caveat-2',
      publisher: 'Reuters',
      publication_date: '2026-07-01',
      retrieved_date: '2026-12-22T04:00:02Z',
      source_type: 'News',
      credibility_level: 'HIGH',
      credibility_score: 82,
      summary: 'Magnitude of effect varies across baseline hypertension groups.',
      is_duplicate: false,
      duplicate_of: null,
    },
  ],
  agent_logs: [],
  report: {
    support_research: {
      agent_role: 'PRO_RESEARCHER',
      stance: 'SUPPORTING',
      supporting_arguments: [
        {
          argument_id: 'PRO-01',
          agent_role: 'PRO_RESEARCHER',
          stance: 'SUPPORTING',
          claim_text: 'Aerobic activity lowers systolic pressure.',
          reasoning: 'Directly measured in Nature trial.',
          evidence_references: [
            {
              evidence_id: 'EVID-001',
              relevance_explanation: 'Primary RCT',
              source_url: 'https://nature.com/trial-1',
            },
          ],
          limitations: null,
          target_argument_id: null,
        },
      ],
      opposing_arguments: [],
      evidence_ids: ['EVID-001'],
      findings_summary: 'Strong supporting clinical trial evidence.',
      limitations: [],
      confidence: 0.9,
      confidence_level: 'HIGH',
      insufficient_evidence: false,
      queries_used: ['exercise blood pressure'],
      duplicate_count: 0,
    },
    opposition_research: {
      agent_role: 'CON_RESEARCHER',
      stance: 'OPPOSING',
      supporting_arguments: [],
      opposing_arguments: [],
      evidence_ids: ['EVID-002'],
      findings_summary: 'Only minor effect-size variation noted.',
      limitations: [],
      confidence: 0.2,
      confidence_level: 'LOW',
      insufficient_evidence: false,
      queries_used: ['exercise blood pressure caveats'],
      duplicate_count: 0,
    },
    analyst_report: {
      overall_assessment: 'High-quality peer-reviewed consensus.',
      source_quality_summary: 'Tier 1 and Tier 2 sources.',
      source_audits: [],
      duplicate_evidence_ids: [],
      duplicate_domains: {},
      outdated_evidence_ids: [],
      weak_evidence_ids: [],
      logical_fallacies: [],
      unsupported_conclusions: [],
      citation_mismatches: [],
      uncertainty_notes: ['Baseline population differences apply.'],
      asymmetry_assessment: 'Supporting evidence is substantially stronger.',
      needs_followup_research: false,
      followup_queries: [],
      limitations: [],
    },
    judge_result: {
      verdict: 'SUPPORTED',
      summary: 'Consistent peer-reviewed evidence supports this claim.',
      reasoning: 'Clinical trial evidence outweighs minor baseline caveats.',
      confidence: 0.91,
      confidence_level: 'HIGH',
      limitations: ['Individual medical conditions may vary.'],
      evidence_references: [
        {
          evidence_id: 'EVID-001',
          relevance_explanation: 'Primary RCT',
          source_url: 'https://nature.com/trial-1',
        },
      ],
      supporting_evidence_ids: ['EVID-001'],
      opposing_evidence_ids: ['EVID-002'],
      decisive_factors: ['Peer-reviewed Nature RCT.'],
      override_applied: false,
      override_reason: null,
    },
    errors: [],
    metadata: {
      duration_ms: 5000,
      follow_up_max_rounds: 1,
      node_retry_limit: 1,
      total_sources_raw: 2,
      total_sources_unique: 2,
      duplicate_count: 0,
      pro_duration_ms: 2100,
      con_duration_ms: 1900,
      targeted_queries_run: [],
      judge_override_applied: false,
      model_name: 'gemini-2.5-flash',
    },
  },
}

function openRoute(path: string) {
  return render(
    <ThemeProvider>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="investigation/:id" element={<Investigation />} />
            <Route path="history" element={<History />} />
          </Route>
        </Routes>
      </MemoryRouter>
    </ThemeProvider>,
  )
}

describe('Dashboard, Investigation, and History rendering', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders Command Center hero, live status cards, quick actions, charts, and recent activity', async () => {
    const user = userEvent.setup()
    vi.mocked(api.getHistory).mockResolvedValue({
      items: SAMPLE_ITEMS,
      total: 2,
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

    openRoute('/dashboard')
    expect(
      await screen.findByText('All Systems Operational'),
    ).toBeInTheDocument()
    expect(screen.getByText('4/4')).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { level: 3, name: 'Reasoning & Verdict Engine' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { level: 3, name: 'Live Web Evidence Index' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Start New Investigation')).toBeInTheDocument()
    expect(screen.getByText('Recent Intelligence Activity')).toBeInTheDocument()
    expect(await screen.findByText('Verdict Distribution')).toBeInTheDocument()
    expect(screen.getByText('Investigations Over Time')).toBeInTheDocument()
    expect(screen.getByText('2 total')).toBeInTheDocument()
    expect(screen.getAllByText('50%').length).toBeGreaterThanOrEqual(2)

    await user.click(screen.getByRole('button', { name: 'Hourly' }))
    expect(
      screen.getByText('Hourly volume & cumulative trend'),
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: '7 Days' }))
    expect(
      screen.getByText('7-day volume & cumulative trend'),
    ).toBeInTheDocument()
  })

  it('gracefully shows Unknown status and empty state when history & status API fail', async () => {
    vi.mocked(api.getHistory).mockResolvedValue({
      items: [],
      total: 0,
      limit: 100,
      offset: 0,
    })
    vi.mocked(settingsApi.getSystemStatus).mockRejectedValue(
      new Error('Status unavailable'),
    )

    openRoute('/dashboard')
    expect(await screen.findByText('No investigations yet.')).toBeInTheDocument()
    expect(screen.getByText('Status Unknown')).toBeInTheDocument()
    expect(screen.getAllByText('Unknown').length).toBeGreaterThanOrEqual(4)
  })

  it('renders full Investigation Report, Analyst observations, and filters Evidence Explorer', async () => {
    const user = userEvent.setup()
    vi.mocked(api.getInvestigation).mockResolvedValue(SAMPLE_DETAIL)

    openRoute('/investigation/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa')

    expect(
      await screen.findByText('Consistent peer-reviewed evidence supports this claim.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Aerobic activity lowers systolic pressure.')).toBeInTheDocument()
    expect(screen.getByText('High-quality peer-reviewed consensus.')).toBeInTheDocument()
    expect(screen.getByText('Nature Cardiovascular Trial')).toBeInTheDocument()
    expect(screen.getByText('Editorial Caveat Note')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'OPPOSING' }))
    expect(screen.queryByText('Nature Cardiovascular Trial')).not.toBeInTheDocument()
    expect(screen.getByText('Editorial Caveat Note')).toBeInTheDocument()
  })

  it('renders History table, handles delete, and retries on API error', async () => {
    const user = userEvent.setup()
    vi.mocked(api.getHistory)
      .mockRejectedValueOnce(new Error('Network offline'))
      .mockResolvedValue({
        items: SAMPLE_ITEMS,
        total: 2,
        limit: 50,
        offset: 0,
      })
    vi.mocked(api.deleteInvestigation).mockResolvedValue({
      investigation_id: 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
      deleted: true,
    })

    openRoute('/history')

    expect(await screen.findByText('Network offline')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Retry' }))

    expect(
      await screen.findByText('Regular exercise lowers blood pressure.'),
    ).toBeInTheDocument()

    await user.click(
      screen.getByRole('button', {
        name: 'Delete investigation Regular exercise lowers blood pressure.',
      }),
    )

    await waitFor(() => {
      expect(api.deleteInvestigation).toHaveBeenCalledWith(
        'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
      )
      expect(
        screen.queryByText('Regular exercise lowers blood pressure.'),
      ).not.toBeInTheDocument()
    })
  })

  it('blocks unsafe non-http evidence URLs and provides export/copy controls', async () => {
    vi.mocked(api.getInvestigation).mockResolvedValue({
      ...SAMPLE_DETAIL,
      evidence: [
        {
          ...SAMPLE_DETAIL.evidence[0],
          url: 'javascript:alert(1)',
          canonical_url: 'javascript:alert(1)',
        },
      ],
    })

    openRoute('/investigation/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa')

    expect(
      await screen.findByText('Source URL unavailable'),
    ).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Open Source/i })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Copy/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Export \.md/i })).toBeInTheDocument()
  })
})
