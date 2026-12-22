import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'
import type { InvestigationSummaryDTO } from '../../types/investigation'
import Card from '../common/Card'
import SectionHeader from '../common/SectionHeader'

interface VerdictDistributionChartProps {
  items: InvestigationSummaryDTO[]
}

const VERDICT_SERIES = [
  {
    key: 'SUPPORTED',
    label: 'Supported',
    color: '#10b981',
    barClass: 'bg-emerald-500',
    description: 'Credible evidence supports the claim',
  },
  {
    key: 'REFUTED',
    label: 'Refuted',
    color: '#f43f5e',
    barClass: 'bg-rose-500',
    description: 'Credible evidence contradicts the claim',
  },
  {
    key: 'MIXED',
    label: 'Mixed',
    color: '#f59e0b',
    barClass: 'bg-amber-500',
    description: 'Evidence is conflicting or inconclusive',
  },
] as const

interface VerdictSlice {
  key: string
  name: string
  value: number
  sharePercent: number
  avgConfidence: number | null
  color: string
  barClass: string
  description: string
}

interface PieTooltipProps {
  active?: boolean
  payload?: Array<{ payload?: VerdictSlice }>
  total: number
}

function VerdictTooltip({ active, payload, total }: PieTooltipProps) {
  if (!active || !payload || payload.length === 0) return null
  const slice = payload[0]?.payload
  if (!slice) return null

  return (
    <div className="min-w-[190px] rounded-xl border border-slate-700/80 bg-slate-900/95 px-3.5 py-2.5 text-xs text-slate-100 shadow-xl backdrop-blur-md">
      <div className="flex items-center justify-between gap-3">
        <span className="flex items-center gap-2 font-semibold text-white">
          <span
            className="h-2.5 w-2.5 rounded-full"
            style={{ backgroundColor: slice.color }}
          />
          {slice.name}
        </span>
        <span className="font-mono font-semibold text-cyan-300">
          {slice.sharePercent}%
        </span>
      </div>

      <div className="mt-1.5 space-y-0.5 text-[11px] text-slate-300">
        <p>
          Investigations:{' '}
          <span className="font-mono font-semibold text-white">
            {slice.value} / {total}
          </span>
        </p>
        {slice.avgConfidence !== null && (
          <p>
            Avg Confidence:{' '}
            <span className="font-mono font-semibold text-emerald-300">
              {slice.avgConfidence}%
            </span>
          </p>
        )}
        <p className="pt-1 text-[10px] text-slate-400">{slice.description}</p>
      </div>
    </div>
  )
}

function renderSliceLabel({
  cx,
  cy,
  midAngle,
  innerRadius,
  outerRadius,
  percent,
  payload,
}: {
  cx: number
  cy: number
  midAngle: number
  innerRadius: number
  outerRadius: number
  percent: number
  payload?: VerdictSlice
}) {
  const displayPct =
    payload?.sharePercent !== undefined
      ? payload.sharePercent
      : Math.round(percent * 100)

  if (displayPct < 8) return null
  const RADIAN = Math.PI / 180
  const radius = innerRadius + (outerRadius - innerRadius) * 0.5
  const x = cx + radius * Math.cos(-midAngle * RADIAN)
  const y = cy + radius * Math.sin(-midAngle * RADIAN)

  return (
    <text
      x={x}
      y={y}
      fill="#ffffff"
      textAnchor="middle"
      dominantBaseline="central"
      fontSize={11}
      fontWeight={600}
    >
      {`${displayPct}%`}
    </text>
  )
}

export default function VerdictDistributionChart({
  items,
}: VerdictDistributionChartProps) {
  const verdictItems = items.filter((item) => Boolean(item.verdict))
  const total = verdictItems.length

  const breakdown: VerdictSlice[] = VERDICT_SERIES.map((entry) => {
    const matching = verdictItems.filter((item) => item.verdict === entry.key)
    const value = matching.length
    const sharePercent = total > 0 ? Math.round((value / total) * 100) : 0
    const confValues = matching
      .map((item) => item.confidence)
      .filter((c): c is number => typeof c === 'number' && !Number.isNaN(c))
    const avgConfidence =
      confValues.length > 0
        ? Math.round(
            (confValues.reduce((sum, c) => sum + c, 0) / confValues.length) *
              100,
          )
        : null

    return {
      key: entry.key,
      name: entry.label,
      value,
      sharePercent,
      avgConfidence,
      color: entry.color,
      barClass: entry.barClass,
      description: entry.description,
    }
  })

  const activeSlices = breakdown.filter((entry) => entry.value > 0)

  return (
    <Card className="flex flex-col">
      <SectionHeader
        title="Verdict Distribution"
        subtitle="Percentage breakdown across completed verdicts"
        actions={
          total > 0 ? (
            <span className="rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 font-mono text-[11px] font-medium text-slate-600 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-300">
              {total} total
            </span>
          ) : undefined
        }
      />

      {total === 0 ? (
        <div className="mt-4 flex h-64 items-center justify-center text-sm text-slate-500 dark:text-slate-400">
          No verdict data available yet.
        </div>
      ) : (
        <div className="mt-4 grid items-center gap-5 sm:grid-cols-12">
          <div className="relative h-56 w-full sm:col-span-6">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={activeSlices}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={86}
                  paddingAngle={3}
                  labelLine={false}
                  label={renderSliceLabel}
                >
                  {activeSlices.map((entry) => (
                    <Cell key={entry.key} fill={entry.color} stroke="none" />
                  ))}
                </Pie>
                <Tooltip
                  wrapperStyle={{ zIndex: 30, outline: 'none' }}
                  content={<VerdictTooltip total={total} />}
                />
              </PieChart>
            </ResponsiveContainer>

            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
              <span className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
                {total}
              </span>
              <span className="font-mono text-[10px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Verdicts
              </span>
            </div>
          </div>

          <div
            aria-label="Verdict percentage breakdown"
            className="space-y-3 sm:col-span-6"
          >
            {breakdown.map((entry) => (
              <div key={entry.key} className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-2 font-medium text-slate-700 dark:text-slate-200">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: entry.color }}
                      aria-hidden="true"
                    />
                    {entry.name}
                  </span>
                  <span className="font-mono text-xs text-slate-600 dark:text-slate-300">
                    <span className="font-semibold">{entry.sharePercent}%</span>{' '}
                    <span className="text-slate-400">({entry.value})</span>
                  </span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${entry.barClass}`}
                    style={{ width: `${entry.sharePercent}%` }}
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
