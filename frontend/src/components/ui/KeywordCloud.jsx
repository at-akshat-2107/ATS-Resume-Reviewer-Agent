/**
 * KeywordCloud — renders a flex-wrap list of keyword chip badges.
 *
 * Props:
 *   keywords   string[]
 *   variant    'success' | 'danger' | 'neutral' | 'brand' | 'warning' | 'added'
 *   prefix     string — prepended to each keyword (e.g. "+ " for added keywords)
 *   label      string — optional SectionLabel above the chips
 *   className  extra wrapper classes
 *   emptyText  string — shown when keywords is empty (default: nothing rendered)
 *
 * Usage:
 *   <KeywordCloud keywords={matched}  variant="success" label="Matched" />
 *   <KeywordCloud keywords={missing}  variant="danger"  label="Missing from resume" />
 *   <KeywordCloud keywords={added}    variant="added"   prefix="+ " />
 */

const VARIANT_CLS = {
  success: 'bg-emerald-50 border-emerald-200 text-emerald-700',
  danger:  'bg-red-50     border-red-200     text-red-700',
  warning: 'bg-amber-50   border-amber-200   text-amber-700',
  brand:   'bg-brand-50   border-brand-200   text-brand-700',
  neutral: 'bg-slate-100  border-slate-200   text-slate-600',
  added:   'bg-emerald-50 border-emerald-200 text-emerald-700',
}

export default function KeywordCloud({
  keywords = [],
  variant  = 'neutral',
  prefix   = '',
  label,
  className = '',
  emptyText,
}) {
  if (!keywords.length) {
    if (!emptyText) return null
    return <p className="text-xs text-slate-400">{emptyText}</p>
  }

  const chipCls = VARIANT_CLS[variant] ?? VARIANT_CLS.neutral

  return (
    <div className={className || undefined}>
      {label && (
        <p className="section-label text-slate-400 mb-2">{label}</p>
      )}
      <div className="flex flex-wrap gap-1.5">
        {keywords.map((kw, i) => (
          <span
            key={i}
            className={`px-2.5 py-1 border rounded-lg text-xs font-semibold ${chipCls}`}
          >
            {prefix}{kw}
          </span>
        ))}
      </div>
    </div>
  )
}
