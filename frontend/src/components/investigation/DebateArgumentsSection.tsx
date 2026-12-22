import { ThumbsDown, ThumbsUp } from 'lucide-react'
import type { DebateArgument, ResearchOutput } from '../../types/investigation'
import Badge from '../common/Badge'
import Card from '../common/Card'
import SectionHeader from '../common/SectionHeader'

interface DebateArgumentsSectionProps {
  supportResearch: ResearchOutput | null
  oppositionResearch: ResearchOutput | null
}

function ArgumentList({
  title,
  argumentsList,
  research,
  tone,
}: {
  title: string
  argumentsList: DebateArgument[]
  research: ResearchOutput | null
  tone: 'emerald' | 'rose'
}) {
  const Icon = tone === 'emerald' ? ThumbsUp : ThumbsDown
  const emptyText =
    research?.findings_summary ||
    (tone === 'emerald'
      ? 'No supporting arguments recorded.'
      : 'No opposing arguments recorded.')

  return (
    <Card className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Icon
            className={`h-4 w-4 ${
              tone === 'emerald' ? 'text-emerald-400' : 'text-rose-400'
            }`}
            aria-hidden="true"
          />
          <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            {title}
          </h3>
        </div>
        <Badge tone={tone}>{argumentsList.length} args</Badge>
      </div>

      {research?.findings_summary && (
        <p className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs leading-relaxed text-slate-600 dark:border-slate-800 dark:bg-obsidian-850/70 dark:text-slate-300">
          {research.findings_summary}
        </p>
      )}

      {argumentsList.length === 0 ? (
        <p className="text-sm text-slate-500 dark:text-slate-400">{emptyText}</p>
      ) : (
        <div className="space-y-3">
          {argumentsList.map((arg) => (
            <div
              key={arg.argument_id}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-obsidian-850/60"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-slate-500 dark:text-slate-400">
                  {arg.argument_id}
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {arg.evidence_references.map((ref) => (
                    <Badge key={ref.evidence_id} tone="cyan">
                      {ref.evidence_id}
                    </Badge>
                  ))}
                </div>
              </div>

              <p className="mt-2 text-sm font-semibold text-slate-900 dark:text-slate-100">
                {arg.claim_text}
              </p>
              <p className="mt-1 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {arg.reasoning}
              </p>
              {arg.limitations && (
                <p className="mt-2 text-xs text-amber-600 dark:text-amber-300/90">
                  Limitation: {arg.limitations}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}

export default function DebateArgumentsSection({
  supportResearch,
  oppositionResearch,
}: DebateArgumentsSectionProps) {
  const proArgs = supportResearch?.supporting_arguments ?? []
  const conArgs = oppositionResearch?.opposing_arguments ?? []

  return (
    <section aria-label="Debate Arguments" className="space-y-4">
      <SectionHeader
        title="PRO vs. CON Arguments"
        subtitle="Independent evidence-backed cases constructed by the two research agents"
      />

      <div className="grid gap-5 lg:grid-cols-2">
        <ArgumentList
          title="Supporting Arguments (PRO)"
          argumentsList={proArgs}
          research={supportResearch}
          tone="emerald"
        />
        <ArgumentList
          title="Opposing Arguments (CON)"
          argumentsList={conArgs}
          research={oppositionResearch}
          tone="rose"
        />
      </div>
    </section>
  )
}
