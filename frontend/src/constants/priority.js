import { AlertCircle, Info, CheckCircle2 } from 'lucide-react'

/**
 * Shared priority config used by SuggestionList, SuggestionCard (ATSCheck), etc.
 * badge variant matches Badge component variants.
 */
export const PRIORITY_CONFIG = {
  high: {
    Icon:       AlertCircle,
    iconColor:  'text-red-400',
    badge:      'danger',
    border:     'border-l-red-400',
  },
  medium: {
    Icon:       Info,
    iconColor:  'text-amber-400',
    badge:      'warning',
    border:     'border-l-amber-400',
  },
  low: {
    Icon:       CheckCircle2,
    iconColor:  'text-sky-400',
    badge:      'info',
    border:     'border-l-sky-400',
  },
}
