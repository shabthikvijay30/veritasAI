import {
  Activity,
  CheckCircle2,
  HelpCircle,
  Scale,
  XCircle,
} from 'lucide-react'
import MetricCard from '../components/common/MetricCard'
import LoadingSpinner from '../components/common/LoadingSpinner'
import ErrorBanner from '../components/common/ErrorBanner'
import InvestigationTrendChart from '../components/dashboard/InvestigationTrendChart'
import QuickActions from '../components/dashboard/QuickActions'
import RecentInvestigations from '../components/dashboard/RecentInvestigations'
import VerdictDistributionChart from '../components/dashboard/VerdictDistributionChart'
import { useHistory } from '../hooks/useHistory'

export default function Dashboard() {
  const { items, total, loading, error, refresh } = useHistory({ limit: 100 })

  const supportedCount = items.filter((i) => i.verdict === 'SUPPORTED').length
  const refutedCount = items.filter((i) => i.verdict === 'REFUTED').length
  const mixedCount = items.filter((i) => i.verdict === 'MIXED').length
  const insufficientCount = items.filter(
    (i) => i.verdict === 'INSUFFICIENT_EVIDENCE',
  ).length

  if (loading && items.length === 0) {
    return <LoadingSpinner label="Loading VeritasAI dashboard metrics..." size="lg" />
  }

  return (
    <div className="space-y-6">
      {error && <ErrorBanner message={error} onRetry={() => void refresh()} />}

      <section
        aria-label="Investigation Overview Metrics"
        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5"
      >
        <MetricCard
          label="Total Investigations"
          value={total}
          icon={Activity}
          accent="cyan"
        />
        <MetricCard
          label="Supported"
          value={supportedCount}
          icon={CheckCircle2}
          accent="emerald"
        />
        <MetricCard
          label="Refuted"
          value={refutedCount}
          icon={XCircle}
          accent="rose"
        />
        <MetricCard
          label="Mixed"
          value={mixedCount}
          icon={Scale}
          accent="amber"
        />
        <MetricCard
          label="Insufficient Evidence"
          value={insufficientCount}
          icon={HelpCircle}
          accent="violet"
        />
      </section>

      <QuickActions onRefresh={() => void refresh()} refreshing={loading} />

      <section
        aria-label="Investigation Analytics Charts"
        className="grid gap-5 lg:grid-cols-2"
      >
        <InvestigationTrendChart items={items} />
        <VerdictDistributionChart items={items} />
      </section>

      <RecentInvestigations items={items} />
    </div>
  )
}
