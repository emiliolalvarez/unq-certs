import { CSSProperties, useState } from 'react'
import { fetchVerifyUrl } from '../api/certificates'

interface ActionIconsProps {
  certId: number
}

const iconLinkStyle: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: 28,
  height: 28,
  borderRadius: 4,
  textDecoration: 'none',
  background: 'rgba(0,51,102,0.07)',
  color: '#003366',
  fontSize: 16,
  transition: 'background 0.15s',
}

const iconBtnStyle: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: 28,
  height: 28,
  borderRadius: 4,
  border: 'none',
  background: 'rgba(0,51,102,0.07)',
  color: '#003366',
  fontSize: 16,
  cursor: 'pointer',
  padding: 0,
  transition: 'background 0.15s',
}

const disabledBtnStyle: CSSProperties = {
  ...iconBtnStyle,
  opacity: 0.5,
  cursor: 'not-allowed',
}

export default function ActionIcons({ certId }: ActionIconsProps) {
  const [verifying, setVerifying] = useState(false)

  const handleVerify = async () => {
    setVerifying(true)
    try {
      const url = await fetchVerifyUrl(certId)
      window.open(url, '_blank', 'noopener,noreferrer')
    } catch {
      // silent fail — icon returns to normal state
    } finally {
      setVerifying(false)
    }
  }

  return (
    <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
      {/* Download JSON */}
      <a
        href={`/v1/microsite/certificates/${certId}/json`}
        download
        title="Descargar JSON"
        style={iconLinkStyle}
      >
        <span aria-hidden>📄</span>
      </a>

      {/* Download PDF */}
      <a
        href={`/v1/microsite/certificates/${certId}/pdf`}
        download
        title="Descargar PDF"
        style={iconLinkStyle}
      >
        <span aria-hidden>📑</span>
      </a>

      {/* Verify */}
      <button
        onClick={handleVerify}
        disabled={verifying}
        title="Verificar certificado"
        style={verifying ? disabledBtnStyle : iconBtnStyle}
        aria-label="Verificar certificado"
      >
        <span aria-hidden>{verifying ? '⏳' : '✓'}</span>
      </button>
    </div>
  )
}
