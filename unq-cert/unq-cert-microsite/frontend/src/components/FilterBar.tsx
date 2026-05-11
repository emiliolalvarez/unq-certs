import { CSSProperties, useState } from 'react'
import type { CertificateFilters } from '../types'

interface FilterBarProps {
  onSearch: (filters: CertificateFilters) => void
  onClear: () => void
}

const containerStyle: CSSProperties = {
  background: '#fff',
  border: '1px solid #ddd',
  borderRadius: 6,
  padding: '16px 24px',
  marginBottom: 16,
  boxShadow: '0 1px 3px rgba(0,0,0,0.06)',
  fontFamily: 'system-ui, sans-serif',
}

const gridRowStyle: CSSProperties = {
  display: 'grid',
  gap: '12px',
  alignItems: 'end',
}

const row1Style: CSSProperties = {
  ...gridRowStyle,
  gridTemplateColumns: '2fr 2fr',
}

const row2Style: CSSProperties = {
  ...gridRowStyle,
  gridTemplateColumns: '1fr 1fr auto',
  marginTop: 10,
}

const labelStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: 4,
  fontSize: 13,
  color: '#444',
  fontWeight: 500,
}

const inputStyle: CSSProperties = {
  border: '1px solid #bbb',
  borderRadius: 4,
  padding: '7px 10px',
  fontSize: 14,
  fontFamily: 'system-ui, sans-serif',
  outline: 'none',
  width: '100%',
  boxSizing: 'border-box',
}

const buttonRowStyle: CSSProperties = {
  display: 'flex',
  gap: 8,
  alignItems: 'flex-end',
}

const primaryBtnStyle: CSSProperties = {
  background: '#003366',
  color: '#fff',
  border: 'none',
  borderRadius: 4,
  padding: '8px 18px',
  fontSize: 14,
  fontWeight: 600,
  cursor: 'pointer',
  fontFamily: 'system-ui, sans-serif',
  whiteSpace: 'nowrap',
}

const secondaryBtnStyle: CSSProperties = {
  background: '#e5e5e5',
  color: '#333',
  border: '1px solid #ccc',
  borderRadius: 4,
  padding: '8px 14px',
  fontSize: 14,
  fontWeight: 500,
  cursor: 'pointer',
  fontFamily: 'system-ui, sans-serif',
  whiteSpace: 'nowrap',
}

export default function FilterBar({ onSearch, onClear }: FilterBarProps) {
  const [draft, setDraft] = useState<Required<{ name: string; dateFrom: string; dateTo: string; merkleRoot: string }>>(
    { name: '', dateFrom: '', dateTo: '', merkleRoot: '' },
  )

  const handleSearch = () => {
    const filters: CertificateFilters = {}
    if (draft.name.trim()) filters.name = draft.name.trim()
    if (draft.dateFrom) filters.dateFrom = draft.dateFrom
    if (draft.dateTo) filters.dateTo = draft.dateTo
    if (draft.merkleRoot.trim()) filters.merkleRoot = draft.merkleRoot.trim()
    onSearch(filters)
  }

  const handleClear = () => {
    setDraft({ name: '', dateFrom: '', dateTo: '', merkleRoot: '' })
    onClear()
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') handleSearch()
  }

  return (
    <div style={containerStyle}>
      {/* Row 1: Beneficiario | Merkle Root */}
      <div style={row1Style}>
        <label style={labelStyle}>
          Beneficiario
          <input
            type="text"
            placeholder="Nombre del beneficiario"
            value={draft.name}
            onChange={(e) => setDraft((d) => ({ ...d, name: e.target.value }))}
            onKeyDown={handleKeyDown}
            style={inputStyle}
          />
        </label>
        <label style={labelStyle}>
          Merkle Root
          <input
            type="text"
            placeholder="0x..."
            value={draft.merkleRoot}
            onChange={(e) => setDraft((d) => ({ ...d, merkleRoot: e.target.value }))}
            onKeyDown={handleKeyDown}
            style={{ ...inputStyle, fontFamily: 'monospace' }}
          />
        </label>
      </div>

      {/* Row 2: Desde | Hasta | Buttons */}
      <div style={row2Style}>
        <label style={labelStyle}>
          Desde
          <input
            type="date"
            value={draft.dateFrom}
            onChange={(e) => setDraft((d) => ({ ...d, dateFrom: e.target.value }))}
            style={inputStyle}
          />
        </label>
        <label style={labelStyle}>
          Hasta
          <input
            type="date"
            value={draft.dateTo}
            onChange={(e) => setDraft((d) => ({ ...d, dateTo: e.target.value }))}
            style={inputStyle}
          />
        </label>
        <div style={buttonRowStyle}>
          <button onClick={handleSearch} style={primaryBtnStyle}>
            Buscar
          </button>
          <button onClick={handleClear} style={secondaryBtnStyle}>
            Limpiar
          </button>
        </div>
      </div>
    </div>
  )
}
