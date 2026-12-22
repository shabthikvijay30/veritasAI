import { lazy, Suspense, useCallback, useMemo } from 'react'
import {
  Activity,
  CheckCircle2,
  Scale,
  XCircle,
} from 'lucide-react'
import ErrorBanner from '../components/common/ErrorBanner'
import LoadingSpinner from '../components/common/LoadingSpinner'
import MetricCard from '../components/common/MetricCard'
import HeroBanner from '../components/dashboard/HeroBanner'
import LiveSystemStatusCards from '../components/dashboard/LiveSystemStatusCards'
import QuickActions from '../components/dashboard/QuickActions'
import RecentInvestigations from '../components/dashboard/RecentInvestigations'
import { useHistory } from '../hooks/useHistory'
import { useSystemStatus } from '../hooks/useSystemStatus'

const InvestigationTrendChart = lazy(
  () => import('../components/dashboard/InvestigationTrendChart'),
)
const VerdictDistributionChart = lazy(
  () => import('../components/dashboard/VerdictDistributionChart'),
)
const ClaimCategoriesChart = lazy(
  () => import('../components/dashboard/ClaimCategoriesChart'),
)

function ChartFallback() {
  return (
    <div className="flex h-80 items-center justify-center rounded-2xl border border-slate-200/80 bg-white/80 dark:border-slate-800/80 dark:bg-obsidian-900/75">
      <LoadingSpinner label="Loading analytics visualization..." size="sm" />
    </div>
  )
}

export default function Dashboard() {
  const { items, total, loading, error, refresh } = useHistory({ limit: 100 })
  const {
    status: systemStatus,
    loading: statusLoading,
    lastChecked,
    refreshStatus,
  } = useSystemStatus()

  const metrics = useMemo(() => {
    let supported = 0
    let refuted = 0
    let mixed = 0

    for (const item of items) {
      if (item.verdict === 'SUPPORTED') supported += 1
      else if (item.verdict === 'REFUTED') refuted += 1
      else if (item.verdict === 'MIXED') mixed += 1
    }

    return { supported, refuted, mixed }
  }, [items])

  const handleRefreshDashboard = useCallback(() => {
    void Promise.all([refresh(), refreshStatus()])
  }, [refresh, refreshStatus])

  if (loading && items.length === 0) {
    return (
      <LoadingSpinner
        label="Loading VeritasAI Intelligence Command Center..."
        size="lg"
      />
    )
  }

  return (
    <div className="space-y-7">
      {error && (
        <ErrorBanner message={error} onRetry={handleRefreshDashboard} />
      )}

      <HeroBanner status={systemStatus} statusLoading={statusLoading} />

      <LiveSystemStatusCards
        status={systemStatus}
        lastChecked={lastChecked}
        loading={statusLoading}
      />

      <section
        aria-label="Investigation Overview Metrics"
        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
      >
        <MetricCard
          label="Total Investigations"
          value={total}
          icon={Activity}
          accent="cyan"
        />
        <MetricCard
          label="Supported"
          value={metrics.supported}
          icon={CheckCircle2}
          accent="emerald"
        />
        <MetricCard
          label="Refuted"
          value={metrics.refuted}
          icon={XCircle}
          accent="rose"
        />
        <MetricCard
          label="Mixed"
          value={metrics.mixed}
          icon={Scale}
          accent="amber"
        />
      </section>

      <QuickActions
        onRefresh={handleRefreshDashboard}
        refreshing={loading || statusLoading}
      />

      <section
        aria-label="Investigation Analytics Charts"
        className="grid gap-6 lg:grid-cols-2"
      >
        <Suspense fallback={<ChartFallback />}>
          <InvestigationTrendChart items={items} />
        </Suspense>
        <Suspense fallback={<ChartFallback />}>
          <VerdictDistributionChart items={items} />
        </Suspense>
      </section>

      <section aria-label="Claim Categories Analytics">
        <Suspense fallback={<ChartFallback />}>
          <ClaimCategoriesChart items={items} />
        </Suspense>
      </section>

      <RecentInvestigations items={items} />
    </div>
  )
}
