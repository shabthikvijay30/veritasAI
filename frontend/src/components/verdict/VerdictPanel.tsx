import { useState } from 'react'
import { AlertCircle, Check, Copy, Download, Gavel, ShieldAlert } from 'lucide-react'
import type { InvestigationDetailDTO } from '../../types/investigation'
import { formatConfidencePercent, formatVerdictLabel, verdictToTone } from '../../utils/format'
import Badge from '../common/Badge'
import Card from '../common/Card'
import CategoryBadge from '../common/CategoryBadge'
import ProgressBar from '../common/ProgressBar'

interface VerdictPanelProps {
  investigation: InvestigationDetailDTO
}

export default function VerdictPanel({ investigation }: VerdictPanelProps) {
  const [copied, setCopied] = useState(false)
  const judge = investigation.report?.judge_result ?? null
  const verdict = judge?.verdict ?? investigation.verdict
  const confidence = judge?.confidence ?? investigation.confidence
  const summary = judge?.summary ?? investigation.summary

  const handleCopyVerdict = async () => {
    if (!verdict) return
    const text = `VeritasAI Verdict: ${formatVerdictLabel(verdict)} (${formatConfidencePercent(confidence)})\nClaim: ${investigation.claim}\nSummary: ${summary || 'N/A'}`
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      // Clipboard API may be unavailable in restricted contexts.
    }
  }

  const handleExportMarkdown = () => {
    const category =
      investigation.category || investigation.report?.classification?.category
    const lines = [
      `# VeritasAI Investigation Report`,
      ``,
      `- **Investigation ID:** ${investigation.investigation_id}`,
      `- **Claim:** ${investigation.claim}`,
      ...(category ? [`- **Category:** ${category}`] : []),
      `- **Verdict:** ${formatVerdictLabel(verdict)}`,
      `- **Confidence:** ${formatConfidencePercent(confidence)}`,
      ``,
      `## Summary`,
      summary || 'N/A',
      ``,
      `## Reasoning`,
      judge?.reasoning || 'N/A',
      ``,
      `## Sources (${investigation.evidence.filter((e) => !e.is_duplicate).length})`,
      ...investigation.evidence
        .filter((e) => !e.is_duplicate)
        .map(
          (e) =>
            `- [${e.evidence_id}] **${e.title}** (${e.publisher}, Score: ${e.credibility_score}/100) — ${e.canonical_url || e.url}`,
        ),
    ]
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `veritasai-${investigation.investigation_id.slice(0, 8)}.md`
    link.click()
    URL.revokeObjectURL(url)
  }

  if (!verdict && !summary) {
    return (
      <Card>
        <div className="flex items-center gap-3 text-slate-500 dark:text-slate-400">
          <Gavel className="h-5 w-5" aria-hidden="true" />
          <p className="text-sm">
            Final verdict is not available yet. Current status:{' '}
            <span className="font-mono font-semibold">{investigation.status}</span>.
          </p>
        </div>
      </Card>
    )
  }

  const tone = verdictToTone(verdict)
  const barTone =
    tone === 'emerald'
      ? 'emerald'
      : tone === 'rose'
        ? 'rose'
        : tone === 'amber'
          ? 'amber'
          : 'cyan'

  return (
    <Card className="border-slate-200 dark:border-slate-800">
      <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-3 lg:max-w-3xl">
          <div className="flex flex-wrap items-center justify-between gap-2.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="inline-flex items-center gap-1.5 font-mono text-xs uppercase tracking-wider text-cyan-600 dark:text-cyan-400">
                <Gavel className="h-4 w-4" aria-hidden="true" />
                Final Judge Verdict
              </span>
              <Badge tone={tone} className="px-3 py-1 text-xs">
                {formatVerdictLabel(verdict)}
              </Badge>
              {(investigation.category ||
                investigation.report?.classification?.category) && (
                <CategoryBadge
                  category={
                    investigation.category ||
                    investigation.report?.classification?.category
                  }
                />
              )}
              {judge?.override_applied && (
                <Badge tone="amber">Guardrail Override</Badge>
              )}
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => void handleCopyVerdict()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-100 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                {copied ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-emerald-400" aria-hidden="true" />
                    Copied
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                    Copy
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={handleExportMarkdown}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-100 dark:border-slate-800 dark:bg-obsidian-850 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Export .md
              </button>
            </div>
          </div>

          {summary && (
            <p className="text-base font-medium leading-relaxed text-slate-900 dark:text-slate-100">
              {summary}
            </p>
          )}

          {judge?.reasoning && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800/80 dark:bg-obsidian-850/70">
              <p className="font-mono text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Verdict Reasoning
              </p>
              <p className="mt-1.5 whitespace-pre-line text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                {judge.reasoning}
              </p>
            </div>
          )}
        </div>

        <div className="w-full shrink-0 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-obsidian-850 lg:w-64">
          <p className="font-mono text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Judge Confidence
          </p>
          <p className="mt-1 text-2xl font-bold text-slate-900 dark:text-slate-100">
            {formatConfidencePercent(confidence)}
          </p>
          {confidence !== null && (
            <div className="mt-3">
              <ProgressBar
                value={Math.round(confidence * 100)}
                tone={barTone}
                showPercent={false}
              />
            </div>
          )}
          {judge?.confidence_level && (
            <p className="mt-2 font-mono text-xs text-slate-500 dark:text-slate-400">
              Level: {judge.confidence_level}
            </p>
          )}
        </div>
      </div>

      {judge && (judge.decisive_factors.length > 0 || judge.limitations.length > 0) && (
        <div className="mt-5 grid gap-4 border-t border-slate-200 pt-5 dark:border-slate-800/80 md:grid-cols-2">
          {judge.decisive_factors.length > 0 && (
            <div>
              <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
                Decisive Factors
              </p>
              <ul className="mt-2 space-y-1.5 text-sm text-slate-600 dark:text-slate-300">
                {judge.decisive_factors.map((factor, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" />
                    <span>{factor}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {judge.limitations.length > 0 && (
            <div>
              <p className="flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-amber-600 dark:text-amber-400">
                <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                Limitations &amp; Uncertainty
              </p>
              <ul className="mt-2 space-y-1.5 text-sm text-slate-600 dark:text-slate-300">
                {judge.limitations.map((lim, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
                    <span>{lim}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </Card>
  )
}
