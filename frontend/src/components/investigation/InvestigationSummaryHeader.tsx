import { ArrowLeft, Clock, RefreshCw } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { InvestigationDetailDTO } from '../../types/investigation'
import { formatDateTime, formatDurationMs } from '../../utils/format'
import Card from '../common/Card'
import CategoryBadge from '../common/CategoryBadge'
import StatusChip from '../common/StatusChip'

interface InvestigationSummaryHeaderProps {
  investigation: InvestigationDetailDTO
  onRefresh: () => void
  refreshing: boolean
}

export default function InvestigationSummaryHeader({
  investigation,
  onRefresh,
  refreshing,
}: InvestigationSummaryHeaderProps) {
  return (
    <Card>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2.5">
            <Link
              to="/history"
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-cyan-500 dark:text-slate-400"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              History
            </Link>
            <span className="text-slate-400">/</span>
            <span className="font-mono text-xs text-slate-500 dark:text-slate-400">
              {investigation.investigation_id}
            </span>
            <StatusChip status={investigation.status} />
            {(investigation.category || investigation.report?.classification) && (
              <CategoryBadge
                category={
                  investigation.category ||
                  investigation.report?.classification?.category
                }
                confidence={
                  investigation.category_confidence ??
                  investigation.report?.classification?.confidence
                }
              />
            )}
          </div>

          <h2 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
            {investigation.claim}
          </h2>

          {investigation.normalized_claim &&
            investigation.normalized_claim !== investigation.claim && (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Normalized:{' '}
                <span className="italic">{investigation.normalized_claim}</span>
              </p>
            )}

          {(investigation.category_reason ||
            investigation.report?.classification?.reason) && (
            <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 px-3.5 py-2 text-xs text-slate-600 dark:border-slate-800 dark:bg-obsidian-850/60 dark:text-slate-300">
              <span className="font-mono text-[10px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Classification Context:{' '}
              </span>
              {investigation.category_reason ||
                investigation.report?.classification?.reason}
            </div>
          )}

          <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-slate-500 dark:text-slate-400">
            <span>Started: {formatDateTime(investigation.started_at)}</span>
            {investigation.completed_at && (
              <span>Completed: {formatDateTime(investigation.completed_at)}</span>
            )}
            <span className="inline-flex items-center gap-1 font-mono">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              Execution: {formatDurationMs(investigation.duration_ms)}
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={refreshing}
          className="inline-flex shrink-0 items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-100 disabled:opacity-60 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`}
            aria-hidden="true"
          />
          Refresh
        </button>
      </div>
    </Card>
  )
}
