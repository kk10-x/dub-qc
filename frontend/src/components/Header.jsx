import { Activity, Moon, Sun } from 'lucide-react'

export default function Header({ theme, onToggleTheme, demo }) {
  return (
    <header className="hdr">
      <div className="hdr-brand">
        <span className="hdr-logo" aria-hidden="true">
          <Activity size={22} strokeWidth={2.4} />
        </span>
        <div>
          <h1>Dub-QC</h1>
          <p className="hdr-tag">
            Broadcast-grade QC for AI dubs — including <b>SCTE-35 ad-break</b> collisions
          </p>
        </div>
      </div>
      <div className="hdr-actions">
        {demo && <span className="badge-demo">demo mode · no API key</span>}
        <button
          className="icon-btn"
          onClick={onToggleTheme}
          aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
          title="Toggle theme"
        >
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </div>
    </header>
  )
}
