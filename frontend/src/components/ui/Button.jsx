import { Loader2 } from 'lucide-react'

const VARIANT_CLS = {
  primary:   'btn-primary',
  secondary: 'btn-secondary',
  ghost:     'btn-ghost',
  danger:
    'inline-flex items-center justify-center gap-2 bg-red-600 hover:bg-red-500 active:bg-red-700 text-white font-semibold text-sm py-2.5 px-5 rounded-xl shadow-sm transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 disabled:opacity-40 disabled:cursor-not-allowed',
  white:
    'inline-flex items-center justify-center gap-1.5 bg-white text-brand-600 font-bold text-xs py-2 px-4 rounded-xl hover:bg-brand-50 transition-colors shadow-sm disabled:opacity-40 disabled:cursor-not-allowed',
}

// Utility overrides applied on top of variant base classes (Tailwind utilities win over components)
const SIZE_OVERRIDES = {
  sm: 'py-1.5 px-3.5 text-xs',
  md: '',
  lg: 'py-3.5 px-7 text-base',
}

/**
 * Button — dynamic, reusable button component
 *
 * Props:
 *   variant      'primary' | 'secondary' | 'ghost' | 'danger' | 'white'
 *   size         'sm' | 'md' | 'lg'
 *   loading      boolean — shows spinner + loadingText
 *   loadingText  string
 *   icon         ReactNode — left icon (hidden when loading)
 *   iconRight    ReactNode — right icon (hidden when loading)
 *   fullWidth    boolean — w-full
 *   type         'button' | 'submit' | 'reset'
 *   className    extra Tailwind classes
 */
export default function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  loadingText = 'Processing…',
  icon = null,
  iconRight = null,
  fullWidth = false,
  children,
  className = '',
  disabled,
  type = 'button',
  ...rest
}) {
  const isDisabled = disabled || loading
  const base = VARIANT_CLS[variant] ?? VARIANT_CLS.primary
  const sizeOverride = SIZE_OVERRIDES[size] ?? ''

  return (
    <button
      type={type}
      disabled={isDisabled}
      className={[base, sizeOverride, fullWidth ? 'w-full' : '', className].filter(Boolean).join(' ')}
      {...rest}
    >
      {loading ? (
        <>
          <Loader2 className="w-4 h-4 animate-spin flex-shrink-0" />
          <span>{loadingText}</span>
        </>
      ) : (
        <>
          {icon && <span className="flex-shrink-0">{icon}</span>}
          {children != null && <span>{children}</span>}
          {iconRight && <span className="flex-shrink-0">{iconRight}</span>}
        </>
      )}
    </button>
  )
}
