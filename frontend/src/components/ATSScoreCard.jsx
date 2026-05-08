import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { ScoreRing, GRADE_CONFIG, SectionLabel, Badge } from './ui'

function StatTile({ label, value, sub }) {
  return (
    <div className="bg-surface-1 border border-slate-100 rounded-xl p-3 text-center space-y-1">
      <p className="text-[10px] font-bold text-slate-400 uppercase tracking-[0.1em]">{label}</p>
      <p className="font-bold text-slate-800 text-sm tabular-nums leading-none">{value ?? '—'}</p>
      {sub && <p className="text-[10px] text-slate-400">{sub}</p>}
    </div>
  )
}

export default function ATSScoreCard({ score, grade, ruleScore, llmScore, llmAvailable }) {
  const cfg = GRADE_CONFIG[grade] ?? GRADE_CONFIG.C

  const llmAvail = llmAvailable ?? llmScore != null
  const llmDiff  = llmAvail && llmScore != null && ruleScore != null
    ? Math.round(llmScore - ruleScore)
    : null

  const llmDisplay = llmAvail && llmScore != null ? (
    <span className="inline-flex items-center justify-center gap-1">
      {llmDiff > 0
        ? <TrendingUp   className="w-3.5 h-3.5 text-emerald-500" />
        : llmDiff < 0
        ? <TrendingDown className="w-3.5 h-3.5 text-red-500" />
        : <Minus        className="w-3.5 h-3.5 text-slate-400" />
      }
      {llmScore}
    </span>
  ) : <span className="text-slate-400 text-xs">N/A</span>

  return (
    <div className="card-elevated space-y-5 animate-slide-up">
      <SectionLabel className="text-center justify-center">ATS Score</SectionLabel>

      <ScoreRing score={score} grade={grade} size="lg" />

      <div className="text-center">
        <Badge
          variant={{ A: 'success', B: 'brand', C: 'warning', D: 'orange', F: 'danger' }[grade] ?? 'neutral'}
          shape="pill"
          size="sm"
        >
          Grade {grade} — {cfg.label}
        </Badge>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <StatTile label="Rule-based" value={ruleScore != null ? `${ruleScore}` : '—'} />
        <StatTile
          label="AI Score"
          value={llmDisplay}
          sub={!llmAvail ? 'unavailable' : undefined}
        />
        <StatTile label="Final" value={`${score}`} />
      </div>

      <p className="text-center text-[11px] text-slate-400 leading-relaxed">
        {llmAvail
          ? 'Final = Rule-based × 0.7 + AI × 0.3'
          : 'Final = Rule-based only (AI scoring unavailable)'}
      </p>
    </div>
  )
}
