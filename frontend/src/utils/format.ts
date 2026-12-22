export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function formatShortDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
  }).format(date)
}

export function formatDurationMs(ms: number | null | undefined): string {
  if (ms === null || ms === undefined || Number.isNaN(ms)) return '—'
  if (ms < 1000) return `${Math.round(ms)} ms`
  return `${(ms / 1000).toFixed(2)}s`
}

export type VerdictTone =
  | 'emerald'
  | 'rose'
  | 'amber'
  | 'cyan'
  | 'violet'
  | 'slate'

export function verdictToTone(verdict: string | null | undefined): VerdictTone {
  switch (verdict) {
    case 'SUPPORTED':
      return 'emerald'
    case 'REFUTED':
      return 'rose'
    case 'MIXED':
      return 'amber'
    case 'INSUFFICIENT_EVIDENCE':
      return 'violet'
    default:
      return 'slate'
  }
}

export function formatVerdictLabel(verdict: string | null | undefined): string {
  if (!verdict) return 'PENDING'
  return verdict.replace(/_/g, ' ')
}

export function formatConfidencePercent(confidence: number | null | undefined): string {
  if (confidence === null || confidence === undefined || Number.isNaN(confidence)) {
    return '—'
  }
  return `${Math.round(confidence * 100)}%`
}
