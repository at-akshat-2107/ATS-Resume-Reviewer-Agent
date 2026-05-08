/**
 * Input — dynamic, reusable field component
 *
 * Works as <input>, <select>, or <textarea> via the `as` prop.
 *
 * Props:
 *   as           'input' (default) | 'select' | 'textarea'
 *   label        string — visible label above the field
 *   labelOptional boolean — appends "(optional)" to label
 *   required     boolean — appends red asterisk to label
 *   icon         Lucide icon component — rendered on the left
 *   iconRight    Lucide icon component — rendered on the right (input only)
 *   error        string — red helper text below field
 *   hint         string — grey helper text below field (hidden when error shown)
 *   placeholder  string
 *   className    extra classes for the field element
 *   children     <option> elements when as="select"
 *   ...rest      forwarded to the underlying element (value, onChange, rows, etc.)
 */
export default function Input({
  as: Tag = 'input',
  label,
  labelOptional = false,
  required = false,
  icon: IconLeft,
  iconRight: IconRight,
  error,
  hint,
  className = '',
  children,
  ...rest
}) {
  const isTextarea = Tag === 'textarea'
  const isSelect   = Tag === 'select'

  const fieldCls = [
    'input',
    IconLeft  ? 'pl-9'          : '',
    IconRight ? 'pr-9'          : '',
    isSelect  ? 'appearance-none bg-white' : '',
    isTextarea ? 'resize-none leading-relaxed' : '',
    error     ? 'border-red-400 focus:border-red-400 focus:ring-red-400/40' : '',
    className,
  ].filter(Boolean).join(' ')

  // Icon vertical position differs between single-line fields and textarea
  const iconBaseCls = 'absolute left-3 w-4 h-4 text-slate-400 pointer-events-none'
  const iconPosCls  = isTextarea ? 'top-3' : 'top-1/2 -translate-y-1/2'
  const iconRightPosCls = isTextarea ? 'top-3' : 'top-1/2 -translate-y-1/2'

  return (
    <div className="space-y-1.5">
      {label && (
        <label className="block text-sm font-medium text-slate-700">
          {label}
          {required      && <span className="text-red-500 ml-0.5">*</span>}
          {labelOptional && (
            <span className="ml-1.5 text-xs text-slate-400 font-normal">(optional)</span>
          )}
        </label>
      )}

      <div className="relative">
        {IconLeft && (
          <IconLeft className={`${iconBaseCls} ${iconPosCls}`} />
        )}

        {isSelect ? (
          <select className={fieldCls} {...rest}>{children}</select>
        ) : isTextarea ? (
          <textarea className={fieldCls} {...rest} />
        ) : (
          <input className={fieldCls} {...rest} />
        )}

        {IconRight && !isTextarea && (
          <IconRight className={`absolute right-3 w-4 h-4 text-slate-400 pointer-events-none ${iconRightPosCls}`} />
        )}
      </div>

      {error && <p className="text-xs text-red-600">{error}</p>}
      {hint && !error && <p className="text-xs text-slate-400">{hint}</p>}
    </div>
  )
}
