import { useState, useEffect, CSSProperties } from 'react'
import { fetchTemplateList, fetchTemplate } from '../api/templates'
import type { TemplateJson, BatchCertificateResult } from '../types'

// ── CSV parser (RFC 4180) ─────────────────────────────────────────────────────

function splitLines(text: string): string[] {
  const lines: string[] = []
  let line = ''
  let inQ = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (c === '"') { inQ = !inQ; line += c }
    else if ((c === '\n' || c === '\r') && !inQ) {
      if (c === '\r' && text[i + 1] === '\n') i++
      lines.push(line)
      line = ''
    } else {
      line += c
    }
  }
  if (line) lines.push(line)
  return lines
}

function parseCSVLine(line: string): string[] {
  const fields: string[] = []
  let field = ''
  let inQ = false
  for (let i = 0; i < line.length; i++) {
    const c = line[i]
    if (c === '"') {
      if (inQ && line[i + 1] === '"') { field += '"'; i++ }
      else inQ = !inQ
    } else if (c === ',' && !inQ) {
      fields.push(field); field = ''
    } else {
      field += c
    }
  }
  fields.push(field)
  return fields
}

function parseCSV(text: string): Record<string, string>[] {
  const lines = splitLines(text.trim())
  if (lines.length < 2) return []
  const headers = parseCSVLine(lines[0])
  const rows: Record<string, string>[] = []
  for (let i = 1; i < lines.length; i++) {
    if (!lines[i].trim()) continue
    const values = parseCSVLine(lines[i])
    const obj: Record<string, string> = {}
    headers.forEach((h, idx) => { if (h) obj[h] = values[idx] ?? '' })
    rows.push(obj)
  }
  return rows
}

// ── Styles ────────────────────────────────────────────────────────────────────

const cardStyle: CSSProperties = {
  background: '#fff', border: '1px solid #ddd', borderRadius: 6, padding: 24, marginBottom: 24,
}
const h2Style: CSSProperties = { fontSize: 15, fontWeight: 600, marginBottom: 16, color: '#003366' }
const labelStyle: CSSProperties = { display: 'block', fontWeight: 500, marginBottom: 6, color: '#444' }
const selectStyle: CSSProperties = {
  width: '100%', padding: '8px 10px', border: '1px solid #ccc', borderRadius: 4, fontSize: 14,
}
const btnPrimary: CSSProperties = {
  padding: '9px 20px', border: 'none', borderRadius: 4, fontSize: 14, fontWeight: 500,
  cursor: 'pointer', background: '#003366', color: '#fff',
}
const btnSecondary: CSSProperties = { ...btnPrimary, background: '#e5e5e5', color: '#333' }
const btnDisabled: CSSProperties = { ...btnPrimary, opacity: 0.45, cursor: 'not-allowed' }
const thStyle: CSSProperties = {
  padding: '8px 10px', textAlign: 'left', fontWeight: 600, color: '#444',
  borderBottom: '1px solid #ddd', whiteSpace: 'nowrap', background: '#f0f4f8',
}
const tdStyle: CSSProperties = {
  padding: '7px 10px', borderBottom: '1px solid #eee',
  maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
}

// ── Component ─────────────────────────────────────────────────────────────────

type View = 'form' | 'result'

interface SubmitResult {
  certs?: BatchCertificateResult[]
  error?: string
}

export default function UploadPage() {
  const [templateNames, setTemplateNames] = useState<string[]>([])
  const [selectedName, setSelectedName] = useState('')
  const [templateJson, setTemplateJson] = useState<TemplateJson | null>(null)
  const [parsedRows, setParsedRows] = useState<Record<string, string>[]>([])
  const [view, setView] = useState<View>('form')
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState<SubmitResult | null>(null)
  const [fileKey, setFileKey] = useState(0)

  // Fetch template names on mount
  useEffect(() => {
    fetchTemplateList()
      .then((names) => {
        setTemplateNames(names)
        if (names.length > 0) setSelectedName(names[0])
      })
      .catch(console.error)
  }, [])

  // Fetch template JSON when selection changes
  useEffect(() => {
    if (!selectedName) { setTemplateJson(null); return }
    fetchTemplate(selectedName)
      .then((json) => setTemplateJson(json))
      .catch(() => setTemplateJson(null))
  }, [selectedName])

  const handleCSVFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) { setParsedRows([]); return }
    const reader = new FileReader()
    reader.onload = (ev) => setParsedRows(parseCSV(ev.target!.result as string))
    reader.readAsText(file)
  }

  const handleAccept = async () => {
    if (!templateJson || parsedRows.length === 0) return
    setSubmitting(true)
    try {
      const res = await fetch('/v1/certificates/batch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ certificates: parsedRows, template: templateJson }),
      })
      const data = await res.json() as { certificates?: BatchCertificateResult[]; detail?: unknown }
      if (!res.ok) {
        const detail = data.detail as { message?: string } | string | undefined
        const msg = typeof detail === 'object' && detail !== null
          ? detail.message ?? JSON.stringify(detail)
          : String(detail ?? 'Error desconocido')
        setResult({ error: msg })
      } else {
        setResult({ certs: data.certificates ?? [] })
      }
    } catch (err) {
      setResult({ error: `Error de red: ${String(err)}` })
    } finally {
      setSubmitting(false)
      setView('result')
    }
  }

  const handleReset = () => {
    setParsedRows([])
    setFileKey((k) => k + 1)
  }

  const handleNewLoad = () => {
    setParsedRows([])
    setResult(null)
    setView('form')
    setFileKey((k) => k + 1)
  }

  const canAccept = parsedRows.length > 0 && templateJson !== null && !submitting
  const headers = parsedRows.length > 0 ? Object.keys(parsedRows[0]) : []

  return (
    <main style={{ maxWidth: 960, margin: '32px auto', padding: '0 16px', fontFamily: 'system-ui, sans-serif' }}>

      {view === 'form' && (
        <>
          {/* Template selector */}
          <div style={cardStyle}>
            <h2 style={h2Style}>1. Seleccionar template</h2>
            <div style={{ marginBottom: 16 }}>
              <label style={labelStyle}>Template de certificado</label>
              <select
                style={selectStyle}
                value={selectedName}
                onChange={(e) => setSelectedName(e.target.value)}
              >
                {templateNames.map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </div>
          </div>

          {/* CSV upload */}
          <div style={cardStyle}>
            <h2 style={h2Style}>2. Cargar CSV</h2>
            <div style={{ marginBottom: 16 }}>
              <label style={labelStyle}>
                Archivo CSV (encabezados = variables del template en minúsculas)
              </label>
              <input
                key={fileKey}
                type="file"
                accept=".csv"
                onChange={handleCSVFile}
                style={{ width: '100%', padding: '8px 10px', border: '1px solid #ccc', borderRadius: 4, fontSize: 14 }}
              />
            </div>

            {parsedRows.length > 0 && (
              <div style={{ marginTop: 20 }}>
                <p style={{ fontSize: 13, fontWeight: 600, color: '#555', marginBottom: 10 }}>
                  {parsedRows.length} recipient{parsedRows.length !== 1 ? 's' : ''} encontrado{parsedRows.length !== 1 ? 's' : ''}
                </p>
                <div style={{ overflowX: 'auto', border: '1px solid #ddd', borderRadius: 4 }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                    <thead>
                      <tr>{headers.map((h) => <th key={h} style={thStyle}>{h}</th>)}</tr>
                    </thead>
                    <tbody>
                      {parsedRows.slice(0, 10).map((row, i) => (
                        <tr key={i}>
                          {headers.map((h) => (
                            <td key={h} style={tdStyle} title={row[h]}>
                              {row[h]?.length > 50 ? row[h].slice(0, 50) + '…' : row[h]}
                            </td>
                          ))}
                        </tr>
                      ))}
                      {parsedRows.length > 10 && (
                        <tr>
                          <td colSpan={headers.length} style={{ ...tdStyle, color: '#888', textAlign: 'center', fontStyle: 'italic' }}>
                            … y {parsedRows.length - 10} más
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>

          <div style={{ display: 'flex', gap: 10 }}>
            <button style={btnSecondary} onClick={handleReset}>Limpiar</button>
            <button
              style={canAccept ? btnPrimary : btnDisabled}
              disabled={!canAccept}
              onClick={handleAccept}
            >
              {submitting ? 'Procesando…' : 'Aceptar'}
            </button>
          </div>
        </>
      )}

      {view === 'result' && result && (
        <div style={cardStyle}>
          <h2 style={h2Style}>Resultado</h2>
          {result.error ? (
            <p style={{ color: '#c0392b', fontWeight: 600, marginBottom: 12 }}>
              Error: {result.error}
            </p>
          ) : (
            <p style={{ color: '#1a7a3a', fontWeight: 600, marginBottom: 12 }}>
              {result.certs!.length} certificado{result.certs!.length !== 1 ? 's' : ''} encolado{result.certs!.length !== 1 ? 's' : ''} para firma.
            </p>
          )}
          {result.certs && (
            <ul style={{ listStyle: 'none', padding: 0 }}>
              {result.certs.map((c) => (
                <li key={c.id} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 0', borderBottom: '1px solid #eee', fontSize: 13 }}>
                  <span style={{ color: '#1a7a3a', fontSize: 16 }}>✓</span>
                  <strong>{c.filename}</strong>
                  <code style={{ fontSize: 12, color: '#555' }}>{c.id}</code>
                  {c.queued && <span style={{ color: '#888', fontSize: 11 }}>encolado</span>}
                </li>
              ))}
            </ul>
          )}
          <div style={{ marginTop: 16 }}>
            <button style={btnSecondary} onClick={handleNewLoad}>Nueva carga</button>
          </div>
        </div>
      )}
    </main>
  )
}
