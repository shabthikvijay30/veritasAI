import { Loader2 } from 'lucide-react'

export interface LoadingSpinnerProps {
  label?: string
  size?: 'sm' | 'md' | 'lg'
  className?: string
}

const SIZE_MAP = {
  sm: 'h-4 w-4',
  md: 'h-6 w-6',
  lg: 'h-9 w-9',
}

export default function LoadingSpinner({
  label = 'Loading...',
  size = 'md',
  className = '',
}: LoadingSpinnerProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={`flex flex-col items-center justify-center gap-3 py-8 text-slate-500 dark:text-slate-400 ${className}`}
    >
      <Loader2 className={`${SIZE_MAP[size]} animate-spin text-emerald-400`} />
      {label && <span className="text-sm font-medium">{label}</span>}
    </div>
  )
}
