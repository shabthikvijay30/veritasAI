import { AlertTriangle, RefreshCw } from 'lucide-react'
import Card from './Card'

export interface ErrorBannerProps {
  message: string
  onRetry?: () => void
  retryLabel?: string
}

export default function ErrorBanner({
  message,
  onRetry,
  retryLabel = 'Retry',
}: ErrorBannerProps) {
  return (
    <Card
      role="alert"
      className="border-rose-500/30 bg-rose-500/5 dark:border-rose-500/30 dark:bg-rose-950/20"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <AlertTriangle
            className="mt-0.5 h-5 w-5 shrink-0 text-rose-500 dark:text-rose-400"
            aria-hidden="true"
          />
          <div>
            <p className="text-sm font-semibold text-rose-700 dark:text-rose-300">
              Operation could not be completed
            </p>
            <p className="mt-0.5 text-sm text-rose-600/90 dark:text-rose-200/80">
              {message}
            </p>
          </div>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex shrink-0 items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2 text-xs font-semibold text-rose-700 transition-colors hover:bg-rose-500/20 dark:text-rose-200"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            {retryLabel}
          </button>
        )}
      </div>
    </Card>
  )
}
