import { Shield } from 'lucide-react'
import type { UserPreferences } from '../../types/settings'
import SettingCard from './SettingCard'
import ToggleSetting from './ToggleSetting'

interface EvidenceSettingsProps {
  preferences: UserPreferences
  onChange: (patch: Partial<UserPreferences>) => void
}

export default function EvidenceSettings({
  preferences,
  onChange,
}: EvidenceSettingsProps) {
  return (
    <SettingCard
      title="Evidence Settings"
      subtitle="Set credibility thresholds and duplicate source handling preferences"
      icon={Shield}
    >
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-obsidian-850/60">
          <div className="flex items-center justify-between">
            <label
              htmlFor="min-credibility-score"
              className="text-sm font-medium text-slate-900 dark:text-slate-100"
            >
              Minimum Credibility Score
            </label>
            <span className="font-mono text-xs font-semibold text-emerald-600 dark:text-emerald-400">
              {preferences.minCredibilityScore} / 100
            </span>
          </div>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            Preferred deterministic credibility threshold for highlighted sources
          </p>
          <input
            id="min-credibility-score"
            type="range"
            min={0}
            max={100}
            step={5}
            value={preferences.minCredibilityScore}
            onChange={(e) =>
              onChange({ minCredibilityScore: Number(e.target.value) })
            }
            className="mt-4 h-2 w-full cursor-pointer appearance-none rounded-lg bg-slate-200 accent-emerald-500 dark:bg-slate-800"
          />
          <div className="mt-1 flex justify-between font-mono text-[10px] text-slate-400">
            <span>0</span>
            <span>50</span>
            <span>100</span>
          </div>
        </div>

        <ToggleSetting
          id="deduplicate-sources"
          label="Deduplicate Sources"
          description="Collapse identical canonical URLs and syndicated copies into single EVID IDs"
          checked={preferences.deduplicateSources}
          onChange={(checked) => onChange({ deduplicateSources: checked })}
        />

        <ToggleSetting
          id="allow-low-credibility"
          label="Allow Low Credibility Sources"
          description="Retain personal blogs and unclassified domains for Analyst auditing"
          checked={preferences.allowLowCredibilitySources}
          onChange={(checked) =>
            onChange({ allowLowCredibilitySources: checked })
          }
        />

        <ToggleSetting
          id="show-duplicate-evidence"
          label="Show Duplicate Evidence"
          description="Include deduplicated source entries by default in Evidence Explorer"
          checked={preferences.showDuplicateEvidence}
          onChange={(checked) => onChange({ showDuplicateEvidence: checked })}
        />
      </div>
    </SettingCard>
  )
}
