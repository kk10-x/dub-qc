// Client-side QC-sheet export: JSON, CSV, and print (via a print stylesheet).

import { toTimecode } from './timecode.js'

function download(filename, text, type) {
  const blob = new Blob([text], { type })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

export function exportJSON(report) {
  download('dub-qc-report.json', JSON.stringify(report, null, 2), 'application/json')
}

export function exportCSV(report, fps = 25) {
  const rows = [['severity', 'rule', 'segment', 'timecode', 'seconds', 'detail']]
  for (const f of report.findings) {
    rows.push([
      f.severity,
      f.rule,
      f.segment_id ?? '',
      toTimecode(f.at_seconds, fps),
      f.at_seconds.toFixed(3),
      `"${f.message.replace(/"/g, '""')}"`,
    ])
  }
  download('dub-qc-report.csv', rows.map((r) => r.join(',')).join('\n'), 'text/csv')
}

export function exportPrint() {
  window.print()
}
