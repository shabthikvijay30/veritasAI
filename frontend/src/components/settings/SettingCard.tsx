import type { ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'

interface SettingCardProps {
  title: string
  subtitle?: string
  icon: LucideIcon
  actions?: ReactNode
  children: ReactNode
}

export default function SettingCard({
  title,
  subtitle,
  icon: Icon,
  actions,
  children,
}: SettingCardProps) {
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 shadow-sm backdrop-blur-md transition-colors hover:border-slate-300 dark:border-slate-800/80 dark:bg-obsidian-900/75 dark:shadow-xl dark:shadow-black/25 dark:hover:border-slate-700/80 sm:p-6">
      <div className="flex flex-col gap-3 border-b border-slate-200/80 pb-4 dark:border-slate-800/80 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-cyan-500/30 bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
            <Icon className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <h3 className="text-base font-semibold tracking-tight text-slate-900 dark:text-slate-100">
              {title}
            </h3>
            {subtitle && (
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                {subtitle}
              </p>
            )}
          </div>
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </div>

      <div className="pt-5">{children}</div>
    </section>
  )
}
