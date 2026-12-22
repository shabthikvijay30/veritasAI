import { useMemo } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { InvestigationSummaryDTO } from '../../types/investigation'
import Card from '../common/Card'
import EmptyState from '../common/EmptyState'
import SectionHeader from '../common/SectionHeader'
import { getCategoryMeta } from '../common/CategoryBadge'

interface ClaimCategoriesChartProps {
  items: InvestigationSummaryDTO[]
}

interface CategoryStat {
  category: string
  shortLabel: string
  emoji: string
  count: number
  sharePercent: number
  color: string
  barClass: string
}

interface CategoryTooltipProps {
  active?: boolean
  payload?: Array<{ payload?: CategoryStat }>
  total: number
}

function CategoryTooltip({ active, payload, total }: CategoryTooltipProps) {
  if (!active || !payload || payload.length === 0) return null
  const stat = payload[0]?.payload
  if (!stat) return null

  return (
    <div className="min-w-[190px] rounded-xl border border-slate-700/80 bg-slate-900/95 px-3.5 py-2.5 text-xs text-slate-100 shadow-xl backdrop-blur-md">
      <div className="flex items-center justify-between gap-3">
        <span className="flex items-center gap-1.5 font-semibold text-white">
          <span aria-hidden="true">{stat.emoji}</span>
          {stat.category}
        </span>
        <span className="font-mono font-semibold text-cyan-300">
          {stat.sharePercent}%
        </span>
      </div>
      <p className="mt-1.5 text-[11px] text-slate-300">
        Claims:{' '}
        <span className="font-mono font-semibold text-white">
          {stat.count} / {total}
        </span>
      </p>
    </div>
  )
}

export default function ClaimCategoriesChart({
  items,
}: ClaimCategoriesChartProps) {
  const { stats, totalCount } = useMemo(() => {
    const counts = new Map<string, number>()

    for (const item of items) {
      const meta = getCategoryMeta(item.category || 'General')
      counts.set(meta.label, (counts.get(meta.label) ?? 0) + 1)
    }

    const total = items.length
    const list: CategoryStat[] = Array.from(counts.entries())
      .map(([category, count]) => {
        const meta = getCategoryMeta(category)
        const shortLabel =
          category.length > 18 ? `${category.slice(0, 16)}…` : category
        return {
          category,
          shortLabel,
          emoji: meta.emoji,
          count,
          sharePercent: total > 0 ? Math.round((count / total) * 100) : 0,
          color: meta.color,
          barClass: meta.barClass,
        }
      })
      .sort((a, b) => b.count - a.count || a.category.localeCompare(b.category))

    return { stats: list, totalCount: total }
  }, [items])

  const topCategories = stats.slice(0, 8)

  return (
    <Card>
      <SectionHeader
        title="Claim Categories"
        subtitle="Automatic topic classification across submitted investigations"
        actions={
          <span className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono text-xs text-slate-600 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-300">
            {stats.length} {stats.length === 1 ? 'category' : 'categories'}
          </span>
        }
      />

      {totalCount === 0 ? (
        <div className="mt-4">
          <EmptyState
            title="No categorized claims yet"
            description="Submit an investigation to see automatic Gemini & fallback category analytics."
          />
        </div>
      ) : (
        <div className="mt-5 grid items-center gap-6 lg:grid-cols-12">
          <div className="h-64 w-full lg:col-span-7">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={topCategories}
                layout="vertical"
                margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  horizontal={false}
                  stroke="#334155"
                  opacity={0.35}
                />
                <XAxis
                  type="number"
                  allowDecimals={false}
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  axisLine={{ stroke: '#334155' }}
                  tickLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="shortLabel"
                  width={132}
                  tick={{ fill: '#cbd5e1', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  cursor={{ fill: 'rgba(148, 163, 184, 0.08)' }}
                  content={<CategoryTooltip total={totalCount} />}
                />
                <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={20}>
                  {topCategories.map((entry) => (
                    <Cell key={entry.category} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="space-y-3 lg:col-span-5">
            {stats.slice(0, 6).map((stat) => (
              <div key={stat.category} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-2 font-medium text-slate-700 dark:text-slate-200">
                    <span aria-hidden="true">{stat.emoji}</span>
                    {stat.category}
                  </span>
                  <span className="font-mono text-slate-600 dark:text-slate-300">
                    <strong className="text-slate-900 dark:text-white">
                      {stat.count}
                    </strong>{' '}
                    ({stat.sharePercent}%)
                  </span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${stat.barClass}`}
                    style={{ width: `${Math.max(4, stat.sharePercent)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  )
}
