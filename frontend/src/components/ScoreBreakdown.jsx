import { useState } from 'react'
import {
  ChevronDown, ChevronUp, AlertCircle, CheckCircle2, XCircle,
  User, Layout, AlignLeft, FileText, Code2, GraduationCap,
  Shield, Target, Briefcase, Wrench, HelpCircle, Minus,
  PenLine, BarChart2, ShieldCheck, TrendingUp, Cpu,
} from 'lucide-react'
import { ScoreRing, SectionLabel, Collapsible, Badge, InfoNotice } from './ui'
import { getThresholdColor, SCORE_THRESHOLDS } from '../constants/thresholds'

// ── Per-module rule metadata ───────────────────────────────────────────────────
const SUB_SCORE_META = {
  MC: {
    name:             { label: 'Full Name (First + Last)',      max: 1   },
    email:            { label: 'Valid Email Address',           max: 1   },
    phone:            { label: 'Phone with Country Code',       max: 1   },
    linkedin:         { label: 'LinkedIn Profile URL',          max: 1   },
    github:           { label: 'GitHub / Portfolio Link',       max: 1   },
    location:         { label: 'City + Country Present',        max: 1   },
    no_profile_image: { label: 'No Profile Photo (ATS Safe)',   max: 1   },
  },
  SS: {
    presence:            { label: 'Summary Section Present',     max: 1    },
    word_count:          { label: 'Word Count (40–120 ideal)',   max: 1    },
    role_identification: { label: 'Role / Domain Identified',   max: 1    },
    skills_presence:     { label: 'Skills Mentioned',           max: 0.75 },
    exp_edu_mention:     { label: 'Experience / Education Ref', max: 0.75 },
    action_language:     { label: 'Action-Oriented Language',   max: 0.75 },
    content_quality:     { label: 'No Generic Buzzwords',       max: 1    },
    grammar_readability: { label: 'Grammar & Readability',      max: 0.75 },
  },
  SK: {
    presence:    { label: 'Skills Section (5+ skills)',     max: 2   },
    categorised: { label: 'Skills Categorised (3+ groups)', max: 2   },
    count_range: { label: 'Count in Ideal Range (8–20)',    max: 1.5 },
    hard_ratio:  { label: 'Hard Skills ≥70% of List',       max: 1.5 },
    no_obsolete: { label: 'No Obsolete Technologies',       max: 1.5 },
    cross_ref:   { label: 'Skills in Exp / Projects (60%+)',max: 1.5 },
  },
  SP: {
    core_sections: { label: 'Core Sections Present',        max: 2   },
    no_duplicates: { label: 'No Duplicate Sections',        max: 1   },
    logical_order: { label: 'Logical Section Order',        max: 1   },
  },
  FR: {
    font_style:           { label: 'No Decorative Artifacts',   max: 1   },
    section_headings:     { label: 'Clear Section Headings',    max: 1   },
    bullet_consistency:   { label: 'Consistent Bullet Style',   max: 1   },
    date_consistency:     { label: 'Consistent Date Format',    max: 1   },
    ats_visuals:          { label: 'No Emoji / Rating Bars',    max: 1   },
  },
  LD: {
    appropriate_length:   { label: 'Appropriate Resume Length', max: 1   },
    content_distribution: { label: 'Core Section Dominance',    max: 1   },
    recent_emphasis:      { label: 'Recent Role Emphasis',      max: 0.5 },
    low_value_control:    { label: 'Low-Value Content Minimal', max: 0.5 },
  },
  PV: {
    presence:             { label: 'Projects Present (2+)',     max: 1   },
    completeness:         { label: 'Project Completeness',      max: 1.5 },
    relevance:            { label: 'Skill–Project Alignment',   max: 1.5 },
    tools:                { label: 'Specific Tools Named',      max: 1   },
    action_clarity:       { label: 'Action Verbs Used',         max: 1   },
    result_clarity:       { label: 'Measurable Outcomes',       max: 1   },
  },
  EC: {
    education_completeness: { label: 'Degree + Institution + Year', max: 2.5 },
    academic_score:          { label: 'CGPA / Percentage Listed',   max: 0.5 },
    cert_relevance:          { label: 'Industry Cert Relevance',    max: 1.5 },
    cert_names:              { label: 'Cert Name Quality',          max: 0.5 },
  },
  CT: {
    title_alignment:         { label: 'Title Matches Body Content',  max: 1   },
    skills_evidenced:        { label: 'Skills Backed by Evidence',   max: 2   },
    date_consistency:        { label: 'Date Logic & Consistency',    max: 1   },
    current_role_match:      { label: 'Current Role Matches Header', max: 1   },
    seniority_realistic:     { label: 'Seniority Claim Realistic',   max: 1.5 },
    no_keyword_stuffing:     { label: 'No Keyword Stuffing',         max: 0.5 },
  },
  WQ: {
    passive_voice:     { label: 'No Passive Voice',           max: 2   },
    first_person:      { label: 'No First-Person Pronouns',   max: 1   },
    'buzzwords_clichés': { label: 'No Clichés / Buzzwords',   max: 2   },
    filler_phrases:    { label: 'No Filler Phrases',          max: 1   },
    sentence_length:   { label: 'Concise Bullet Length',      max: 1   },
  },
  IM: {
    quantification_rate: { label: 'Bullets With Numbers',     max: 3   },
    scale_indicators:    { label: 'Scale Indicators Present', max: 2.5 },
    result_framing:      { label: 'Outcome-Framed Bullets',   max: 2.5 },
    achievement_density: { label: 'Achievement Signals',      max: 2   },
  },
  AP: {
    table_detection:           { label: 'No Table Structures',        max: 2   },
    multi_column_layout:       { label: 'Single-Column Layout',       max: 1   },
    special_character_bullets: { label: 'Standard Bullet Characters', max: 1   },
    header_footer_risk:        { label: 'Contact in Body (not header)', max: 1 },
  },
  CS: {
    employment_gap:     { label: 'No Unexplained Gaps',       max: 1.5 },
    job_hopping:        { label: 'Stable Tenure',             max: 1   },
    career_progression: { label: 'Upward Career Trajectory',  max: 0.5 },
  },
  TD: {
    tech_categorization: { label: 'Tech Category Coverage',   max: 0.5 },
    version_specificity: { label: 'Version Specificity',      max: 0.5 },
    stack_recency:       { label: 'Modern Stack Present',     max: 1.5 },
    depth_evidence:      { label: 'Skills Evidenced in Work', max: 0.5 },
  },
  JD: {
    keyword_match:       { label: 'Keyword Match Rate',       max: 100, isPercent: true },
    required_coverage:   { label: 'Required Skills Coverage', max: 100, isPercent: true },
    tool_match:          { label: 'Tool Match Rate',          max: 100, isPercent: true },
  },
}

// ── Category metadata ─────────────────────────────────────────────────────────
const CATEGORY_META = {
  // ── 14 BRD modules ──────────────────────────────────────────────────────────
  MC: { label: 'Personal Details',            Icon: User,          color: 'indigo',  desc: 'Checks name, email, phone, location, LinkedIn, GitHub, and profile photo absence' },
  SS: { label: 'Summary Section',             Icon: AlignLeft,     color: 'violet',  desc: 'Scores summary depth: presence, word count, role ID, skills, experience mention, action verbs, and quality' },
  SK: { label: 'Skills Section',              Icon: Wrench,        color: 'sky',     desc: 'Evaluates skills quantity, categorisation, hard/soft ratio, obsolete tech, and evidence in experience' },
  SP: { label: 'Section Presence',            Icon: Layout,        color: 'teal',    desc: 'Verifies core sections (skills, experience, education) exist with no duplicates and in logical order' },
  FR: { label: 'Formatting & Readability',    Icon: FileText,      color: 'purple',  desc: 'Checks font artifacts, bullet styles, date formats, section headings, and ATS-friendly visuals' },
  LD: { label: 'Length & Density',            Icon: Minus,         color: 'amber',   desc: 'Validates resume length vs. experience level and checks content distribution across sections' },
  PV: { label: 'Project Validation',          Icon: Code2,         color: 'rose',    desc: 'Scores projects on presence, tools named, role relevance, action verbs, and measurable outcomes' },
  EC: { label: 'Education & Certifications',  Icon: GraduationCap, color: 'cyan',    desc: 'Checks degree completeness, academic score (freshers), cert relevance, and naming quality' },
  CT: { label: 'Consistency & Truthfulness',  Icon: Shield,        color: 'green',   desc: 'Detects seniority inflation, skill-evidence gaps, keyword stuffing, and date inconsistencies' },
  WQ: { label: 'Writing Quality',             Icon: PenLine,       color: 'orange',  desc: 'Detects passive voice, first-person pronouns, clichés (team player, synergy), and filler phrases' },
  IM: { label: 'Impact & Metrics',            Icon: BarChart2,     color: 'lime',    desc: 'Measures quantification rate, scale indicators, outcome-framed bullets, and achievement density' },
  AP: { label: 'ATS Parsing Safety',          Icon: ShieldCheck,   color: 'blue',    desc: 'Checks for tables, multi-column layout, non-standard bullet chars, and header/footer contact risk' },
  CS: { label: 'Career Signals',              Icon: TrendingUp,    color: 'emerald', desc: 'Detects employment gaps > 6 months, job hopping, and validates career progression trajectory' },
  TD: { label: 'Technical Depth',             Icon: Cpu,           color: 'indigo',  desc: 'Checks tech category coverage, version specificity, modern stack presence, and skill evidence' },
  JD: { label: 'JD / ATS Fit',                Icon: Target,        color: 'violet',  desc: 'Keyword match rate against the job description — unlocked only when a JD is provided' },
  // ── Legacy 5-category model ─────────────────────────────────────────────────
  structure:   { label: 'Resume Structure',    Icon: Layout,     color: 'indigo',  desc: 'Contact, summary, experience, education, skills presence' },
  experience:  { label: 'Experience Quality',  Icon: Briefcase,  color: 'violet',  desc: 'Action verbs, role clarity, bullet format, tech stack' },
  skills:      { label: 'Skills & Tools',      Icon: Wrench,     color: 'sky',     desc: 'Technical tools listed, categorization, specificity' },
  content:     { label: 'Content & Impact',    Icon: FileText,   color: 'teal',    desc: 'Quantified results, achievements, contribution clarity' },
  readability: { label: 'Readability',         Icon: AlignLeft,  color: 'purple',  desc: 'Grammar, bullet structure, concise writing' },
}

const BRD_ORDER = ['MC', 'SS', 'SK', 'SP', 'FR', 'LD', 'PV', 'EC', 'CT', 'WQ', 'IM', 'AP', 'CS', 'TD', 'JD']

// ── Colour tokens (kept for icon/badge styling) ───────────────────────────────
const COLOR_TOKENS = {
  indigo:  { iconBg: 'bg-indigo-50',  iconFg: 'text-indigo-500',  badge: 'bg-indigo-50 text-indigo-700 border-indigo-200'   },
  violet:  { iconBg: 'bg-violet-50',  iconFg: 'text-violet-500',  badge: 'bg-violet-50 text-violet-700 border-violet-200'   },
  sky:     { iconBg: 'bg-sky-50',     iconFg: 'text-sky-500',     badge: 'bg-sky-50 text-sky-700 border-sky-200'            },
  teal:    { iconBg: 'bg-teal-50',    iconFg: 'text-teal-500',    badge: 'bg-teal-50 text-teal-700 border-teal-200'         },
  purple:  { iconBg: 'bg-purple-50',  iconFg: 'text-purple-500',  badge: 'bg-purple-50 text-purple-700 border-purple-200'   },
  amber:   { iconBg: 'bg-amber-50',   iconFg: 'text-amber-500',   badge: 'bg-amber-50 text-amber-700 border-amber-200'      },
  rose:    { iconBg: 'bg-rose-50',    iconFg: 'text-rose-500',    badge: 'bg-rose-50 text-rose-700 border-rose-200'         },
  emerald: { iconBg: 'bg-emerald-50', iconFg: 'text-emerald-500', badge: 'bg-emerald-50 text-emerald-700 border-emerald-200'},
  cyan:    { iconBg: 'bg-cyan-50',    iconFg: 'text-cyan-500',    badge: 'bg-cyan-50 text-cyan-700 border-cyan-200'         },
  green:   { iconBg: 'bg-green-50',   iconFg: 'text-green-500',   badge: 'bg-green-50 text-green-700 border-green-200'      },
  orange:  { iconBg: 'bg-orange-50',  iconFg: 'text-orange-500',  badge: 'bg-orange-50 text-orange-700 border-orange-200'   },
  lime:    { iconBg: 'bg-lime-50',    iconFg: 'text-lime-600',    badge: 'bg-lime-50 text-lime-700 border-lime-200'         },
  blue:    { iconBg: 'bg-blue-50',    iconFg: 'text-blue-500',    badge: 'bg-blue-50 text-blue-700 border-blue-200'         },
}

// ── Rule ID extraction helper ─────────────────────────────────────────────────
function extractRuleId(text) {
  const m = text.match(/^(\w{2}-\d{2}(?:\/\d{2})?):?\s*/)
  if (m) return { id: m[1], rest: text.slice(m[0].length) }
  return { id: null, rest: text }
}

// ── Sub-score rule row ────────────────────────────────────────────────────────
function SubScoreRow({ label, earned, max, isPercent }) {
  const pct     = Math.max(0, Math.min(100, isPercent ? earned : (earned / max) * 100))
  const passed  = isPercent ? pct >= 50 : earned >= max
  const partial = !passed && earned > 0
  const col     = getThresholdColor(pct, SCORE_THRESHOLDS)

  return (
    <div className="flex items-center gap-3 py-2 border-b border-slate-100 last:border-0">
      <div className="flex-shrink-0">
        {passed
          ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
          : partial
          ? <Minus        className="w-3.5 h-3.5 text-amber-400" />
          : <XCircle      className="w-3.5 h-3.5 text-red-400" />
        }
      </div>
      <span className="flex-1 text-xs text-slate-600 font-medium leading-tight">{label}</span>
      <div className="w-20 h-1.5 bg-slate-100 rounded-full overflow-hidden flex-shrink-0">
        <div className={`h-full rounded-full ${col.bar}`} style={{ width: `${pct}%`, transition: 'width 0.6s ease' }} />
      </div>
      <span className={`text-[11px] font-bold tabular-nums flex-shrink-0 w-12 text-right ${col.text}`}>
        {isPercent
          ? `${earned?.toFixed(0) ?? '0'}%`
          : `${typeof earned === 'number' ? (Number.isInteger(earned) ? earned : earned.toFixed(1)) : 0}/${max}`
        }
      </span>
    </div>
  )
}

// ── Flagged issue row ─────────────────────────────────────────────────────────
function IssueRow({ text, type }) {
  const { id, rest } = extractRuleId(text.replace(/^\[.*?\]\s*/, ''))
  const isPenalty    = type === 'penalty'

  return (
    <div className={`flex items-start gap-2.5 rounded-xl px-3 py-2.5 ${
      isPenalty ? 'bg-orange-50/80 border border-orange-100' : 'bg-red-50/60 border border-red-100'
    }`}>
      <AlertCircle className={`w-3.5 h-3.5 mt-0.5 flex-shrink-0 ${isPenalty ? 'text-orange-500' : 'text-red-400'}`} />
      <div className="flex-1 min-w-0">
        {id && (
          <Badge variant={isPenalty ? 'orange' : 'danger'} shape="rounded" size="xs" className="font-mono mr-2">
            {id}
          </Badge>
        )}
        <span className={`text-xs leading-relaxed ${isPenalty ? 'text-orange-800' : 'text-red-800'}`}>{rest}</span>
      </div>
    </div>
  )
}

// ── Bonus row ─────────────────────────────────────────────────────────────────
function BonusRow({ text }) {
  return (
    <div className="flex items-start gap-2.5 bg-emerald-50/60 border border-emerald-100 rounded-xl px-3 py-2.5">
      <CheckCircle2 className="w-3.5 h-3.5 mt-0.5 flex-shrink-0 text-emerald-500" />
      <span className="text-xs text-emerald-800 leading-relaxed">{text.replace(/^\[.*?\]\s*/, '')}</span>
    </div>
  )
}

// ── Module overview tile ──────────────────────────────────────────────────────
function ModuleTile({ catKey, score, max, onClick, active }) {
  const meta   = CATEGORY_META[catKey] || { label: catKey, Icon: HelpCircle, color: 'brand' }
  const tokens = COLOR_TOKENS[meta.color] || COLOR_TOKENS.indigo
  const pct    = Math.round((score / max) * 100)
  const col    = getThresholdColor(pct, SCORE_THRESHOLDS)

  return (
    <button
      onClick={onClick}
      className={`relative p-3 rounded-xl border text-left transition-all duration-150 flex flex-col gap-2 ${
        active
          ? 'border-brand-300 bg-brand-50 shadow-card-md ring-1 ring-brand-300'
          : 'border-slate-200 bg-white hover:border-slate-300 hover:shadow-card-md'
      }`}
    >
      <div className="flex items-start justify-between gap-1">
        <div className={`w-6 h-6 rounded-md flex items-center justify-center flex-shrink-0 ${tokens.iconBg}`}>
          <meta.Icon className={`w-3 h-3 ${tokens.iconFg}`} />
        </div>
        <span className="module-chip">{catKey}</span>
      </div>
      <div>
        <p className="text-[11px] font-bold text-slate-700 leading-tight truncate">{meta.label}</p>
        <p className={`text-xs font-bold tabular-nums mt-0.5 ${col.text}`}>{score}/{max}</p>
      </div>
      <div className="w-full h-1 bg-slate-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${col.bar}`} style={{ width: `${pct}%` }} />
      </div>
    </button>
  )
}

// ── Expanded module detail card ───────────────────────────────────────────────
function ModuleDetailCard({ catKey, score, max, reasons, penalties, bonuses, subScores, delay }) {
  const meta    = CATEGORY_META[catKey] || { label: catKey, Icon: HelpCircle, color: 'brand', desc: '' }
  const tokens  = COLOR_TOKENS[meta.color] || COLOR_TOKENS.indigo
  const { Icon } = meta
  const pct     = Math.round((score / max) * 100)
  const col     = getThresholdColor(pct, SCORE_THRESHOLDS)
  const subMeta = SUB_SCORE_META[catKey] || {}

  const issueCount = reasons.length + penalties.length
  const goodCount  = bonuses.length

  return (
    <div
      className="bg-white border border-slate-200/80 rounded-2xl overflow-hidden shadow-card hover:shadow-card-md transition-all duration-200 animate-slide-up"
      style={{ animationDelay: `${delay}ms` }}
    >
      <Collapsible
        triggerClassName="w-full text-left hover:bg-slate-50/60 transition-colors"
        trigger={(open) => (
          <div className="flex items-start gap-3.5 px-5 py-4">
            {/* Icon */}
            <div className={`w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0 mt-0.5 ${tokens.iconBg}`}>
              <Icon className={`w-4 h-4 ${tokens.iconFg}`} />
            </div>

            {/* Name + bar */}
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <p className="text-sm font-bold text-slate-800 leading-tight">{meta.label}</p>
                <span className="module-chip">{catKey}</span>
                <div className="flex gap-1 ml-auto flex-shrink-0">
                  {issueCount > 0 && (
                    <Badge variant="danger" shape="pill" size="xs">
                      {issueCount} issue{issueCount !== 1 ? 's' : ''}
                    </Badge>
                  )}
                  {goodCount > 0 && (
                    <Badge variant="success" shape="pill" size="xs">
                      {goodCount} passed
                    </Badge>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
                  <div className={`h-full rounded-full ${col.bar}`} style={{ width: `${pct}%`, transition: 'width 0.7s ease' }} />
                </div>
                <span className={`text-xs font-bold tabular-nums flex-shrink-0 ${col.text}`}>
                  {typeof score === 'number' ? (Number.isInteger(score) ? score : score.toFixed(1)) : score}
                  <span className="text-slate-300 font-normal">/{max}</span>
                </span>
                <span className={`text-[11px] font-semibold flex-shrink-0 px-1.5 py-0.5 rounded ${col.bar} text-white`}>
                  {pct}%
                </span>
              </div>
              <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed">{meta.desc}</p>
            </div>

            {/* Chevron */}
            <span className="text-slate-300 mt-1 flex-shrink-0">
              {open ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </span>
          </div>
        )}
      >
        <div className="border-t border-slate-100">
          {/* Sub-score rules table */}
          {Object.keys(subMeta).length > 0 && Object.keys(subScores).length > 0 && (
            <div className="px-5 pt-4 pb-2">
              <SectionLabel className="mb-3">Rules checked ({Object.keys(subMeta).length} checks)</SectionLabel>
              <div className="bg-slate-50/60 border border-slate-100 rounded-xl px-4 py-1">
                {Object.entries(subMeta).map(([key, m]) => {
                  const earned = subScores[key] ?? 0
                  return (
                    <SubScoreRow
                      key={key}
                      label={m.label}
                      earned={typeof earned === 'number' ? earned : parseFloat(earned) || 0}
                      max={m.max}
                      isPercent={m.isPercent}
                    />
                  )
                })}
              </div>
            </div>
          )}

          <div className="px-5 py-4 grid gap-4">
            {bonuses.length > 0 && (
              <div className="space-y-2">
                <SectionLabel color="success" icon={CheckCircle2}>
                  Passing checks ({bonuses.length})
                </SectionLabel>
                <div className="space-y-1.5">
                  {bonuses.map((b, i) => <BonusRow key={i} text={b} />)}
                </div>
              </div>
            )}

            {reasons.length > 0 && (
              <div className="space-y-2">
                <SectionLabel color="danger" icon={AlertCircle}>
                  Issues to fix ({reasons.length})
                </SectionLabel>
                <div className="space-y-1.5">
                  {reasons.map((r, i) => <IssueRow key={i} text={r} type="issue" />)}
                </div>
              </div>
            )}

            {penalties.length > 0 && (
              <div className="space-y-2">
                <SectionLabel color="orange" icon={XCircle}>
                  Point deductions ({penalties.length})
                </SectionLabel>
                <div className="space-y-1.5">
                  {penalties.map((p, i) => <IssueRow key={i} text={p} type="penalty" />)}
                </div>
              </div>
            )}

            {reasons.length === 0 && penalties.length === 0 && bonuses.length === 0 && (
              <InfoNotice variant="success" icon={CheckCircle2}>
                All checks passed for this module
              </InfoNotice>
            )}
          </div>
        </div>
      </Collapsible>
    </div>
  )
}

// ── Row builder ───────────────────────────────────────────────────────────────
function buildRows(breakdown, categories) {
  if (categories?.length > 0) {
    const isBRD = categories.some(c => BRD_ORDER.includes(c.category))
    const cats  = isBRD
      ? [...categories].sort((a, b) => BRD_ORDER.indexOf(a.category) - BRD_ORDER.indexOf(b.category))
      : categories
    return cats.map(cat => ({
      catKey:    cat.category,
      score:     typeof cat.score === 'number' ? cat.score : parseFloat(cat.score) || 0,
      max:       cat.max,
      reasons:   (cat.reasons   || []).map(r => r.replace(/^\[.*?\]\s*/, '')),
      penalties: (cat.penalties || []).map(p => p.replace(/^\[.*?\]\s*/, '')),
      bonuses:   (cat.bonuses   || []).map(b => b.replace(/^\[.*?\]\s*/, '')),
      subScores: cat.sub_scores || {},
    }))
  }
  if (breakdown && typeof breakdown === 'object') {
    return Object.entries(breakdown).map(([key, score]) => ({
      catKey: key, score: typeof score === 'number' ? score : 0,
      max: CATEGORY_META[key]?.max ?? 25,
      reasons: [], penalties: [], bonuses: [], subScores: {},
    }))
  }
  return []
}

// ── Main export ───────────────────────────────────────────────────────────────
export default function ScoreBreakdown({ breakdown, categories }) {
  const [activeKey, setActiveKey] = useState(null)
  const rows = buildRows(breakdown, categories)
  if (!rows.length) return null

  const total    = rows.reduce((s, r) => s + (r.score || 0), 0)
  const maxTotal = rows.reduce((s, r) => s + (r.max   || 0), 0)
  const isBRD    = categories?.some(c => BRD_ORDER.includes(c.category))
  const totalPct = Math.round((total / maxTotal) * 100)
  const col      = getThresholdColor(totalPct, SCORE_THRESHOLDS)

  const totalIssues = rows.reduce((s, r) => s + r.reasons.length + r.penalties.length, 0)
  const totalPassed = rows.reduce((s, r) => s + r.bonuses.length, 0)

  const modGood    = rows.filter(r => (r.score / r.max) >= 0.8).length
  const modPartial = rows.filter(r => { const p = r.score / r.max; return p >= 0.5 && p < 0.8 }).length
  const modWeak    = rows.filter(r => (r.score / r.max) < 0.5).length

  return (
    <div className="space-y-4 animate-slide-up">

      {/* ── Header card ───────────────────────────────────────────────────── */}
      <div className="card-elevated">
        <div className="flex items-start justify-between gap-4 mb-5">
          <div>
            <h2 className="text-sm font-bold text-slate-900">
              {isBRD ? 'BRD Module Breakdown' : 'Section Breakdown'}
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              {isBRD ? `${rows.length} modules scanned · ${maxTotal} pts total` : 'Expand any section for details'}
            </p>
          </div>
          <div className="text-right flex-shrink-0">
            <p className={`text-2xl font-extrabold tabular-nums ${col.text}`}>
              {typeof total === 'number' ? total.toFixed(1) : total}
              <span className="text-slate-300 font-normal text-base">/{maxTotal}</span>
            </p>
            <p className={`text-[11px] font-bold ${col.text}`}>{totalPct}% score</p>
          </div>
        </div>

        {/* Overall progress bar */}
        <div className="mb-5">
          <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
            <div className={`h-full rounded-full ${col.bar}`} style={{ width: `${totalPct}%`, transition: 'width 1s ease' }} />
          </div>
        </div>

        {/* Stats row */}
        {isBRD && (
          <div className="grid grid-cols-3 gap-2 mb-5">
            <div className="text-center p-2.5 bg-emerald-50 border border-emerald-100 rounded-xl">
              <p className="text-lg font-extrabold text-emerald-600">{modGood}</p>
              <p className="text-[10px] font-bold text-emerald-600 uppercase tracking-wide">Strong</p>
              <p className="text-[10px] text-emerald-500">≥ 80%</p>
            </div>
            <div className="text-center p-2.5 bg-amber-50 border border-amber-100 rounded-xl">
              <p className="text-lg font-extrabold text-amber-600">{modPartial}</p>
              <p className="text-[10px] font-bold text-amber-600 uppercase tracking-wide">Partial</p>
              <p className="text-[10px] text-amber-500">50–79%</p>
            </div>
            <div className="text-center p-2.5 bg-red-50 border border-red-100 rounded-xl">
              <p className="text-lg font-extrabold text-red-600">{modWeak}</p>
              <p className="text-[10px] font-bold text-red-600 uppercase tracking-wide">Needs work</p>
              <p className="text-[10px] text-red-500">{'< 50%'}</p>
            </div>
          </div>
        )}

        {/* Module overview grid */}
        {isBRD && (
          <div>
            <SectionLabel className="mb-3">Click any module to jump to details</SectionLabel>
            <div className="grid grid-cols-4 gap-2">
              {rows.map(row => (
                <ModuleTile
                  key={row.catKey}
                  catKey={row.catKey}
                  score={row.score}
                  max={row.max}
                  active={activeKey === row.catKey}
                  onClick={() => setActiveKey(activeKey === row.catKey ? null : row.catKey)}
                />
              ))}
            </div>
          </div>
        )}

        {/* Issues / passed summary */}
        {isBRD && (
          <div className="flex items-center gap-3 mt-4 pt-4 border-t border-slate-100">
            <span className="flex items-center gap-1.5 text-xs text-red-600 font-semibold">
              <AlertCircle className="w-3.5 h-3.5" />
              {totalIssues} issues found
            </span>
            <span className="text-slate-200">·</span>
            <span className="flex items-center gap-1.5 text-xs text-emerald-600 font-semibold">
              <CheckCircle2 className="w-3.5 h-3.5" />
              {totalPassed} checks passed
            </span>
            <span className="text-slate-200">·</span>
            <span className="text-xs text-slate-400">Tap any module below to expand</span>
          </div>
        )}
      </div>

      {/* ── Module detail cards ────────────────────────────────────────────── */}
      <div className="space-y-2">
        {rows.map((row, i) => (
          <ModuleDetailCard
            key={row.catKey}
            catKey={row.catKey}
            score={row.score}
            max={row.max}
            reasons={row.reasons}
            penalties={row.penalties}
            bonuses={row.bonuses}
            subScores={row.subScores}
            delay={i * 40}
          />
        ))}
      </div>
    </div>
  )
}
