import {
  Activity,
  Brain,
  Database,
  Radio,
  RefreshCw,
  Search,
  Workflow,
} from 'lucide-react'
import type { SystemStatusResponse } from '../../types/settings'
import { formatDateTime } from '../../utils/format'
import Badge from '../common/Badge'
import ErrorBanner from '../common/ErrorBanner'
import LoadingSpinner from '../common/LoadingSpinner'
import SettingCard from './SettingCard'

interface ServiceStatusCardProps {
  status: SystemStatusResponse | null
  loading: boolean
  error: string | null
  lastChecked: string | null
  onRefresh: () => void
}

export default function ServiceStatusCard({
  status,
  loading,
  error,
  lastChecked,
  onRefresh,
}: ServiceStatusCardProps) {
  const services = status
    ? [
        {
          name: 'Gemini API',
          subtitle: 'Google Gemini LLM',
          ok: status.gemini,
          okLabel: 'Connected',
          failLabel: 'Disconnected',
          icon: Brain,
        },
        {
          name: 'Tavily API',
          subtitle: 'Web Search Engine',
          ok: status.tavily,
          okLabel: 'Connected',
          failLabel: 'Disconnected',
          icon: Search,
        },
        {
          name: 'LangGraph',
          subtitle: 'Multi-Agent Workflow',
          ok: status.langgraph,
          okLabel: 'Ready',
          failLabel: 'Unavailable',
          icon: Workflow,
        },
        {
          name: 'SQLite',
          subtitle: 'Persistence Engine',
          ok: status.database,
          okLabel: 'Connected',
          failLabel: 'Disconnected',
          icon: Database,
        },
        {
          name: 'WebSocket',
          subtitle: 'Live Event Stream',
          ok: status.websocket,
          okLabel: 'Connected',
          failLabel: 'Disconnected',
          icon: Radio,
        },
      ]
    : []

  return (
    <SettingCard
      title="AI Services Status"
      subtitle="Live readiness status reported by the VeritasAI backend (keys never exposed)"
      icon={Activity}
      actions={
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-100 disabled:opacity-60 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`}
            aria-hidden="true"
          />
          Refresh Status
        </button>
      }
    >
      {error && (
        <div className="mb-4">
          <ErrorBanner message={error} onRetry={onRefresh} />
        </div>
      )}

      {loading && !status ? (
        <LoadingSpinner label="Checking AI and infrastructure status..." />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {services.map(
            ({ name, subtitle, ok, okLabel, failLabel, icon: Icon }) => (
              <div
                key={name}
                className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 transition-all hover:border-slate-300 dark:border-slate-800/80 dark:bg-obsidian-850/60 dark:hover:border-slate-700"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-cyan-600 dark:border-slate-800 dark:bg-obsidian-900 dark:text-cyan-400">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </div>
                  <Badge tone={ok ? 'emerald' : 'rose'}>
                    {ok ? okLabel : failLabel}
                  </Badge>
                </div>

                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    {name}
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    {subtitle}
                  </p>
                </div>

                <div className="border-t border-slate-200/80 pt-2 font-mono text-[10px] text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  <div className="flex items-center justify-between">
                    <span>Health</span>
                    <span
                      className={
                        ok
                          ? 'text-emerald-600 dark:text-emerald-400'
                          : 'text-rose-600 dark:text-rose-400'
                      }
                    >
                      {ok ? 'Healthy' : 'Attention'}
                    </span>
                  </div>
                  <div className="mt-1 truncate">
                    Checked: {formatDateTime(lastChecked || status?.server_time)}
                  </div>
                </div>
              </div>
            ),
          )}
        </div>
      )}
    </SettingCard>
  )
}
