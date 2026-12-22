import { Calendar, ExternalLink, Globe, Shield } from 'lucide-react'
import type { EvidenceRecordDTO } from '../../types/investigation'
import Badge, { type BadgeTone } from '../common/Badge'
import Card from '../common/Card'

interface EvidenceCardProps {
  item: EvidenceRecordDTO
}

function stanceTone(stance: string): BadgeTone {
  switch (stance.toUpperCase()) {
    case 'SUPPORTING':
      return 'emerald'
    case 'OPPOSING':
      return 'rose'
    case 'NEUTRAL':
      return 'cyan'
    default:
      return 'slate'
  }
}

function credibilityColor(score: number): string {
  if (score >= 78) return 'text-emerald-600 dark:text-emerald-400'
  if (score >= 55) return 'text-cyan-600 dark:text-cyan-400'
  if (score >= 35) return 'text-amber-600 dark:text-amber-400'
  return 'text-rose-600 dark:text-rose-400'
}

function isSafeHttpUrl(raw: string): boolean {
  return /^https?:\/\//i.test(raw.trim())
}

export default function EvidenceCard({ item }: EvidenceCardProps) {
  const displayUrl = item.canonical_url || item.url
  const safeHref = isSafeHttpUrl(displayUrl) ? displayUrl : null

  return (
    <Card className="flex h-full flex-col justify-between gap-4">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="cyan">{item.evidence_id}</Badge>
            <Badge tone={stanceTone(item.stance)}>{item.stance}</Badge>
            {item.is_duplicate && (
              <Badge tone="amber">Duplicate of {item.duplicate_of}</Badge>
            )}
          </div>

          <div
            className="flex items-center gap-1.5 font-mono text-xs font-semibold"
            title="Deterministic credibility score"
          >
            <Shield className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
            <span className={credibilityColor(item.credibility_score)}>
              {item.credibility_score}/100
            </span>
          </div>
        </div>

        <h3 className="text-sm font-semibold leading-snug text-slate-900 dark:text-slate-100">
          {item.title}
        </h3>

        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
          <span className="inline-flex items-center gap-1">
            <Globe className="h-3.5 w-3.5" aria-hidden="true" />
            {item.publisher}
          </span>
          <span className="inline-flex items-center gap-1">
            <Calendar className="h-3.5 w-3.5" aria-hidden="true" />
            {item.publication_date || 'Date unavailable'}
          </span>
          {item.source_type && (
            <span className="font-mono text-[11px] text-slate-400">
              {item.source_type}
            </span>
          )}
        </div>

        <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          {item.summary}
        </p>
      </div>

      <div className="border-t border-slate-200 pt-3 dark:border-slate-800/80">
        {safeHref ? (
          <a
            href={safeHref}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-cyan-600 transition-colors hover:text-cyan-500 dark:text-cyan-400"
          >
            <span>Open Source</span>
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
        ) : (
          <span className="font-mono text-xs text-slate-400">
            Source URL unavailable
          </span>
        )}
      </div>
    </Card>
  )
}
