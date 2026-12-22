import { useCallback, useState } from 'react'
import type {
  MaxSearchResultsOption,
  UserPreferences,
} from '../types/settings'

export const PREFERENCES_STORAGE_KEY = 'veritasai.preferences'

export const DEFAULT_USER_PREFERENCES: UserPreferences = {
  maxSearchResults: 5,
  researchTimeoutSeconds: 30,
  enableFollowUpResearch: true,
  retryFailedSearches: true,
  minCredibilityScore: 40,
  deduplicateSources: true,
  allowLowCredibilitySources: true,
  showDuplicateEvidence: false,
}

function clamp(num: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, num))
}

function sanitizePreferences(raw: Partial<UserPreferences>): UserPreferences {
  const allowedResults: MaxSearchResultsOption[] = [5, 10, 15, 20]
  const maxResults = allowedResults.includes(
    raw.maxSearchResults as MaxSearchResultsOption,
  )
    ? (raw.maxSearchResults as MaxSearchResultsOption)
    : DEFAULT_USER_PREFERENCES.maxSearchResults

  return {
    maxSearchResults: maxResults,
    researchTimeoutSeconds:
      typeof raw.researchTimeoutSeconds === 'number'
        ? clamp(Math.round(raw.researchTimeoutSeconds), 10, 60)
        : DEFAULT_USER_PREFERENCES.researchTimeoutSeconds,
    enableFollowUpResearch:
      typeof raw.enableFollowUpResearch === 'boolean'
        ? raw.enableFollowUpResearch
        : DEFAULT_USER_PREFERENCES.enableFollowUpResearch,
    retryFailedSearches:
      typeof raw.retryFailedSearches === 'boolean'
        ? raw.retryFailedSearches
        : DEFAULT_USER_PREFERENCES.retryFailedSearches,
    minCredibilityScore:
      typeof raw.minCredibilityScore === 'number'
        ? clamp(Math.round(raw.minCredibilityScore), 0, 100)
        : DEFAULT_USER_PREFERENCES.minCredibilityScore,
    deduplicateSources:
      typeof raw.deduplicateSources === 'boolean'
        ? raw.deduplicateSources
        : DEFAULT_USER_PREFERENCES.deduplicateSources,
    allowLowCredibilitySources:
      typeof raw.allowLowCredibilitySources === 'boolean'
        ? raw.allowLowCredibilitySources
        : DEFAULT_USER_PREFERENCES.allowLowCredibilitySources,
    showDuplicateEvidence:
      typeof raw.showDuplicateEvidence === 'boolean'
        ? raw.showDuplicateEvidence
        : DEFAULT_USER_PREFERENCES.showDuplicateEvidence,
  }
}

function readStoredPreferences(): UserPreferences {
  if (typeof window === 'undefined') return DEFAULT_USER_PREFERENCES
  try {
    const raw = window.localStorage.getItem(PREFERENCES_STORAGE_KEY)
    if (!raw) return DEFAULT_USER_PREFERENCES
    const parsed = JSON.parse(raw) as Partial<UserPreferences>
    return sanitizePreferences(parsed)
  } catch {
    return DEFAULT_USER_PREFERENCES
  }
}

export function useUserSettings() {
  const [preferences, setPreferences] = useState<UserPreferences>(() =>
    readStoredPreferences(),
  )

  const updatePreferences = useCallback(
    (patch: Partial<UserPreferences>) => {
      setPreferences((prev) => {
        const next = sanitizePreferences({ ...prev, ...patch })
        try {
          window.localStorage.setItem(
            PREFERENCES_STORAGE_KEY,
            JSON.stringify(next),
          )
        } catch {
          // Ignore storage write errors.
        }
        return next
      })
    },
    [],
  )

  const resetPreferences = useCallback(() => {
    setPreferences(DEFAULT_USER_PREFERENCES)
    try {
      window.localStorage.setItem(
        PREFERENCES_STORAGE_KEY,
        JSON.stringify(DEFAULT_USER_PREFERENCES),
      )
    } catch {
      // Ignore storage write errors.
    }
  }, [])

  return {
    preferences,
    updatePreferences,
    resetPreferences,
  }
}
