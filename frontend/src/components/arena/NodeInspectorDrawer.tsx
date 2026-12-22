import { Clock, Crosshair, ExternalLink, X } from 'lucide-react'
import type { EvidenceRecordDTO } from '../../types/investigation'
import { formatDateTime, formatDurationMs } from '../../utils/format'
import {
  ARENA_NODE_CONFIGS,
  type ArenaNodeId,
  type ArenaNodeState,
} from './arenaTypes'

interface NodeInspectorDrawerProps {
  nodeState: ArenaNodeState | null
  evidenceById: Record<string, EvidenceRecordDTO>
  onClose: () => void
  onFocusCamera: (id: ArenaNodeId) => void
}

export default function NodeInspectorDrawer({
  nodeState,
  evidenceById,
  onClose,
  onFocusCamera,
}: NodeInspectorDrawerProps) {
  if (!nodeState) return null
  const config = ARENA_NODE_CONFIGS[nodeState.id]
  const linkedEvidence = nodeState.evidenceIds
    .map((id) => evidenceById[id])
    .filter((item): item is EvidenceRecordDTO => Boolean(item))

  return (
    <aside
      aria-label="Node Inspector"
      className="pointer-events-auto absolute bottom-16 left-4 top-20 z-20 flex w-80 max-w-[calc(100%-2rem)] flex-col overflow-hidden rounded-2xl border border-slate-700/80 bg-slate-950/92 shadow-2xl backdrop-blur-xl"
    >
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <div className="flex items-center gap-2.5">
          <span
            className="h-2.5 w-2.5 rounded-full"
            style={{ backgroundColor: config.accentColor }}
          />
          <div>
            <h3 className="text-xs font-semibold text-white">{config.label}</h3>
            <p className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
              {nodeState.status}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close inspector"
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4 text-xs text-slate-300">
        <div className="flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-slate-400">
            <Clock className="h-3.5 w-3.5" />
            {nodeState.durationMs !== null
              ? formatDurationMs(nodeState.durationMs)
              : '—'}
          </span>
          <button
            type="button"
            onClick={() => onFocusCamera(nodeState.id)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-1 text-[11px] font-semibold text-cyan-200 hover:bg-cyan-500/25"
          >
            <Crosshair className="h-3 w-3" />
            Focus Camera
          </button>
        </div>

        <div>
          <p className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
            Activity
          </p>
          <p className="mt-1 leading-relaxed text-slate-200">
            {nodeState.activity}
          </p>
        </div>

        {(nodeState.startedAt || nodeState.completedAt) && (
          <div className="grid grid-cols-1 gap-1.5 rounded-xl border border-slate-800 bg-slate-900/70 p-2.5 text-[11px]">
            {nodeState.startedAt && (
              <p>
                <span className="text-slate-500">Started:</span>{' '}
                {formatDateTime(nodeState.startedAt)}
              </p>
            )}
            {nodeState.completedAt && (
              <p>
                <span className="text-slate-500">Completed:</span>{' '}
                {formatDateTime(nodeState.completedAt)}
              </p>
            )}
          </div>
        )}

        {nodeState.inputsSummary && (
          <div>
            <p className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
              Input
            </p>
            <p className="mt-1 rounded-lg border border-slate-800 bg-slate-900/60 p-2 text-[11px] text-slate-300">
              {nodeState.inputsSummary}
            </p>
          </div>
        )}

        {nodeState.outputsSummary && (
          <div>
            <p className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
              Output
            </p>
            <p className="mt-1 rounded-lg border border-slate-800 bg-slate-900/60 p-2 text-[11px] text-slate-300">
              {nodeState.outputsSummary}
            </p>
          </div>
        )}

        {nodeState.errors.length > 0 && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-2.5 text-rose-200">
            <p className="font-mono text-[10px] uppercase tracking-wider">
              Errors / Warnings
            </p>
            <ul className="mt-1 list-disc space-y-1 pl-4 text-[11px]">
              {nodeState.errors.map((err, idx) => (
                <li key={idx}>{err}</li>
              ))}
            </ul>
          </div>
        )}

        {linkedEvidence.length > 0 && (
          <div>
            <p className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
              Linked Evidence ({linkedEvidence.length})
            </p>
            <div className="mt-1.5 space-y-2">
              {linkedEvidence.slice(0, 6).map((ev) => (
                <a
                  key={ev.evidence_id}
                  href={ev.canonical_url || ev.url}
                  target="_blank"
                  rel="noreferrer"
                  className="block rounded-xl border border-slate-800 bg-slate-900/70 p-2.5 transition-colors hover:border-cyan-500/40"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[10px] font-semibold text-cyan-300">
                      {ev.evidence_id}
                    </span>
                    <ExternalLink className="h-3 w-3 text-slate-400" />
                  </div>
                  <p className="mt-1 line-clamp-2 text-[11px] font-medium text-slate-200">
                    {ev.title}
                  </p>
                  <p className="mt-0.5 text-[10px] text-slate-400">
                    {ev.publisher} • Score {ev.credibility_score}/100
                  </p>
                </a>
              ))}
            </div>
          </div>
        )}
      </div>
    </aside>
  )
}
