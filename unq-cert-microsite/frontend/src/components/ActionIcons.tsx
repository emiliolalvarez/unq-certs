import { CSSProperties, useEffect, useState } from 'react'
import { fetchVerifyUrl, revokeCertificate, sendCertificateEmail } from '../api/certificates'
import { listSendingAccounts } from '../api/sending-accounts'
import type { SendingAccount } from '../types'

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

const modalOverlayStyle: CSSProperties = {
  position: 'fixed',
  inset: 0,
  background: 'rgba(0,0,0,0.4)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 1000,
}

const modalStyle: CSSProperties = {
  background: '#fff',
  borderRadius: 12,
  padding: 24,
  minWidth: 400,
  maxWidth: '90vw',
  boxShadow: '0 8px 32px rgba(0,0,0,0.2)',
}

const modalTitleStyle: CSSProperties = {
  margin: '0 0 16px',
  fontSize: 18,
  color: '#003366',
}

const fieldLabelStyle: CSSProperties = {
  display: 'block',
  fontSize: 12,
  fontWeight: 600,
  color: '#555',
  textTransform: 'uppercase',
  letterSpacing: '0.5px',
  marginBottom: 4,
}

const inputStyle: CSSProperties = {
  width: '100%',
  boxSizing: 'border-box',
  padding: 8,
  borderRadius: 6,
  border: '1px solid #c9d2dc',
  fontSize: 14,
  marginBottom: 12,
}

const selectStyle: CSSProperties = {
  ...inputStyle,
  background: '#fff',
}

const modalActionsStyle: CSSProperties = {
  display: 'flex',
  gap: 8,
  justifyContent: 'flex-end',
  marginTop: 16,
}

const btnStyle: CSSProperties = {
  padding: '8px 16px',
  borderRadius: 6,
  border: 'none',
  fontSize: 14,
  cursor: 'pointer',
  fontWeight: 500,
}

const btnPrimaryStyle: CSSProperties = {
  ...btnStyle,
  background: '#003366',
  color: '#fff',
}

const btnSecondaryStyle: CSSProperties = {
  ...btnStyle,
  background: '#e0e0e0',
  color: '#333',
}

export default function ActionIcons({ certId, uid, status, disabled, onRevoked }: ActionIconsProps) {
  const [verifying, setVerifying] = useState(false)
  const [revoking, setRevoking] = useState(false)
  const [showEmailModal, setShowEmailModal] = useState(false)
  const [emailTo, setEmailTo] = useState('')
  const [selectedAccountId, setSelectedAccountId] = useState<number | undefined>(undefined)
  const [accounts, setAccounts] = useState<SendingAccount[]>([])
  const [sendingEmail, setSendingEmail] = useState(false)
  const [emailError, setEmailError] = useState<string | null>(null)
  const [emailSent, setEmailSent] = useState(false)

  // Fetch accounts when modal opens
  useEffect(() => {
    if (!showEmailModal) return
    setEmailTo('')
    setSelectedAccountId(undefined)
    setEmailError(null)
    setEmailSent(false)
    ;(async () => {
      try {
        const list = await listSendingAccounts()
        setAccounts(list)
        const def = list.find((a) => a.is_default) ?? list[0]
        if (def) setSelectedAccountId(def.id)
      } catch {
        setAccounts([])
      }
    })()
  }, [showEmailModal])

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

  const handleSendClick = () => {
    setShowEmailModal(true)
  }

  const handleSendEmail = async () => {
    if (sendingEmail) return
    // Validate email
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailTo)) {
      setEmailError('Email inválido')
      return
    }
    setEmailError(null)
    setSendingEmail(true)
    try {
      await sendCertificateEmail(certId, emailTo, selectedAccountId)
      setEmailSent(true)
    } catch (err) {
      setEmailError(`No se pudo enviar el email: ${String(err)}`)
    } finally {
      setSendingEmail(false)
    }
  }

  const handleModalClose = () => {
    if (sendingEmail) return
    setShowEmailModal(false)
  }

  return (
    <>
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
          onClick={handleSendClick}
          title="Enviar por email"
          style={iconBtnStyle}
          aria-label="Enviar por email"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <rect x="2" y="4" width="20" height="16" rx="2"/>
            <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>
          </svg>
        </button>
      </div>

      {/* Email modal */}
      {showEmailModal ? (
        <div style={modalOverlayStyle} onClick={handleModalClose}>
          <div style={modalStyle} onClick={(e) => e.stopPropagation()}>
            {emailSent ? (
              <>
                <h3 style={modalTitleStyle}>Certificado enviado</h3>
                <p style={{ fontSize: 15, color: '#2e7d32', margin: '24px 0' }}>
                  Certificado enviado a <strong>{emailTo}</strong>
                </p>
                <div style={modalActionsStyle}>
                  <button style={btnPrimaryStyle} onClick={handleModalClose}>
                    Aceptar
                  </button>
                </div>
              </>
            ) : (
              <>
                <h3 style={modalTitleStyle}>Enviar certificado por email</h3>

                <label style={fieldLabelStyle}>Email del destinatario</label>
                <input
                  style={inputStyle}
                  type="email"
                  value={emailTo}
                  onChange={(e) => setEmailTo(e.target.value)}
                  placeholder="correo@ejemplo.com"
                  autoFocus
                />

                <label style={fieldLabelStyle}>Cuenta de envío</label>
                {accounts.length === 0 ? (
                  <p style={{ color: '#b42318', fontSize: 13, margin: '0 0 12px' }}>
                    No hay cuentas de envío configuradas.
                  </p>
                ) : (
                  <select
                    style={selectStyle}
                    value={selectedAccountId ?? ''}
                    onChange={(e) => setSelectedAccountId(e.target.value ? Number(e.target.value) : undefined)}
                  >
                    {accounts.map((acc) => (
                      <option key={acc.id} value={acc.id}>
                        {acc.from_name} ({acc.from_address}){acc.is_default ? ' — Default' : ''}
                      </option>
                    ))}
                  </select>
                )}

                {emailError ? <p style={{ color: '#b42318', fontSize: 13, margin: '4px 0' }}>{emailError}</p> : null}

                <div style={modalActionsStyle}>
                  <button style={btnSecondaryStyle} onClick={handleModalClose} disabled={sendingEmail}>
                    Cancelar
                  </button>
                  <button
                    style={btnPrimaryStyle}
                    onClick={() => void handleSendEmail()}
                    disabled={sendingEmail || accounts.length === 0}
                  >
                    {sendingEmail ? 'Enviando...' : 'Enviar'}
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      ) : null}
    </>
  )
}
