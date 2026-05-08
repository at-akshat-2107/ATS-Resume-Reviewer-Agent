import { useEffect } from 'react'
import { X } from 'lucide-react'

/**
 * Modal — generic dialog component.
 *
 * Compose with Modal.Body and Modal.Footer:
 *
 *   <Modal open={show} onClose={close} title="Confirm Action" icon={ScanSearch}>
 *     <Modal.Body>
 *       <p>Are you sure?</p>
 *     </Modal.Body>
 *     <Modal.Footer>
 *       <Button variant="secondary" onClick={close}>Cancel</Button>
 *       <Button onClick={confirm}>Confirm</Button>
 *     </Modal.Footer>
 *   </Modal>
 *
 * Props:
 *   open      boolean  — controls visibility
 *   onClose   fn       — called on backdrop click, X button, or Escape key
 *   title     string   — header title
 *   icon      Lucide icon component — shown in header icon badge
 *   maxWidth  string   — Tailwind max-w-* class (default 'max-w-md')
 */
export default function Modal({
  open,
  onClose,
  title,
  icon: Icon,
  maxWidth = 'max-w-md',
  children,
}) {
  useEffect(() => {
    if (!open) return
    const onKey = (e) => { if (e.key === 'Escape') onClose?.() }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [open, onClose])

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-fade-in"
      onClick={(e) => { if (e.target === e.currentTarget) onClose?.() }}
    >
      <div className={`bg-white rounded-2xl shadow-xl w-full ${maxWidth} animate-slide-up`}>
        {/* Header */}
        {(title || Icon) && (
          <div className="flex items-center justify-between px-6 pt-5 pb-4 border-b border-slate-100">
            <div className="flex items-center gap-2.5">
              {Icon && (
                <div className="w-8 h-8 rounded-lg bg-brand-50 flex items-center justify-center flex-shrink-0">
                  <Icon className="w-4 h-4 text-brand-600" />
                </div>
              )}
              {title && (
                <h2 className="font-semibold text-slate-900 text-base">{title}</h2>
              )}
            </div>
            <button
              onClick={onClose}
              className="text-slate-400 hover:text-slate-600 transition-colors p-1 rounded-lg hover:bg-slate-100"
              aria-label="Close"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {children}
      </div>
    </div>
  )
}

/** Modal.Body — scrollable body area */
Modal.Body = function ModalBody({ children, className = '' }) {
  return (
    <div className={['px-6 py-5 space-y-5', className].filter(Boolean).join(' ')}>
      {children}
    </div>
  )
}

/** Modal.Footer — action row at the bottom */
Modal.Footer = function ModalFooter({ children, className = '' }) {
  return (
    <div className={['px-6 pb-5 flex gap-3', className].filter(Boolean).join(' ')}>
      {children}
    </div>
  )
}
