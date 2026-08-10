import { useEffect, useState } from 'react'
import { analyze, getConfig } from './api.js'
import Timeline from './components/Timeline.jsx'
import FindingsTable from './components/FindingsTable.jsx'

export default function App() {
  const [config, setConfig] = useState(null)
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    getConfig().then(setConfig).catch(() => setConfig({ mock: true }))
  }, [])

  const run = async () => {
    setLoading(true); setError(null)
    try {
      setReport(await analyze())
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header>
        <div>
          <h1>Dub-QC</h1>
          <p className="tag">Broadcast-grade QC for AI dubs — including SCTE-35 ad-break collisions</p>
        </div>
        {config?.mock && <span className="demo">demo mode · no API key</span>}
      </header>

      <div className="controls">
        <button onClick={run} disabled={loading}>
          {loading ? 'Analyzing…' : report ? 'Re-run QC' : 'Analyze sample dub'}
        </button>
        {report && (
          <div className="summary">
            <span className="pill fail">{report.failed} fail</span>
            <span className="pill warn">{report.warned} warn</span>
            <span className="pill info">{report.segments.length} segments</span>
            <span className="pill info">{report.splice_points.length} ad breaks</span>
            <span className="pill info">lang: {report.language}</span>
          </div>
        )}
      </div>

      {error && <p className="error">⚠ {error}</p>}

      {report ? (
        <>
          <Timeline report={report} />
          <FindingsTable findings={report.findings} />
        </>
      ) : (
        !loading && (
          <p className="empty">
            Run the analyzer on the bundled sample dub. It ships with deliberate
            defects — a shot overflow, a timing drift, an overlap, a rushed line,
            and a dubbed line that spills across an SCTE-35 ad break — so the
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
