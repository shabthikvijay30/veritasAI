import { CheckCircle2, Loader2, Play, ShieldCheck, XCircle } from 'lucide-react'
import type { DiagnosticsResponse } from '../../types/settings'
import { formatDateTime } from '../../utils/format'
import Badge from '../common/Badge'
import ErrorBanner from '../common/ErrorBanner'
import SettingCard from './SettingCard'

interface DiagnosticsPanelProps {
  diagnostics: DiagnosticsResponse | null
  running: boolean
  error: string | null
  onRunCheck: () => void
}

export default function DiagnosticsPanel({
  diagnostics,
  running,
  error,
  onRunCheck,
}: DiagnosticsPanelProps) {
  return (
    <SettingCard
      title="Diagnostics"
      subtitle="Run a live backend configuration and subsystem self-check without exposing secrets"
      icon={ShieldCheck}
      actions={
        <button
          type="button"
          onClick={onRunCheck}
          disabled={running}
          className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 transition-colors hover:bg-emerald-400 focus:outline-none focus:ring-2 focus:ring-emerald-400/60 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {running ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              <span>Running System Check...</span>
            </>
          ) : (
            <>
              <Play className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Run System Check</span>
            </>
          )}
        </button>
      }
    >
      {error && (
        <div className="mb-4">
          <ErrorBanner message={error} onRetry={onRunCheck} />
        </div>
      )}

      {!diagnostics ? (
        <p className="rounded-xl border border-dashed border-slate-300 bg-slate-50/60 px-4 py-6 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-obsidian-850/40 dark:text-slate-400">
          Click <span className="font-semibold">Run System Check</span> to verify Gemini, Tavily, SQLite, LangGraph, and WebSocket readiness.
        </p>
      ) : (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
            <div className="flex items-center gap-2">
              <span>Overall Status:</span>
              <Badge tone={diagnostics.healthy ? 'emerald' : 'amber'}>
                {diagnostics.healthy ? 'All Systems Operational' : 'Issues Detected'}
              </Badge>
            </div>
            <span className="font-mono">
              Checked: {formatDateTime(diagnostics.checked_at)}
            </span>
          </div>

          <div className="space-y-2">
            {diagnostics.checks.map((item) => (
              <div
                key={item.key}
                className={`flex items-start gap-3 rounded-xl border p-3.5 ${
                  item.passed
                    ? 'border-emerald-500/25 bg-emerald-500/5'
                    : 'border-rose-500/30 bg-rose-500/5'
                }`}
              >
                {item.passed ? (
                  <CheckCircle2
                    className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500 dark:text-emerald-400"
                    aria-hidden="true"
                  />
                ) : (
                  <XCircle
                    className="mt-0.5 h-4 w-4 shrink-0 text-rose-500 dark:text-rose-400"
                    aria-hidden="true"
                  />
                )}
                <div className="min-w-0 flex-1">
                  <p
                    className={`font-mono text-xs font-semibold ${
                      item.passed
                        ? 'text-emerald-700 dark:text-emerald-300'
                        : 'text-rose-700 dark:text-rose-300'
                    }`}
                  >
                    {item.status_text}
                  </p>
                  <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                    {item.explanation}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </SettingCard>
  )
}
