// Shared severity helpers so the timeline, lanes, and table agree on colour.

export const COLORS = {
  fail: '#ff4d5e',
  warn: '#f5a623',
  pass: '#2fd67a',
  splice: '#a855f7',
}

// Translucent fills (regions read over the waveform).
export const FILL = {
  fail: 'rgba(255, 77, 94, 0.30)',
  warn: 'rgba(245, 166, 35, 0.26)',
  pass: 'rgba(47, 214, 122, 0.18)',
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

// Which segment ids each splice point collides with (for the connector line).
export function collidingSegments(segments, splice) {
  return segments
    .filter((s) => s.dub_start < splice.pts_seconds && splice.pts_seconds < s.dub_end)
    .map((s) => s.id)
}
