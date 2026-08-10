import { useRef } from 'react'
import { useGSAP } from '@gsap/react'
import gsap from 'gsap'
import { COLORS } from '../severity.js'
import { toTimecode } from '../timecode.js'

export default function FindingsTable({ findings, selected, onSelect, fps }) {
  const ref = useRef(null)

  useGSAP(() => {
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduce) return
    gsap.from(ref.current.querySelectorAll('tbody tr'), {
      opacity: 0, y: 10, duration: 0.4, stagger: 0.05, ease: 'power2.out',
    })
  }, { scope: ref, dependencies: [findings] })

  if (findings.length === 0) {
    return <p className="clean">✓ No QC issues — every dubbed line is airable.</p>
  }

  return (
    <table className="findings" ref={ref}>
      <thead>
        <tr><th>Severity</th><th>Rule</th><th>Seg</th><th>Timecode</th><th>Detail</th></tr>
      </thead>
      <tbody>
        {findings.map((f, i) => {
          const isSel = f.segment_id != null && f.segment_id === selected
          return (
            <tr key={i} className={`${isSel ? 'sel' : ''} clickable`}
              onClick={() => onSelect(f.segment_id === selected ? null : f.segment_id)}>
              <td><span className="badge" style={{ background: COLORS[f.severity] }}>{f.severity}</span></td>
              <td className="mono">{f.rule}</td>
              <td className="mono">{f.segment_id != null ? `#${f.segment_id}` : '—'}</td>
              <td className="mono">{toTimecode(f.at_seconds, fps)}</td>
              <td>{f.message}</td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}
