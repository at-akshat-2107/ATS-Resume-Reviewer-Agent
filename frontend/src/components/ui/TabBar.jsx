/**
 * TabBar — reusable tab switcher.
 *
 * Props:
 *   tabs      Array<{ key: string, label: string, count?: number }>
 *   active    string — key of the active tab
 *   onChange  (key: string) => void
 *   variant   'pills' (default, frosted-glass background) | 'underline'
 *   className extra wrapper classes
 *
 * Usage:
 *   const TABS = [
 *     { key: 'strengths', label: 'Strengths', count: 4 },
 *     { key: 'risks',     label: 'Risks',     count: 2 },
 *   ]
 *   <TabBar tabs={TABS} active={tab} onChange={setTab} />
 */
export default function TabBar({
  tabs,
  active,
  onChange,
  variant   = 'pills',
  className = '',
}) {
  if (!tabs?.length) return null

  if (variant === 'underline') {
    return (
      <div className={['flex gap-0 border-b border-slate-200', className].filter(Boolean).join(' ')}>
        {tabs.map(t => (
          <button
            key={t.key}
            onClick={() => onChange(t.key)}
            className={[
              'px-4 py-2 text-xs font-bold border-b-2 -mb-px transition-colors',
              active === t.key
                ? 'text-brand-600 border-brand-500'
                : 'text-slate-500 border-transparent hover:text-slate-800',
            ].join(' ')}
          >
            {t.label}
            {t.count > 0 && (
              <span className={`ml-1.5 text-[10px] ${active === t.key ? 'text-brand-400' : 'text-slate-300'}`}>
                {t.count}
              </span>
            )}
          </button>
        ))}
      </div>
    )
  }

  // default: pills
  return (
    <div
      className={[
        'flex gap-1 bg-white/50 backdrop-blur-sm rounded-xl p-1 border border-white/70',
        className,
      ].filter(Boolean).join(' ')}
    >
      {tabs.map(t => (
        <button
          key={t.key}
          onClick={() => onChange(t.key)}
          className={[
            'flex-1 text-[11px] font-bold py-1.5 px-2 rounded-lg transition-all duration-150',
            active === t.key
              ? 'bg-white text-slate-900 shadow-card'
              : 'text-slate-500 hover:text-slate-700',
          ].join(' ')}
        >
          {t.label}
          {t.count > 0 && (
            <span className={`ml-1 text-[10px] ${active === t.key ? 'text-slate-400' : 'text-slate-300'}`}>
              ({t.count})
            </span>
          )}
        </button>
      ))}
    </div>
  )
}
