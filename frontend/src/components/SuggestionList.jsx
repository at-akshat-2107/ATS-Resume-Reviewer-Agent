import { Tag } from 'lucide-react'
import { Badge, SectionLabel } from './ui'
import { PRIORITY_CONFIG } from '../constants/priority'

function SuggestionCard({ s, index }) {
  const cfg   = PRIORITY_CONFIG[s.priority] || PRIORITY_CONFIG.low
  const { Icon } = cfg

  return (
    <div
      className={`border border-slate-200 border-l-4 ${cfg.border} bg-white rounded-lg p-4 space-y-2 animate-slide-up`}
      style={{ animationDelay: `${index * 50}ms` }}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-2.5">
          <Icon className="w-4 h-4 mt-0.5 flex-shrink-0 text-slate-400" />
          <p className="text-sm font-medium text-slate-800 leading-snug">{s.issue}</p>
        </div>
        <Badge variant={cfg.badge} shape="pill" size="xs">{s.priority}</Badge>
      </div>

      <p className="text-xs text-slate-600 pl-7 leading-relaxed">{s.suggestion}</p>

      {s.section && (
        <div className="pl-7 flex items-center gap-1 text-[11px] text-slate-400">
          <Tag className="w-3 h-3" />
          {s.section}
        </div>
      )}
    </div>
  )
}

export default function SuggestionList({ suggestions, title = 'Improvement Suggestions' }) {
  if (!suggestions?.length) return null

  const high = suggestions.filter(s => s.priority === 'high')
  const rest = suggestions.filter(s => s.priority !== 'high')

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-5 animate-slide-up">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-900">{title}</h2>
        <span className="text-xs text-slate-400 tabular-nums">{suggestions.length} items</span>
      </div>

      {high.length > 0 && (
        <div className="space-y-2">
          <SectionLabel color="danger">High priority</SectionLabel>
          {high.map((s, i) => <SuggestionCard key={i} s={s} index={i} />)}
        </div>
      )}

      {rest.length > 0 && (
        <div className="space-y-2">
          {high.length > 0 && <SectionLabel>Other suggestions</SectionLabel>}
          {rest.map((s, i) => <SuggestionCard key={i} s={s} index={i} />)}
        </div>
      )}
    </div>
  )
}
