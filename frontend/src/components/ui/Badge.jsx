import { getThresholdColor, KEYWORD_THRESHOLDS } from '../../constants/thresholds'

// ── Colour map ─────────────────────────────────────────────────────────────────
const VARIANT_CLS = {
  // semantic
  success: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  warning: 'bg-amber-50  text-amber-700  border-amber-200',
  danger:  'bg-red-50    text-red-700    border-red-200',
  info:    'bg-sky-50    text-sky-700    border-sky-200',
  neutral: 'bg-slate-100 text-slate-600  border-slate-200',
  brand:   'bg-brand-50  text-brand-700  border-brand-200',
  violet:  'bg-violet-50 text-violet-700 border-violet-200',
  orange:  'bg-orange-50 text-orange-700 border-orange-200',
  // ATS priority aliases
  high:    'bg-red-50   text-red-700   border-red-200',
  medium:  'bg-amber-50 text-amber-700 border-amber-200',
  low:     'bg-sky-50   text-sky-700   border-sky-200',
}

// ── Shape map ──────────────────────────────────────────────────────────────────
const SHAPE_CLS = {
  pill:    'rounded-full',
  rounded: 'rounded-md',
  chip:    'rounded-lg',   // default
}

// ── Size map ───────────────────────────────────────────────────────────────────
const SIZE_CLS = {
  xs: 'px-1.5 py-0.5 text-[10px]',
  sm: 'px-2   py-0.5 text-[11px]',
  md: 'px-2.5 py-1   text-xs',      // default
}

/**
 * Badge — reusable inline label / chip.
 *
 * Props:
 *   variant   'success'|'warning'|'danger'|'info'|'neutral'|'brand'|'high'|'medium'|'low'|'orange'|'violet'
 *   shape     'chip' (default) | 'pill' | 'rounded'
 *   size      'xs' | 'sm' | 'md'
 *   icon      Lucide icon component — rendered before text
 *   className extra classes
 */
export default function Badge({
  variant  = 'neutral',
  shape    = 'chip',
  size     = 'md',
  icon: Icon,
  children,
  className = '',
}) {
  const color  = VARIANT_CLS[variant] ?? VARIANT_CLS.neutral
  const shapeC = SHAPE_CLS[shape]     ?? SHAPE_CLS.chip
  const sizeC  = SIZE_CLS[size]       ?? SIZE_CLS.md

  return (
    <span
      className={[
        'inline-flex items-center gap-1 font-semibold border',
        color, shapeC, sizeC, className,
      ].join(' ')}
    >
      {Icon && <Icon className="w-3 h-3 flex-shrink-0" />}
      {children}
    </span>
  )
}

/**
 * ThresholdBadge — Badge whose colour is driven by a numeric percentage.
 *
 * Props:
 *   value       number  0–100
 *   thresholds  { good, ok, warn }  — defaults to KEYWORD_THRESHOLDS
 *   suffix      string  appended after the value (e.g. "% match")
 *   prefix      string  prepended before the value
 *   shape / size / className — forwarded to Badge
 */
export function ThresholdBadge({
  value,
  thresholds = KEYWORD_THRESHOLDS,
  suffix = '',
  prefix = '',
  shape,
  size,
  className = '',
}) {
  const pct = typeof value === 'number' ? value : parseFloat(value) || 0
  const col = getThresholdColor(pct, thresholds)

  return (
    <span
      className={[
        'inline-flex items-center font-bold tabular-nums border',
        SHAPE_CLS[shape ?? 'chip'],
        SIZE_CLS[size  ?? 'md'],
        col.badge,
        className,
      ].join(' ')}
    >
      {prefix}{pct.toFixed(0)}{suffix}
    </span>
  )
}
