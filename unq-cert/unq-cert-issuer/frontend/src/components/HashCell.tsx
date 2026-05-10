import { useState, CSSProperties } from 'react'

interface HashCellProps {
  value: string | null
  short: string | null
  label: string
}

const btnStyle: CSSProperties = {
  marginLeft: '6px',
  padding: '1px 5px',
  fontSize: '11px',
  cursor: 'pointer',
  border: '1px solid #ddd',
  borderRadius: '3px',
  background: '#f5f5f5',
  color: '#003366',
  lineHeight: 1.4,
  verticalAlign: 'middle',
}

const copiedStyle: CSSProperties = {
  ...btnStyle,
  background: '#e0ffe0',
  borderColor: '#8bc88b',
  color: '#2a7a2a',
}

export default function HashCell({ value, short, label }: HashCellProps) {
  const [copied, setCopied] = useState(false)

  if (value === null) {
    return <span aria-label={label}>—</span>
  }

  const display = short ?? value

  const handleCopy = () => {
    navigator.clipboard.writeText(value).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    })
  }

  return (
    <span aria-label={label} style={{ whiteSpace: 'nowrap' }}>
      <span title={value} style={{ fontFamily: 'monospace', fontSize: '13px' }}>
        {display}
      </span>
      <button
        onClick={handleCopy}
        style={copied ? copiedStyle : btnStyle}
        title="Copiar hash completo"
        aria-label={`Copiar ${label}`}
      >
        {copied ? '¡Copiado!' : '📋'}
      </button>
    </span>
  )
}
