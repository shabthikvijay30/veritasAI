import { useState } from 'react'
import { ChevronDown, ChevronUp, Terminal } from 'lucide-react'
import type { WebSocketEvent } from '../../types/websocket'
import Card from '../common/Card'

interface EventLogProps {
  events: WebSocketEvent[]
}

export default function EventLog({ events }: EventLogProps) {
  const [expanded, setExpanded] = useState(false)

  return (
    <Card padded={false}>
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between px-5 py-3.5 text-left text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:text-slate-200 dark:hover:bg-obsidian-850/60"
      >
        <span className="inline-flex items-center gap-2 font-mono uppercase tracking-wider">
          <Terminal className="h-3.5 w-3.5 text-cyan-400" aria-hidden="true" />
          WebSocket Event Log ({events.length})
        </span>
        {expanded ? (
          <ChevronUp className="h-4 w-4 text-slate-400" />
        ) : (
          <ChevronDown className="h-4 w-4 text-slate-400" />
        )}
      </button>

      {expanded && (
        <div className="max-h-60 overflow-y-auto border-t border-slate-200 bg-slate-950 p-4 font-mono text-[11px] text-slate-300 dark:border-slate-800/80">
          {events.length === 0 ? (
            <p className="text-slate-500">No WebSocket frames received yet.</p>
          ) : (
            <div className="space-y-1.5">
              {events.map((ev, idx) => (
                <div
                  key={`${ev.timestamp}-${idx}`}
                  className="flex flex-wrap items-baseline gap-2 border-b border-slate-800/60 pb-1"
                >
                  <span className="text-slate-500">
                    [{new Date(ev.timestamp).toLocaleTimeString()}]
                  </span>
                  <span className="text-cyan-400">{ev.event_type}</span>
                  <span className="text-emerald-400">[{ev.agent}]</span>
                  <span className="text-slate-300">{ev.message}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </Card>
  )
}
