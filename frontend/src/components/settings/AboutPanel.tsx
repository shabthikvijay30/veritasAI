import { Info, Server } from 'lucide-react'
import type { SystemStatusResponse } from '../../types/settings'
import { formatDateTime } from '../../utils/format'
import SettingCard from './SettingCard'

interface AboutPanelProps {
  status: SystemStatusResponse | null
}

const ABOUT_ROWS = [
  { label: 'Project', value: 'VERITASAI' },
  { label: 'Version', value: '1.0' },
  { label: 'Framework', value: 'FastAPI' },
  { label: 'Frontend', value: 'React' },
  { label: 'Workflow', value: 'LangGraph' },
  { label: 'LLM', value: 'Google Gemini' },
  { label: 'Search', value: 'Tavily' },
  { label: 'Database', value: 'SQLite' },
] as const

export default function AboutPanel({ status }: AboutPanelProps) {
  const envRows = [
    { label: 'Environment', value: status?.environment ?? 'Development' },
    { label: 'Backend Version', value: status?.version ?? '1.0.0' },
    { label: 'Frontend Version', value: '1.0.0' },
    {
      label: 'Current Time',
      value: status?.server_time
        ? formatDateTime(status.server_time)
        : formatDateTime(new Date().toISOString()),
    },
  ]

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <SettingCard
        title="About"
        subtitle="Platform stack and multi-agent architecture summary"
        icon={Info}
      >
        <dl className="grid grid-cols-2 gap-3">
          {ABOUT_ROWS.map((row) => (
            <div
              key={row.label}
              className="rounded-xl border border-slate-200/80 bg-slate-50/70 px-3.5 py-2.5 dark:border-slate-800/80 dark:bg-obsidian-850/60"
            >
              <dt className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                {row.label}
              </dt>
              <dd className="mt-1 text-sm font-semibold text-slate-900 dark:text-slate-100">
                {row.value}
              </dd>
            </div>
          ))}
        </dl>
      </SettingCard>

      <SettingCard
        title="Environment Information"
        subtitle="Runtime metadata (API keys, secrets, and tokens are never displayed)"
        icon={Server}
      >
        <dl className="space-y-2.5">
          {envRows.map((row) => (
            <div
              key={row.label}
              className="flex items-center justify-between gap-4 rounded-xl border border-slate-200/80 bg-slate-50/70 px-4 py-3 dark:border-slate-800/80 dark:bg-obsidian-850/60"
            >
              <dt className="font-mono text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400">
                {row.label}
              </dt>
              <dd className="font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">
                {row.value}
              </dd>
            </div>
          ))}
        </dl>
      </SettingCard>
    </div>
  )
}
