import { Menu, Moon, Plus, Sun } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { useTheme } from '../../hooks/themeContext'

interface TopBarProps {
  onMenuClick: () => void
}

function getPageTitle(pathname: string): string {
  if (pathname === '/' || pathname.startsWith('/dashboard')) return 'Intelligence Dashboard'
  if (pathname.startsWith('/new-investigation')) return 'New Investigation'
  if (pathname.startsWith('/investigation')) return 'Investigation Report'
  if (pathname.startsWith('/history')) return 'Investigation History'
  if (pathname.startsWith('/settings')) return 'Settings'
  if (pathname.startsWith('/about')) return 'About VeritasAI'
  return 'VeritasAI'
}

export default function TopBar({ onMenuClick }: TopBarProps) {
  const location = useLocation()
  const { resolvedTheme, toggleTheme } = useTheme()
  const title = getPageTitle(location.pathname)

  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white/85 px-4 backdrop-blur-md dark:border-slate-800/80 dark:bg-obsidian-900/85 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          className="rounded-lg p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <h1 className="text-base font-semibold tracking-tight text-slate-900 dark:text-slate-100 sm:text-lg">
          {title}
        </h1>
      </div>

      <div className="flex items-center gap-2.5">
        <button
          type="button"
          onClick={toggleTheme}
          aria-label={`Switch to ${resolvedTheme === 'dark' ? 'light' : 'dark'} theme`}
          title={`Switch to ${resolvedTheme === 'dark' ? 'light' : 'dark'} theme`}
          className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-slate-600 transition-colors hover:border-cyan-500/40 hover:text-cyan-600 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-300 dark:hover:text-cyan-400"
        >
          {resolvedTheme === 'dark' ? (
            <Sun className="h-4 w-4" aria-hidden="true" />
          ) : (
            <Moon className="h-4 w-4" aria-hidden="true" />
          )}
        </button>

        <Link
          to="/new-investigation"
          className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/30 bg-emerald-500/15 px-3.5 py-2 text-xs font-semibold text-emerald-700 transition-colors hover:bg-emerald-500/25 dark:text-emerald-300"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          <span className="hidden sm:inline">New Claim</span>
          <span className="sm:hidden">New</span>
        </Link>
      </div>
    </header>
  )
}
