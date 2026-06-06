import { useEffect, useState } from 'react'
import type { CSSProperties, ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchTransactionDetail } from '../api/certificates'
import type { TransactionDetail } from '../types'

const cardStyle: CSSProperties = { background: '#fff', border: '1px solid #ddd', borderRadius: 6, padding: 24 }
const rowStyle: CSSProperties = { display: 'grid', gridTemplateColumns: '220px 1fr', gap: 16, padding: '12px 0', borderBottom: '1px solid #eee' }
const labelStyle: CSSProperties = { color: '#666', fontWeight: 600 }
const monoStyle: CSSProperties = { fontFamily: 'monospace', overflowWrap: 'anywhere' }
const badgeStyle: CSSProperties = { display: 'inline-block', padding: '3px 8px', borderRadius: 999, fontSize: 12, fontWeight: 700 }

function formatInteger(value: string | null): string {
  if (value === null) return '—'
  return BigInt(value).toLocaleString('en-US')
}

function formatWei(value: string | null): string {
  if (value === null) return '—'
  return `${formatInteger(value)} wei`
}

function formatDate(timestamp: number | null): string {
  if (timestamp === null) return '—'
  return new Date(timestamp * 1000).toLocaleString()
}

function statusStyle(status: string): CSSProperties {
  if (status === 'success') return { ...badgeStyle, color: '#1b5e20', background: '#e8f5e9' }
  if (status === 'failed') return { ...badgeStyle, color: '#b71c1c', background: '#ffebee' }
  return { ...badgeStyle, color: '#795548', background: '#fff3e0' }
}

function DetailRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div style={rowStyle}>
      <div style={labelStyle}>{label}</div>
      <div>{children}</div>
    </div>
  )
}

export default function TransactionPage() {
  const { txHash } = useParams()
  const [tx, setTx] = useState<TransactionDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!txHash) return
    setLoading(true)
    setError(null)
    fetchTransactionDetail(txHash)
      .then(setTx)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false))
  }, [txHash])

  return (
    <main style={{ maxWidth: 1100, margin: '32px auto', padding: '0 16px' }}>
      <Link to="/certificates" style={{ color: '#003366' }}>← Volver a certificados</Link>
      <h1 style={{ color: '#003366', marginTop: 16 }}>Transaction Details</h1>
      {loading && <div style={cardStyle}>Loading transaction...</div>}
      {error && <div style={{ ...cardStyle, color: '#c0392b' }}>Could not load transaction: {error}</div>}
      {tx && (
        <section style={cardStyle}>
          <DetailRow label="Transaction Hash"><span style={monoStyle}>{tx.hash}</span></DetailRow>
          <DetailRow label="Status"><span style={statusStyle(tx.status)}>{tx.status.toUpperCase()}</span></DetailRow>
          <DetailRow label="Block">{tx.block_number ?? 'Pending'} {tx.confirmations > 0 ? `(${tx.confirmations} confirmations)` : ''}</DetailRow>
          <DetailRow label="Block Hash"><span style={monoStyle}>{tx.block_hash ?? '—'}</span></DetailRow>
          <DetailRow label="Timestamp">{formatDate(tx.timestamp)}</DetailRow>
          <DetailRow label="From"><span style={monoStyle}>{tx.from_address}</span></DetailRow>
          <DetailRow label="To"><span style={monoStyle}>{tx.to_address ?? 'Contract creation'}</span></DetailRow>
          <DetailRow label="Value">{formatWei(tx.value_wei)}</DetailRow>
          <DetailRow label="Nonce">{tx.nonce}</DetailRow>
          <DetailRow label="Transaction Index">{tx.transaction_index ?? '—'}</DetailRow>
          <DetailRow label="Gas Limit">{formatInteger(tx.gas_limit)}</DetailRow>
          <DetailRow label="Gas Used">{formatInteger(tx.gas_used)}</DetailRow>
          <DetailRow label="Gas Price">{formatWei(tx.gas_price)}</DetailRow>
          <DetailRow label="Effective Gas Price">{formatWei(tx.effective_gas_price)}</DetailRow>
          <DetailRow label="Transaction Fee">{formatWei(tx.fee_wei)}</DetailRow>
          <DetailRow label="Chain">{tx.chain} ({tx.chain_id})</DetailRow>
          <DetailRow label="Input Data">
            <pre style={{ ...monoStyle, whiteSpace: 'pre-wrap', background: '#f8f9fa', padding: 12, borderRadius: 4, margin: 0 }}>{tx.input}</pre>
          </DetailRow>
        </section>
      )}
    </main>
  )
}
