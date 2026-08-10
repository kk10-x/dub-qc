// Shared severity helpers so the timeline and the table agree on colour.

export const COLORS = {
  fail: '#ff4d4f',
  warn: '#f5a623',
  pass: '#3ecf8e',
  splice: '#8b5cf6',
}

const RANK = { pass: 0, warn: 1, fail: 2 }

// Map each segment id -> its worst finding severity ("pass" if none).
export function segmentSeverity(segments, findings) {
  const worst = {}
  for (const s of segments) worst[s.id] = 'pass'
  for (const f of findings) {
    if (f.segment_id == null) continue
    if (RANK[f.severity] > RANK[worst[f.segment_id] ?? 'pass']) {
      worst[f.segment_id] = f.severity
    }
  }
  return worst
}

export const fmtTime = (s) => {
  const m = Math.floor(s / 60)
  const sec = (s % 60).toFixed(1).padStart(4, '0')
  return `${m}:${sec}`
}
