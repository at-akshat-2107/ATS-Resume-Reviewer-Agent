import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, RotateCcw, Tag, AlertCircle, CheckCircle2,
  TrendingUp, ChevronDown, ChevronUp, Lightbulb, Zap,
  Target, Shield, MessageSquare, Award, RefreshCw,
  XCircle, FileWarning, Sparkles,
} from 'lucide-react'
import ATSScoreCard   from '../components/ATSScoreCard'
import ScoreBreakdown from '../components/ScoreBreakdown'
import {
  Button, Placeholder, Badge, Collapsible,
  TabBar, SectionLabel, KeywordCloud, ThresholdBadge, InfoNotice,
} from '../components/ui'
import { PRIORITY_CONFIG }   from '../constants/priority'
import { KEYWORD_THRESHOLDS } from '../constants/thresholds'

// ── Readiness config ──────────────────────────────────────────────────────────
const READINESS_CONFIG = {
  'Strong fit':                   { bg: 'from-emerald-50 to-teal-50',   border: 'border-emerald-200', text: 'text-emerald-700', iconBg: 'bg-emerald-500', scoreColor: 'text-emerald-600', Icon: Award      },
  'Moderate fit':                 { bg: 'from-brand-50 to-violet-50',   border: 'border-brand-200',   text: 'text-brand-700',   iconBg: 'bg-brand-500',   scoreColor: 'text-brand-600',   Icon: TrendingUp },
  'Needs improvement':            { bg: 'from-amber-50 to-orange-50',   border: 'border-amber-200',   text: 'text-amber-700',   iconBg: 'bg-amber-500',   scoreColor: 'text-amber-600',   Icon: RefreshCw  },
  'High risk for ATS rejection':  { bg: 'from-red-50 to-rose-50',       border: 'border-red-200',     text: 'text-red-700',     iconBg: 'bg-red-500',     scoreColor: 'text-red-600',     Icon: XCircle    },
}

// ── Code block ────────────────────────────────────────────────────────────────
function CodeBlock({ label, text, variant }) {
  const isAfter = variant === 'after'
  return (
    <div className={`rounded-xl border overflow-hidden ${isAfter ? 'border-emerald-200' : 'border-slate-200'}`}>
      <div className={`px-3 py-1.5 border-b text-[10px] font-bold uppercase tracking-[0.1em] ${
        isAfter ? 'bg-emerald-50 border-emerald-200 text-emerald-700' : 'bg-slate-50 border-slate-200 text-slate-500'
      }`}>
        {label}
      </div>
      <pre className={`px-3 py-2.5 text-[11px] leading-relaxed whitespace-pre-wrap font-mono ${
        isAfter ? 'bg-emerald-50/40 text-emerald-900' : 'bg-white text-slate-600'
      }`}>
        {text}
      </pre>
    </div>
  )
}

// ── Expandable suggestion card ────────────────────────────────────────────────
function SuggestionCard({ s, index }) {
  const cfg = PRIORITY_CONFIG[s.priority] || PRIORITY_CONFIG.low
  const { Icon } = cfg
  const hasDetail = s.suggestion || s.before || s.after || s.tip

  return (
    <div
      className={`border border-slate-200/80 border-l-4 ${cfg.border} bg-white rounded-xl overflow-hidden shadow-card hover:shadow-card-md transition-shadow animate-slide-up`}
      style={{ animationDelay: `${index * 35}ms` }}
    >
      <Collapsible
        triggerClassName={`w-full flex items-start gap-3 px-4 py-3.5 text-left transition-colors ${
          hasDetail ? 'hover:bg-slate-50/70 cursor-pointer' : 'cursor-default pointer-events-none'
        }`}
        trigger={(open) => (
          <>
            <Icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${cfg.iconColor}`} />
            <div className="flex-1 min-w-0 space-y-1.5">
              <p className="text-sm font-semibold text-slate-800 leading-snug">{s.issue}</p>
              <div className="flex items-center gap-2 flex-wrap">
                {s.section && (
                  <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                    <Tag className="w-3 h-3" />
                    {s.section}
                  </span>
                )}
                <Badge variant={cfg.badge} shape="pill" size="xs">{s.priority}</Badge>
              </div>
            </div>
            {hasDetail && (
              <span className="flex-shrink-0 text-slate-300 mt-0.5">
                {open ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </span>
            )}
          </>
        )}
      >
        {hasDetail && (
          <div className="border-t border-slate-100 bg-surface-1 px-4 py-4 space-y-4">
            <div className="space-y-1">
              <SectionLabel>What's the issue</SectionLabel>
              <p className="text-sm text-slate-700 leading-relaxed">{s.issue}</p>
            </div>
            {s.suggestion && s.suggestion !== s.issue && (
              <div className="space-y-1">
                <SectionLabel>How to fix</SectionLabel>
                <p className="text-sm text-slate-700 leading-relaxed">{s.suggestion}</p>
              </div>
            )}
            {(s.before || s.after) && (
              <div className="space-y-2">
                <SectionLabel>Example</SectionLabel>
                <div className="grid gap-2 sm:grid-cols-2">
                  {s.before && <CodeBlock label="Before (weak)"  text={s.before} variant="before" />}
                  {s.after  && <CodeBlock label="After (strong)" text={s.after}  variant="after"  />}
                </div>
              </div>
            )}
            {s.tip && (
              <InfoNotice variant="info" icon={Lightbulb} title="Pro tip">
                {s.tip}
              </InfoNotice>
            )}
          </div>
        )}
      </Collapsible>
    </div>
  )
}

// ── Smart Summary hero panel ───────────────────────────────────────────────────
function SmartSummaryPanel({ summary, readinessLevel, score }) {
  const [activeTab, setActiveTab] = useState('strengths')

  if (!summary && !readinessLevel) return null

  const level = readinessLevel || summary?.ats_readiness_level || 'Needs improvement'
  const cfg   = READINESS_CONFIG[level] || READINESS_CONFIG['Needs improvement']
  const { Icon } = cfg

  const tabs = [
    { key: 'strengths', label: 'Strengths',       count: summary?.top_strengths?.length          },
    { key: 'risks',     label: 'Risks',            count: summary?.top_risks?.length             },
    { key: 'missing',  label: 'Missing Keywords',  count: summary?.missing_keywords?.length      },
    { key: 'rewrites', label: 'Rewrite Now',        count: summary?.rewrite_opportunities?.length },
  ].filter(t => t.count > 0)

  const tabContent = {
    strengths: summary?.top_strengths          || [],
    risks:     summary?.top_risks              || [],
    missing:   summary?.missing_keywords       || [],
    rewrites:  summary?.rewrite_opportunities  || [],
  }

  return (
    <div className={`rounded-2xl border ${cfg.border} bg-gradient-to-br ${cfg.bg} p-6 space-y-5 animate-slide-up shadow-card-md`}>
      {/* Hero row */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className={`w-11 h-11 rounded-2xl ${cfg.iconBg} flex items-center justify-center flex-shrink-0 shadow-sm`}>
            <Icon className="w-5 h-5 text-white" />
          </div>
          <div>
            <SectionLabel className="mb-0.5">ATS Readiness</SectionLabel>
            <h2 className={`text-lg font-extrabold ${cfg.text} tracking-tight`}>{level}</h2>
          </div>
        </div>
        <div className="text-right flex-shrink-0">
          <p className={`text-4xl font-extrabold tabular-nums tracking-tight ${cfg.scoreColor}`}>
            {score?.toFixed(1) ?? '—'}
          </p>
          <p className="text-xs text-slate-400 font-medium -mt-0.5">/ 100 pts</p>
        </div>
      </div>

      {/* Assessment */}
      {summary?.overall_assessment && (
        <div className="bg-white/60 backdrop-blur-sm border border-white/80 rounded-xl px-4 py-3 shadow-inner-sm">
          <p className="text-xs text-slate-700 leading-relaxed">{summary.overall_assessment}</p>
        </div>
      )}

      {/* Tabbed insights */}
      {tabs.length > 0 && (
        <div className="space-y-3">
          <TabBar tabs={tabs} active={activeTab} onChange={setActiveTab} />

          <div className="space-y-2">
            {activeTab === 'strengths' && tabContent.strengths.map((s, i) => (
              <InfoNotice key={i} variant="success" icon={TrendingUp}>
                {s.replace(/^\[.*?\]\s*/, '')}
              </InfoNotice>
            ))}

            {activeTab === 'risks' && tabContent.risks.map((r, i) => (
              <InfoNotice key={i} variant="danger" icon={AlertCircle}>
                {r.replace(/^\[.*?\]\s*/, '')}
              </InfoNotice>
            ))}

            {activeTab === 'missing' && (
              <div>
                <p className="text-xs text-slate-500 mb-2.5">Add these keywords to improve ATS match rate:</p>
                <KeywordCloud keywords={tabContent.missing} variant="danger" />
              </div>
            )}

            {activeTab === 'rewrites' && tabContent.rewrites.map((r, i) => (
              <InfoNotice key={i} variant="info" icon={Sparkles}>
                {r.replace(/^\[.*?\]\s*/, '')}
              </InfoNotice>
            ))}
          </div>
        </div>
      )}

      {/* Non-ATS warning */}
      {summary?.non_ats_elements?.length > 0 && (
        <div className="border-t border-white/60 pt-4 space-y-2">
          <SectionLabel color="warning" icon={FileWarning}>Non-ATS-friendly elements</SectionLabel>
          {summary.non_ats_elements.map((el, i) => (
            <InfoNotice key={i} variant="warning" icon={AlertCircle}>
              {el}
            </InfoNotice>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Gap analysis panel ────────────────────────────────────────────────────────
function GapPanel({ weakAreas = [], keywordScore = 0, jdRoleLevel, jdDomain }) {
  if (!weakAreas.length && !jdRoleLevel) return null
  return (
    <div className="card-elevated space-y-4 animate-slide-up">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
          <Target className="w-4 h-4 text-amber-500" />
          Gap Analysis
        </h2>
        {keywordScore > 0 && (
          <ThresholdBadge value={keywordScore} thresholds={KEYWORD_THRESHOLDS} suffix="% alignment" />
        )}
      </div>
      {(jdRoleLevel || jdDomain) && (
        <div className="flex flex-wrap gap-2">
          {jdRoleLevel && jdRoleLevel !== 'not_specified' && (
            <Badge variant="brand" shape="rounded" size="sm" className="capitalize">
              <Shield className="w-3 h-3 mr-1" />{jdRoleLevel} level
            </Badge>
          )}
          {jdDomain && jdDomain !== 'other' && (
            <Badge variant="neutral" shape="rounded" size="sm" className="capitalize">
              {jdDomain} role
            </Badge>
          )}
        </div>
      )}
      {weakAreas.length > 0 && (
        <div className="space-y-2">
          <SectionLabel color="warning">Identified gaps</SectionLabel>
          <div className="space-y-1.5">
            {weakAreas.map((area, i) => (
              <InfoNotice key={i} variant="warning" icon={AlertCircle}>
                {area}
              </InfoNotice>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

// ── Keyword coverage panel ────────────────────────────────────────────────────
function KeywordPanel({ matched = [], missing = [], rate = 0 }) {
  if (!matched.length && !missing.length) return null
  return (
    <div className="card-elevated space-y-4 animate-slide-up">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
          <Tag className="w-4 h-4 text-brand-500" />
          Keyword Coverage
        </h2>
        {rate > 0 && (
          <ThresholdBadge value={rate} thresholds={KEYWORD_THRESHOLDS} suffix="% match" />
        )}
      </div>
      {matched.length > 0 && (
        <KeywordCloud keywords={matched} variant="success" label="Matched" />
      )}
      {missing.length > 0 && (
        <KeywordCloud keywords={missing} variant="danger" label="Missing from resume" />
      )}
    </div>
  )
}

// ── Overall feedback banner ───────────────────────────────────────────────────
function FeedbackBanner({ feedback }) {
  if (!feedback) return null
  return (
    <div className="card-elevated flex items-start gap-3 animate-slide-up">
      <div className="w-8 h-8 rounded-lg bg-brand-50 flex items-center justify-center flex-shrink-0 mt-0.5">
        <MessageSquare className="w-4 h-4 text-brand-500" />
      </div>
      <div>
        <p className="text-xs font-bold text-slate-700 mb-1">Overall Assessment</p>
        <p className="text-sm text-slate-600 leading-relaxed">{feedback}</p>
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function ATSCheck() {
  const location = useLocation()
  const navigate = useNavigate()

  const result   = location.state?.result
  const userInfo = location.state?.userInfo

  if (!result) {
    return (
      <div className="max-w-lg mx-auto">
        <Placeholder
          icon={AlertCircle}
          title="No analysis result found"
          description="Head back to the home page, upload your resume, and run an analysis to see results here."
          action={{ label: 'Go back and analyse a resume', onClick: () => navigate('/') }}
        />
      </div>
    )
  }

  const structuredSuggestions = result.structured_suggestions?.length
    ? result.structured_suggestions
    : (result.suggestions || []).map((s, i) => ({
        section: 'General', issue: s, suggestion: '', priority: i < 2 ? 'high' : i < 5 ? 'medium' : 'low',
        before: null, after: null, tip: null,
      }))

  const highSuggestions  = structuredSuggestions.filter(s => s.priority === 'high')
  const otherSuggestions = structuredSuggestions.filter(s => s.priority !== 'high')
  const smartSummary     = result.smart_summary

  return (
    <div className="max-w-2xl mx-auto space-y-5">

      {/* ── Header ──────────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between animate-fade-in">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={() => navigate('/')} aria-label="Back" className="w-8 h-8 p-0">
            <ArrowLeft className="w-4 h-4" />
          </Button>
          <div>
            <h1 className="text-lg font-bold text-slate-900 tracking-tight">ATS Analysis Report</h1>
            {userInfo?.fullName && (
              <p className="text-xs text-slate-400 mt-0.5">
                {userInfo.fullName}
                {userInfo.jobTitle ? ` · ${userInfo.jobTitle}` : ''}
                {userInfo.yearsExp ? ` · ${userInfo.yearsExp} yrs exp` : ''}
              </p>
            )}
          </div>
        </div>
        <Button variant="secondary" size="sm" onClick={() => navigate('/')} icon={<RotateCcw className="w-3.5 h-3.5" />}>
          New Analysis
        </Button>
      </div>

      {/* ── Smart Summary ───────────────────────────────────────────────────── */}
      <SmartSummaryPanel
        summary={smartSummary}
        readinessLevel={result.ats_readiness_level}
        score={result.score}
      />

      {/* ── Score card (fallback) ────────────────────────────────────────────── */}
      {!smartSummary && (
        <ATSScoreCard
          score={result.score}
          grade={result.grade}
          ruleScore={result.rule_score}
          llmScore={result.llm_score}
          llmAvailable={result.llm_available}
        />
      )}

      {/* ── BRD Module Breakdown ─────────────────────────────────────────────── */}
      {result.categories?.length > 0 && (
        <div className="space-y-1">
          <div className="flex items-center gap-2 px-1">
            <div className="w-1.5 h-1.5 rounded-full bg-brand-500" />
            <p className="text-[11px] font-bold text-slate-400 uppercase tracking-widest">
              8 Modules · {result.categories.length} sections analysed
            </p>
          </div>
          <ScoreBreakdown breakdown={result.breakdown} categories={result.categories} />
        </div>
      )}

      {/* ── Improve CTA ──────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between gap-4 bg-gradient-to-r from-brand-600 to-violet-600 rounded-2xl px-5 py-4 animate-slide-up shadow-glow-brand">
        <div className="min-w-0">
          <p className="text-sm font-bold text-white">Ready to improve your resume?</p>
          <p className="text-xs text-brand-200 mt-0.5">Paste a JD — get a tailored, keyword-aligned rewrite.</p>
        </div>
        <Button
          variant="white"
          onClick={() => navigate('/improve', { state: { userInfo } })}
          icon={<Zap className="w-3.5 h-3.5" />}
          className="flex-shrink-0"
        >
          Improve
        </Button>
      </div>

      {/* ── Overall feedback ─────────────────────────────────────────────────── */}
      <FeedbackBanner feedback={result.overall_feedback} />

      {/* ── Gap analysis ─────────────────────────────────────────────────────── */}
      <GapPanel
        weakAreas={result.weak_areas}
        keywordScore={result.keyword_score}
        jdRoleLevel={result.jd_role_level}
        jdDomain={result.jd_domain}
      />

      {/* ── Improvement suggestions ──────────────────────────────────────────── */}
      {structuredSuggestions.length > 0 && (
        <div className="card-elevated space-y-5 animate-slide-up">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Improvement Suggestions</h2>
              <p className="text-xs text-slate-400 mt-0.5">Expand any item to see the issue, how to fix it, and a before/after example.</p>
            </div>
            <Badge variant="neutral" shape="rounded" size="sm" className="flex-shrink-0">
              {structuredSuggestions.length} items
            </Badge>
          </div>

          {highSuggestions.length > 0 && (
            <div className="space-y-2">
              <SectionLabel color="danger">High priority — fix these first</SectionLabel>
              {highSuggestions.map((s, i) => <SuggestionCard key={i} s={s} index={i} />)}
            </div>
          )}

          {otherSuggestions.length > 0 && (
            <div className="space-y-2">
              {highSuggestions.length > 0 && <SectionLabel className="pt-1">Other improvements</SectionLabel>}
              {otherSuggestions.map((s, i) => <SuggestionCard key={i} s={s} index={i} />)}
            </div>
          )}
        </div>
      )}

      {/* ── Keyword coverage ─────────────────────────────────────────────────── */}
      <KeywordPanel
        matched={result.matched_keywords}
        missing={result.missing_keywords}
        rate={result.keyword_match_rate}
      />

    </div>
  )
}
