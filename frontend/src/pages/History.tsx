import { useState } from 'react'
import { RefreshCw } from 'lucide-react'
import ErrorBanner from '../components/common/ErrorBanner'
import LoadingSpinner from '../components/common/LoadingSpinner'
import SearchBox from '../components/common/SearchBox'
import SectionHeader from '../components/common/SectionHeader'
import HistoryTable from '../components/history/HistoryTable'
import { useDebouncedValue } from '../hooks/useDebouncedValue'
import { useHistory } from '../hooks/useHistory'
import { CLAIM_CATEGORIES } from '../types/investigation'

const VERDICT_OPTIONS = [
  { label: 'All Verdicts', value: '' },
  { label: 'Supported', value: 'SUPPORTED' },
  { label: 'Refuted', value: 'REFUTED' },
  { label: 'Mixed', value: 'MIXED' },
]

export default function History() {
  const [searchTerm, setSearchTerm] = useState('')
  const [verdictFilter, setVerdictFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const debouncedSearch = useDebouncedValue(searchTerm, 250)

  const { items, total, loading, error, deletingId, refresh, remove } =
    useHistory({
      limit: 50,
      verdict: verdictFilter || undefined,
      category: categoryFilter || undefined,
      q: debouncedSearch || undefined,
    })

  return (
    <div className="space-y-6">
      <SectionHeader
        title={`Investigation History (${total})`}
        subtitle="Browse, open, or remove previously executed fact-check investigations"
        actions={
          <button
            type="button"
            onClick={() => void refresh()}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60 dark:border-slate-800 dark:bg-obsidian-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`}
              aria-hidden="true"
            />
            Refresh
          </button>
        }
      />

      {error && <ErrorBanner message={error} onRetry={() => void refresh()} />}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <SearchBox
          value={searchTerm}
          onChange={setSearchTerm}
          placeholder="Search claims in history..."
          ariaLabel="Search investigation history"
          className="w-full sm:max-w-sm"
        />

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <label
              htmlFor="category-filter"
              className="font-mono text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400"
            >
              Category
            </label>
            <select
              id="category-filter"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-cyan-500 focus:outline-none dark:border-slate-700/80 dark:bg-obsidian-850 dark:text-slate-100"
            >
              <option value="">All Categories</option>
              {CLAIM_CATEGORIES.map((categoryName) => (
                <option key={categoryName} value={categoryName}>
                  {categoryName}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <label
              htmlFor="verdict-filter"
              className="font-mono text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400"
            >
              Verdict
            </label>
            <select
              id="verdict-filter"
              value={verdictFilter}
              onChange={(e) => setVerdictFilter(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-cyan-500 focus:outline-none dark:border-slate-700/80 dark:bg-obsidian-850 dark:text-slate-100"
            >
              {VERDICT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {loading && items.length === 0 ? (
        <LoadingSpinner label="Loading investigation history..." size="lg" />
      ) : (
        <HistoryTable
          items={items}
          deletingId={deletingId}
          onDelete={(id) => void remove(id)}
        />
      )}
    </div>
  )
}
