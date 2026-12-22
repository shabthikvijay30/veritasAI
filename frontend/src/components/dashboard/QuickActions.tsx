import { ArrowRight, FileSearch, History, RefreshCw } from 'lucide-react'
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
        subtitle="Launch investigations or inspect verified claim intelligence"
      />

      <div className="mt-5 grid gap-4 lg:grid-cols-12">
        <Link
          to="/new-investigation"
          className="group relative flex items-center justify-between gap-4 overflow-hidden rounded-2xl border border-emerald-500/35 bg-gradient-to-br from-emerald-500/15 via-cyan-500/10 to-indigo-500/10 p-5 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-emerald-400/60 hover:shadow-lg hover:shadow-emerald-500/10 lg:col-span-6"
        >
          <div className="flex items-start gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-emerald-500/40 bg-emerald-500/20 text-emerald-500 transition-transform duration-200 group-hover:scale-105 dark:text-emerald-300">
              <FileSearch className="h-6 w-6" aria-hidden="true" />
            </div>
            <div>
              <span className="font-mono text-[10px] font-semibold uppercase tracking-widest text-emerald-600 dark:text-emerald-400">
                Primary Workflow
              </span>
              <h3 className="mt-1 text-base font-semibold text-slate-900 dark:text-white">
                Start New Investigation
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                Launch the 4-agent fact-checking workflow
              </p>
            </div>
          </div>

          <ArrowRight
            className="h-5 w-5 shrink-0 text-emerald-500 transition-transform duration-200 group-hover:translate-x-1 dark:text-emerald-300"
            aria-hidden="true"
          />
        </Link>

        <Link
          to="/history"
          className="group flex items-start gap-3.5 rounded-2xl border border-slate-200/90 bg-slate-50/75 p-5 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-cyan-500/40 hover:shadow-md dark:border-slate-800/80 dark:bg-obsidian-850/70 dark:hover:border-cyan-500/40 lg:col-span-3"
        >
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-cyan-500/30 bg-cyan-500/10 text-cyan-600 dark:text-cyan-300">
            <History className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Investigation History
            </h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Search and inspect past verdicts
            </p>
          </div>
        </Link>

        <button
          type="button"
          onClick={onRefresh}
          disabled={refreshing}
          className="group flex items-start gap-3.5 rounded-2xl border border-slate-200/90 bg-slate-50/75 p-5 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-indigo-500/40 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-800/80 dark:bg-obsidian-850/70 dark:hover:border-indigo-500/40 lg:col-span-3"
        >
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-indigo-500/30 bg-indigo-500/10 text-indigo-600 dark:text-indigo-300">
            <RefreshCw
              className={`h-5 w-5 ${refreshing ? 'animate-spin' : ''}`}
              aria-hidden="true"
            />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Refresh Dashboard
            </h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Sync live metrics &amp; service health
            </p>
          </div>
        </button>
      </div>
    </Card>
  )
}
