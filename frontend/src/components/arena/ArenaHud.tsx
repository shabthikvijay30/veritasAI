import {
  Eye,
  EyeOff,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  RotateCcw,
  Sparkles,
} from 'lucide-react'
import { useMemo } from 'react'
import { formatDateTime } from '../../utils/format'
import {
  ARENA_NODE_CONFIGS,
  type ArenaEdgeId,
  type ArenaNodeId,
  type ArenaTransferEvent,
} from './arenaTypes'

interface ArenaHudProps {
  claim: string
  status: string
  elapsedSeconds: number
  isLive: boolean
  isReplaying: boolean
  isFullscreen: boolean
  showLabels: boolean
  showFlowParticles: boolean
  transfers: ArenaTransferEvent[]
  highlightedEdgeId: ArenaEdgeId | null
  hasTargetedResearch: boolean
  onToggleReplay: () => void
  onToggleFullscreen: () => void
  onResetView: () => void
  onToggleLabels: () => void
  onToggleFlowParticles: () => void
  onSelectTransfer: (transfer: ArenaTransferEvent) => void
}

interface CondensedTransfer {
  key: string
  primary: ArenaTransferEvent
  summary: string
}

function condenseTransfers(
  transfers: ArenaTransferEvent[],
): CondensedTransfer[] {
  const result: CondensedTransfer[] = []
  for (let i = 0; i < transfers.length; i += 1) {
    const current = transfers[i]
    const next = transfers[i + 1]
    if (
      current.fromNode === 'normalize_claim' &&
      next &&
      next.fromNode === 'normalize_claim'
    ) {
      result.push({
        key: `${current.transferId}-${next.transferId}`,
        primary: current,
        summary: 'Dispatched normalized claim to PRO & CON Researchers.',
      })
      i += 1
      continue
    }
    result.push({
      key: current.transferId,
      primary: current,
      summary: current.summary,
    })
  }
  return result
}

export default function ArenaHud({
  claim,
  status,
  elapsedSeconds,
  isLive,
  isReplaying,
  isFullscreen,
  showLabels,
  showFlowParticles,
  transfers,
  highlightedEdgeId,
  hasTargetedResearch,
  onToggleReplay,
  onToggleFullscreen,
  onResetView,
  onToggleLabels,
  onToggleFlowParticles,
  onSelectTransfer,
}: ArenaHudProps) {
  const condensed = useMemo(() => condenseTransfers(transfers), [transfers])

  const legendItems: Array<{ id: ArenaNodeId; label: string; color: string }> =
    [
      { id: 'normalize_claim', label: 'Normalize', color: '#3b82f6' },
      { id: 'pro_researcher', label: 'PRO', color: '#10b981' },
      { id: 'con_researcher', label: 'CON', color: '#f43f5e' },
      { id: 'merge_evidence', label: 'Merge', color: '#06b6d4' },
      { id: 'critical_analyst', label: 'Analyst', color: '#a855f7' },
      ...(hasTargetedResearch
        ? [
            {
              id: 'targeted_research' as ArenaNodeId,
              label: 'Targeted',
              color: '#f59e0b',
            },
          ]
        : []),
      { id: 'judge', label: 'Judge', color: '#eab308' },
    ]

  return (
    <div className="pointer-events-none absolute inset-0 z-10 flex flex-col justify-between p-4">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="pointer-events-auto flex items-center gap-2.5 rounded-xl border border-slate-700/80 bg-slate-950/85 px-3.5 py-2 backdrop-blur-md">
          <span className="h-2 w-2 rounded-full bg-cyan-400" />
          <span className="text-xs font-semibold tracking-wide text-white">
            VERITASAI
          </span>
          <span className="rounded-full border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
            3D Workflow Arena
          </span>
        </div>

        <div className="pointer-events-auto flex items-center gap-2">
          <span className="rounded-xl border border-slate-700/80 bg-slate-950/85 px-3 py-1.5 font-mono text-xs text-slate-200 backdrop-blur-md">
            {isLive ? 'Live' : 'Completed'} • {elapsedSeconds}s
          </span>

          <button
            type="button"
            onClick={onToggleReplay}
            disabled={transfers.length === 0}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/85 px-3 py-1.5 text-xs font-semibold text-slate-200 backdrop-blur-md hover:border-cyan-500/50 disabled:opacity-50"
          >
            {isReplaying ? (
              <>
                <Pause className="h-3.5 w-3.5 text-amber-400" />
                Pause
              </>
            ) : (
              <>
                <Play className="h-3.5 w-3.5 text-emerald-400" />
                Replay
              </>
            )}
          </button>

          <button
            type="button"
            onClick={onToggleFullscreen}
            aria-label={isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/85 px-3 py-1.5 text-xs font-semibold text-slate-200 backdrop-blur-md hover:border-cyan-500/50"
          >
            {isFullscreen ? (
              <Minimize2 className="h-3.5 w-3.5" />
            ) : (
              <Maximize2 className="h-3.5 w-3.5" />
            )}
            Fullscreen
          </button>
        </div>
      </div>

      {/* Middle Row: Top-left claim card + Right Communication Flow */}
      <div className="my-3 flex flex-1 items-start justify-between gap-4 overflow-hidden">
        <div className="pointer-events-auto max-w-xs rounded-2xl border border-slate-700/80 bg-slate-950/85 p-3.5 backdrop-blur-md">
          <div className="flex items-center justify-between gap-2">
            <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
              Active Investigation
            </span>
            <span className="rounded-full border border-emerald-500/35 bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
              {status}
            </span>
          </div>
          <p className="mt-1.5 line-clamp-3 text-xs font-medium leading-relaxed text-slate-100">
            {claim}
          </p>
        </div>

        <aside
          aria-label="Communication Flow"
          className="pointer-events-auto flex max-h-full w-72 flex-col overflow-hidden rounded-2xl border border-slate-700/80 bg-slate-950/88 backdrop-blur-md max-md:hidden"
        >
          <div className="border-b border-slate-800 px-3.5 py-2.5">
            <h3 className="font-mono text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
              Communication Flow
            </h3>
          </div>
          <div className="flex-1 space-y-2 overflow-y-auto p-3">
            {condensed.length === 0 ? (
              <p className="text-[11px] text-slate-400">
                Waiting for agent handoffs...
              </p>
            ) : (
              condensed.map(({ key, primary, summary }) => {
                const cfg = ARENA_NODE_CONFIGS[primary.fromNode]
                const isActive = highlightedEdgeId === primary.edgeId
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => onSelectTransfer(primary)}
                    className={`w-full rounded-xl border p-2.5 text-left transition-colors ${
                      isActive
                        ? 'border-cyan-400/70 bg-cyan-500/15'
                        : 'border-slate-800 bg-slate-900/70 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-100">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{ backgroundColor: cfg.accentColor }}
                        />
                        {cfg.shortLabel} →{' '}
                        {ARENA_NODE_CONFIGS[primary.toNode].shortLabel}
                      </span>
                      <span className="font-mono text-[9px] text-slate-400">
                        {formatDateTime(primary.timestamp).split(',').pop()?.trim()}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] leading-snug text-slate-300">
                      {summary}
                    </p>
                    {primary.evidenceIds.length > 0 && (
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {primary.evidenceIds.slice(0, 3).map((evId) => (
                          <span
                            key={evId}
                            className="rounded border border-cyan-500/35 bg-cyan-500/10 px-1.5 py-0.5 font-mono text-[9px] text-cyan-300"
                          >
                            {evId}
                          </span>
                        ))}
                      </div>
                    )}
                  </button>
                )
              })
            )}
          </div>
        </aside>
      </div>

      {/* Bottom Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="pointer-events-auto flex flex-wrap items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-950/85 px-3 py-1.5 text-[11px] text-slate-300 backdrop-blur-md">
          <span className="hidden text-slate-400 sm:inline">
            Drag to rotate • Scroll to zoom • Click node to inspect
          </span>
          <button
            type="button"
            onClick={onResetView}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] font-medium text-slate-200 hover:border-cyan-500/50"
          >
            <RotateCcw className="h-3 w-3" />
            Reset View
          </button>
          <button
            type="button"
            onClick={onToggleLabels}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] font-medium text-slate-200 hover:border-cyan-500/50"
          >
            {showLabels ? (
              <Eye className="h-3 w-3 text-cyan-400" />
            ) : (
              <EyeOff className="h-3 w-3 text-slate-400" />
            )}
            Labels
          </button>
          <button
            type="button"
            onClick={onToggleFlowParticles}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] font-medium text-slate-200 hover:border-cyan-500/50"
          >
            <Sparkles
              className={`h-3 w-3 ${showFlowParticles ? 'text-emerald-400' : 'text-slate-400'}`}
            />
            Flow
          </button>
        </div>

        <div className="pointer-events-auto flex flex-wrap items-center gap-3 rounded-xl border border-slate-700/80 bg-slate-950/85 px-3 py-1.5 backdrop-blur-md">
          {legendItems.map((item) => (
            <span
              key={item.id}
              className="inline-flex items-center gap-1.5 text-[11px] text-slate-300"
            >
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: item.color }}
              />
              {item.label}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}
