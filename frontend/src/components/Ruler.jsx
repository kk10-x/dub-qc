import { niceStep, tickLabel } from '../timecode.js'

// A timecode ruler across the full timeline width. Positions are percentages of
// the duration so it stays aligned with the waveform and lanes at any zoom.
export default function Ruler({ duration, fps }) {
  if (duration <= 0) return null
  const step = niceStep(duration)
  const ticks = []
  for (let t = 0; t <= duration + 0.001; t += step) ticks.push(t)
  return (
    <div className="ruler">
      {ticks.map((t) => (
        <div key={t} className="tick" style={{ left: `${(t / duration) * 100}%` }}>
          <span className="tick-label mono">{tickLabel(t, fps)}</span>
        </div>
      ))}
    </div>
  )
}
