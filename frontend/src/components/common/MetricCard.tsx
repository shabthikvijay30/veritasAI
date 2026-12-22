import type { LucideIcon } from 'lucide-react'
import Card from './Card'

export type MetricAccent = 'slate' | 'emerald' | 'rose' | 'amber' | 'cyan' | 'violet'

const ACCENT_STYLES: Record<MetricAccent, string> = {
  slate: 'border-slate-500/20 bg-slate-500/10 text-slate-400',
  emerald: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400',
  rose: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  amber: 'border-amber-500/30 bg-amber-500/10 text-amber-400',
  cyan: 'border-cyan-500/30 bg-cyan-500/10 text-cyan-400',
  violet: 'border-violet-500/30 bg-violet-500/10 text-violet-400',
}

export interface MetricCardProps {
  label: string
  value: number | string
  subtitle?: string
  icon: LucideIcon
  accent?: MetricAccent
}

export default function MetricCard({
  label,
  value,
  subtitle,
  icon: Icon,
  accent = 'slate',
}: MetricCardProps) {
  return (
    <Card className="flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="font-mono text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {label}
        </p>
        <p className="mt-2 text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          {value}
        </p>
        {subtitle && (
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {subtitle}
          </p>
        )}
      </div>

      <div
        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border ${ACCENT_STYLES[accent]}`}
      >
        <Icon className="h-5 w-5" aria-hidden="true" />
      </div>
    </Card>
  )
}
