import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, Loader2, ShieldCheck, Sparkles } from 'lucide-react'
import Card from '../components/common/Card'
import ErrorBanner from '../components/common/ErrorBanner'
import SectionHeader from '../components/common/SectionHeader'
import { extractApiErrorMessage } from '../services/apiClient'
import { createInvestigation } from '../services/investigationApi'

const MIN_CLAIM_LENGTH = 10
const MAX_CLAIM_LENGTH = 600

const SAMPLE_CLAIMS = [
  'Regular aerobic exercise reduces resting systolic blood pressure in adults.',
  '5G cellular towers transmit viral infections between people.',
  'Drinking four cups of coffee daily guarantees complete protection against heart disease.',
]

export default function NewInvestigation() {
  const navigate = useNavigate()
  const [claim, setClaim] = useState('')
  const [validationError, setValidationError] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const trimmedLength = claim.trim().length
  const remaining = MAX_CLAIM_LENGTH - claim.length

  const validateClaim = (value: string): string | null => {
    const trimmed = value.trim()
    if (!trimmed) {
      return 'Please enter a claim to investigate.'
    }
    if (trimmed.length < MIN_CLAIM_LENGTH) {
      return `Claim must be at least ${MIN_CLAIM_LENGTH} characters (currently ${trimmed.length}).`
    }
    if (trimmed.length > MAX_CLAIM_LENGTH) {
      return `Claim cannot exceed ${MAX_CLAIM_LENGTH} characters.`
    }
    return null
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setSubmitError(null)

    const err = validateClaim(claim)
    if (err) {
      setValidationError(err)
      return
    }

    setValidationError(null)
    setSubmitting(true)
    try {
      const response = await createInvestigation({ claim: claim.trim() })
      navigate(`/investigation/${response.investigation_id}`)
    } catch (apiErr) {
      setSubmitError(extractApiErrorMessage(apiErr))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <SectionHeader
        title="Launch New Fact-Check Investigation"
        subtitle="Submit a viral claim or statement for independent PRO/CON evidence gathering, critical auditing, and judge synthesis."
      />

      {submitError && <ErrorBanner message={submitError} />}

      <Card>
        <form onSubmit={(e) => void handleSubmit(e)} noValidate className="space-y-5">
          <div>
            <div className="mb-2 flex items-center justify-between">
              <label
                htmlFor="claim-input"
                className="text-sm font-semibold text-slate-900 dark:text-slate-100"
              >
                Claim to Verify
              </label>
              <span
                className={`font-mono text-xs ${
                  remaining < 0
                    ? 'text-rose-500'
                    : trimmedLength >= MIN_CLAIM_LENGTH
                      ? 'text-emerald-500 dark:text-emerald-400'
                      : 'text-slate-400'
                }`}
                aria-live="polite"
              >
                {claim.length} / {MAX_CLAIM_LENGTH}
              </span>
            </div>

            <textarea
              id="claim-input"
              rows={5}
              value={claim}
              onChange={(e) => {
                setClaim(e.target.value)
                if (validationError) {
                  setValidationError(null)
                }
              }}
              maxLength={MAX_CLAIM_LENGTH + 50}
              placeholder="Enter a viral claim, news headline, or statement to investigate..."
              aria-describedby="claim-help claim-error"
              aria-invalid={Boolean(validationError)}
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/30 dark:border-slate-700/80 dark:bg-obsidian-850 dark:text-slate-100 dark:placeholder:text-slate-500"
            />

            <div className="mt-2 flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
              <p id="claim-help" className="text-xs text-slate-500 dark:text-slate-400">
                Minimum {MIN_CLAIM_LENGTH} characters, maximum {MAX_CLAIM_LENGTH} characters.
              </p>
              {validationError && (
                <p
                  id="claim-error"
                  role="alert"
                  className="text-xs font-medium text-rose-500 dark:text-rose-400"
                >
                  {validationError}
                </p>
              )}
            </div>
          </div>

          <div className="space-y-2">
            <p className="flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
              <Sparkles className="h-3.5 w-3.5 text-cyan-400" aria-hidden="true" />
              Example Claims
            </p>
            <div className="flex flex-wrap gap-2">
              {SAMPLE_CLAIMS.map((sample) => (
                <button
                  key={sample}
                  type="button"
                  onClick={() => {
                    setClaim(sample)
                    setValidationError(null)
                    setSubmitError(null)
                  }}
                  className="rounded-xl border border-slate-200 bg-slate-100/80 px-3 py-1.5 text-left text-xs text-slate-700 transition-colors hover:border-cyan-500/40 hover:text-cyan-700 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-300 dark:hover:text-cyan-300"
                >
                  {sample}
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center justify-between border-t border-slate-200 pt-4 dark:border-slate-800/80">
            <span className="inline-flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
              <ShieldCheck className="h-4 w-4 text-emerald-400" aria-hidden="true" />
              Grounded in real web citations
            </span>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-emerald-400 focus:outline-none focus:ring-2 focus:ring-emerald-400/60 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  <span>Starting Investigation...</span>
                </>
              ) : (
                <>
                  <span>Start Investigation</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </>
              )}
            </button>
          </div>
        </form>
      </Card>
    </div>
  )
}
