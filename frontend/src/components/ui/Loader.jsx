/**
 * Loader — flexible loading spinner.
 *
 * Props:
 *   message   string  — primary message (default 'Processing…')
 *   subtext   string  — secondary line (default 'This may take a few seconds')
 *   size      'sm' | 'md' | 'lg'
 *   variant   'centered' (default) | 'inline'
 *
 * Usage:
 *   <Loader message="Analysing resume…" />
 *   <Loader size="sm" variant="inline" message="Saving…" subtext="" />
 */

const SIZES = {
  sm: { ring: 'w-6 h-6',  border: 'border-2',      text: 'text-xs'  },
  md: { ring: 'w-10 h-10', border: 'border-2',     text: 'text-sm'  },
  lg: { ring: 'w-14 h-14', border: 'border-[3px]', text: 'text-base' },
}

export default function Loader({
  message = 'Processing…',
  subtext = 'This may take a few seconds',
  size    = 'md',
  variant = 'centered',
}) {
  const s = SIZES[size] ?? SIZES.md

  const Spinner = (
    <div className={`relative flex-shrink-0 ${s.ring}`}>
      <div className={`absolute inset-0 rounded-full ${s.border} border-slate-200`} />
      <div className={`absolute inset-0 rounded-full ${s.border} border-brand-600 border-t-transparent animate-spin`} />
    </div>
  )

  if (variant === 'inline') {
    return (
      <div className="flex items-center gap-3">
        {Spinner}
        {message && (
          <p className={`font-medium text-slate-700 ${s.text}`}>{message}</p>
        )}
      </div>
    )
  }

  return (
    <div className="flex flex-col items-center justify-center gap-5 py-16">
      {Spinner}
      <div className="text-center space-y-1">
        <p className={`font-medium text-slate-700 ${s.text}`}>{message}</p>
        {subtext && <p className="text-xs text-slate-400">{subtext}</p>}
      </div>
    </div>
  )
}
