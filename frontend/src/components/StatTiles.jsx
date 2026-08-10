import { useCountUp } from '../hooks/useCountUp.js'

function Tile({ label, value, kind }) {
  const ref = useCountUp(value)
  return (
    <div className={`tile tile-${kind}`}>
      <span className="tile-num" ref={ref}>0</span>
      <span className="tile-label">{label}</span>
    </div>
  )
}

export default function StatTiles({ report }) {
  return (
    <div className="tiles">
      <Tile label="fail" value={report.failed} kind="fail" />
      <Tile label="warn" value={report.warned} kind="warn" />
      <Tile label="segments" value={report.segments.length} kind="info" />
      <Tile label="ad breaks" value={report.splice_points.length} kind="splice" />
      <div className="tile tile-info">
        <span className="tile-num tile-text">{report.language.toUpperCase()}</span>
        <span className="tile-label">target</span>
      </div>
    </div>
  )
}
