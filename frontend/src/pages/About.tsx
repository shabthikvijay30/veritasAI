import { Gavel, Microscope, Scale, ShieldCheck } from 'lucide-react'
import Card from '../components/common/Card'
import SectionHeader from '../components/common/SectionHeader'

const AGENTS = [
  {
    name: 'PRO Researcher',
    desc: 'Independently searches real web sources for supporting evidence and explains relevance with verified Evidence IDs.',
    icon: ShieldCheck,
  },
  {
    name: 'CON Researcher',
    desc: 'Independently investigates contradictory evidence, alternative explanations, and missing context.',
    icon: Scale,
  },
  {
    name: 'Critical Analyst',
    desc: 'Audits source quality, duplicates, outdated references, logical fallacies, and citation mismatches.',
    icon: Microscope,
  },
  {
    name: 'Judge Agent',
    desc: 'Weighs both sides and the analyst audit to deliver SUPPORTED, REFUTED, MIXED, or INSUFFICIENT_EVIDENCE.',
    icon: Gavel,
  },
]

export default function About() {
  return (
    <div className="space-y-6">
      <SectionHeader
        title="About VeritasAI"
        subtitle="AGX-06 — Multi-Agent Truth Intelligence System (THIRAN Hackathon 2026)"
      />

      <Card>
        <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          VeritasAI replaces single-model answers with an adversarial,
          evidence-grounded multi-agent investigation pipeline orchestrated via
          LangGraph. Every retrieved web source receives a deterministic{' '}
          <span className="font-mono text-cyan-500">EVID-NNN</span> identifier
          and credibility score so all citations stay traceable and verifiable.
        </p>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        {AGENTS.map(({ name, desc, icon: Icon }) => (
          <Card key={name} className="flex items-start gap-3.5">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-500 dark:text-emerald-400">
              <Icon className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                {name}
              </h3>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                {desc}
              </p>
            </div>
          </Card>
        ))}
      </div>
    </div>
  )
}
