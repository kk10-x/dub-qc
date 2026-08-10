import { useRef } from 'react'
import { useGSAP } from '@gsap/react'
import gsap from 'gsap'
import { COLORS, FILL } from '../severity.js'

// Two stacked lanes: the original line's on-screen window (source) and where the
// dub is actually placed. Seeing the dub bar sit off or spill past its source
// bar is the drift / overflow story at a glance.
export default function SegmentLanes({ report, severity, selected, onSelect, fps }) {
  const { duration, segments } = report
  const rootRef = useRef(null)

  useGSAP(() => {
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduce) return
    gsap.from(rootRef.current.querySelectorAll('.lane-bar'), {
      scaleX: 0, transformOrigin: 'left center', opacity: 0,
      duration: 0.5, stagger: 0.03, ease: 'expo.out',
    })
  }, { scope: rootRef, dependencies: [report] })

  const pct = (t) => (t / duration) * 100
  void fps

  return (
    <div className="lanes" ref={rootRef}>
      {['source', 'dub'].map((kind) => (
        <div className="lane" key={kind}>
          <span className="lane-tag">{kind}</span>
          <div className="lane-track">
            {segments.map((s) => {
              const start = kind === 'source' ? s.source_start : s.dub_start
              const end = kind === 'source' ? s.source_end : s.dub_end
              const sev = kind === 'dub' ? severity[s.id] : 'pass'
              const isSel = selected === s.id
              return (
                <button
                  key={s.id}
                  className={`lane-bar ${isSel ? 'sel' : ''}`}
                  style={{
                    left: `${pct(start)}%`,
                    width: `${Math.max(0.6, pct(end - start))}%`,
                    background: FILL[sev],
                    borderColor: COLORS[sev],
                  }}
                  onClick={() => onSelect(isSel ? null : s.id)}
                  title={`#${s.id} ${kind}: ${start.toFixed(2)}–${end.toFixed(2)}s`}
                >
                  <span className="lane-id">{s.id}</span>
                </button>
              )
            })}
          </div>
        </div>
      ))}
    </div>
  )
}
