export default function Footer() {
  return (
    <footer className="border-t border-slate-200 px-4 py-3 text-xs text-slate-500 dark:border-slate-800/80 dark:text-slate-500 sm:px-6 lg:px-8">
      <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-1 sm:flex-row sm:items-center">
        <span>VeritasAI — Multi-Agent Truth Intelligence System</span>
        <span className="font-mono text-[11px] text-slate-400 dark:text-slate-500">
          AGX-06 · Evidence-Grounded Verification
        </span>
      </div>
    </footer>
  )
}
