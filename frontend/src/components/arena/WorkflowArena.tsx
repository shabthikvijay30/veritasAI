import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import type { InvestigationDetailDTO } from '../../types/investigation'
import type { UseInvestigationStreamResult } from '../../hooks/useInvestigationStream'
import LoadingSpinner from '../common/LoadingSpinner'
import ArenaHud from './ArenaHud'
import { buildArenaStateFromInvestigation } from './arenaReconstruction'
import type {
  ArenaEdgeId,
  ArenaNodeId,
  ArenaTransferEvent,
} from './arenaTypes'
import NodeInspectorDrawer from './NodeInspectorDrawer'

const ArenaCanvas = lazy(() => import('./ArenaCanvas'))

interface WorkflowArenaProps {
  investigation: InvestigationDetailDTO
  stream: UseInvestigationStreamResult
}

export default function WorkflowArena({
  investigation,
  stream,
}: WorkflowArenaProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [selectedNodeId, setSelectedNodeId] = useState<ArenaNodeId | null>(null)
  const [highlightedEdgeId, setHighlightedEdgeId] =
    useState<ArenaEdgeId | null>(null)
  const [focusTarget, setFocusTarget] = useState<ArenaNodeId | null>(null)
  const [resetSignal, setResetSignal] = useState(0)
  const [showLabels, setShowLabels] = useState(true)
  const [showFlowParticles, setShowFlowParticles] = useState(true)
  const [isFullscreen, setIsFullscreen] = useState(false)

  const [isReplaying, setIsReplaying] = useState(false)
  const [replayIndex, setReplayIndex] = useState<number | undefined>(undefined)

  const isLive =
    investigation.status === 'PENDING' || investigation.status === 'RUNNING'

  const baseGraphState = useMemo(
    () =>
      buildArenaStateFromInvestigation(
        investigation,
        stream.chronologicalEvents,
      ),
    [investigation, stream.chronologicalEvents],
  )

  const graphState = useMemo(() => {
    if (replayIndex === undefined) return baseGraphState
    return buildArenaStateFromInvestigation(
      investigation,
      stream.chronologicalEvents,
      replayIndex,
    )
  }, [baseGraphState, investigation, replayIndex, stream.chronologicalEvents])

  const totalSteps =
    stream.chronologicalEvents.length > 0
      ? stream.chronologicalEvents.length
      : baseGraphState.transfers.length

  useEffect(() => {
    if (!isReplaying) return
    const timer = window.setInterval(() => {
      setReplayIndex((prev) => {
        const next = (prev ?? 0) + 1
        if (next >= totalSteps) {
          setIsReplaying(false)
          return undefined
        }
        return next
      })
    }, 900)
    return () => window.clearInterval(timer)
  }, [isReplaying, totalSteps])

  useEffect(() => {
    const handleFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement))
    }
    document.addEventListener('fullscreenchange', handleFsChange)
    return () => document.removeEventListener('fullscreenchange', handleFsChange)
  }, [])

  const handleToggleReplay = () => {
    if (isReplaying) {
      setIsReplaying(false)
      return
    }
    setReplayIndex(1)
    setIsReplaying(true)
  }

  const handleToggleFullscreen = async () => {
    const el = containerRef.current
    if (!el) return
    try {
      if (!document.fullscreenElement) {
        await el.requestFullscreen()
      } else {
        await document.exitFullscreen()
      }
    } catch {
      // Fullscreen may be blocked in headless/restricted environments
    }
  }

  const handleSelectTransfer = (transfer: ArenaTransferEvent) => {
    setHighlightedEdgeId(transfer.edgeId)
    setSelectedNodeId(transfer.toNode)
    setFocusTarget(transfer.toNode)
  }

  const elapsedSeconds = useMemo(() => {
    if (investigation.duration_ms !== null) {
      return Math.max(1, Math.round(investigation.duration_ms / 1000))
    }
    return Math.max(1, Math.round(stream.progress / 10))
  }, [investigation.duration_ms, stream.progress])

  return (
    <section
      ref={containerRef}
      aria-label="3D Workflow Arena"
      className={`relative overflow-hidden rounded-2xl border border-slate-800 bg-[#060A14] shadow-2xl ${
        isFullscreen ? 'h-screen w-screen rounded-none' : 'h-[640px] w-full'
      }`}
    >
      <Suspense
        fallback={
          <div className="flex h-full w-full items-center justify-center bg-[#060A14]">
            <LoadingSpinner label="Initializing 3D Workflow Arena..." size="lg" />
          </div>
        }
      >
        <ArenaCanvas
          graphState={graphState}
          selectedNodeId={selectedNodeId}
          highlightedEdgeId={highlightedEdgeId}
          focusTarget={focusTarget}
          resetSignal={resetSignal}
          showLabels={showLabels}
          showFlowParticles={showFlowParticles}
          onSelectNode={(id) => {
            setSelectedNodeId(id)
            if (id) setHighlightedEdgeId(null)
          }}
        />
      </Suspense>

      <ArenaHud
        claim={investigation.claim}
        status={investigation.status}
        elapsedSeconds={elapsedSeconds}
        isLive={isLive}
        isReplaying={isReplaying}
        isFullscreen={isFullscreen}
        showLabels={showLabels}
        showFlowParticles={showFlowParticles}
        transfers={graphState.transfers}
        highlightedEdgeId={highlightedEdgeId}
        hasTargetedResearch={graphState.triggeredTargetedResearch}
        onToggleReplay={handleToggleReplay}
        onToggleFullscreen={() => void handleToggleFullscreen()}
        onResetView={() => {
          setFocusTarget(null)
          setHighlightedEdgeId(null)
          setResetSignal((n) => n + 1)
        }}
        onToggleLabels={() => setShowLabels((v) => !v)}
        onToggleFlowParticles={() => setShowFlowParticles((v) => !v)}
        onSelectTransfer={handleSelectTransfer}
      />

      <NodeInspectorDrawer
        nodeState={selectedNodeId ? graphState.nodes[selectedNodeId] : null}
        evidenceById={graphState.evidenceById}
        onClose={() => setSelectedNodeId(null)}
        onFocusCamera={(id) => setFocusTarget(id)}
      />
    </section>
  )
}
