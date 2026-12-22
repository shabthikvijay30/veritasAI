import { CheckCircle2, Clock, Loader2, XCircle } from 'lucide-react'

export interface StatusChipProps {
  status: string
}

export default function StatusChip({ status }: StatusChipProps) {
  const normalized = status.toUpperCase()

  if (normalized === 'COMPLETED') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wider text-emerald-600 dark:text-emerald-300">
        <CheckCircle2 className="h-3.5 w-3.5" />
        Completed
      </span>
    )
  }

  if (normalized === 'RUNNING') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wider text-cyan-600 dark:text-cyan-300">
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
        Running
      </span>
    )
  }

  if (normalized === 'FAILED') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/30 bg-rose-500/10 px-2.5 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wider text-rose-600 dark:text-rose-300">
        <XCircle className="h-3.5 w-3.5" />
        Failed
      </span>
    )
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wider text-amber-600 dark:text-amber-300">
      <Clock className="h-3.5 w-3.5" />
      {normalized}
    </span>
  )
}
