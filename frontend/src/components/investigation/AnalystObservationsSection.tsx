import { AlertTriangle, Microscope } from 'lucide-react'
import type { AnalystReport } from '../../types/investigation'
import Badge from '../common/Badge'
import Card from '../common/Card'
import SectionHeader from '../common/SectionHeader'

interface AnalystObservationsSectionProps {
  report: AnalystReport | null
}

export default function AnalystObservationsSection({
  report,
}: AnalystObservationsSectionProps) {
  if (!report) {
    return null
  }

  const allIssues = [
    ...report.logical_fallacies,
    ...report.unsupported_conclusions,
    ...report.citation_mismatches,
  ]

  return (
    <section aria-label="Analyst Observations" className="space-y-4">
      <SectionHeader
        title="Critical Analyst Observations"
        subtitle="Forensic audit of source quality, logical fallacies, and citation integrity"
      />

      <Card className="space-y-4">
        <div className="flex items-start gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-cyan-500/30 bg-cyan-500/10 text-cyan-500 dark:text-cyan-400">
            <Microscope className="h-4 w-4" aria-hidden="true" />
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-slate-900 dark:text-slate-100">
              {report.overall_assessment}
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {report.source_quality_summary}
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 dark:border-slate-800/80 dark:bg-obsidian-850/70">
          <p className="font-mono text-[11px] uppercase tracking-wider text-cyan-600 dark:text-cyan-400">
            Evidence Asymmetry Assessment
          </p>
          <p className="mt-1 text-sm text-slate-700 dark:text-slate-300">
            {report.asymmetry_assessment}
          </p>
        </div>

        {(report.duplicate_evidence_ids.length > 0 ||
          report.outdated_evidence_ids.length > 0 ||
          report.weak_evidence_ids.length > 0) && (
          <div className="flex flex-wrap gap-2">
            {report.duplicate_evidence_ids.length > 0 && (
              <Badge tone="amber">
                {report.duplicate_evidence_ids.length} duplicate sources
              </Badge>
            )}
            {report.outdated_evidence_ids.length > 0 && (
              <Badge tone="amber">
                {report.outdated_evidence_ids.length} outdated sources
              </Badge>
            )}
            {report.weak_evidence_ids.length > 0 && (
              <Badge tone="rose">
                {report.weak_evidence_ids.length} weak sources
              </Badge>
            )}
          </div>
        )}

        {allIssues.length > 0 && (
          <div className="space-y-2.5">
            <p className="font-mono text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Flagged Reasoning &amp; Citation Issues ({allIssues.length})
            </p>
            <div className="space-y-2">
              {allIssues.map((issue, idx) => (
                <div
                  key={`${issue.issue_type}-${idx}`}
                  className="flex items-start gap-2.5 rounded-xl border border-amber-500/25 bg-amber-500/5 p-3 text-sm"
                >
                  <AlertTriangle
                    className="mt-0.5 h-4 w-4 shrink-0 text-amber-400"
                    aria-hidden="true"
                  />
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold uppercase text-amber-600 dark:text-amber-300">
                        {issue.issue_type.replace(/_/g, ' ')}
                      </span>
                      <Badge tone="slate">{issue.severity}</Badge>
                    </div>
                    <p className="mt-1 text-slate-700 dark:text-slate-300">
                      {issue.description}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {report.uncertainty_notes.length > 0 && (
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Uncertainty Notes
            </p>
            <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm text-slate-600 dark:text-slate-300">
              {report.uncertainty_notes.map((note, idx) => (
                <li key={idx}>{note}</li>
              ))}
            </ul>
          </div>
        )}
      </Card>
    </section>
  )
}
