import { useState } from 'react'
import { useParams } from 'react-router-dom'
import ErrorBanner from '../components/common/ErrorBanner'
import LoadingSpinner from '../components/common/LoadingSpinner'
import WorkflowArena from '../components/arena/WorkflowArena'
import EvidenceExplorer from '../components/evidence/EvidenceExplorer'
import AnalystObservationsSection from '../components/investigation/AnalystObservationsSection'
import DebateArgumentsSection from '../components/investigation/DebateArgumentsSection'
import InvestigationSummaryHeader from '../components/investigation/InvestigationSummaryHeader'
import LiveAgentMonitor from '../components/monitor/LiveAgentMonitor'
import VerdictPanel from '../components/verdict/VerdictPanel'
import { useInvestigation } from '../hooks/useInvestigation'
import { useInvestigationStream } from '../hooks/useInvestigationStream'

export default function Investigation() {
  const { id } = useParams<{ id: string }>()
  const { data, loading, error, refresh } = useInvestigation(id)
  const [monitorView, setMonitorView] = useState<'arena' | 'classic'>('arena')

  const shouldStream =
    data !== null &&
    (data.status === 'PENDING' || data.status === 'RUNNING')

  const stream = useInvestigationStream(id, {
    enabled: shouldStream,
    initialStatus: data?.status,
    onCompleted: () => {
      void refresh()
    },
  })

  if (loading && !data) {
    return <LoadingSpinner label="Loading investigation report..." size="lg" />
  }

  if (error && !data) {
    return <ErrorBanner message={error} onRetry={() => void refresh()} />
  }

  if (!data) {
    return null
  }

  return (
    <div className="space-y-6">
      {error && <ErrorBanner message={error} onRetry={() => void refresh()} />}

      <InvestigationSummaryHeader
        investigation={data}
        onRefresh={() => void refresh()}
        refreshing={loading}
      />

      <div className="flex items-center justify-between gap-3">
        <div
          role="tablist"
          aria-label="Workflow visualization mode"
          className="inline-flex rounded-xl border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-obsidian-900"
        >
          <button
            type="button"
            role="tab"
            aria-selected={monitorView === 'arena'}
            onClick={() => setMonitorView('arena')}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
              monitorView === 'arena'
                ? 'bg-cyan-500/15 text-cyan-700 dark:text-cyan-300'
                : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
            }`}
          >
            3D Workflow Arena
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={monitorView === 'classic'}
            onClick={() => setMonitorView('classic')}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
              monitorView === 'classic'
                ? 'bg-cyan-500/15 text-cyan-700 dark:text-cyan-300'
                : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
            }`}
          >
            Classic Monitor
          </button>
        </div>
      </div>

      {monitorView === 'arena' ? (
        <WorkflowArena investigation={data} stream={stream} />
      ) : (
        (shouldStream || stream.activityFeed.length > 0) && (
          <LiveAgentMonitor stream={stream} />
        )
      )}

      {data.status === 'FAILED' && data.error_message && (
        <ErrorBanner
          message={`Investigation failed: ${data.error_message}`}
          onRetry={() => void refresh()}
        />
      )}

      <VerdictPanel investigation={data} />

      <DebateArgumentsSection
        supportResearch={data.report?.support_research ?? null}
        oppositionResearch={data.report?.opposition_research ?? null}
      />

      <AnalystObservationsSection
        report={data.report?.analyst_report ?? null}
      />

      <EvidenceExplorer
        evidence={data.evidence}
        category={
          data.category || data.report?.classification?.category || null
        }
      />
    </div>
  )
}
