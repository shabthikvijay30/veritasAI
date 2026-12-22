import { ExternalLink, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { InvestigationSummaryDTO } from '../../types/investigation'
import { formatDateTime, formatDurationMs, formatVerdictLabel, verdictToTone } from '../../utils/format'
import Badge from '../common/Badge'
import Card from '../common/Card'
import CategoryBadge from '../common/CategoryBadge'
import EmptyState from '../common/EmptyState'
import StatusChip from '../common/StatusChip'

interface HistoryTableProps {
  items: InvestigationSummaryDTO[]
  deletingId: string | null
  onDelete: (id: string) => void
}

export default function HistoryTable({
  items,
  deletingId,
  onDelete,
}: HistoryTableProps) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No investigations found"
        description="No investigations matched your current search or filter criteria."
        action={
          <Link
            to="/new-investigation"
            className="inline-flex items-center rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
          >
            Start New Investigation
          </Link>
        }
      />
    )
  }

  return (
    <Card padded={false} className="overflow-hidden">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800/80">
          <thead className="bg-slate-50 font-mono text-[11px] uppercase tracking-wider text-slate-500 dark:bg-obsidian-850/90 dark:text-slate-400">
            <tr>
              <th scope="col" className="px-5 py-3.5">
                Claim
              </th>
              <th scope="col" className="px-4 py-3.5">
                Category
              </th>
              <th scope="col" className="px-4 py-3.5">
                Verdict
              </th>
              <th scope="col" className="px-4 py-3.5">
                Status
              </th>
              <th scope="col" className="px-4 py-3.5">
                Date
              </th>
              <th scope="col" className="px-4 py-3.5">
                Duration
              </th>
              <th scope="col" className="px-5 py-3.5 text-right">
                Actions
              </th>
            </tr>
          </thead>

          <tbody className="divide-y divide-slate-200 dark:divide-slate-800/80">
            {items.map((item) => {
              const isDeleting = deletingId === item.investigation_id
              return (
                <tr
                  key={item.investigation_id}
                  className="transition-colors hover:bg-slate-50/80 dark:hover:bg-obsidian-850/50"
                >
                  <td className="max-w-md px-5 py-4">
                    <p className="line-clamp-2 font-medium text-slate-900 dark:text-slate-100">
                      {item.claim}
                    </p>
                    <span className="mt-1 block font-mono text-[11px] text-slate-400">
                      {item.evidence_count} sources
                    </span>
                  </td>

                  <td className="whitespace-nowrap px-4 py-4">
                    <CategoryBadge
                      category={item.category || 'General'}
                    />
                  </td>

                  <td className="whitespace-nowrap px-4 py-4">
                    {item.verdict ? (
                      <Badge tone={verdictToTone(item.verdict)}>
                        {formatVerdictLabel(item.verdict)}
                      </Badge>
                    ) : (
                      <span className="font-mono text-xs text-slate-400">—</span>
                    )}
                  </td>

                  <td className="whitespace-nowrap px-4 py-4">
                    <StatusChip status={item.status} />
                  </td>

                  <td className="whitespace-nowrap px-4 py-4 text-xs text-slate-500 dark:text-slate-400">
                    {formatDateTime(item.started_at)}
                  </td>

                  <td className="whitespace-nowrap px-4 py-4 font-mono text-xs text-slate-500 dark:text-slate-400">
                    {formatDurationMs(item.duration_ms)}
                  </td>

                  <td className="whitespace-nowrap px-5 py-4 text-right">
                    <div className="inline-flex items-center gap-2">
                      <Link
                        to={`/investigation/${item.investigation_id}`}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-semibold text-cyan-700 transition-colors hover:bg-cyan-500/20 dark:text-cyan-300"
                      >
                        <span>Open Report</span>
                        <ExternalLink className="h-3 w-3" aria-hidden="true" />
                      </Link>

                      <button
                        type="button"
                        onClick={() => onDelete(item.investigation_id)}
                        disabled={isDeleting}
                        aria-label={`Delete investigation ${item.claim}`}
                        className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 bg-rose-500/10 px-2.5 py-1.5 text-xs font-semibold text-rose-600 transition-colors hover:bg-rose-500/20 disabled:opacity-50 dark:text-rose-300"
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>{isDeleting ? 'Deleting...' : 'Delete'}</span>
                      </button>
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
