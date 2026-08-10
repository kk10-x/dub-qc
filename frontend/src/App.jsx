import { useEffect, useRef, useState } from 'react'
import { useGSAP } from '@gsap/react'
import gsap from 'gsap'
import { analyze, getConfig } from './api.js'
import { segmentSeverity } from './severity.js'
import Header from './components/Header.jsx'
import Controls from './components/Controls.jsx'
import Thresholds from './components/Thresholds.jsx'
import Progress from './components/Progress.jsx'
import StatTiles from './components/StatTiles.jsx'
import Timeline from './components/Timeline.jsx'
import FindingsTable from './components/FindingsTable.jsx'

const DEFAULT_THRESHOLDS = {
  drift_tolerance_s: 0.3,
  speaking_rate_max_cps: 17,
  overflow_slack_s: 0.15,
}

export default function App() {
  const [config, setConfig] = useState(null)
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [selected, setSelected] = useState(null)
  const [thresholds, setThresholds] = useState(DEFAULT_THRESHOLDS)
  const [video, setVideo] = useState(null)
  const [ts, setTs] = useState(null)
  const [lang, setLang] = useState('es')
  const [fps, setFps] = useState(25)
  const [theme, setTheme] = useState(() => localStorage.getItem('dubqc-theme') || 'dark')
  const resultsRef = useRef(null)

  useEffect(() => {
    getConfig().then(setConfig).catch(() => setConfig({ mock: true, live_enabled: false }))
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('dubqc-theme', theme)
  }, [theme])

  const run = async () => {
    setLoading(true); setError(null); setSelected(null)
    try {
      setReport(await analyze({ video, ts, thresholds, lang }))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useGSAP(() => {
    if (!report) return
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduce) return
    gsap.from(resultsRef.current.children, {
      opacity: 0, y: 18, duration: 0.5, stagger: 0.1, ease: 'expo.out',
    })
  }, { scope: resultsRef, dependencies: [report] })

  const severity = report ? segmentSeverity(report.segments, report.findings) : {}
  const live = !!config?.live_enabled

  return (
    <div className="app">
      <Header theme={theme} onToggleTheme={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
        demo={config?.mock} />

      <div className="panel controls-panel">
        <Controls
          hasReport={!!report} loading={loading} onRun={run} report={report} fps={fps}
          video={video} ts={ts} onVideo={setVideo} onTs={setTs}
          lang={lang} onLang={setLang} live={live}
        />
        <div className="controls-row">
          <Thresholds values={thresholds} onChange={setThresholds} disabled={loading} />
          <label className="fps">
            fps
            <input type="number" min="1" max="60" value={fps}
              onChange={(e) => setFps(Math.max(1, Number(e.target.value) || 25))} />
          </label>
        </div>
      </div>

      {error && <p className="error">⚠ {error}</p>}
      {loading && <Progress />}

      {report && !loading ? (
        <div ref={resultsRef} className="results">
          <StatTiles report={report} />
          <Timeline report={report} severity={severity}
            selected={selected} onSelect={setSelected} fps={fps} />
          <FindingsTable findings={report.findings}
            selected={selected} onSelect={setSelected} fps={fps} />
        </div>
      ) : (
        !loading && (
          <p className="empty">
            Run the analyzer on the bundled sample dub. It ships with deliberate
            defects — a shot overflow, a timing drift, an overlap, a rushed line,
            and a dubbed line that spills across an <b>SCTE-35 ad break</b> — so the
            report lights up with no API key.
          </p>
        )
      )}

      <footer>
        SCTE-35 parsed by the standalone C++ <code>scte35-qc</code> binary · dubs via the ElevenLabs Dubbing API
      </footer>
    </div>
  )
}
