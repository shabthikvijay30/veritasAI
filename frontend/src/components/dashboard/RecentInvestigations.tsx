import {
  ArrowRight,
  CheckCircle2,
  Clock,
  FileSearch,
  Loader2,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import type { InvestigationSummaryDTO } from '../../types/investigation'
import {
  formatConfidencePercent,
  formatDateTime,
  formatDurationMs,
  formatVerdictLabel,
  verdictToTone,
} from '../../utils/format'
import Badge from '../common/Badge'
import Card from '../common/Card'
import CategoryBadge from '../common/CategoryBadge'
import EmptyState from '../common/EmptyState'
import SectionHeader from '../common/SectionHeader'

interface RecentInvestigationsProps {
  items: InvestigationSummaryDTO[]
}

function StatusIcon({ status }: { status: string }) {
  const normalized = status.toUpperCase()
  if (normalized === 'COMPLETED') {
    return (
      <CheckCircle2
        className="h-4 w-4 shrink-0 text-emerald-400"
        aria-label="Completed"
      />
    )
  }
  if (normalized === 'RUNNING') {
    return (
      <Loader2
        className="h-4 w-4 shrink-0 animate-spin text-cyan-400"
        aria-label="Running"
      />
    )
  }
  if (normalized === 'FAILED') {
    return (
      <XCircle
        className="h-4 w-4 shrink-0 text-rose-400"
        aria-label="Failed"
      />
    )
  }
  return (
    <Clock
      className="h-4 w-4 shrink-0 text-amber-400"
      aria-label={normalized}
    />
  )
}

export default function RecentInvestigations({
  items,
}: RecentInvestigationsProps) {
  const recent = items.slice(0, 5)

  return (
    <Card>
      <SectionHeader
        title="Recent Intelligence Activity"
        subtitle="Five most recent multi-agent claim verifications"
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
            title="No investigations yet."
            description="Start your first investigation to see live AI research, debate, and verdict generation."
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
          <div className="space-y-2.5">
            {recent.map((item) => (
              <Link
                key={item.investigation_id}
                to={`/investigation/${item.investigation_id}`}
                className="group flex flex-col gap-3 rounded-xl border border-slate-200/80 bg-slate-50/60 px-4 py-3.5 transition-all duration-150 hover:border-cyan-500/40 hover:bg-white dark:border-slate-800/80 dark:bg-obsidian-850/50 dark:hover:border-cyan-500/40 dark:hover:bg-obsidian-850 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="flex min-w-0 flex-1 items-start gap-3">
                  <div className="mt-0.5">
                    <StatusIcon status={item.status} />
                  </div>

                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-semibold text-slate-900 transition-colors group-hover:text-cyan-600 dark:text-slate-100 dark:group-hover:text-cyan-300">
                      {item.claim}
                    </p>
                    <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
                      <span>{formatDateTime(item.started_at)}</span>
                      <span className="inline-flex items-center gap-1 font-mono">
                        <Clock className="h-3 w-3" aria-hidden="true" />
                        {formatDurationMs(item.duration_ms)}
                      </span>
                      <span className="inline-flex items-center gap-1 font-mono text-emerald-600 dark:text-emerald-400">
                        <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                        {formatConfidencePercent(item.confidence)} confidence
                      </span>
                      <span className="font-mono text-cyan-600 dark:text-cyan-400">
                        {item.evidence_count} sources found
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-2.5 self-end sm:self-center">
                  {item.category && (
                    <CategoryBadge category={item.category} />
                  )}
                  {item.verdict ? (
                    <Badge tone={verdictToTone(item.verdict)}>
                      {formatVerdictLabel(item.verdict)}
                    </Badge>
                  ) : (
                    <Badge tone="slate">{item.status}</Badge>
                  )}
                  <ArrowRight
                    className="h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-cyan-400"
                    aria-hidden="true"
                  />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </Card>
  )
}
