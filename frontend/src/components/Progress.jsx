import { useEffect, useRef, useState } from 'react'
import gsap from 'gsap'
import { Check, Loader } from 'lucide-react'

const STAGES = [
  'Uploading media',
  'Dubbing via ElevenLabs',
  'Parsing SCTE-35 (scte35-qc)',
  'Running QC rules',
]

// A staged, animated progress card shown while /api/analyze is in flight.
// Stages advance on a timer (the request is opaque), and settle on the last one.
export default function Progress() {
  const [stage, setStage] = useState(0)
  const barRef = useRef(null)
  const cardRef = useRef(null)

  useEffect(() => {
    const id = setInterval(() => setStage((s) => Math.min(s + 1, STAGES.length - 1)), 650)
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const tweens = []
    if (!reduce) {
      tweens.push(gsap.from(cardRef.current, { opacity: 0, y: 12, duration: 0.4, ease: 'expo.out' }))
      tweens.push(gsap.fromTo(barRef.current,
        { backgroundPosition: '0% 0' },
        { backgroundPosition: '200% 0', duration: 1.2, ease: 'sine.inOut', repeat: -1 }))
    }
    return () => { clearInterval(id); tweens.forEach((t) => t.kill()) }
  }, [])

  return (
    <div className="progress" ref={cardRef}>
      <div className="progress-bar" ref={barRef} />
      <ul className="stages">
        {STAGES.map((label, i) => (
          <li key={label} className={i < stage ? 'done' : i === stage ? 'active' : ''}>
            {i < stage ? <Check size={15} /> : <Loader size={15} className={i === stage ? 'spin' : ''} />}
            {label}
          </li>
        ))}
      </ul>
    </div>
  )
}
