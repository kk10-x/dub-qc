import { useEffect, useRef, useState } from 'react'
import { useGSAP } from '@gsap/react'
import gsap from 'gsap'
import WaveSurfer from 'wavesurfer.js'
import { Pause, Play, ZoomIn } from 'lucide-react'
import { audioUrl } from '../api.js'
import { COLORS, FILL, collidingSegments } from '../severity.js'
import { toTimecode } from '../timecode.js'
import Ruler from './Ruler.jsx'
import SegmentLanes from './SegmentLanes.jsx'

export default function Timeline({ report, severity, selected, onSelect, fps }) {
  const { duration, segments, splice_points } = report
  const waveRef = useRef(null)
  const wsRef = useRef(null)
  const scrollRef = useRef(null)
  const rootRef = useRef(null)
  const [time, setTime] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [zoom, setZoom] = useState(1)
  const [tip, setTip] = useState(null)
  const [baseW, setBaseW] = useState(0)

  const pct = (t) => (t / duration) * 100
  // The overlays and the waveform share one exact pixel width so they never
  // drift apart at any zoom. Falls back to % until the viewport is measured.
  const innerW = baseW ? Math.round(baseW * zoom) : 0

  // Track the scroll viewport width so zoom maps to explicit pixels.
  useEffect(() => {
    const el = scrollRef.current
    if (!el) return
    const ro = new ResizeObserver(() => setBaseW(el.clientWidth))
    ro.observe(el)
    setBaseW(el.clientWidth)
    return () => ro.disconnect()
  }, [])

  // --- wavesurfer (decorative waveform under the QC overlays) ---------------
  useEffect(() => {
    const ws = WaveSurfer.create({
      container: waveRef.current,
      height: 72,
      waveColor: 'rgba(120,134,170,0.45)',
      progressColor: 'rgba(168,85,247,0.55)',
      cursorColor: 'transparent',
      autoScroll: false,
      url: audioUrl(),
    })
    wsRef.current = ws
    ws.on('timeupdate', (t) => setTime(t))
    ws.on('play', () => setPlaying(true))
    ws.on('pause', () => setPlaying(false))
    ws.on('finish', () => setPlaying(false))
    return () => ws.destroy()
  }, [report])

  // Drive the waveform width explicitly (no ResizeObserver debounce lag) so it
  // tracks the overlays frame-for-frame while dragging the zoom.
  useEffect(() => {
    if (wsRef.current && innerW) wsRef.current.setOptions({ width: innerW })
  }, [innerW, report])

  // --- entrance + marker pulse ---------------------------------------------
  useGSAP(() => {
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduce) return
    gsap.from(rootRef.current.querySelectorAll('.region'), {
      scaleY: 0, transformOrigin: 'bottom center', opacity: 0,
      duration: 0.5, stagger: 0.03, ease: 'back.out(1.6)',
    })
    gsap.from(rootRef.current.querySelectorAll('.marker'), {
      scaleY: 0, opacity: 0, duration: 0.5, stagger: 0.08, ease: 'expo.out', delay: 0.2,
    })
    gsap.to(rootRef.current.querySelectorAll('.marker.collide .marker-line'), {
      boxShadow: `0 0 14px 2px ${COLORS.fail}`, repeat: -1, yoyo: true,
      duration: 0.9, ease: 'sine.inOut',
    })
  }, { scope: rootRef, dependencies: [report] })

  // --- seek + scroll when a segment is selected ----------------------------
  useEffect(() => {
    if (selected == null || !wsRef.current) return
    const seg = segments.find((s) => s.id === selected)
    if (!seg) return
    if (duration > 0) wsRef.current.seekTo(Math.min(0.999, seg.dub_start / duration))
    const el = rootRef.current?.querySelector(`.region[data-id="${selected}"]`)
    el?.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' })
  }, [selected, segments, duration])

  const togglePlay = () => wsRef.current?.playPause()

  return (
    <section className="timeline" ref={rootRef}>
      <div className="tl-toolbar">
        <button className="icon-btn" onClick={togglePlay} aria-label={playing ? 'Pause' : 'Play'}>
          {playing ? <Pause size={16} /> : <Play size={16} />}
        </button>
        <span className="tl-time mono">{toTimecode(time, fps)}</span>
        <span className="tl-dur mono">/ {toTimecode(duration, fps)}</span>
        <div className="tl-zoom">
          <ZoomIn size={15} />
          <input type="range" min="1" max="5" step="0.5" value={zoom}
            onChange={(e) => setZoom(parseFloat(e.target.value))} aria-label="Zoom" />
          <span className="mono">{zoom}×</span>
        </div>
      </div>

      <div className="tl-scroll" ref={scrollRef}>
        <div className="tl-inner" style={{ width: innerW ? `${innerW}px` : `${zoom * 100}%` }}>
          <Ruler duration={duration} fps={fps} />

          <div className="tl-stage">
            <div className="tl-waveform" ref={waveRef} />

            <div className="regions">
              {segments.map((s) => {
                const sev = severity[s.id] ?? 'pass'
                const isSel = selected === s.id
                return (
                  <button
                    key={s.id}
                    data-id={s.id}
                    className={`region region-${sev} ${isSel ? 'sel' : ''}`}
                    style={{
                      left: `${pct(s.dub_start)}%`,
                      width: `${Math.max(0.5, pct(s.audio_duration))}%`,
                      background: FILL[sev],
                      borderColor: COLORS[sev],
                    }}
                    onClick={() => onSelect(isSel ? null : s.id)}
                    onMouseEnter={(e) => setTip({
                      id: s.id, sev,
                      x: e.currentTarget.offsetLeft, text: s.translated_text,
                      cps: (s.translated_text.length / Math.max(0.1, s.audio_duration)).toFixed(1),
                      t: `${toTimecode(s.dub_start, fps)} · ${s.audio_duration.toFixed(2)}s`,
                    })}
                    onMouseLeave={() => setTip(null)}
                  >
                    <span className="region-id">#{s.id}</span>
                  </button>
                )
              })}
            </div>

            {/* playhead */}
            <div className="playhead" style={{ left: `${pct(time)}%` }} />

            {/* SCTE-35 markers */}
            {splice_points.map((sp, i) => {
              const collide = collidingSegments(segments, sp).length > 0
              return (
                <div key={i} className={`marker ${collide ? 'collide' : ''}`}
                  style={{ left: `${pct(sp.pts_seconds)}%` }}>
                  <div className="marker-line" />
                  <span className="marker-label mono">
                    AD {sp.event_id ?? ''} · {toTimecode(sp.pts_seconds, fps)}
                  </span>
                </div>
              )
            })}

            {tip && (
              <div className={`region-tip region-tip-${tip.sev}`} style={{ left: `${tip.x}px` }}>
                <b>#{tip.id}</b> · {tip.t} · {tip.cps} cps
                <span>{tip.text}</span>
              </div>
            )}
          </div>

          <SegmentLanes report={report} severity={severity}
            selected={selected} onSelect={onSelect} fps={fps} />
        </div>
      </div>

      <div className="legend">
        <span><i style={{ background: COLORS.fail }} /> fail</span>
        <span><i style={{ background: COLORS.warn }} /> warn</span>
        <span><i style={{ background: COLORS.pass }} /> pass</span>
        <span><i style={{ background: COLORS.splice }} /> SCTE-35 ad break</span>
        <span className="hint">click a segment or finding to sync · space plays</span>
      </div>
    </section>
  )
}
