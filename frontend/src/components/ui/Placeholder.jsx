import Button from './Button'

/**
 * Placeholder — reusable empty-state component.
 *
 * Props:
 *   icon        Lucide icon component — displayed in a rounded square
 *   title       string — short heading
 *   description string — supporting text
 *   action      { label, onClick, variant?, size? } — optional CTA button
 *   className   extra wrapper classes
 */
export default function Placeholder({
  icon: Icon,
  title,
  description,
  action,
  className = '',
}) {
  return (
    <div
      className={[
        'flex flex-col items-center justify-center text-center py-16 space-y-3',
        className,
      ].filter(Boolean).join(' ')}
    >
      {Icon && (
        <div className="w-14 h-14 rounded-2xl bg-slate-100 flex items-center justify-center mb-1">
          <Icon className="w-6 h-6 text-slate-400" />
        </div>
      )}

      {title && (
        <p className="text-sm font-semibold text-slate-600">{title}</p>
      )}

      {description && (
        <p className="text-xs text-slate-400 leading-relaxed max-w-xs">{description}</p>
      )}

      {action && (
        <div className="pt-1">
          <Button
            variant={action.variant ?? 'primary'}
            size={action.size ?? 'sm'}
            onClick={action.onClick}
            icon={action.icon}
          >
            {action.label}
          </Button>
        </div>
      )}
    </div>
  )
}
