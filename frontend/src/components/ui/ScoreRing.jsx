import { useEffect, useRef } from 'react'
import { getThresholdColor, SCORE_THRESHOLDS } from '../../constants/thresholds'

// ── Grade config (used for size="lg") ─────────────────────────────────────────
export const GRADE_CONFIG = {
  A: { stroke: '#10b981', glow: 'shadow-glow-emerald', text: 'text-emerald-600', badge: 'bg-emerald-50 text-emerald-700 border-emerald-200', label: 'Excellent' },
  B: { stroke: '#6366f1', glow: 'shadow-glow-brand',   text: 'text-brand-600',   badge: 'bg-brand-50 text-brand-700 border-brand-200',     label: 'Good'      },
  C: { stroke: '#f59e0b', glow: '',                     text: 'text-amber-600',   badge: 'bg-amber-50 text-amber-700 border-amber-200',     label: 'Average'   },
  D: { stroke: '#f97316', glow: '',                     text: 'text-orange-600',  badge: 'bg-orange-50 text-orange-700 border-orange-200',  label: 'Below Avg' },
  F: { stroke: '#ef4444', glow: 'shadow-glow-red',      text: 'text-red-600',     badge: 'bg-red-50 text-red-700 border-red-200',           label: 'Poor'      },
}

/**
 * ScoreRing — unified SVG ring component.
 *
 * size="lg"  Large ring (160×160) with animated fill, center score text, grade-based colour.
 *            Used in ATSScoreCard.
 *
 * size="sm"  Small ring (44×44) static fill, threshold-based colour, no center text.
 *            Used in ScoreBreakdown module tiles (MiniScoreRing).
 *
 * Props:
 *   score        number   Raw score value
 *   max          number   Maximum value (default 100); pct = score/max * 100
 *   grade        string   A–F — used for lg ring colour (falls back to threshold colour)
 *   gradeConfig  object   Override GRADE_CONFIG
 *   size         'lg' | 'sm'
 *   animated     boolean  Animate the ring on mount (default true for lg, false for sm)
 *   thresholds   object   { good, ok, warn } for sm ring colour
 *   centerLabel  string   Replaces "out of 100" sub-label in lg ring
 */
export default function ScoreRing({
  score,
  max         = 100,
  grade,
  gradeConfig = GRADE_CONFIG,
  size        = 'lg',
  animated,
  thresholds  = SCORE_THRESHOLDS,
  centerLabel,
}) {
  const circleRef = useRef(null)
  const pct = Math.max(0, Math.min(100, max === 100 ? score : (score / max) * 100))

  // ── Small ring ───────────────────────────────────────────────────────────────
  if (size === 'sm') {
    const shouldAnimate = animated ?? false
    const r    = 18
    const circ = 2 * Math.PI * r
    const col  = getThresholdColor(pct, thresholds)

    // Convert Tailwind text colour to hex for SVG stroke
    const STROKE = {
      'text-emerald-600': '#10b981',
      'text-brand-600':   '#6366f1',
      'text-amber-600':   '#f59e0b',
      'text-red-600':     '#ef4444',
    }
    const stroke = STROKE[col.text] ?? '#6366f1'

    return (
      <svg width="44" height="44" viewBox="0 0 44 44" className="-rotate-90">
        <circle cx="22" cy="22" r={r} fill="none" stroke="#f1f5f9" strokeWidth="4" />
        <circle
          cx="22" cy="22" r={r}
          fill="none"
          stroke={stroke}
          strokeWidth="4"
          strokeDasharray={circ}
          strokeDashoffset={circ - (pct / 100) * circ}
          strokeLinecap="round"
          style={shouldAnimate ? { transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4,0,0.2,1)' } : undefined}
        />
      </svg>
    )
  }

  // ── Large ring ───────────────────────────────────────────────────────────────
  const shouldAnimate = animated ?? true
  const cfg           = (gradeConfig[grade] ?? gradeConfig.C) || gradeConfig.C
  const radius        = 54
  const circumference = 2 * Math.PI * radius
  const targetOffset  = circumference - (pct / 100) * circumference

  useEffect(() => {
    if (!shouldAnimate) return
    const el = circleRef.current
    if (!el) return
    el.style.strokeDashoffset = String(circumference)
    const raf = requestAnimationFrame(() => {
      el.style.transition      = 'stroke-dashoffset 1.4s cubic-bezier(0.4,0,0.2,1)'
      el.style.strokeDashoffset = String(targetOffset)
    })
    return () => cancelAnimationFrame(raf)
  }, [score, circumference, targetOffset, shouldAnimate])

  const displayScore = max === 100 ? score : Math.round(pct)

  return (
    <div className={`relative w-40 h-40 mx-auto rounded-full ${cfg.glow}`}>
      <svg className="w-full h-full -rotate-90" viewBox="0 0 124 124">
        <circle cx="62" cy="62" r={radius} fill="none" stroke="#f1f5f9" strokeWidth="9" />
        <circle
          ref={circleRef}
          cx="62" cy="62" r={radius}
          fill="none"
          stroke={cfg.stroke}
          strokeWidth="9"
          strokeDasharray={circumference}
          strokeDashoffset={shouldAnimate ? circumference : targetOffset}
          strokeLinecap="round"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`text-4xl font-extrabold tabular-nums leading-none tracking-tight ${cfg.text}`}>
          {displayScore}
        </span>
        <span className="text-[10px] text-slate-400 font-semibold tracking-[0.12em] mt-1 uppercase">
          {centerLabel ?? (max === 100 ? 'out of 100' : `of ${max}`)}
        </span>
      </div>
    </div>
  )
}
