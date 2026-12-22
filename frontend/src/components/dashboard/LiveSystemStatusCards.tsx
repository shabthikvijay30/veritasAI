import { Brain, Database, Search, Workflow } from 'lucide-react'
import type { SystemStatusResponse } from '../../types/settings'
import { formatDateTime } from '../../utils/format'
import Badge from '../common/Badge'

interface LiveSystemStatusCardsProps {
  status: SystemStatusResponse | null
  lastChecked: string | null
  loading: boolean
}

export default function LiveSystemStatusCards({
  status,
  lastChecked,
  loading,
}: LiveSystemStatusCardsProps) {
  const checkedText = loading && !lastChecked
    ? 'Checking...'
    : lastChecked
      ? formatDateTime(lastChecked)
      : 'Unavailable'

  const cards = [
    {
      name: 'Reasoning & Verdict Engine',
      description: 'Claim classification, synthesis & calibrated verdicts',
      icon: Brain,
      state:
        status === null ? 'unknown' : status.gemini ? 'active' : 'offline',
      label:
        status === null
          ? 'Unknown'
          : status.gemini
            ? 'Connected'
            : 'Disconnected',
      accentClass:
        'border-emerald-500/30 bg-emerald-500/10 text-emerald-500 dark:text-emerald-400',
    },
    {
      name: 'Live Web Evidence Index',
      description: 'Real-time source retrieval & URL deduplication',
      icon: Search,
      state:
        status === null ? 'unknown' : status.tavily ? 'active' : 'offline',
      label:
        status === null
          ? 'Unknown'
          : status.tavily
            ? 'Connected'
            : 'Disconnected',
      accentClass:
        'border-cyan-500/30 bg-cyan-500/10 text-cyan-600 dark:text-cyan-400',
    },
    {
      name: 'Multi-Agent Verification Pipeline',
      description: 'Parallel PRO/CON debate, audit & judge routing',
      icon: Workflow,
      state:
        status === null ? 'unknown' : status.langgraph ? 'active' : 'offline',
      label:
        status === null
          ? 'Unknown'
          : status.langgraph
            ? 'Ready'
            : 'Unavailable',
      accentClass:
        'border-indigo-500/30 bg-indigo-500/10 text-indigo-600 dark:text-indigo-400',
    },
    {
      name: 'Case Archive & Evidence Ledger',
      description: 'Persistent investigation history & source citations',
      icon: Database,
      state:
        status === null ? 'unknown' : status.database ? 'active' : 'offline',
      label:
        status === null
          ? 'Unknown'
          : status.database
            ? 'Healthy'
            : 'Disconnected',
      accentClass:
        'border-slate-500/30 bg-slate-500/10 text-slate-600 dark:text-slate-300',
    },
  ] as const

  return (
    <section
      aria-label="Live System Status"
      className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
    >
      {cards.map(({ name, description, icon: Icon, state, label, accentClass }) => {
        const isActive = state === 'active'
        const badgeTone =
          state === 'active'
            ? 'emerald'
            : state === 'offline'
              ? 'rose'
              : 'slate'

        return (
          <div
            key={name}
            className={`group rounded-2xl border bg-white/90 p-4 backdrop-blur-md transition-all duration-200 hover:-translate-y-0.5 dark:bg-obsidian-900/75 ${
              isActive
                ? 'border-emerald-500/25 shadow-sm shadow-emerald-500/5 hover:border-emerald-500/45 hover:shadow-md hover:shadow-emerald-500/10 dark:border-emerald-500/20 dark:hover:border-emerald-500/40'
                : 'border-slate-200/90 hover:border-slate-300 dark:border-slate-800/80 dark:hover:border-slate-700'
            }`}
          >
            <div className="flex items-start justify-between gap-3">
              <div
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border ${accentClass}`}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
              </div>

              <Badge tone={badgeTone}>
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    state === 'active'
                      ? 'bg-emerald-400'
                      : state === 'offline'
                        ? 'bg-rose-400'
                        : 'bg-slate-400'
                  }`}
                />
                {label}
              </Badge>
            </div>

            <div className="mt-3">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                {name}
              </h3>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                {description}
              </p>
            </div>

            <p className="mt-3 border-t border-slate-200/80 pt-2.5 font-mono text-[10px] text-slate-400 dark:border-slate-800/80 dark:text-slate-500">
              Checked: {checkedText}
            </p>
          </div>
        )
      })}
    </section>
  )
}
