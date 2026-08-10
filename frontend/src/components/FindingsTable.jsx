import { COLORS, fmtTime } from '../severity.js'

export default function FindingsTable({ findings }) {
  if (findings.length === 0) {
    return <p className="clean">✓ No QC issues — every dubbed line is airable.</p>
  }
  return (
    <table className="findings">
      <thead>
        <tr>
          <th>Severity</th><th>Rule</th><th>Segment</th><th>At</th><th>Detail</th>
        </tr>
      </thead>
      <tbody>
        {findings.map((f, i) => (
          <tr key={i}>
            <td>
              <span className="badge" style={{ background: COLORS[f.severity] }}>
                {f.severity}
              </span>
            </td>
            <td className="mono">{f.rule}</td>
            <td className="mono">{f.segment_id != null ? `#${f.segment_id}` : '—'}</td>
            <td className="mono">{fmtTime(f.at_seconds)}</td>
            <td>{f.message}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
