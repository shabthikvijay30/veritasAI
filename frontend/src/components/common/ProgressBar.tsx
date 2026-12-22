export interface ProgressBarProps {
  value: number
  max?: number
  label?: string
  tone?: 'emerald' | 'cyan' | 'amber' | 'rose'
  showPercent?: boolean
}

const BAR_COLORS = {
  emerald: 'bg-emerald-500',
  cyan: 'bg-cyan-500',
  amber: 'bg-amber-500',
  rose: 'bg-rose-500',
}

export default function ProgressBar({
  value,
  max = 100,
  label,
  tone = 'emerald',
  showPercent = true,
}: ProgressBarProps) {
  const pct = max > 0 ? Math.max(0, Math.min(100, Math.round((value / max) * 100))) : 0

  return (
    <div className="w-full">
      {(label || showPercent) && (
        <div className="mb-1.5 flex items-center justify-between text-xs">
          {label && (
            <span className="font-medium text-slate-600 dark:text-slate-300">
              {label}
            </span>
          )}
          {showPercent && (
            <span className="font-mono text-slate-500 dark:text-slate-400">
              {pct}%
            </span>
          )}
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800"
      >
        <div
          className={`h-full rounded-full transition-all duration-300 ${BAR_COLORS[tone]}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}
