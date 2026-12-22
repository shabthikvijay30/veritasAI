import { useCallback, useEffect, useState } from 'react'
import { RotateCcw, Settings as SettingsIcon } from 'lucide-react'
import SectionHeader from '../components/common/SectionHeader'
import AboutPanel from '../components/settings/AboutPanel'
import AppearanceSettings from '../components/settings/AppearanceSettings'
import DiagnosticsPanel from '../components/settings/DiagnosticsPanel'
import EvidenceSettings from '../components/settings/EvidenceSettings'
import InvestigationSettings from '../components/settings/InvestigationSettings'
import ServiceStatusCard from '../components/settings/ServiceStatusCard'
import { useUserSettings } from '../hooks/useUserSettings'
import { extractApiErrorMessage } from '../services/apiClient'
import {
  getSystemStatus,
  runSystemDiagnostics,
} from '../services/settingsApi'
import type {
  DiagnosticsResponse,
  SystemStatusResponse,
} from '../types/settings'

export default function Settings() {
  const { preferences, updatePreferences, resetPreferences } = useUserSettings()

  const [systemStatus, setSystemStatus] =
    useState<SystemStatusResponse | null>(null)
  const [statusLoading, setStatusLoading] = useState<boolean>(true)
  const [statusError, setStatusError] = useState<string | null>(null)
  const [lastChecked, setLastChecked] = useState<string | null>(null)

  const [diagnostics, setDiagnostics] = useState<DiagnosticsResponse | null>(
    null,
  )
  const [diagnosticsRunning, setDiagnosticsRunning] = useState<boolean>(false)
  const [diagnosticsError, setDiagnosticsError] = useState<string | null>(null)

  const fetchSystemStatus = useCallback(async () => {
    setStatusLoading(true)
    setStatusError(null)
    try {
      const data = await getSystemStatus()
      setSystemStatus(data)
      setLastChecked(new Date().toISOString())
    } catch (err) {
      setStatusError(extractApiErrorMessage(err))
    } finally {
      setStatusLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchSystemStatus()
  }, [fetchSystemStatus])

  const handleRunDiagnostics = useCallback(async () => {
    setDiagnosticsRunning(true)
    setDiagnosticsError(null)
    try {
      const report = await runSystemDiagnostics()
      setDiagnostics(report)
      await fetchSystemStatus()
    } catch (err) {
      setDiagnosticsError(extractApiErrorMessage(err))
    } finally {
      setDiagnosticsRunning(false)
    }
  }, [fetchSystemStatus])

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Platform Settings & Diagnostics"
        subtitle="Manage workspace appearance, research preferences, live AI service readiness, and system health"
        actions={
          <div className="flex items-center gap-2">
            <span className="hidden items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1.5 font-mono text-[11px] text-slate-500 dark:border-slate-800 dark:bg-obsidian-900 dark:text-slate-400 sm:inline-flex">
              <SettingsIcon className="h-3.5 w-3.5 text-cyan-400" aria-hidden="true" />
              Saved locally
            </span>
            <button
              type="button"
              onClick={resetPreferences}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50 dark:border-slate-800 dark:bg-obsidian-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Reset Defaults
            </button>
          </div>
        }
      />

      <AppearanceSettings />

      <div className="grid gap-6 xl:grid-cols-2">
        <InvestigationSettings
          preferences={preferences}
          onChange={updatePreferences}
        />
        <EvidenceSettings
          preferences={preferences}
          onChange={updatePreferences}
        />
      </div>

      <ServiceStatusCard
        status={systemStatus}
        loading={statusLoading}
        error={statusError}
        lastChecked={lastChecked}
        onRefresh={() => void fetchSystemStatus()}
      />

      <DiagnosticsPanel
        diagnostics={diagnostics}
        running={diagnosticsRunning}
        error={diagnosticsError}
        onRunCheck={() => void handleRunDiagnostics()}
      />

      <AboutPanel status={systemStatus} />
    </div>
  )
}
