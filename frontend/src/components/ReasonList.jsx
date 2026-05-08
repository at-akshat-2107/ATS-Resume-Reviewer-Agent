import { TrendingUp, MinusCircle, AlertCircle } from 'lucide-react'
import { SectionLabel, InfoNotice } from './ui'

export default function ReasonList({ reasons = [], strengths = [], title = 'Score Explanation' }) {
  if (!reasons.length && !strengths.length) return null

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-5 animate-slide-up">
      <h2 className="text-sm font-semibold text-slate-900">{title}</h2>

      {strengths.length > 0 && (
        <div className="space-y-2">
          <SectionLabel color="success" icon={TrendingUp}>What is working</SectionLabel>
          <ul className="space-y-1.5">
            {strengths.map((s, i) => (
              <InfoNotice key={i} variant="success" icon={TrendingUp}>
                {s}
              </InfoNotice>
            ))}
          </ul>
        </div>
      )}

      {reasons.length > 0 && (
        <div className="space-y-2">
          <SectionLabel color="danger" icon={AlertCircle}>What to fix</SectionLabel>
          <ul className="space-y-1.5">
            {reasons.map((r, i) => (
              <InfoNotice key={i} variant="danger" icon={AlertCircle}>
                {r}
              </InfoNotice>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
