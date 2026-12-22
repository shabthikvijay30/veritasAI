import { Search } from 'lucide-react'
import type {
  MaxSearchResultsOption,
  UserPreferences,
} from '../../types/settings'
import SettingCard from './SettingCard'
import ToggleSetting from './ToggleSetting'

interface InvestigationSettingsProps {
  preferences: UserPreferences
  onChange: (patch: Partial<UserPreferences>) => void
}

const RESULT_OPTIONS: MaxSearchResultsOption[] = [5, 10, 15, 20]

export default function InvestigationSettings({
  preferences,
  onChange,
}: InvestigationSettingsProps) {
  return (
    <SettingCard
      title="Investigation Settings"
      subtitle="Configure search depth, execution timeouts, and follow-up preferences"
      icon={Search}
    >
      <div className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-obsidian-850/60">
            <label
              htmlFor="max-search-results"
              className="block text-sm font-medium text-slate-900 dark:text-slate-100"
            >
              Maximum Search Results
            </label>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Results requested per Tavily research query
            </p>
            <select
              id="max-search-results"
              value={preferences.maxSearchResults}
              onChange={(e) =>
                onChange({
                  maxSearchResults: Number(
                    e.target.value,
                  ) as MaxSearchResultsOption,
                })
              }
              className="mt-3 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-cyan-500 focus:outline-none dark:border-slate-700 dark:bg-obsidian-900 dark:text-slate-100"
            >
              {RESULT_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt} results per query
                </option>
              ))}
            </select>
          </div>

          <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-obsidian-850/60">
            <div className="flex items-center justify-between">
              <label
                htmlFor="research-timeout"
                className="text-sm font-medium text-slate-900 dark:text-slate-100"
              >
                Research Timeout
              </label>
              <span className="font-mono text-xs font-semibold text-cyan-600 dark:text-cyan-400">
                {preferences.researchTimeoutSeconds}s
              </span>
            </div>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Maximum wait time per search stage (10–60 seconds)
            </p>
            <input
              id="research-timeout"
              type="range"
              min={10}
              max={60}
              step={5}
              value={preferences.researchTimeoutSeconds}
              onChange={(e) =>
                onChange({ researchTimeoutSeconds: Number(e.target.value) })
              }
              className="mt-4 h-2 w-full cursor-pointer appearance-none rounded-lg bg-slate-200 accent-cyan-500 dark:bg-slate-800"
            />
            <div className="mt-1 flex justify-between font-mono text-[10px] text-slate-400">
              <span>10s</span>
              <span>35s</span>
              <span>60s</span>
            </div>
          </div>
        </div>

        <ToggleSetting
          id="enable-followup-research"
          label="Enable Follow-up Research"
          description="Allow Critical Analyst to trigger one targeted gap-fill search round"
          checked={preferences.enableFollowUpResearch}
          onChange={(checked) => onChange({ enableFollowUpResearch: checked })}
        />

        <ToggleSetting
          id="retry-failed-searches"
          label="Retry Failed Searches"
          description="Automatically retry transient search timeouts and rate-limit errors"
          checked={preferences.retryFailedSearches}
          onChange={(checked) => onChange({ retryFailedSearches: checked })}
        />
      </div>
    </SettingCard>
  )
}
