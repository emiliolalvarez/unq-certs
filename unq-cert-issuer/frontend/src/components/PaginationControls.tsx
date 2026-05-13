import { CSSProperties } from 'react'

interface PaginationControlsProps {
  hasNext: boolean
  hasPrev: boolean
  loading: boolean
  onNext: () => void
  onPrev: () => void
}

const baseBtn: CSSProperties = {
  padding: '8px 18px',
  fontSize: '14px',
  border: 'none',
  borderRadius: '4px',
  cursor: 'pointer',
  background: '#003366',
  color: '#ffffff',
  fontWeight: 600,
  transition: 'opacity 0.15s',
}

const disabledBtn: CSSProperties = {
  ...baseBtn,
  opacity: 0.4,
  cursor: 'not-allowed',
}

const containerStyle: CSSProperties = {
  display: 'flex',
  gap: '12px',
  justifyContent: 'center',
  padding: '16px 0',
}

export default function PaginationControls({
  hasNext,
  hasPrev,
  loading,
  onNext,
  onPrev,
}: PaginationControlsProps) {
  const prevDisabled = loading || !hasPrev
  const nextDisabled = loading || !hasNext

  return (
    <div style={containerStyle}>
      <button
        onClick={onPrev}
        disabled={prevDisabled}
        style={prevDisabled ? disabledBtn : baseBtn}
        aria-label="Página anterior"
      >
        ← Anterior
      </button>
      <button
        onClick={onNext}
        disabled={nextDisabled}
        style={nextDisabled ? disabledBtn : baseBtn}
        aria-label="Página siguiente"
      >
        Siguiente →
      </button>
    </div>
  )
}
