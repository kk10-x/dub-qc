import { useRef, useState } from 'react'
import { Download, FileJson, FileSpreadsheet, Printer, Play, RotateCw, Upload, X } from 'lucide-react'
import { exportCSV, exportJSON, exportPrint } from '../export.js'

const LANGS = [
  ['es', 'Spanish'], ['fr', 'French'], ['de', 'German'],
  ['pt', 'Portuguese'], ['ja', 'Japanese'], ['hi', 'Hindi'],
]

function Drop({ label, accept, file, onFile }) {
  const inputRef = useRef(null)
  const [over, setOver] = useState(false)
  return (
    <div
      className={`drop ${over ? 'over' : ''} ${file ? 'has' : ''}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true) }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => {
        e.preventDefault(); setOver(false)
        if (e.dataTransfer.files[0]) onFile(e.dataTransfer.files[0])
      }}
      onClick={() => inputRef.current?.click()}
    >
      <input ref={inputRef} type="file" accept={accept} hidden
        onChange={(e) => e.target.files[0] && onFile(e.target.files[0])} />
      {file ? (
        <span className="drop-file">
          {file.name}
          <button className="drop-x" onClick={(e) => { e.stopPropagation(); onFile(null) }}
            aria-label="remove file"><X size={13} /></button>
        </span>
      ) : (
        <><Upload size={15} /> <span>{label}</span></>
      )}
    </div>
  )
}

export default function Controls({
  hasReport, loading, onRun, report, fps,
  video, ts, onVideo, onTs, lang, onLang, live,
}) {
  const [menu, setMenu] = useState(false)
  return (
    <div className="controls">
      <button className="btn-primary" onClick={onRun} disabled={loading}>
        {loading ? <><RotateCw size={17} className="spin" /> Analyzing…</>
          : hasReport ? <><RotateCw size={17} /> Re-run QC</>
          : <><Play size={17} /> Analyze sample dub</>}
      </button>

      <div className="uploads">
        <Drop label="Drop video" accept="video/*,audio/*" file={video} onFile={onVideo} />
        <Drop label="Drop .ts (SCTE-35)" accept=".ts" file={ts} onFile={onTs} />
        <select className="lang" value={lang} onChange={(e) => onLang(e.target.value)}
          aria-label="Target language" disabled={!live}>
          {LANGS.map(([v, n]) => <option key={v} value={v}>{n}</option>)}
        </select>
      </div>

      {hasReport && (
        <div className="export">
          <button className="btn-ghost" onClick={() => setMenu((m) => !m)}>
            <Download size={16} /> Export
          </button>
          {menu && (
            <div className="export-menu" onMouseLeave={() => setMenu(false)}>
              <button onClick={() => { exportJSON(report); setMenu(false) }}>
                <FileJson size={15} /> JSON
              </button>
              <button onClick={() => { exportCSV(report, fps); setMenu(false) }}>
                <FileSpreadsheet size={15} /> CSV
              </button>
              <button onClick={() => { exportPrint(); setMenu(false) }}>
                <Printer size={15} /> Print sheet
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
