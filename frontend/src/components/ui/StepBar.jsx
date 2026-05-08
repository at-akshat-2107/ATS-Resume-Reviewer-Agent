import { Check } from 'lucide-react'

/**
 * StepBar — horizontal step-progress indicator.
 *
 * Props:
 *   current  number   — the active step id (1-based)
 *   steps    Array<{ id: number, label: string }>
 *
 * Usage:
 *   const STEPS = [
 *     { id: 1, label: 'About You' },
 *     { id: 2, label: 'Choose Feature' },
 *     { id: 3, label: 'Upload Resume' },
 *   ]
 *   <StepBar current={step} steps={STEPS} />
 */
export default function StepBar({ current, steps = [] }) {
  return (
    <div className="flex items-center gap-0 mb-8">
      {steps.map((step, i) => {
        const done   = current > step.id
        const active = current === step.id

        return (
          <div key={step.id} className="flex items-center flex-1 last:flex-none">
            <div className="flex flex-col items-center gap-1.5">
              {/* Circle */}
              <div
                className={[
                  'w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold transition-all duration-300',
                  done   ? 'bg-gradient-brand text-white shadow-sm'
                  : active ? 'bg-brand-600 text-white ring-4 ring-brand-100 shadow-glow-brand'
                  : 'bg-slate-100 text-slate-400',
                ].join(' ')}
              >
                {done ? <Check className="w-3.5 h-3.5" /> : step.id}
              </div>

              {/* Label */}
              <span
                className={[
                  'text-[11px] font-semibold whitespace-nowrap tracking-wide',
                  active ? 'text-brand-600' : done ? 'text-slate-500' : 'text-slate-300',
                ].join(' ')}
              >
                {step.label}
              </span>
            </div>

            {/* Connector line */}
            {i < steps.length - 1 && (
              <div
                className={[
                  'flex-1 h-px mx-2 mb-5 rounded transition-all duration-500',
                  current > step.id
                    ? 'bg-gradient-to-r from-brand-400 to-brand-200'
                    : 'bg-slate-200',
                ].join(' ')}
              />
            )}
          </div>
        )
      })}
    </div>
  )
}
