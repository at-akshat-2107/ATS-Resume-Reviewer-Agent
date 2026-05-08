import { User, Briefcase, Clock, ChevronRight } from 'lucide-react'
import { Button, Input } from './ui'

export default function UserInfoForm({ values, onChange, onNext, error }) {
  const canProceed = values.fullName.trim().length >= 2

  const handleKey = (e) => {
    if (e.key === 'Enter' && canProceed) onNext()
  }

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h2 className="text-xl font-semibold text-slate-900">Tell us about yourself</h2>
        <p className="text-sm text-slate-500">
          We use this to personalise your report. Only your name is required.
        </p>
      </div>

      <div className="space-y-4">
        <Input
          label="Full Name"
          required
          icon={User}
          placeholder="e.g. Akshat Sharma"
          value={values.fullName}
          onChange={e => onChange({ ...values, fullName: e.target.value })}
          onKeyDown={handleKey}
          autoFocus
          error={error}
        />

        <Input
          label="Current / Target Job Title"
          labelOptional
          icon={Briefcase}
          placeholder="e.g. Senior Software Engineer"
          value={values.jobTitle}
          onChange={e => onChange({ ...values, jobTitle: e.target.value })}
          onKeyDown={handleKey}
        />

        <Input
          as="select"
          label="Years of Experience"
          labelOptional
          icon={Clock}
          value={values.yearsExp}
          onChange={e => onChange({ ...values, yearsExp: e.target.value })}
        >
          <option value="">Select range</option>
          <option value="0-1">Less than 1 year</option>
          <option value="1-3">1 – 3 years</option>
          <option value="3-5">3 – 5 years</option>
          <option value="5-8">5 – 8 years</option>
          <option value="8-12">8 – 12 years</option>
          <option value="12+">12+ years</option>
        </Input>
      </div>

      <Button
        fullWidth
        disabled={!canProceed}
        onClick={onNext}
        iconRight={<ChevronRight className="w-4 h-4" />}
      >
        Continue
      </Button>
    </div>
  )
}
