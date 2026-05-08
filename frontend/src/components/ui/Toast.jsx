import { createContext, useContext, useState, useCallback, useEffect, useRef } from 'react'
import { AlertCircle, CheckCircle2, Info, AlertTriangle, X } from 'lucide-react'

// ── Config ─────────────────────────────────────────────────────────────────────
const CONFIG = {
  success: {
    bg:   'bg-emerald-50 border-emerald-200',
    icon: 'text-emerald-500',
    text: 'text-emerald-800',
    Icon: CheckCircle2,
  },
  error: {
    bg:   'bg-red-50 border-red-200',
    icon: 'text-red-500',
    text: 'text-red-800',
    Icon: AlertCircle,
  },
  warning: {
    bg:   'bg-amber-50 border-amber-200',
    icon: 'text-amber-500',
    text: 'text-amber-800',
    Icon: AlertTriangle,
  },
  info: {
    bg:   'bg-sky-50 border-sky-200',
    icon: 'text-sky-500',
    text: 'text-sky-800',
    Icon: Info,
  },
}

const AUTO_DISMISS_MS = 4500

// ── Single toast item ──────────────────────────────────────────────────────────
function ToastItem({ id, message, type, onDismiss }) {
  const cfg = CONFIG[type] ?? CONFIG.info
  const { Icon } = cfg
  const timerRef = useRef(null)

  useEffect(() => {
    timerRef.current = setTimeout(() => onDismiss(id), AUTO_DISMISS_MS)
    return () => clearTimeout(timerRef.current)
  }, [id, onDismiss])

  return (
    <div
      role="alert"
      aria-live="assertive"
      className={[
        'flex items-start gap-3 border rounded-xl px-4 py-3 text-sm',
        'shadow-card-md pointer-events-auto animate-slide-up',
        'w-80 max-w-[calc(100vw-2rem)]',
        cfg.bg,
      ].join(' ')}
    >
      <Icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${cfg.icon}`} />
      <span className={`flex-1 leading-snug ${cfg.text}`}>{message}</span>
      <button
        onClick={() => onDismiss(id)}
        className="flex-shrink-0 opacity-50 hover:opacity-100 transition-opacity mt-0.5"
        aria-label="Dismiss notification"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </div>
  )
}

// ── Context ────────────────────────────────────────────────────────────────────
const ToastContext = createContext(null)

// ── Provider ───────────────────────────────────────────────────────────────────
/**
 * ToastProvider — wrap your app (or <main>) with this.
 * Renders toasts in a fixed bottom-right stack.
 */
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const dismiss = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id))
  }, [])

  const show = useCallback((message, type = 'info') => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`
    setToasts(prev => [...prev.slice(-4), { id, message, type }])
  }, [])

  const api = {
    show,
    success: (msg) => show(msg, 'success'),
    error:   (msg) => show(msg, 'error'),
    warning: (msg) => show(msg, 'warning'),
    info:    (msg) => show(msg, 'info'),
  }

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div
        aria-label="Notifications"
        className="fixed bottom-4 right-4 z-[9999] flex flex-col gap-2 items-end pointer-events-none"
      >
        {toasts.map(t => (
          <ToastItem key={t.id} {...t} onDismiss={dismiss} />
        ))}
      </div>
    </ToastContext.Provider>
  )
}

// ── Hook ───────────────────────────────────────────────────────────────────────
/**
 * useToast — call anywhere inside <ToastProvider>.
 *
 * const toast = useToast()
 * toast.success('Saved!')
 * toast.error('Something went wrong')
 * toast.warning('Check your input')
 * toast.info('Analysis started')
 */
export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used inside <ToastProvider>')
  return ctx
}
