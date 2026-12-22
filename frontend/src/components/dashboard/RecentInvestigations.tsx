import { ArrowRight, Clock, FileSearch } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { InvestigationSummaryDTO } from '../../types/investigation'
import { formatDateTime, formatDurationMs, formatVerdictLabel, verdictToTone } from '../../utils/format'
import Badge from '../common/Badge'
import Card from '../common/Card'
import EmptyState from '../common/EmptyState'
import SectionHeader from '../common/SectionHeader'
import StatusChip from '../common/StatusChip'

interface RecentInvestigationsProps {
  items: InvestigationSummaryDTO[]
}

export default function RecentInvestigations({
  items,
}: RecentInvestigationsProps) {
  const recent = items.slice(0, 5)

  return (
    <Card>
      <SectionHeader
        title="Recent Investigations"
        subtitle="Latest claims processed by the multi-agent pipeline"
        actions={
          <Link
            to="/history"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-cyan-600 hover:text-cyan-500 dark:text-cyan-400"
          >
            View All
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        }
      />

      <div className="mt-5">
        {recent.length === 0 ? (
          <EmptyState
            title="No investigations yet"
            description="Launch your first multi-agent fact-check to inspect supporting evidence, counterarguments, and verdict reasoning."
            action={
              <Link
                to="/new-investigation"
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 transition-colors hover:bg-emerald-400"
              >
                <FileSearch className="h-4 w-4" aria-hidden="true" />
                Start Investigation
              </Link>
            }
          />
        ) : (
          <div className="divide-y divide-slate-200 dark:divide-slate-800/80">
            {recent.map((item) => (
              <Link
                key={item.investigation_id}
                to={`/investigation/${item.investigation_id}`}
                className="flex flex-col gap-3 py-3.5 transition-colors hover:bg-slate-50 dark:hover:bg-obsidian-850/60 sm:flex-row sm:items-center sm:justify-between sm:rounded-xl sm:px-3"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-slate-900 dark:text-slate-100">
                    {item.claim}
                  </p>
                  <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                    <span>{formatDateTime(item.started_at)}</span>
                    <span className="inline-flex items-center gap-1 font-mono">
                      <Clock className="h-3 w-3" aria-hidden="true" />
                      {formatDurationMs(item.duration_ms)}
                    </span>
                    <span className="font-mono">
                      {item.evidence_count} sources
                    </span>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  <StatusChip status={item.status} />
                  {item.verdict && (
                    <Badge tone={verdictToTone(item.verdict)}>
                      {formatVerdictLabel(item.verdict)}
                    </Badge>
                  )}
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </Card>
  )
}
