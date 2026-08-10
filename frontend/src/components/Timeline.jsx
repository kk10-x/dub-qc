import { useEffect, useRef } from 'react'
import WaveSurfer from 'wavesurfer.js'
import RegionsPlugin from 'wavesurfer.js/dist/plugins/regions.esm.js'
import { audioUrl } from '../api.js'
import { COLORS, segmentSeverity } from '../severity.js'

// A translucent fill for each severity so the waveform still reads through it.
const FILL = {
  fail: 'rgba(255, 77, 79, 0.28)',
  warn: 'rgba(245, 166, 35, 0.25)',
  pass: 'rgba(62, 207, 142, 0.18)',
}

export default function Timeline({ report }) {
  const containerRef = useRef(null)
  const wsRef = useRef(null)

  useEffect(() => {
    if (!report || !containerRef.current) return

    const regions = RegionsPlugin.create()
    const ws = WaveSurfer.create({
      container: containerRef.current,
      height: 96,
      waveColor: '#3a4256',
      progressColor: '#5b6580',
      cursorColor: '#e7ecf5',
      url: audioUrl(),
      plugins: [regions],
    })
    wsRef.current = ws

    const worst = segmentSeverity(report.segments, report.findings)

    ws.on('decode', () => {
      for (const s of report.segments) {
        const sev = worst[s.id] ?? 'pass'
        regions.addRegion({
          start: s.dub_start,
          end: s.dub_end,
          color: FILL[sev],
          content: `#${s.id}`,
          drag: false,
          resize: false,
        })
      }
      // SCTE-35 ad-break splice points as vertical markers.
      for (const sp of report.splice_points) {
        regions.addRegion({
          start: sp.pts_seconds,
          color: COLORS.splice,
          content: `⎸ ad ${sp.event_id ?? ''}`.trim(),
          drag: false,
          resize: false,
        })
      }
    })

    const onKey = (e) => {
      if (e.code === 'Space') { e.preventDefault(); ws.playPause() }
    }
    window.addEventListener('keydown', onKey)

    return () => {
      window.removeEventListener('keydown', onKey)
      ws.destroy()
    }
  }, [report])

  return (
    <div className="timeline">
      <div ref={containerRef} className="waveform" />
      <div className="legend">
        <span><i style={{ background: COLORS.fail }} /> fail</span>
        <span><i style={{ background: COLORS.warn }} /> warn</span>
        <span><i style={{ background: COLORS.pass }} /> pass</span>
        <span><i style={{ background: COLORS.splice }} /> SCTE-35 ad break</span>
        <span className="hint">space = play / pause</span>
      </div>
    </div>
  )
}
