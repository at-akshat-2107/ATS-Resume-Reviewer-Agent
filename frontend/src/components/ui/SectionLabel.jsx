/**
 * SectionLabel — styled section heading using the `.section-label` utility class.
 *
 * Props:
 *   color     'default' | 'danger' | 'warning' | 'success' | 'info' | 'brand' | 'orange'
 *   icon      Lucide icon component — rendered before text
 *   className extra classes
 */

const COLOR_CLS = {
  default: 'text-slate-400',
  danger:  'text-red-500',
  warning: 'text-amber-600',
  success: 'text-emerald-600',
  info:    'text-sky-500',
  brand:   'text-brand-600',
  orange:  'text-orange-600',
  violet:  'text-violet-600',
}

export default function SectionLabel({
  children,
  color     = 'default',
  icon: Icon,
  className = '',
}) {
  const colorCls = COLOR_CLS[color] ?? COLOR_CLS.default

  return (
    <p className={['section-label flex items-center gap-1.5', colorCls, className].filter(Boolean).join(' ')}>
      {Icon && <Icon className="w-3 h-3 flex-shrink-0" />}
      {children}
    </p>
  )
}
