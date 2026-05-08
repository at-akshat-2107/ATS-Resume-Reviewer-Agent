/**
 * Shared score thresholds and color resolver.
 *
 * SCORE_THRESHOLDS  — used in ScoreBreakdown (per-module %)
 * KEYWORD_THRESHOLDS — used in GapPanel, KeywordPanel (alignment %)
 */

export const SCORE_THRESHOLDS   = { good: 80, ok: 60, warn: 35 }
export const KEYWORD_THRESHOLDS = { good: 60, ok: 30, warn: 0  }

/**
 * Returns Tailwind color classes for a numeric percentage value.
 *
 * @param {number} pct         0–100
 * @param {object} thresholds  { good, ok, warn }
 * @returns {{ bar, text, badge }} Tailwind class strings
 */
export function getThresholdColor(pct, thresholds = SCORE_THRESHOLDS) {
  if (pct >= thresholds.good)
    return {
      bar:   'bg-emerald-500',
      text:  'text-emerald-600',
      badge: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    }
  if (pct >= thresholds.ok)
    return {
      bar:   'bg-brand-500',
      text:  'text-brand-600',
      badge: 'bg-brand-50 text-brand-700 border-brand-200',
    }
  if (pct >= thresholds.warn)
    return {
      bar:   'bg-amber-500',
      text:  'text-amber-600',
      badge: 'bg-amber-50 text-amber-700 border-amber-200',
    }
  return {
    bar:   'bg-red-500',
    text:  'text-red-600',
    badge: 'bg-red-50 text-red-700 border-red-200',
  }
}
