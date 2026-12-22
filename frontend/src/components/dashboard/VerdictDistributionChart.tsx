import {
  Cell,
  Legend,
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
  { key: 'SUPPORTED', label: 'Supported', color: '#10b981' },
  { key: 'REFUTED', label: 'Refuted', color: '#f43f5e' },
  { key: 'MIXED', label: 'Mixed', color: '#f59e0b' },
  { key: 'INSUFFICIENT_EVIDENCE', label: 'Insufficient', color: '#8b5cf6' },
] as const

export default function VerdictDistributionChart({
  items,
}: VerdictDistributionChartProps) {
  const counts = VERDICT_SERIES.map((entry) => ({
    name: entry.label,
    value: items.filter((item) => item.verdict === entry.key).length,
    color: entry.color,
  })).filter((entry) => entry.value > 0)

  return (
    <Card className="flex flex-col">
      <SectionHeader
        title="Verdict Distribution"
        subtitle="Breakdown across completed investigations"
      />

      <div className="mt-4 h-64 w-full">
        {counts.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-slate-500 dark:text-slate-400">
            No verdict data available yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={counts}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="48%"
                innerRadius={56}
                outerRadius={84}
                paddingAngle={3}
              >
                {counts.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} stroke="none" />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  borderColor: '#1e293b',
                  borderRadius: '0.75rem',
                  color: '#f1f5f9',
                  fontSize: '12px',
                }}
              />
              <Legend
                verticalAlign="bottom"
                height={32}
                iconType="circle"
                wrapperStyle={{ fontSize: '12px', color: '#94a3b8' }}
              />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  )
}
