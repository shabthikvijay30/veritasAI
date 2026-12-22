import { useParams } from 'react-router-dom'
import ErrorBanner from '../components/common/ErrorBanner'
import LoadingSpinner from '../components/common/LoadingSpinner'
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

      {(shouldStream || stream.activityFeed.length > 0) && (
        <LiveAgentMonitor stream={stream} />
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

      <EvidenceExplorer evidence={data.evidence} />
    </div>
  )
}
