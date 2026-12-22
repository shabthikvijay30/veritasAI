import { RefreshCw, Wifi, WifiOff } from 'lucide-react'
import type { UseInvestigationStreamResult } from '../../hooks/useInvestigationStream'
import Card from '../common/Card'
import SectionHeader from '../common/SectionHeader'
import ActivityFeed from './ActivityFeed'
import AgentCard from './AgentCard'
import EventLog from './EventLog'
import ProgressTracker from './ProgressTracker'
import Timeline from './Timeline'

interface LiveAgentMonitorProps {
  stream: UseInvestigationStreamResult
}

export default function LiveAgentMonitor({ stream }: LiveAgentMonitorProps) {
  const {
    connectionState,
    connectionError,
    progress,
    currentStage,
    stageLabel,
    agents,
    activityFeed,
    eventLog,
    isCompleted,
    reconnect,
  } = stream

  const runningCount = agents.filter((a) => a.status === 'RUNNING').length
  const completedCount = agents.filter((a) => a.status === 'COMPLETED').length

  const statusPill = () => {
    switch (connectionState) {
      case 'connected':
        return (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 font-mono text-[11px] text-emerald-600 dark:text-emerald-300">
            <Wifi className="h-3.5 w-3.5" aria-hidden="true" />
            Live Connected
          </span>
        )
      case 'reconnecting':
      case 'connecting':
        return (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 font-mono text-[11px] text-cyan-600 dark:text-cyan-300">
            <RefreshCw className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            {connectionState === 'reconnecting' ? 'Reconnecting' : 'Connecting'}
          </span>
        )
      case 'error':
        return (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/30 bg-rose-500/10 px-2.5 py-1 font-mono text-[11px] text-rose-600 dark:text-rose-300">
            <WifiOff className="h-3.5 w-3.5" aria-hidden="true" />
            Stream Disconnected
          </span>
        )
      default:
        return (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-300 bg-slate-100 px-2.5 py-1 font-mono text-[11px] text-slate-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
            Stream Closed
          </span>
        )
    }
  }

  return (
    <section aria-label="Live Agent Monitor" className="space-y-4">
      <SectionHeader
        title="Live Agent Execution Monitor"
        subtitle={`Running: ${runningCount} · Completed: ${completedCount}/4`}
        actions={
          <div className="flex items-center gap-2">
            {statusPill()}
            {(connectionState === 'error' ||
              connectionState === 'disconnected') &&
              !isCompleted && (
                <button
                  type="button"
                  onClick={reconnect}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-semibold text-cyan-700 hover:bg-cyan-500/20 dark:text-cyan-300"
                >
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                  Reconnect
                </button>
              )}
          </div>
        }
      />

      {connectionError && !isCompleted && (
        <Card className="border-amber-500/30 bg-amber-500/5 py-3">
          <p className="text-xs text-amber-700 dark:text-amber-300">
            {connectionError} Report details remain accessible via REST refresh.
          </p>
        </Card>
      )}

      <Card className="space-y-5">
        <ProgressTracker progress={progress} stageLabel={stageLabel} />
        <Timeline currentStage={currentStage} isCompleted={isCompleted} />
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {agents.map((agent) => (
          <AgentCard key={agent.key} agent={agent} />
        ))}
      </div>

      <ActivityFeed events={activityFeed} />
      <EventLog events={eventLog} />
    </section>
  )
}
