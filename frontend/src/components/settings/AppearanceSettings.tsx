import { Monitor, Moon, Palette, Sun } from 'lucide-react'
import { useTheme, type ThemeMode } from '../../hooks/themeContext'
import SettingCard from './SettingCard'

const THEME_OPTIONS: {
  value: ThemeMode
  label: string
  description: string
  icon: typeof Sun
}[] = [
  {
    value: 'light',
    label: 'Light',
    description: 'High-clarity light surface',
    icon: Sun,
  },
  {
    value: 'dark',
    label: 'Dark',
    description: 'Obsidian intelligence dark UI',
    icon: Moon,
  },
  {
    value: 'system',
    label: 'System',
    description: 'Match OS appearance setting',
    icon: Monitor,
  },
]

export default function AppearanceSettings() {
  const { theme, resolvedTheme, setTheme } = useTheme()

  return (
    <SettingCard
      title="Appearance"
      subtitle="Select your workspace color theme (persisted in localStorage)"
      icon={Palette}
      actions={
        <span className="rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 font-mono text-[11px] uppercase tracking-wider text-slate-600 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-300">
          Active: {resolvedTheme}
        </span>
      }
    >
      <div
        role="radiogroup"
        aria-label="Theme selection"
        className="grid gap-3 sm:grid-cols-3"
      >
        {THEME_OPTIONS.map(({ value, label, description, icon: Icon }) => {
          const selected = theme === value
          return (
            <button
              key={value}
              type="button"
              role="radio"
              aria-checked={selected}
              onClick={() => setTheme(value)}
              className={`flex items-start gap-3 rounded-xl border p-4 text-left transition-all focus:outline-none focus:ring-2 focus:ring-cyan-500/60 ${
                selected
                  ? 'border-emerald-500/50 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
                  : 'border-slate-200 bg-slate-50/70 text-slate-700 hover:border-slate-300 dark:border-slate-800 dark:bg-obsidian-850/60 dark:text-slate-300 dark:hover:border-slate-700'
              }`}
            >
              <div
                className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${
                  selected
                    ? 'border-emerald-500/40 bg-emerald-500/20 text-emerald-500 dark:text-emerald-300'
                    : 'border-slate-200 bg-white text-slate-500 dark:border-slate-700 dark:bg-obsidian-900 dark:text-slate-400'
                }`}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {label}
                </p>
                <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                  {description}
                </p>
              </div>
            </button>
          )
        })}
      </div>
    </SettingCard>
  )
}
