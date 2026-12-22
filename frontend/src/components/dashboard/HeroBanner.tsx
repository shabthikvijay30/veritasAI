import { ArrowRight, Check, FileSearch, History, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { SystemStatusResponse } from '../../types/settings'

interface HeroBannerProps {
  status: SystemStatusResponse | null
  statusLoading: boolean
}

const CAPABILITY_BADGES = [
  'Parallel PRO/CON Research',
  'Credibility Scoring (0-100)',
  'Adversarial Bias Audit',
  'Auto Claim Categorization',
  'Live 3D Pipeline Monitor',
] as const

export default function HeroBanner({
  status,
  statusLoading,
}: HeroBannerProps) {
  const allOperational =
    status !== null &&
    status.gemini &&
    status.tavily &&
    status.database &&
    status.langgraph

  const agentsReadyCount = status?.langgraph ? '4/4' : status ? '0/4' : 'Unknown'
  const dbLabel =
    status === null ? 'Unknown' : status.database ? 'Connected' : 'Disconnected'
  const searchLabel =
    status === null ? 'Unknown' : status.tavily ? 'Ready' : 'Disconnected'

  const headlineStatus = statusLoading && !status
    ? 'Checking Systems...'
    : status === null
      ? 'Status Unknown'
      : allOperational
        ? 'All Systems Operational'
        : 'Partial Degradation'

  const indicatorColor =
    status === null
      ? 'bg-slate-400'
      : allOperational
        ? 'bg-emerald-400'
        : 'bg-amber-400'

  return (
    <section
      aria-label="VeritasAI Command Overview"
      className="relative overflow-hidden rounded-2xl border border-slate-200/90 bg-white/90 p-6 shadow-sm backdrop-blur-md dark:border-slate-800/80 dark:bg-obsidian-900/80 dark:shadow-2xl dark:shadow-black/30 sm:p-8"
    >
      <div
        aria-hidden="true"
        className="hero-ambient-gradient pointer-events-none absolute inset-0 opacity-90"
      />

      <div className="relative z-10 grid gap-6 lg:grid-cols-12 lg:items-center">
        <div className="space-y-4 lg:col-span-8">
          <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 font-mono text-[11px] font-medium uppercase tracking-widest text-emerald-700 dark:text-emerald-300">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            AI Intelligence Command Center
          </div>

          <div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white sm:text-3xl">
              VERITAS<span className="text-emerald-500 dark:text-emerald-400">AI</span>{' '}
              <span className="block text-lg font-semibold text-slate-700 dark:text-slate-200 sm:inline sm:text-2xl">
                — Multi-Agent Truth Intelligence System
              </span>
            </h2>
            <p className="mt-2.5 max-w-2xl text-sm leading-relaxed text-slate-600 dark:text-slate-300 sm:text-base">
              Analyze viral claims using four autonomous AI agents that gather
              evidence, debate findings, and deliver transparent,
              evidence-backed verdicts.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {CAPABILITY_BADGES.map((badge) => (
              <span
                key={badge}
                className="inline-flex items-center gap-1.5 rounded-full border border-slate-200/90 bg-white/75 px-3 py-1 font-mono text-[11px] font-medium text-slate-700 dark:border-slate-700/80 dark:bg-obsidian-850/80 dark:text-slate-300"
              >
                <Check
                  className="h-3 w-3 text-emerald-500 dark:text-emerald-400"
                  aria-hidden="true"
                />
                {badge}
              </span>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/new-investigation"
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 shadow-lg shadow-emerald-500/20 transition-all hover:-translate-y-0.5 hover:bg-emerald-400 focus:outline-none focus:ring-2 focus:ring-emerald-400/60"
            >
              <FileSearch className="h-4 w-4" aria-hidden="true" />
              <span>New Investigation</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>

            <Link
              to="/history"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white/80 px-4 py-2.5 text-sm font-semibold text-slate-700 transition-colors hover:border-cyan-500/40 hover:text-cyan-700 dark:border-slate-700/80 dark:bg-obsidian-850/80 dark:text-slate-200 dark:hover:border-cyan-500/40 dark:hover:text-cyan-300"
            >
              <History className="h-4 w-4" aria-hidden="true" />
              <span>View Investigation History</span>
            </Link>
          </div>
        </div>

        <div className="lg:col-span-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white/85 p-5 shadow-md backdrop-blur-md dark:border-slate-700/70 dark:bg-obsidian-950/75">
            <div className="flex items-center justify-between border-b border-slate-200/80 pb-3 dark:border-slate-800">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-slate-500 dark:text-slate-400">
                System Status
              </span>
              <span className="relative flex h-2.5 w-2.5">
                {allOperational && (
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
                )}
                <span
                  className={`relative inline-flex h-2.5 w-2.5 rounded-full ${indicatorColor}`}
                />
              </span>
            </div>

            <p className="mt-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
              {headlineStatus}
            </p>

            <dl className="mt-4 space-y-2.5 text-xs">
              <div className="flex items-center justify-between rounded-lg border border-slate-200/70 bg-slate-50/70 px-3 py-2 dark:border-slate-800/80 dark:bg-obsidian-900/70">
                <dt className="text-slate-500 dark:text-slate-400">
                  Agents Ready
                </dt>
                <dd className="font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                  {agentsReadyCount}
                </dd>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-200/70 bg-slate-50/70 px-3 py-2 dark:border-slate-800/80 dark:bg-obsidian-900/70">
                <dt className="text-slate-500 dark:text-slate-400">Database</dt>
                <dd className="font-mono font-semibold text-cyan-600 dark:text-cyan-300">
                  {dbLabel}
                </dd>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-200/70 bg-slate-50/70 px-3 py-2 dark:border-slate-800/80 dark:bg-obsidian-900/70">
                <dt className="text-slate-500 dark:text-slate-400">Search</dt>
                <dd className="font-mono font-semibold text-indigo-600 dark:text-indigo-300">
                  {searchLabel}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </div>
    </section>
  )
}
