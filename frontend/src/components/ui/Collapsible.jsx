import { useState } from 'react'

/**
 * Collapsible — generic expand/collapse wrapper.
 *
 * Props:
 *   trigger          ReactNode | (open: boolean) => ReactNode
 *                    Content rendered inside the toggle button.
 *                    Pass a function to conditionally render chevrons based on state.
 *   children         ReactNode — the collapsible body
 *   defaultOpen      boolean   — initial open state (uncontrolled)
 *   open             boolean   — controlled open state (requires onOpenChange)
 *   onOpenChange     (next: boolean) => void
 *   triggerClassName CSS classes applied to the <button> wrapper
 *   className        CSS classes applied to the root wrapper <div>
 *
 * Usage (uncontrolled):
 *   <Collapsible
 *     trigger={(open) => (
 *       <div className="flex items-center justify-between px-4 py-3">
 *         <span>Section title</span>
 *         {open ? <ChevronUp /> : <ChevronDown />}
 *       </div>
 *     )}
 *     triggerClassName="w-full text-left hover:bg-slate-50"
 *   >
 *     <p>Hidden content</p>
 *   </Collapsible>
 */
export default function Collapsible({
  trigger,
  children,
  defaultOpen    = false,
  open:          controlledOpen,
  onOpenChange,
  triggerClassName = 'w-full text-left',
  className        = '',
}) {
  const [localOpen, setLocal] = useState(defaultOpen)
  const isControlled = controlledOpen !== undefined
  const open = isControlled ? controlledOpen : localOpen

  const toggle = () => {
    const next = !open
    if (!isControlled) setLocal(next)
    onOpenChange?.(next)
  }

  return (
    <div className={className || undefined}>
      <button type="button" onClick={toggle} className={triggerClassName}>
        {typeof trigger === 'function' ? trigger(open) : trigger}
      </button>
      {open && (
        <div className="animate-fade-in">
          {children}
        </div>
      )}
    </div>
  )
}
