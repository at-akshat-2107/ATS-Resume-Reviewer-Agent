import Button from './ui/Button'

/**
 * SubmitButton — thin wrapper around <Button> kept for backwards compatibility.
 * Prefer using <Button> directly in new code.
 */
export default function SubmitButton({
  onClick,
  loading = false,
  disabled = false,
  icon = null,
  loadingText = 'Processing…',
  children,
  fullWidth = true,
  variant = 'primary',
}) {
  return (
    <Button
      variant={variant === 'danger' ? 'danger' : 'primary'}
      loading={loading}
      loadingText={loadingText}
      icon={icon}
      fullWidth={fullWidth}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </Button>
  )
}
