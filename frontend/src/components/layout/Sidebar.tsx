import { NavLink } from 'react-router-dom'
import {
  FileSearch,
  History,
  Info,
  LayoutDashboard,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react'

interface SidebarProps {
  isOpen: boolean
  onClose: () => void
}

const NAV_ITEMS = [
  { label: 'Dashboard', to: '/dashboard', icon: LayoutDashboard, disabled: false },
  {
    label: 'New Investigation',
    to: '/new-investigation',
    icon: FileSearch,
    disabled: false,
  },
  {
    label: 'Investigation History',
    to: '/history',
    icon: History,
    disabled: false,
  },
  { label: 'Settings', to: '/settings', icon: Settings, disabled: false },
  { label: 'About', to: '/about', icon: Info, disabled: false },
] as const

export default function Sidebar({ isOpen, onClose }: SidebarProps) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/70 backdrop-blur-sm lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Sidebar Navigation"
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform duration-200 ease-out dark:border-slate-800/80 dark:bg-obsidian-900 lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-5 dark:border-slate-800/80">
          <NavLink
            to="/dashboard"
            onClick={onClose}
            className="flex items-center gap-3 focus:outline-none"
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-emerald-500/30 bg-gradient-to-br from-emerald-500/20 to-cyan-500/20 text-emerald-500 dark:text-emerald-400">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <span className="block text-sm font-semibold tracking-wide text-slate-900 dark:text-slate-100">
                VERITAS<span className="text-emerald-500 dark:text-emerald-400">AI</span>
              </span>
              <span className="block font-mono text-[10px] uppercase tracking-widest text-slate-500 dark:text-slate-400">
                Truth Intel
              </span>
            </div>
          </NavLink>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100 lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1.5 px-3 py-5" aria-label="Main">
          <p className="px-3 pb-2 font-mono text-[10px] font-medium uppercase tracking-widest text-slate-400 dark:text-slate-500">
            Intelligence Suite
          </p>

          {NAV_ITEMS.map(({ label, to, icon: Icon, disabled }) => {
            if (disabled) {
              return (
                <div
                  key={label}
                  aria-disabled="true"
                  title="Settings are not enabled in this phase"
                  className="flex cursor-not-allowed items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium text-slate-400 dark:text-slate-600"
                >
                  <span className="flex items-center gap-3">
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>{label}</span>
                  </span>
                  <span className="rounded-md border border-slate-200 bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-900/80">
                    Soon
                  </span>
                </div>
              )
            }

            return (
              <NavLink
                key={label}
                to={to}
                onClick={onClose}
                className={({ isActive }) =>
                  `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-cyan-500/60 ${
                    isActive
                      ? 'border border-emerald-500/30 bg-gradient-to-r from-emerald-500/15 to-cyan-500/10 text-emerald-700 dark:text-emerald-300'
                      : 'border border-transparent text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/60 dark:hover:text-slate-100'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="border-t border-slate-200 p-4 dark:border-slate-800/80">
          <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-3 dark:border-slate-800/80 dark:bg-obsidian-850/80">
            <p className="font-mono text-[10px] uppercase tracking-widest text-cyan-600 dark:text-cyan-400">
              Multi-Agent Engine
            </p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              PRO · CON · Critical Analyst · Judge
            </p>
          </div>
        </div>
      </aside>
    </>
  )
}
