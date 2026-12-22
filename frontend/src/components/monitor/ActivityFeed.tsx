import { Radio } from 'lucide-react'
import type { WebSocketEvent } from '../../types/websocket'
import Badge from '../common/Badge'
import Card from '../common/Card'

interface ActivityFeedProps {
  events: WebSocketEvent[]
}

function eventTone(event: WebSocketEvent) {
  if (event.event_type === 'error') return 'rose'
  if (event.event_type === 'warning') return 'amber'
  if (
    event.event_type === 'investigation_completed' ||
    event.event_type === 'agent_completed' ||
    event.event_type === 'analyst_completed' ||
    event.event_type === 'judge_completed'
  ) {
    return 'emerald'
  }
  return 'cyan'
}

export default function ActivityFeed({ events }: ActivityFeedProps) {
  return (
    <Card className="flex flex-col">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Radio className="h-4 w-4 text-emerald-400" aria-hidden="true" />
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Live Activity Feed
          </h3>
        </div>
        <span className="font-mono text-[11px] text-slate-400">
          Newest first
        </span>
      </div>

      <div className="mt-3 max-h-64 space-y-2 overflow-y-auto pr-1">
        {events.length === 0 ? (
          <p className="py-6 text-center text-xs text-slate-500 dark:text-slate-400">
            Waiting for real-time backend activity...
          </p>
        ) : (
          events.map((ev, idx) => (
            <div
              key={`${ev.timestamp}-${ev.event_type}-${idx}`}
              className="flex items-start justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2.5 text-xs dark:border-slate-800/80 dark:bg-obsidian-850/60"
            >
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge tone={eventTone(ev)}>{ev.agent}</Badge>
                  <span className="font-mono text-[10px] text-slate-400">
                    {ev.progress}%
                  </span>
                </div>
                <p className="text-slate-700 dark:text-slate-200">
                  {ev.message}
                </p>
              </div>
              <span className="shrink-0 font-mono text-[10px] text-slate-400">
                {new Date(ev.timestamp).toLocaleTimeString()}
              </span>
            </div>
          ))
        )}
      </div>
    </Card>
  )
}
