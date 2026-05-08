import { useCallback, useRef } from 'react'
import { Upload, FileText, X, CheckCircle2 } from 'lucide-react'
import { Badge, Button } from './ui'

const MAX_FILE_SIZE = 5 * 1024 * 1024
const ALLOWED_TYPE  = 'application/pdf'

export default function UploadResume({ file, onSelect, onReset, onError }) {
  const inputRef = useRef(null)

  const _validate = useCallback((f) => {
    if (!f) return 'No file selected'
    if (!f.name.toLowerCase().endsWith('.pdf')) return 'Only PDF files are allowed'
    if (f.type !== ALLOWED_TYPE) return 'Only PDF files are allowed'
    if (f.size === 0) return 'Selected file is empty'
    if (f.size > MAX_FILE_SIZE) return 'File must be under 5 MB'
    return null
  }, [])

  const handleFile = useCallback((f) => {
    if (!f) return
    const err = _validate(f)
    if (err) { if (onError) onError(err); return }
    onSelect(f)
  }, [_validate, onError, onSelect])

  const handleDrop      = useCallback((e) => { e.preventDefault(); handleFile(e.dataTransfer.files[0]) }, [handleFile])
  const handleDragOver  = (e) => e.preventDefault()
  const handleChange    = (e) => handleFile(e.target.files[0])

  const sizeMB  = file ? (file.size / 1024 / 1024).toFixed(2) : '0'
  const hasFile = !!file

  return (
    <div className="space-y-2.5">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onClick={() => !hasFile && inputRef.current?.click()}
        onKeyDown={(e) => e.key === 'Enter' && !hasFile && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        aria-label="Upload resume PDF"
        className={`
          relative border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200 outline-none
          ${hasFile
            ? 'border-brand-300 bg-brand-50/60 cursor-default'
            : 'border-slate-300 bg-slate-50 hover:border-brand-400 hover:bg-brand-50/40 cursor-pointer focus:border-brand-400'
          }
        `}
      >
        {hasFile ? (
          <div className="space-y-2">
            <div className="w-10 h-10 rounded-full bg-brand-100 flex items-center justify-center mx-auto">
              <FileText className="w-5 h-5 text-brand-600" />
            </div>
            <p className="font-medium text-slate-900 truncate max-w-xs mx-auto text-sm">{file.name}</p>
            <p className="text-xs text-slate-500">{sizeMB} MB</p>
            <Badge variant="success" shape="pill" size="sm" className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" />
              Ready to analyze
            </Badge>
          </div>
        ) : (
          <div className="space-y-3 pointer-events-none select-none">
            <div className="w-10 h-10 rounded-full bg-slate-200 flex items-center justify-center mx-auto">
              <Upload className="w-5 h-5 text-slate-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-700">Drop your resume here or click to browse</p>
              <p className="text-xs text-slate-400 mt-1">PDF · up to 5 MB</p>
            </div>
          </div>
        )}

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={handleChange}
        />
      </div>

      {hasFile && (
        <Button variant="ghost" fullWidth onClick={onReset} icon={<X className="w-3.5 h-3.5" />} className="justify-center">
          Remove file
        </Button>
      )}
    </div>
  )
}
