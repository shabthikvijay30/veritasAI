import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  XCircle,
} from 'lucide-react'
import type { AgentRuntimeState } from '../../types/websocket'
import { formatDurationMs } from '../../utils/format'
import Badge from '../common/Badge'
import Card from '../common/Card'

interface AgentCardProps {
  agent: AgentRuntimeState
}

export default function AgentCard({ agent }: AgentCardProps) {
  const renderIcon = () => {
    switch (agent.status) {
      case 'RUNNING':
        return (
          <Loader2
            className="h-4 w-4 animate-spin text-cyan-400"
            aria-hidden="true"
          />
        )
      case 'COMPLETED':
        return (
          <CheckCircle2
            className="h-4 w-4 text-emerald-400"
            aria-hidden="true"
          />
        )
      case 'WARNING':
        return (
          <AlertTriangle
            className="h-4 w-4 text-amber-400"
            aria-hidden="true"
          />
        )
      case 'FAILED':
        return (
          <XCircle className="h-4 w-4 text-rose-400" aria-hidden="true" />
        )
      default:
        return <Clock className="h-4 w-4 text-slate-400" aria-hidden="true" />
    }
  }

  const badgeTone =
    agent.status === 'COMPLETED'
      ? 'emerald'
      : agent.status === 'RUNNING'
        ? 'cyan'
        : agent.status === 'WARNING'
          ? 'amber'
          : agent.status === 'FAILED'
            ? 'rose'
            : 'slate'

  return (
    <Card
      className={`flex flex-col justify-between gap-3 ${
        agent.status === 'RUNNING'
          ? 'border-cyan-500/40 dark:border-cyan-500/40'
          : ''
      }`}
    >
      <div className="space-y-2.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {renderIcon()}
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              {agent.label}
            </h3>
          </div>
          <Badge tone={badgeTone}>{agent.status}</Badge>
        </div>

        <p className="line-clamp-2 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
          {agent.activity}
        </p>
      </div>

      <div className="flex items-center justify-between border-t border-slate-200 pt-2.5 font-mono text-[11px] text-slate-500 dark:border-slate-800/80 dark:text-slate-400">
        <span>
          Duration: {formatDurationMs(agent.durationMs)}
        </span>
        {agent.evidenceCount !== null && (
          <span className="text-cyan-600 dark:text-cyan-400">
            {agent.evidenceCount} sources
          </span>
        )}
      </div>
    </Card>
  )
}
