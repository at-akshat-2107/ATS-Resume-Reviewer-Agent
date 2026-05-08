import { FileText, CheckCircle2, ScanSearch } from 'lucide-react'
import { Modal, Button, Badge } from './ui'

const DEFAULT_CHECKS = [
  'Resume structure and completeness (25 pts)',
  'Experience quality and action verbs (25 pts)',
  'Skills and tools relevance (15 pts)',
  'Content strength and impact metrics (20 pts)',
  'Readability and formatting (15 pts)',
]

/**
 * ConfirmModal — pre-analysis confirmation dialog.
 *
 * Props:
 *   file      File    — uploaded PDF
 *   userInfo  object  — { fullName, jobTitle, yearsExp }
 *   onConfirm fn      — run analysis
 *   onCancel  fn      — go back
 *   loading   boolean
 *   checks    string[] — override default check list items
 */
export default function ConfirmModal({
  file,
  userInfo,
  onConfirm,
  onCancel,
  loading,
  checks = DEFAULT_CHECKS,
}) {
  if (!file) return null
  const sizeMB = (file.size / 1024 / 1024).toFixed(2)

  return (
    <Modal open onClose={() => !loading && onCancel()} title="Ready to Analyse" icon={ScanSearch}>
      <Modal.Body>
        {/* User greeting */}
        <p className="text-sm text-slate-600">
          Hi <span className="font-semibold text-slate-900">{userInfo?.fullName}</span>
          {userInfo?.jobTitle ? `, targeting ${userInfo.jobTitle}` : ''}
          {userInfo?.yearsExp ? ` with ${userInfo.yearsExp} years of experience` : ''}.
        </p>

        {/* File summary */}
        <div className="flex items-center gap-3 bg-slate-50 border border-slate-200 rounded-lg px-4 py-3">
          <div className="w-9 h-9 rounded-lg bg-brand-100 flex items-center justify-center flex-shrink-0">
            <FileText className="w-4 h-4 text-brand-600" />
          </div>
          <div className="min-w-0">
            <p className="text-sm font-medium text-slate-900 truncate">{file.name}</p>
            <p className="text-xs text-slate-400">{sizeMB} MB · PDF</p>
          </div>
          <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 ml-auto" />
        </div>

        {/* What happens next */}
        <div className="space-y-2">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide">What we will check</p>
          <ul className="space-y-1.5">
            {checks.map((item, i) => (
              <li key={i} className="flex items-center gap-2 text-xs text-slate-600">
                <Badge variant="brand" shape="pill" size="xs" className="flex-shrink-0 w-4 h-4 flex items-center justify-center">
                  {i + 1}
                </Badge>
                {item}
              </li>
            ))}
          </ul>
        </div>
      </Modal.Body>

      <Modal.Footer>
        <Button variant="secondary" fullWidth onClick={onCancel} disabled={loading}>
          Go Back
        </Button>
        <Button
          fullWidth
          loading={loading}
          loadingText="Analysing..."
          icon={<ScanSearch className="w-4 h-4" />}
          onClick={onConfirm}
        >
          Analyse Now
        </Button>
      </Modal.Footer>
    </Modal>
  )
}
