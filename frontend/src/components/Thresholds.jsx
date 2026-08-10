import { SlidersHorizontal } from 'lucide-react'

const FIELDS = [
  { key: 'drift_tolerance_s', label: 'Drift tolerance', min: 0.05, max: 1, step: 0.05, unit: 's' },
  { key: 'speaking_rate_max_cps', label: 'Max speaking rate', min: 10, max: 25, step: 0.5, unit: 'cps' },
  { key: 'overflow_slack_s', label: 'Overflow slack', min: 0, max: 0.6, step: 0.05, unit: 's' },
]

export default function Thresholds({ values, onChange, disabled }) {
  return (
    <div className="thresholds">
      <div className="thresholds-head">
        <SlidersHorizontal size={15} /> QC thresholds
      </div>
      {FIELDS.map((f) => (
        <label key={f.key} className="threshold">
          <span className="threshold-label">{f.label}</span>
          <input
            type="range"
            min={f.min}
            max={f.max}
            step={f.step}
            value={values[f.key]}
            disabled={disabled}
            onChange={(e) => onChange({ ...values, [f.key]: parseFloat(e.target.value) })}
          />
          <span className="threshold-val mono">
            {values[f.key]}<em>{f.unit}</em>
          </span>
        </label>
      ))}
    </div>
  )
}
