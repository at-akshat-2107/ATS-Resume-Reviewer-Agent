import { useState, useCallback } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, RotateCcw, ShieldAlert } from 'lucide-react'
// ShieldAlert used as InfoNotice icon override
import { uploadResume, fullImprovement } from '../services/api'
import UploadResume from '../components/UploadResume'
import SuggestionList from '../components/SuggestionList'
import ResumeComparison from '../components/ResumeComparison'
import ErrorMessage from '../components/ErrorMessage'
import Loader from '../components/Loader'
import { Button, Input, useToast, InfoNotice, SectionLabel, Badge, KeywordCloud } from '../components/ui'

const MAX_FILE_SIZE = 5 * 1024 * 1024
const ALLOWED_TYPE  = 'application/pdf'

function validateFile(file) {
  if (!file)                                      return 'Please upload a resume PDF'
  if (!file.name.toLowerCase().endsWith('.pdf'))  return 'Only PDF files are allowed'
  if (file.type !== ALLOWED_TYPE)                 return 'Only PDF files are allowed'
  if (file.size > MAX_FILE_SIZE)                  return 'File must be under 5 MB'
  if (file.size === 0)                            return 'The selected file is empty'
  return null
}

export default function ImproveResume() {
  const location = useLocation()
  const navigate = useNavigate()
  const toast    = useToast()

  const userInfo = location.state?.userInfo

  const [file, setFile]           = useState(null)
  const [resumeId, setResumeId]   = useState(null)
  const [jobDescription, setJD]   = useState('')
  const [loading, setLoading]     = useState(false)
  const [result, setResult]       = useState(null)
  const [error, setError]         = useState(null)

  const handleSelect = useCallback((selected) => {
    setError(null); setResumeId(null); setResult(null)
    if (!selected) return
    const err = validateFile(selected)
    if (err) { setError(err); return }
    setFile(selected)
  }, [])

  const handleReset = useCallback(() => {
    setFile(null); setResumeId(null); setResult(null); setError(null)
  }, [])

  const handleImprove = async () => {
    const fileErr = validateFile(file)
    if (fileErr) { setError(fileErr); return }
    if (!jobDescription.trim()) {
      setError('Please paste a job description to continue')
      return
    }

    setLoading(true)
    setError(null)
    try {
      let id = resumeId
      if (!id) {
        const uploaded = await uploadResume(file)
        id = uploaded.resume_id
        setResumeId(id)
      }
      const data = await fullImprovement(id, jobDescription)
      setResult(data)
      toast.success('Resume improved successfully!')
    } catch (err) {
      const detail = err.response?.data?.detail
      const msg = typeof detail === 'string' ? detail : 'Improvement failed. Please try again.'
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const suggestions = result?.suggestions?.suggestions || []
  const rewritten   = result?.rewritten || {}

  return (
    <div className="max-w-3xl mx-auto">

      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/')}
            aria-label="Back"
            className="w-8 h-8 p-0"
          >
            <ArrowLeft className="w-4 h-4" />
          </Button>
          <div>
            <h1 className="text-xl font-semibold text-slate-900 tracking-tight">Resume Improvement</h1>
            {userInfo?.fullName && (
              <p className="text-xs text-slate-400 mt-0.5">
                {userInfo.fullName}
                {userInfo.jobTitle ? ` · ${userInfo.jobTitle}` : ''}
              </p>
            )}
          </div>
        </div>
        {result && (
          <Button
            variant="ghost"
            size="sm"
            onClick={handleReset}
            icon={<RotateCcw className="w-3.5 h-3.5" />}
          >
            Start over
          </Button>
        )}
      </div>

      {/* No-hallucination notice */}
      <InfoNotice variant="warning" icon={ShieldAlert} title="Strict no-hallucination policy" className="mb-6">
        the AI only improves wording and keyword alignment. It will never add skills, experience,
        or achievements you do not already have.
      </InfoNotice>

      {!result && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden mb-4">
          {/* Upload */}
          <div className="p-6">
            <SectionLabel className="mb-4">Step 1 — Resume</SectionLabel>
            <UploadResume
              file={file}
              onSelect={handleSelect}
              onReset={handleReset}
              onError={setError}
            />
          </div>

          {/* Job description */}
          <div className="border-t border-slate-100 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <SectionLabel>Step 2 — Job Description</SectionLabel>
              <Badge variant="danger" shape="pill" size="xs">Required</Badge>
            </div>
            <Input
              as="textarea"
              value={jobDescription}
              onChange={e => { setJD(e.target.value); setError(null) }}
              placeholder="Paste the full job description here. The AI will align your resume with its keywords and requirements."
              rows={8}
              hint="Include the complete JD for the best keyword coverage."
            />
          </div>
        </div>
      )}

      <ErrorMessage message={error} onDismiss={() => setError(null)} />

      {!result && (
        <div className="mt-4">
          <Button
            fullWidth
            loading={loading}
            loadingText="Improving with LLaMA 3.3…"
            disabled={!file}
            onClick={handleImprove}
          >
            Improve My Resume
          </Button>
        </div>
      )}

      {loading && (
        <div className="mt-6">
          <Loader message="Running improvement pipeline — analysing sections and aligning with JD…" />
        </div>
      )}

      {result && !loading && (
        <div className="space-y-4 animate-fade-in">

          {/* Overall assessment */}
          {result.suggestions?.overall_feedback && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-2">
              <p className="section-label text-brand-600">Overall Assessment</p>
              <p className="text-sm text-slate-700 leading-relaxed">
                {result.suggestions.overall_feedback}
              </p>
            </div>
          )}

          {/* Suggestions */}
          {suggestions.length > 0 && <SuggestionList suggestions={suggestions} />}

          {/* Side-by-side comparison */}
          <ResumeComparison
            rewrittenSections={rewritten.rewritten_sections}
            improvedSummary={rewritten.improved_summary}
            addedKeywords={rewritten.added_keywords}
            improvementScore={rewritten.overall_improvement_score}
          />

          {/* Still-missing keywords */}
          {result.suggestions?.missing_keywords?.length > 0 && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">Keywords Not Incorporated</h3>
                <p className="text-xs text-slate-400 mt-1">
                  These JD keywords could not be naturally added. Consider listing them in a Skills
                  section if they genuinely apply to you.
                </p>
              </div>
              <KeywordCloud keywords={result.suggestions.missing_keywords} variant="neutral" />
            </div>
          )}
        </div>
      )}
    </div>
  )
}
