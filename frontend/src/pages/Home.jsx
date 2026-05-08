import { useState, useCallback, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { BarChart2, Zap, Check, FileText, Sparkles, ArrowRight } from 'lucide-react'
// Check is still used in FeatureCard radio dot — kept in import
import UserInfoForm  from '../components/UserInfoForm'
import UploadResume  from '../components/UploadResume'
import ConfirmModal  from '../components/ConfirmModal'
import ErrorMessage  from '../components/ErrorMessage'
import { Button, Input, StepBar, Badge } from '../components/ui'
import { atsScore }  from '../services/api'

// ── Step metadata ──────────────────────────────────────────────────────────────
const STEPS = [
  { id: 1, label: 'About You'      },
  { id: 2, label: 'Choose Feature' },
  { id: 3, label: 'Upload Resume'  },
]

const FEATURES = [
  {
    id: 'ats',
    Icon: BarChart2,
    title: 'ATS Checker',
    description:
      'Full BRD-compliant score out of 100 with module-level breakdown, Smart Summary, and actionable AI feedback.',
    tags: ['Score 0–100', 'BRD Modules', 'Smart Summary'],
    color: 'brand',
  },
  {
    id: 'improve',
    Icon: Zap,
    title: 'Resume Improvement',
    description:
      'Paste a job description and get your resume rewritten to match it — keyword-aligned, no fake experience.',
    tags: ['JD Alignment', 'Keyword Boost', 'Safe Rewrite'],
    color: 'violet',
  },
]


// ── Feature card ───────────────────────────────────────────────────────────────
const COLOR_MAP = {
  brand:  { ring: 'ring-brand-400',  icon: 'bg-gradient-brand',   tag: 'bg-brand-100 text-brand-700',  radio: 'border-brand-500 bg-brand-500'  },
  violet: { ring: 'ring-violet-400', icon: 'bg-gradient-to-br from-violet-500 to-violet-700', tag: 'bg-violet-100 text-violet-700', radio: 'border-violet-500 bg-violet-500' },
}

function FeatureCard({ feature, selected, onClick }) {
  const { Icon, title, description, tags, color } = feature
  const active = selected === feature.id
  const c = COLOR_MAP[color]

  return (
    <button
      type="button"
      onClick={onClick}
      className={`text-left w-full p-5 rounded-2xl border-2 transition-all duration-200 focus:outline-none ${
        active
          ? `border-transparent ring-2 ${c.ring} bg-white shadow-card-md`
          : 'border-slate-200/80 bg-white hover:border-slate-300 hover:shadow-card-md'
      }`}
    >
      <div className="flex items-start gap-4">
        <div className={`w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0 mt-0.5 shadow-sm ${
          active ? c.icon : 'bg-slate-100'
        }`}>
          <Icon className={`w-4 h-4 ${active ? 'text-white' : 'text-slate-400'}`} />
        </div>

        <div className="flex-1 min-w-0 space-y-2">
          <p className="font-semibold text-sm text-slate-900">{title}</p>
          <p className="text-xs text-slate-500 leading-relaxed">{description}</p>
          <div className="flex flex-wrap gap-1.5 pt-0.5">
            {tags.map(tag => (
              <Badge
                key={tag}
                variant={active ? (color === 'brand' ? 'brand' : 'violet') : 'neutral'}
                shape="rounded"
                size="xs"
              >
                {tag}
              </Badge>
            ))}
          </div>
        </div>

        <div className={`w-4 h-4 rounded-full border-2 flex-shrink-0 mt-1 flex items-center justify-center transition-all duration-200 ${
          active ? `${c.radio} border-0` : 'border-slate-300'
        }`}>
          {active && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
        </div>
      </div>
    </button>
  )
}

// ── Main page ──────────────────────────────────────────────────────────────────
const SESSION_KEY = 'ats_userInfo'

export default function Home() {
  const navigate = useNavigate()

  const [step, setStep]                     = useState(1)
  const [userInfo, setUserInfo]             = useState({ fullName: '', jobTitle: '', yearsExp: '' })
  const [feature, setFeature]               = useState('ats')
  const [file, setFile]                     = useState(null)
  const [jobDescription, setJobDescription] = useState('')
  const [showModal, setShowModal]           = useState(false)
  const [loading, setLoading]               = useState(false)
  const [error, setError]                   = useState(null)
  const [nameErr, setNameErr]               = useState(null)

  useEffect(() => {
    try {
      const saved = sessionStorage.getItem(SESSION_KEY)
      if (saved) {
        const parsed = JSON.parse(saved)
        if (parsed?.fullName?.trim().length >= 2) {
          setUserInfo(parsed)
          setStep(2)
        }
      }
    } catch { /* ignore */ }
  }, [])

  const saveUserInfo = (info) => {
    setUserInfo(info)
    try { sessionStorage.setItem(SESSION_KEY, JSON.stringify(info)) } catch { /* ignore */ }
  }

  const handleUserNext = () => {
    if (!userInfo.fullName.trim()) { setNameErr('Full name is required'); return }
    if (userInfo.fullName.trim().length < 2) { setNameErr('Enter at least 2 characters'); return }
    setNameErr(null)
    try { sessionStorage.setItem(SESSION_KEY, JSON.stringify(userInfo)) } catch { /* ignore */ }
    setStep(2)
  }

  const handleFeatureNext = () => {
    if (feature === 'improve') { navigate('/improve', { state: { userInfo } }); return }
    setStep(3)
  }

  const handleSelect  = useCallback((f) => { setError(null); setFile(f) }, [])
  const handleReset   = useCallback(() => { setFile(null); setError(null) }, [])
  const handleReadyClick = () => {
    if (!file) { setError('Please upload your resume PDF first'); return }
    setError(null)
    setShowModal(true)
  }

  const handleConfirm = async () => {
    setLoading(true)
    setError(null)
    try {
      const result = await atsScore(file, jobDescription)
      setShowModal(false)
      navigate('/ats-check', { state: { result, userInfo } })
    } catch (err) {
      setShowModal(false)
      const detail = err.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Analysis failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-lg mx-auto">

      {/* ── Hero ──────────────────────────────────────────────────────────── */}
      <div className="text-center mb-10 space-y-3 animate-slide-up">
        <div className="flex justify-center mb-4">
          <span className="ai-tag">
            <Sparkles className="w-3 h-3" />
            Powered by LLaMA 3.3 · BRD-Compliant
          </span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="gradient-text">ATS Resume</span>
          <br />
          <span className="text-slate-800">Intelligence Agent</span>
        </h1>
        <p className="text-sm text-slate-500 leading-relaxed max-w-sm mx-auto">
          8-module scoring · Smart Summary · Gap analysis · Keyword matching.<br />
          Know exactly why you're getting rejected — and how to fix it.
        </p>
      </div>

      {/* ── Step bar ──────────────────────────────────────────────────────── */}
      <StepBar current={step} steps={STEPS} />

      {/* ── Step 1: User Info ─────────────────────────────────────────────── */}
      {step === 1 && (
        <div className="card-elevated animate-slide-up">
          <div className="space-y-1 mb-5">
            <h2 className="text-base font-bold text-slate-900">Let's get started</h2>
            <p className="text-xs text-slate-400">Tell us a bit about yourself to personalise your analysis.</p>
          </div>
          <UserInfoForm
            values={userInfo}
            onChange={saveUserInfo}
            onNext={handleUserNext}
            error={nameErr}
          />
        </div>
      )}

      {/* ── Step 2: Feature selection ──────────────────────────────────────── */}
      {step === 2 && (
        <div className="card-elevated animate-slide-up space-y-5">
          <div className="space-y-1">
            <h2 className="text-base font-bold text-slate-900">Choose your tool</h2>
            <p className="text-xs text-slate-400">
              Welcome back, <span className="font-semibold text-slate-600">{userInfo.fullName}</span> — what would you like to do?
            </p>
          </div>

          <div className="space-y-3">
            {FEATURES.map(f => (
              <FeatureCard
                key={f.id}
                feature={f}
                selected={feature}
                onClick={() => setFeature(f.id)}
              />
            ))}
          </div>

          <div className="flex gap-3 pt-1">
            <Button variant="secondary" className="flex-1" onClick={() => setStep(1)}>Back</Button>
            <Button
              variant="primary"
              className="flex-1"
              onClick={handleFeatureNext}
              iconRight={<ArrowRight className="w-4 h-4" />}
            >
              Continue
            </Button>
          </div>
        </div>
      )}

      {/* ── Step 3: Upload + optional JD ──────────────────────────────────── */}
      {step === 3 && (
        <div className="card-elevated animate-slide-up space-y-5">
          <div className="space-y-1">
            <h2 className="text-base font-bold text-slate-900">Upload your resume</h2>
            <p className="text-xs text-slate-400">PDF only · up to 10 MB · full BRD analysis will run</p>
          </div>

          <UploadResume
            file={file}
            onSelect={handleSelect}
            onReset={handleReset}
            onError={setError}
          />

          {/* Optional JD */}
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <FileText className="w-3.5 h-3.5 text-brand-500 flex-shrink-0" />
              <label className="text-xs font-semibold text-slate-700">
                Job Description
                <span className="ml-1.5 text-[10px] font-normal text-slate-400 normal-case">
                  optional — unlocks keyword match &amp; gap analysis
                </span>
              </label>
            </div>
            <Input
              as="textarea"
              value={jobDescription}
              onChange={e => setJobDescription(e.target.value)}
              placeholder="Paste the job description here to get keyword coverage, gap analysis, and role-aligned suggestions…"
              rows={5}
            />
            {jobDescription.trim().length > 0 && (
              <p className="text-[11px] text-brand-600 flex items-center gap-1.5 font-medium">
                <Check className="w-3 h-3" />
                JD provided — keyword matching &amp; gap analysis will run
              </p>
            )}
          </div>

          <ErrorMessage message={error} onDismiss={() => setError(null)} />

          <div className="flex gap-3 pt-1">
            <Button variant="secondary" className="flex-1" onClick={() => setStep(2)}>Back</Button>
            <Button
              variant="primary"
              className="flex-1"
              disabled={!file}
              onClick={handleReadyClick}
              icon={<BarChart2 className="w-4 h-4" />}
            >
              Analyse Resume
            </Button>
          </div>
        </div>
      )}

      {/* ── Confirm modal ─────────────────────────────────────────────────── */}
      {showModal && (
        <ConfirmModal
          file={file}
          userInfo={userInfo}
          onConfirm={handleConfirm}
          onCancel={() => !loading && setShowModal(false)}
          loading={loading}
        />
      )}
    </div>
  )
}
