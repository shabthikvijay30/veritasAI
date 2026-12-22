import { ArrowLeft, Compass } from 'lucide-react'
import { Link } from 'react-router-dom'
import Card from '../components/common/Card'

export default function NotFound() {
  return (
    <div className="mx-auto max-w-lg py-12">
      <Card className="flex flex-col items-center text-center">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-200 bg-slate-100 text-cyan-500 dark:border-slate-800 dark:bg-obsidian-850">
          <Compass className="h-6 w-6" aria-hidden="true" />
        </div>
        <p className="mt-4 font-mono text-xs uppercase tracking-widest text-cyan-500">
          404 · Route Not Found
        </p>
        <h2 className="mt-2 text-xl font-semibold text-slate-900 dark:text-slate-100">
          Intelligence page not found
        </h2>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          The requested path does not exist in VeritasAI. Return to the dashboard
          or start a new claim investigation.
        </p>
        <Link
          to="/dashboard"
          className="mt-6 inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to Dashboard
        </Link>
      </Card>
    </div>
  )
}
