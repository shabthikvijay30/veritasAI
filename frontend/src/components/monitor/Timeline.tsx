import { Check } from 'lucide-react'
import type { TimelineStageKey } from '../../types/websocket'

interface TimelineProps {
  currentStage: TimelineStageKey
  isCompleted: boolean
}

const STAGES: { key: TimelineStageKey; label: string }[] = [
  { key: 'CLAIM_RECEIVED', label: 'Claim Received' },
  { key: 'RESEARCH', label: 'Research' },
  { key: 'EVIDENCE_MERGE', label: 'Evidence Merge' },
  { key: 'ANALYSIS', label: 'Analysis' },
  { key: 'JUDGE', label: 'Judge' },
  { key: 'COMPLETED', label: 'Completed' },
]

export default function Timeline({ currentStage, isCompleted }: TimelineProps) {
  const activeIdx = STAGES.findIndex((s) => s.key === currentStage)

  return (
    <div aria-label="Execution Timeline" className="overflow-x-auto pb-1">
      <ol className="flex min-w-[600px] items-center justify-between gap-2">
        {STAGES.map((stage, idx) => {
          const done = isCompleted || idx < activeIdx
          const active = !isCompleted && idx === activeIdx

          return (
            <li
              key={stage.key}
              className="flex flex-1 items-center gap-2 last:flex-none"
            >
              <div className="flex flex-col items-center gap-1.5 text-center">
                <div
                  className={`flex h-7 w-7 items-center justify-center rounded-full border font-mono text-xs font-semibold transition-colors ${
                    done
                      ? 'border-emerald-500/40 bg-emerald-500/20 text-emerald-500 dark:text-emerald-300'
                      : active
                        ? 'border-cyan-400 bg-cyan-500/20 text-cyan-600 ring-2 ring-cyan-500/30 dark:text-cyan-300'
                        : 'border-slate-300 bg-slate-100 text-slate-400 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-500'
                  }`}
                >
                  {done ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : idx + 1}
                </div>
                <span
                  className={`whitespace-nowrap text-[11px] font-medium ${
                    active
                      ? 'text-cyan-600 dark:text-cyan-300'
                      : done
                        ? 'text-emerald-600 dark:text-emerald-300'
                        : 'text-slate-400 dark:text-slate-500'
                  }`}
                >
                  {stage.label}
                </span>
              </div>

              {idx < STAGES.length - 1 && (
                <div
                  className={`mb-5 h-0.5 flex-1 rounded-full ${
                    idx < activeIdx || isCompleted
                      ? 'bg-emerald-500/50'
                      : 'bg-slate-200 dark:bg-slate-800'
                  }`}
                />
              )}
            </li>
          )
        })}
      </ol>
    </div>
  )
}
