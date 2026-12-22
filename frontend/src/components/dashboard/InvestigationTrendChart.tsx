import { useMemo, useState } from 'react'
import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { InvestigationSummaryDTO } from '../../types/investigation'
import Card from '../common/Card'
import SectionHeader from '../common/SectionHeader'

interface InvestigationTrendChartProps {
  items: InvestigationSummaryDTO[]
}

export type TrendGranularity = 'hourly' | 'daily'

interface TrendPoint {
  bucketKey: string
  label: string
  count: number
  cumulative: number
}

function formatHourLabel(date: Date): string {
  return new Intl.DateTimeFormat('en-US', {
    hour: 'numeric',
    hour12: true,
  }).format(date)
}

function formatDayLabel(date: Date): string {
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
  }).format(date)
}

function toDayKey(date: Date): string {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

function toHourKey(date: Date): string {
  return `${toDayKey(date)}-${String(date.getHours()).padStart(2, '0')}`
}

function buildHourlySeries(items: InvestigationSummaryDTO[]): TrendPoint[] {
  const parsedDates = items
    .map((item) => new Date(item.started_at))
    .filter((d) => !Number.isNaN(d.getTime()))
    .sort((a, b) => a.getTime() - b.getTime())

  if (parsedDates.length === 0) return []

  const counts = new Map<string, number>()
  for (const d of parsedDates) {
    const key = toHourKey(d)
    counts.set(key, (counts.get(key) ?? 0) + 1)
  }

  const latest = new Date(parsedDates[parsedDates.length - 1])
  latest.setMinutes(0, 0, 0)

  const earliest = new Date(parsedDates[0])
  earliest.setMinutes(0, 0, 0)

  // Show at least a 6-hour continuous window (up to 12 hours) so the graph always has rich bars & curve.
  const minStart = new Date(latest.getTime() - 5 * 3600 * 1000)
  const windowStart = new Date(
    Math.max(
      latest.getTime() - 11 * 3600 * 1000,
      Math.min(earliest.getTime() - 3600 * 1000, minStart.getTime()),
    ),
  )

  const points: TrendPoint[] = []
  let runningTotal = 0

  for (
    let cursor = new Date(windowStart);
    cursor.getTime() <= latest.getTime();
    cursor = new Date(cursor.getTime() + 3600 * 1000)
  ) {
    const key = toHourKey(cursor)
    const count = counts.get(key) ?? 0
    runningTotal += count
    points.push({
      bucketKey: key,
      label: formatHourLabel(cursor),
      count,
      cumulative: runningTotal,
    })
  }

  return points
}

function buildDailySeries(items: InvestigationSummaryDTO[]): TrendPoint[] {
  const parsedDates = items
    .map((item) => new Date(item.started_at))
    .filter((d) => !Number.isNaN(d.getTime()))
    .sort((a, b) => a.getTime() - b.getTime())

  if (parsedDates.length === 0) return []

  const counts = new Map<string, number>()
  for (const d of parsedDates) {
    const key = toDayKey(d)
    counts.set(key, (counts.get(key) ?? 0) + 1)
  }

  const latest = new Date(parsedDates[parsedDates.length - 1])
  latest.setHours(0, 0, 0, 0)

  const points: TrendPoint[] = []
  let runningTotal = 0

  // Continuous 7-day trailing window ending at the latest investigation date.
  for (let offset = 6; offset >= 0; offset -= 1) {
    const day = new Date(latest)
    day.setDate(latest.getDate() - offset)
    const key = toDayKey(day)
    const count = counts.get(key) ?? 0
    runningTotal += count
    points.push({
      bucketKey: key,
      label: formatDayLabel(day),
      count,
      cumulative: runningTotal,
    })
  }

  return points
}

interface TrendTooltipProps {
  active?: boolean
  label?: string
  payload?: Array<{
    name?: string
    value?: number
    color?: string
  }>
}

function TrendTooltip({ active, label, payload }: TrendTooltipProps) {
  if (!active || !payload || payload.length === 0) return null

  return (
    <div className="min-w-[165px] rounded-xl border border-slate-700/80 bg-slate-900/95 px-3.5 py-2.5 text-xs text-slate-100 shadow-xl backdrop-blur-md">
      <p className="font-mono text-[11px] font-semibold text-cyan-300">
        {label}
      </p>
      <div className="mt-1.5 space-y-1 text-[11px]">
        {payload.map((entry, idx) => (
          <div
            key={`${entry.name}-${idx}`}
            className="flex items-center justify-between gap-4"
          >
            <span className="flex items-center gap-1.5 text-slate-300">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: entry.color || '#06b6d4' }}
              />
              {entry.name}
            </span>
            <span className="font-mono font-semibold text-white">
              {entry.value ?? 0}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function InvestigationTrendChart({
  items,
}: InvestigationTrendChartProps) {
  const uniqueDayCount = useMemo(() => {
    const days = new Set(items.map((item) => item.started_at.slice(0, 10)).filter(Boolean))
    return days.size
  }, [items])

  const [manualGranularity, setManualGranularity] =
    useState<TrendGranularity | null>(null)

  const granularity: TrendGranularity =
    manualGranularity ?? (uniqueDayCount <= 1 ? 'hourly' : 'daily')

  const data = useMemo(
    () =>
      granularity === 'hourly'
        ? buildHourlySeries(items)
        : buildDailySeries(items),
    [granularity, items],
  )

  return (
    <Card className="flex flex-col">
      <SectionHeader
        title="Investigations Over Time"
        subtitle={
          granularity === 'hourly'
            ? 'Hourly volume & cumulative trend'
            : '7-day volume & cumulative trend'
        }
        actions={
          <div
            role="group"
            aria-label="Trend chart granularity"
            className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-800 dark:bg-obsidian-850"
          >
            {(['hourly', 'daily'] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setManualGranularity(mode)}
                className={`rounded-lg px-2.5 py-1 font-mono text-[11px] font-medium transition-colors ${
                  granularity === mode
                    ? 'bg-white text-cyan-600 shadow-sm dark:bg-obsidian-900 dark:text-cyan-300'
                    : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200'
                }`}
              >
                {mode === 'hourly' ? 'Hourly' : '7 Days'}
              </button>
            ))}
          </div>
        }
      />

      <div className="mt-4 h-64 w-full">
        {data.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-slate-500 dark:text-slate-400">
            Submit an investigation to view trend activity.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart
              data={data}
              margin={{ top: 10, right: 12, left: -18, bottom: 0 }}
            >
              <defs>
                <linearGradient id="veritasCumGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.28} />
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#64748b"
                opacity={0.2}
              />
              <XAxis
                dataKey="label"
                stroke="#64748b"
                tick={{ fontSize: 11 }}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                stroke="#64748b"
                tick={{ fontSize: 11 }}
                tickLine={false}
              />
              <Tooltip
                wrapperStyle={{ zIndex: 30, outline: 'none' }}
                content={<TrendTooltip />}
              />
              <Legend
                verticalAlign="top"
                height={28}
                iconType="circle"
                wrapperStyle={{ fontSize: '11px', color: '#94a3b8' }}
              />
              <Area
                type="monotone"
                dataKey="cumulative"
                name="Cumulative Total"
                stroke="#10b981"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#veritasCumGrad)"
              />
              <Bar
                dataKey="count"
                name={
                  granularity === 'hourly' ? 'Per Hour' : 'Per Day'
                }
                fill="#06b6d4"
                radius={[6, 6, 0, 0]}
                barSize={24}
              />
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  )
}
