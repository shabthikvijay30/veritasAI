import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { InvestigationSummaryDTO } from '../../types/investigation'
import { formatShortDate } from '../../utils/format'
import Card from '../common/Card'
import SectionHeader from '../common/SectionHeader'

interface InvestigationTrendChartProps {
  items: InvestigationSummaryDTO[]
}

interface TrendPoint {
  dateKey: string
  label: string
  count: number
}

function buildTrendSeries(items: InvestigationSummaryDTO[]): TrendPoint[] {
  const buckets = new Map<string, number>()

  for (const item of items) {
    const dayKey = item.started_at.slice(0, 10)
    if (!dayKey) continue
    buckets.set(dayKey, (buckets.get(dayKey) ?? 0) + 1)
  }

  return Array.from(buckets.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .slice(-14)
    .map(([dateKey, count]) => ({
      dateKey,
      label: formatShortDate(`${dateKey}T00:00:00Z`),
      count,
    }))
}

export default function InvestigationTrendChart({
  items,
}: InvestigationTrendChartProps) {
  const data = buildTrendSeries(items)

  return (
    <Card className="flex flex-col">
      <SectionHeader
        title="Investigations Over Time"
        subtitle="Daily volume of submitted fact-checks"
      />

      <div className="mt-4 h-64 w-full">
        {data.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-slate-500 dark:text-slate-400">
            Submit an investigation to view trend activity.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 10, right: 12, left: -18, bottom: 0 }}>
              <defs>
                <linearGradient id="veritasTrendGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" opacity={0.45} />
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
                contentStyle={{
                  backgroundColor: '#0f172a',
                  borderColor: '#1e293b',
                  borderRadius: '0.75rem',
                  color: '#f1f5f9',
                  fontSize: '12px',
                }}
              />
              <Area
                type="monotone"
                dataKey="count"
                name="Investigations"
                stroke="#06b6d4"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#veritasTrendGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  )
}
