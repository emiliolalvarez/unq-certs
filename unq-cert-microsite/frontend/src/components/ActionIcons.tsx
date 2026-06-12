import { CSSProperties, useState } from 'react'
import { fetchVerifyUrl, revokeCertificate, sendCertificateEmail } from '../api/certificates'

interface ActionIconsProps {
  certId: number
  uid: string | null
  status: string
  disabled?: boolean
  onRevoked?: () => void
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

export default function ActionIcons({ certId, uid, status, disabled, onRevoked }: ActionIconsProps) {
  const [verifying, setVerifying] = useState(false)
  const [revoking, setRevoking] = useState(false)
  const [sendingEmail, setSendingEmail] = useState(false)

  const handleVerify = async () => {
    setVerifying(true)
    try {
      const url = uid ? `/verify?uid=${encodeURIComponent(uid)}` : await fetchVerifyUrl(certId)
      window.open(url, '_blank', 'noopener,noreferrer')
    } catch {
      // silent fail — icon returns to normal state
    } finally {
      setVerifying(false)
    }
  }

  const canRevoke = status !== 'revoked'

  const handleRevoke = async () => {
    if (!canRevoke || revoking) return
    const confirmed = window.confirm('Deseas revocar este certificado?')
    if (!confirmed) return
    setRevoking(true)
    try {
      await revokeCertificate(certId, 'revoked from microsite')
      onRevoked?.()
    } catch {
      // silent fail
    } finally {
      setRevoking(false)
    }
  }

  if (disabled) {
    return (
      <div style={{ display: 'flex', gap: 6, alignItems: 'center', opacity: 0.4 }}>
        <span style={{ ...iconLinkStyle, cursor: 'not-allowed' }} title="Otra cadena — no disponible">
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <line x1="12" y1="11" x2="12" y2="17"/>
            <polyline points="9 14 12 17 15 14"/>
          </svg>
        </span>
        <span style={{ ...iconLinkStyle, cursor: 'not-allowed' }} title="Otra cadena — no disponible">
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <text x="5.5" y="19.5" fontSize="5.5" fill="currentColor" stroke="none" fontWeight="bold" fontFamily="sans-serif">PDF</text>
          </svg>
        </span>
        <span style={{ ...iconBtnStyle, cursor: 'not-allowed' }} title="Otra cadena — no disponible">✓</span>
        <span style={{ ...iconBtnStyle, cursor: 'not-allowed' }} title="Otra cadena — no disponible">🚫</span>
      </div>
    )
  }

  const handleSendEmail = async () => {
    if (sendingEmail) return
    const email = window.prompt('Ingresá el email del destinatario:')
    if (!email) return
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      alert('Email inválido')
      return
    }
    setSendingEmail(true)
    try {
      await sendCertificateEmail(certId, email)
      alert(`Certificado enviado a ${email}`)
    } catch (err) {
      alert(`No se pudo enviar el email: ${String(err)}`)
    } finally {
      setSendingEmail(false)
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
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="12" y1="11" x2="12" y2="17"/>
          <polyline points="9 14 12 17 15 14"/>
        </svg>
      </a>

      {/* Download PDF */}
      <a
        href={`/v1/microsite/certificates/${certId}/pdf`}
        download
        title="Descargar PDF"
        style={iconLinkStyle}
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <text x="5.5" y="19.5" fontSize="5.5" fill="currentColor" stroke="none" fontWeight="bold" fontFamily="sans-serif">PDF</text>
        </svg>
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

      <button
        onClick={handleRevoke}
        disabled={!canRevoke || revoking}
        title={canRevoke ? 'Revocar certificado' : 'Certificado revocado'}
        style={!canRevoke || revoking ? disabledBtnStyle : iconBtnStyle}
        aria-label="Revocar certificado"
      >
        <span aria-hidden>{revoking ? '⏳' : '🚫'}</span>
      </button>

      <button
        onClick={handleSendEmail}
        disabled={sendingEmail}
        title="Enviar por email"
        style={sendingEmail ? disabledBtnStyle : iconBtnStyle}
        aria-label="Enviar por email"
      >
        {sendingEmail ? (
          <span aria-hidden>⏳</span>
        ) : (
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <rect x="2" y="4" width="20" height="16" rx="2"/>
            <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>
          </svg>
        )}
      </button>
    </div>
  )
}
