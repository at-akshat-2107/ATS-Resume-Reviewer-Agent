import { BarChart2, Zap } from 'lucide-react'

const MODES = [
  {
    id:          'ats',
    Icon:        BarChart2,
    title:       'ATS Check',
    description: 'Score your resume, get a section breakdown, and receive explainable AI feedback.',
  },
  {
    id:          'improve',
    Icon:        Zap,
    title:       'Improve Resume',
    description: 'Align your resume with a job description and get AI-rewritten sections.',
  },
]

export default function ModeSelector({ selected, onChange }) {
  return (
    <div className="grid sm:grid-cols-2 gap-3">
      {MODES.map(({ id, Icon, title, description }) => {
        const active = selected === id
        return (
          <button
            key={id}
            onClick={() => onChange(id)}
            className={`text-left p-4 rounded-lg border-2 transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-1 ${
              active
                ? 'border-brand-500 bg-brand-50'
                : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
            }`}
          >
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center mb-3 transition-colors duration-150 ${
              active ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-500'
            }`}>
              <Icon className="w-4 h-4" />
            </div>
            <p className={`font-semibold text-sm mb-1 ${active ? 'text-slate-900' : 'text-slate-800'}`}>
              {title}
            </p>
            <p className="text-xs text-slate-500 leading-relaxed">{description}</p>
          </button>
        )
      })}
    </div>
  )
}
