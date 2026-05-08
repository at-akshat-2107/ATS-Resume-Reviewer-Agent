import { AlertCircle, Info, AlertTriangle, X } from 'lucide-react'

const CONFIG = {
  error: {
    wrapper: 'bg-red-50 border-red-200 text-red-800',
    icon:    'text-red-500',
    Icon:    AlertCircle,
  },
  warning: {
    wrapper: 'bg-amber-50 border-amber-200 text-amber-800',
    icon:    'text-amber-500',
    Icon:    AlertTriangle,
  },
  info: {
    wrapper: 'bg-sky-50 border-sky-200 text-sky-800',
    icon:    'text-sky-500',
    Icon:    Info,
  },
}

export default function ErrorMessage({ message, onDismiss = null, variant = 'error' }) {
  if (!message) return null
  const { wrapper, icon, Icon } = CONFIG[variant] || CONFIG.error

  return (
    <div
      role="alert"
      className={`flex items-start gap-3 border rounded-lg px-4 py-3 text-sm animate-slide-up ${wrapper}`}
    >
      <Icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${icon}`} />
      <span className="flex-1 leading-snug">{message}</span>
      {onDismiss && (
        <button
          onClick={onDismiss}
          className="flex-shrink-0 opacity-50 hover:opacity-100 transition-opacity mt-0.5"
          aria-label="Dismiss"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  )
}
