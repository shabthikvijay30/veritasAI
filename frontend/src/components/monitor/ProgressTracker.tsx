import ProgressBar from '../common/ProgressBar'

interface ProgressTrackerProps {
  progress: number
  stageLabel: string
}

export default function ProgressTracker({
  progress,
  stageLabel,
}: ProgressTrackerProps) {
  const tone = progress >= 100 ? 'emerald' : 'cyan'

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 dark:border-slate-800/80 dark:bg-obsidian-850/70">
      <ProgressBar
        value={progress}
        label={stageLabel}
        tone={tone}
        showPercent
      />
    </div>
  )
}
