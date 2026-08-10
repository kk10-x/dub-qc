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

export async function analyze() {
  // Mock mode ignores the body and analyzes the bundled sample.
  const r = await fetch('/api/analyze', { method: 'POST' })
  if (!r.ok) {
    const detail = await r.json().catch(() => ({}))
    throw new Error(detail.detail || 'analyze failed')
  }
  return r.json()
}

// Cache-bust so the waveform reloads for each run.
export const audioUrl = () => `/api/audio?t=${Date.now()}`
