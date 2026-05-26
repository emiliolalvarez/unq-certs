import { CSSProperties } from 'react'
import type { CertificateSummary } from '../types'
import HashCell from './HashCell'
import TxLink from './TxLink'
import ActionIcons from './ActionIcons'

interface CertificatesTableProps {
  items: CertificateSummary[]
  loading: boolean
  onRevoked?: () => void
}

const tableStyle: CSSProperties = { width: '100%', borderCollapse: 'collapse', fontSize: '14px' }
const thStyle: CSSProperties = {
  background: '#003366', color: '#fff', padding: '10px 12px',
  textAlign: 'left', fontWeight: 600, borderBottom: '2px solid #ddd',
}
const thRightStyle: CSSProperties = { ...thStyle, textAlign: 'right' }
const tdStyle: CSSProperties = { padding: '9px 12px', borderBottom: '1px solid #ddd', verticalAlign: 'middle' }
const tdRightStyle: CSSProperties = { ...tdStyle, textAlign: 'right', fontFamily: 'monospace' }

function formatDate(iso: string): string {
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  const dd = String(d.getDate()).padStart(2, '0')
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const yyyy = d.getFullYear()
  const HH = String(d.getHours()).padStart(2, '0')
  const MM = String(d.getMinutes()).padStart(2, '0')
  return `${dd}/${mm}/${yyyy} ${HH}:${MM}`
}

function statusLabel(status: string): string {
  if (status === 'revoked') return 'Revocado'
  return 'Activo'
}

export default function CertificatesTable({ items, loading, onRevoked }: CertificatesTableProps) {
  return (
    <div style={{ opacity: loading ? 0.5 : 1, transition: 'opacity 0.2s' }}>
      <table style={tableStyle}>
        <thead>
          <tr>
            <th style={thRightStyle}>ID</th>
            <th style={thStyle}>Beneficiario</th>
            <th style={thStyle}>Fecha</th>
            <th style={thStyle}>Merkle Root</th>
            <th style={thStyle}>TX Hash</th>
            <th style={thStyle}>Cadena</th>
            <th style={thStyle}>Status</th>
            <th style={thStyle}>Acciones</th>
          </tr>
        </thead>
        <tbody>
          {items.length === 0 && !loading ? (
            <tr>
              <td colSpan={8} style={{ ...tdStyle, textAlign: 'center', color: '#666', padding: '24px 12px' }}>
                No hay certificados emitidos aún.
              </td>
            </tr>
          ) : (
            items.map((cert) => (
              <tr key={cert.id}>
                <td style={tdRightStyle}>{cert.id}</td>
                <td style={tdStyle}>{cert.recipient_name || '—'}</td>
                <td style={tdStyle}>{formatDate(cert.created_at)}</td>
                <td style={tdStyle}>
                  <HashCell value={cert.merkle_root} short={cert.merkle_root_short} label="Merkle Root" />
                </td>
                <td style={tdStyle}>
                  <TxLink txHash={cert.tx_hash} url={cert.tx_explorer_url} short={cert.tx_hash_short} />
                </td>
                <td style={tdStyle}>{cert.chain_type}</td>
                <td style={tdStyle}>{statusLabel(cert.status)}</td>
                <td style={tdStyle}><ActionIcons certId={cert.id} uid={cert.uid} status={cert.status} onRevoked={onRevoked} /></td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  )
}
