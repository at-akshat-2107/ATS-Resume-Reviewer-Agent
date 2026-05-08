import { AlertCircle, CheckCircle2, Info, AlertTriangle, ShieldAlert } from 'lucide-react'

/**
 * InfoNotice — non-dismissible inline notice / alert banner.
 * Distinct from ErrorMessage (which is dismissible) and Toast (which floats).
 *
 * Props:
 *   variant   'warning' | 'info' | 'success' | 'danger'
 *   icon      Lucide icon component — overrides the default icon for the variant
 *   title     string — optional bold heading before the body
 *   children  ReactNode — notice body
 *   className extra wrapper classes
 *
 * Usage:
 *   <InfoNotice variant="warning" icon={ShieldAlert}>
 *     <span className="font-semibold">No hallucinations:</span> AI only improves wording.
 *   </InfoNotice>
 */

const CONFIG = {
  warning: { bg: 'bg-amber-50 border-amber-200',   icon: 'text-amber-500',   text: 'text-amber-800',   Icon: ShieldAlert  },
  info:    { bg: 'bg-sky-50 border-sky-200',        icon: 'text-sky-500',     text: 'text-sky-800',     Icon: Info         },
  success: { bg: 'bg-emerald-50 border-emerald-200', icon: 'text-emerald-500', text: 'text-emerald-800', Icon: CheckCircle2 },
  danger:  { bg: 'bg-red-50 border-red-200',        icon: 'text-red-500',     text: 'text-red-800',     Icon: AlertCircle  },
  neutral: { bg: 'bg-slate-50 border-slate-200',    icon: 'text-slate-400',   text: 'text-slate-700',   Icon: Info         },
}

export default function InfoNotice({
  variant  = 'info',
  icon: OverrideIcon,
  title,
  children,
  className = '',
}) {
  const cfg  = CONFIG[variant] ?? CONFIG.info
  const Icon = OverrideIcon ?? cfg.Icon

  return (
    <div
      className={[
        'flex items-start gap-3 border rounded-lg px-4 py-3',
        cfg.bg,
        className,
      ].filter(Boolean).join(' ')}
    >
      <Icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${cfg.icon}`} />
      <div className={`text-xs leading-relaxed ${cfg.text}`}>
        {title && <span className="font-semibold">{title}: </span>}
        {children}
      </div>
    </div>
  )
}
