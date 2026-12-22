import { useMemo, useState } from 'react'
import type { EvidenceRecordDTO } from '../../types/investigation'
import CategoryBadge from '../common/CategoryBadge'
import EmptyState from '../common/EmptyState'
import SearchBox from '../common/SearchBox'
import SectionHeader from '../common/SectionHeader'
import EvidenceCard from './EvidenceCard'

interface EvidenceExplorerProps {
  evidence: EvidenceRecordDTO[]
  category?: string | null
}

const STANCE_FILTERS = ['ALL', 'SUPPORTING', 'OPPOSING', 'NEUTRAL'] as const

export default function EvidenceExplorer({
  evidence,
  category,
}: EvidenceExplorerProps) {
  const [stanceFilter, setStanceFilter] = useState<string>('ALL')
  const [query, setQuery] = useState<string>('')
  const [showDuplicates, setShowDuplicates] = useState<boolean>(false)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return evidence.filter((item) => {
      if (!showDuplicates && item.is_duplicate) return false
      if (stanceFilter !== 'ALL' && item.stance.toUpperCase() !== stanceFilter) {
        return false
      }
      if (q) {
        const haystack = `${item.title} ${item.publisher} ${item.summary} ${item.evidence_id}`.toLowerCase()
        if (!haystack.includes(q)) return false
      }
      return true
    })
  }, [evidence, query, showDuplicates, stanceFilter])

  return (
    <section aria-label="Evidence Explorer" className="space-y-4">
      <SectionHeader
        title={`Evidence Explorer (${filtered.length})`}
        subtitle="Retrieved web sources with deterministic credibility scoring"
        actions={
          category ? <CategoryBadge category={category} /> : undefined
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          {STANCE_FILTERS.map((stance) => (
            <button
              key={stance}
              type="button"
              onClick={() => setStanceFilter(stance)}
              className={`rounded-xl border px-3 py-1.5 font-mono text-xs font-medium transition-colors ${
                stanceFilter === stance
                  ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-700 dark:text-cyan-300'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:bg-obsidian-900 dark:text-slate-400 dark:hover:bg-slate-800'
              }`}
            >
              {stance}
            </button>
          ))}

          <label className="ml-1 inline-flex cursor-pointer items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
            <input
              type="checkbox"
              checked={showDuplicates}
              onChange={(e) => setShowDuplicates(e.target.checked)}
              className="rounded border-slate-700 bg-obsidian-850 text-cyan-500 focus:ring-cyan-500"
            />
            Show duplicates
          </label>
        </div>

        <SearchBox
          value={query}
          onChange={setQuery}
          placeholder="Filter by title, publisher, or ID..."
          ariaLabel="Filter evidence"
          className="w-full sm:w-72"
        />
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No matching evidence items"
          description="No retrieved sources matched the current filters for this investigation."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {filtered.map((item) => (
            <EvidenceCard key={item.id ?? item.evidence_id} item={item} />
          ))}
        </div>
      )}
    </section>
  )
}
