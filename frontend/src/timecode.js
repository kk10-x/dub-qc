// SMPTE-style timecode helpers. Broadcast QC is read in HH:MM:SS:FF, not
// decimal seconds — the fps is user-selectable so the frame field is real.

export function toTimecode(seconds, fps = 25) {
  const s = Math.max(0, seconds)
  const whole = Math.floor(s)
  const frames = Math.floor((s - whole) * fps)
  const hh = Math.floor(whole / 3600)
  const mm = Math.floor((whole % 3600) / 60)
  const ss = whole % 60
  const p = (n, w = 2) => String(n).padStart(w, '0')
  return `${p(hh)}:${p(mm)}:${p(ss)}:${p(frames)}`
}

// Short label for ruler ticks: drop the hour when zero.
export function tickLabel(seconds, fps = 25) {
  const tc = toTimecode(seconds, fps)
  return tc.startsWith('00:') ? tc.slice(3) : tc
}

// Choose a "nice" tick interval (seconds) so ~8-14 labels fit the width.
export function niceStep(duration, targetTicks = 10) {
  const raw = duration / targetTicks
  const steps = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600]
  return steps.find((s) => s >= raw) ?? 600
}
