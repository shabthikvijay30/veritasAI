import { FileSearch, History, RefreshCw } from 'lucide-react'
import { Link } from 'react-router-dom'
import Card from '../common/Card'
import SectionHeader from '../common/SectionHeader'

interface QuickActionsProps {
  onRefresh: () => void
  refreshing: boolean
}

export default function QuickActions({
  onRefresh,
  refreshing,
}: QuickActionsProps) {
  return (
    <Card>
      <SectionHeader
        title="Quick Actions"
        subtitle="Common intelligence operations"
      />

      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        <Link
          to="/new-investigation"
          className="flex items-center gap-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5 text-left transition-colors hover:bg-emerald-500/20"
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-emerald-500/20 text-emerald-500 dark:text-emerald-300">
            <FileSearch className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Investigate Claim
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Run 4-agent verification
            </p>
          </div>
        </Link>

        <Link
          to="/history"
          className="flex items-center gap-3 rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3.5 text-left transition-colors hover:bg-cyan-500/20"
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-cyan-500/20 text-cyan-600 dark:text-cyan-300">
            <History className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Browse Archive
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Filter past verdicts
            </p>
          </div>
        </Link>

        <button
          type="button"
          onClick={onRefresh}
          disabled={refreshing}
          className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left transition-colors hover:border-slate-300 hover:bg-slate-100 disabled:opacity-60 dark:border-slate-800 dark:bg-obsidian-850 dark:hover:border-slate-700"
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-200/70 text-slate-600 dark:bg-slate-800 dark:text-slate-300">
            <RefreshCw
              className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`}
              aria-hidden="true"
            />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Refresh Metrics
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Sync latest REST state
            </p>
          </div>
        </button>
      </div>
    </Card>
  )
}
