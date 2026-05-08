import { useState } from 'react'
import { Download, SplitSquareHorizontal, Square } from 'lucide-react'
import { Button, KeywordCloud, SectionLabel, Badge } from './ui'

function SectionPanel({ title, content, accent = false }) {
  return (
    <div className={`flex flex-col rounded-lg border overflow-hidden ${accent ? 'border-emerald-200' : 'border-slate-200'}`}>
      <div className={`px-4 py-2 border-b ${accent ? 'bg-emerald-50 border-emerald-200' : 'bg-slate-50 border-slate-200'}`}>
        <SectionLabel color={accent ? 'success' : 'default'}>{title}</SectionLabel>
      </div>
      <div className="p-4 flex-1 overflow-y-auto max-h-64 bg-white">
        <pre className="whitespace-pre-wrap text-xs text-slate-700 font-sans leading-relaxed">
          {content || '—'}
        </pre>
      </div>
    </div>
  )
}

function downloadText(text, filename) {
  const blob = new Blob([text], { type: 'text/plain' })
  const url  = URL.createObjectURL(blob)
  const a    = document.createElement('a')
  a.href = url; a.download = filename; a.click()
  URL.revokeObjectURL(url)
}

export default function ResumeComparison({ rewrittenSections, improvedSummary, addedKeywords, improvementScore }) {
  const [showOriginal, setShowOriginal] = useState(true)

  if (!rewrittenSections?.length && !improvedSummary) return null

  const allImproved = [
    improvedSummary ? `PROFESSIONAL SUMMARY\n${improvedSummary}` : '',
    ...(rewrittenSections || []).map(s => `${s.section.toUpperCase()}\n${s.improved}`),
  ].filter(Boolean).join('\n\n')

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-5 animate-slide-up">
      <div className="flex items-start justify-between flex-wrap gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">Resume Comparison</h2>
          {improvementScore && (
            <p className="text-xs text-emerald-600 font-medium mt-0.5">
              Improvement score: {improvementScore}/100
            </p>
          )}
        </div>
        <div className="flex gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setShowOriginal(!showOriginal)}
            icon={showOriginal
              ? <Square className="w-3.5 h-3.5" />
              : <SplitSquareHorizontal className="w-3.5 h-3.5" />
            }
          >
            {showOriginal ? 'Hide original' : 'Show original'}
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={() => downloadText(allImproved, 'improved_resume.txt')}
            icon={<Download className="w-3.5 h-3.5" />}
          >
            Download
          </Button>
        </div>
      </div>

      {addedKeywords?.length > 0 && (
        <KeywordCloud
          keywords={addedKeywords}
          variant="added"
          prefix="+ "
          label="Keywords added"
        />
      )}

      {improvedSummary && (
        <div>
          <SectionLabel className="mb-2.5">Professional Summary</SectionLabel>
          <div className={`grid gap-3 ${showOriginal ? 'sm:grid-cols-2' : ''}`}>
            {showOriginal && (
              <SectionPanel title="Original" content="[See your uploaded PDF]" />
            )}
            <SectionPanel title="Improved" content={improvedSummary} accent />
          </div>
        </div>
      )}

      {rewrittenSections?.map((s, i) => (
        <div key={i}>
          <SectionLabel className="mb-2.5">{s.section}</SectionLabel>
          <div className={`grid gap-3 ${showOriginal ? 'sm:grid-cols-2' : ''}`}>
            {showOriginal && (
              <SectionPanel title="Original" content={s.original} />
            )}
            <SectionPanel title="Improved" content={s.improved} accent />
          </div>
        </div>
      ))}
    </div>
  )
}
