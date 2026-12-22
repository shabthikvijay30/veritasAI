import { Tag } from 'lucide-react'

export interface CategoryVisualMeta {
  label: string
  emoji: string
  color: string
  badgeClass: string
  barClass: string
}

const CATEGORY_MAP: Record<string, CategoryVisualMeta> = {
  'medical & health': {
    label: 'Medical & Health',
    emoji: '🩺',
    color: '#10b981',
    badgeClass:
      'border-emerald-500/35 bg-emerald-500/12 text-emerald-700 dark:text-emerald-300',
    barClass: 'bg-emerald-500',
  },
  'food & nutrition': {
    label: 'Food & Nutrition',
    emoji: '🥗',
    color: '#84cc16',
    badgeClass:
      'border-lime-500/35 bg-lime-500/12 text-lime-700 dark:text-lime-300',
    barClass: 'bg-lime-500',
  },
  science: {
    label: 'Science',
    emoji: '🔬',
    color: '#06b6d4',
    badgeClass:
      'border-cyan-500/35 bg-cyan-500/12 text-cyan-700 dark:text-cyan-300',
    barClass: 'bg-cyan-500',
  },
  'space & astronomy': {
    label: 'Space & Astronomy',
    emoji: '🚀',
    color: '#818cf8',
    badgeClass:
      'border-indigo-500/35 bg-indigo-500/12 text-indigo-700 dark:text-indigo-300',
    barClass: 'bg-indigo-400',
  },
  'technology & ai': {
    label: 'Technology & AI',
    emoji: '💻',
    color: '#3b82f6',
    badgeClass:
      'border-blue-500/35 bg-blue-500/12 text-blue-700 dark:text-blue-300',
    barClass: 'bg-blue-500',
  },
  'cybersecurity & privacy': {
    label: 'Cybersecurity & Privacy',
    emoji: '🔐',
    color: '#0ea5e9',
    badgeClass:
      'border-sky-500/35 bg-sky-500/12 text-sky-700 dark:text-sky-300',
    barClass: 'bg-sky-500',
  },
  politics: {
    label: 'Politics',
    emoji: '🏛',
    color: '#a855f7',
    badgeClass:
      'border-purple-500/35 bg-purple-500/12 text-purple-700 dark:text-purple-300',
    barClass: 'bg-purple-500',
  },
  'geopolitics & defense': {
    label: 'Geopolitics & Defense',
    emoji: '🌍',
    color: '#2dd4bf',
    badgeClass:
      'border-teal-500/35 bg-teal-500/12 text-teal-700 dark:text-teal-300',
    barClass: 'bg-teal-400',
  },
  'economics & finance': {
    label: 'Economics & Finance',
    emoji: '💰',
    color: '#eab308',
    badgeClass:
      'border-yellow-500/35 bg-yellow-500/12 text-yellow-700 dark:text-yellow-300',
    barClass: 'bg-yellow-500',
  },
  'consumer & product claims': {
    label: 'Consumer & Product Claims',
    emoji: '🛒',
    color: '#fb7185',
    badgeClass:
      'border-rose-500/35 bg-rose-500/12 text-rose-700 dark:text-rose-300',
    barClass: 'bg-rose-400',
  },
  'environment & climate': {
    label: 'Environment & Climate',
    emoji: '🌿',
    color: '#14b8a6',
    badgeClass:
      'border-teal-500/35 bg-teal-500/12 text-teal-700 dark:text-teal-300',
    barClass: 'bg-teal-500',
  },
  'energy & transportation': {
    label: 'Energy & Transportation',
    emoji: '⚡',
    color: '#facc15',
    badgeClass:
      'border-amber-500/35 bg-amber-500/12 text-amber-700 dark:text-amber-300',
    barClass: 'bg-yellow-400',
  },
  education: {
    label: 'Education',
    emoji: '🎓',
    color: '#6366f1',
    badgeClass:
      'border-indigo-500/35 bg-indigo-500/12 text-indigo-700 dark:text-indigo-300',
    barClass: 'bg-indigo-500',
  },
  'crime & law': {
    label: 'Crime & Law',
    emoji: '⚖️',
    color: '#ef4444',
    badgeClass:
      'border-rose-500/35 bg-rose-500/12 text-rose-700 dark:text-rose-300',
    barClass: 'bg-rose-500',
  },
  business: {
    label: 'Business',
    emoji: '💼',
    color: '#f59e0b',
    badgeClass:
      'border-amber-500/35 bg-amber-500/12 text-amber-700 dark:text-amber-300',
    barClass: 'bg-amber-500',
  },
  sports: {
    label: 'Sports',
    emoji: '🏆',
    color: '#f97316',
    badgeClass:
      'border-orange-500/35 bg-orange-500/12 text-orange-700 dark:text-orange-300',
    barClass: 'bg-orange-500',
  },
  entertainment: {
    label: 'Entertainment',
    emoji: '🎬',
    color: '#ec4899',
    badgeClass:
      'border-pink-500/35 bg-pink-500/12 text-pink-700 dark:text-pink-300',
    barClass: 'bg-pink-500',
  },
  history: {
    label: 'History',
    emoji: '📜',
    color: '#d97706',
    badgeClass:
      'border-amber-500/35 bg-amber-500/12 text-amber-700 dark:text-amber-300',
    barClass: 'bg-amber-600',
  },
  'social media / viral rumor': {
    label: 'Social Media / Viral Rumor',
    emoji: '📢',
    color: '#d946ef',
    badgeClass:
      'border-fuchsia-500/35 bg-fuchsia-500/12 text-fuchsia-700 dark:text-fuchsia-300',
    barClass: 'bg-fuchsia-500',
  },
  general: {
    label: 'General',
    emoji: '⚪',
    color: '#94a3b8',
    badgeClass:
      'border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800/80 dark:text-slate-300',
    barClass: 'bg-slate-400',
  },
  unknown: {
    label: 'Unknown',
    emoji: '⚪',
    color: '#64748b',
    badgeClass:
      'border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800/80 dark:text-slate-300',
    barClass: 'bg-slate-500',
  },
}

const ALIAS_LOOKUP: Record<string, string> = {
  medical: 'medical & health',
  health: 'medical & health',
  food: 'food & nutrition',
  nutrition: 'food & nutrition',
  space: 'space & astronomy',
  astronomy: 'space & astronomy',
  technology: 'technology & ai',
  tech: 'technology & ai',
  ai: 'technology & ai',
  cybersecurity: 'cybersecurity & privacy',
  privacy: 'cybersecurity & privacy',
  geopolitics: 'geopolitics & defense',
  defense: 'geopolitics & defense',
  finance: 'economics & finance',
  economics: 'economics & finance',
  consumer: 'consumer & product claims',
  product: 'consumer & product claims',
  environment: 'environment & climate',
  climate: 'environment & climate',
  energy: 'energy & transportation',
  transportation: 'energy & transportation',
  crime: 'crime & law',
  law: 'crime & law',
  viral: 'social media / viral rumor',
  rumor: 'social media / viral rumor',
}

export function getCategoryMeta(category?: string | null): CategoryVisualMeta {
  const cleaned = (category || 'General').trim()
  const lower = cleaned.toLowerCase()
  const mappedKey = CATEGORY_MAP[lower]
    ? lower
    : ALIAS_LOOKUP[lower] || (CATEGORY_MAP[lower] ? lower : null)

  if (mappedKey && CATEGORY_MAP[mappedKey]) {
    return CATEGORY_MAP[mappedKey]
  }

  return {
    ...CATEGORY_MAP.general,
    label: cleaned || 'General',
  }
}

interface CategoryBadgeProps {
  category?: string | null
  confidence?: number | null
  className?: string
  showPlaceholderWhenEmpty?: boolean
}

export default function CategoryBadge({
  category,
  confidence,
  className = '',
  showPlaceholderWhenEmpty = false,
}: CategoryBadgeProps) {
  if (!category && !showPlaceholderWhenEmpty) {
    return null
  }

  const meta = getCategoryMeta(category)
  const confidencePct =
    confidence !== null && confidence !== undefined
      ? Math.round(confidence <= 1 ? confidence * 100 : confidence)
      : null

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide ${meta.badgeClass} ${className}`}
      title={`Category: ${meta.label}`}
    >
      {meta.emoji ? (
        <span aria-hidden="true" className="text-xs leading-none">
          {meta.emoji}
        </span>
      ) : (
        <Tag className="h-3 w-3" aria-hidden="true" />
      )}
      <span>{meta.label}</span>
      {confidencePct !== null && (
        <span className="font-mono text-[10px] opacity-85">
          {confidencePct}%
        </span>
      )}
    </span>
  )
}
