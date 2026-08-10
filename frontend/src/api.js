// Thin fetch wrappers around the FastAPI backend.

export async function getConfig() {
  const r = await fetch('/api/config')
  if (!r.ok) throw new Error('config failed')
  return r.json()
}

export async function getRules() {
  const r = await fetch('/api/rules')
  if (!r.ok) throw new Error('rules failed')
  return r.json()
}

// Run QC. In mock mode the files are ignored and the bundled sample is used;
// thresholds always apply. `opts` = { video, ts, thresholds, lang }.
export async function analyze(opts = {}) {
  const body = new FormData()
  if (opts.video) body.append('file', opts.video)
  if (opts.ts) body.append('ts', opts.ts)
  const t = opts.thresholds || {}
  if (t.drift_tolerance_s != null) body.append('drift_tolerance_s', t.drift_tolerance_s)
  if (t.speaking_rate_max_cps != null) body.append('speaking_rate_max_cps', t.speaking_rate_max_cps)
  if (t.overflow_slack_s != null) body.append('overflow_slack_s', t.overflow_slack_s)

  const r = await fetch('/api/analyze', { method: 'POST', body })
  if (!r.ok) {
    const detail = await r.json().catch(() => ({}))
    throw new Error(detail.detail || 'analyze failed')
  }
  return r.json()
}

// Cache-bust so the waveform reloads for each run.
export const audioUrl = () => `/api/audio?t=${Date.now()}`
