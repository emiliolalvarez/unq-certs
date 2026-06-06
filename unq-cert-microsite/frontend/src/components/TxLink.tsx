import { CSSProperties } from 'react'

interface TxLinkProps {
  txHash: string | null
  short: string | null
}

const linkStyle: CSSProperties = {
  color: '#003366',
  fontFamily: 'monospace',
  fontSize: '13px',
  textDecoration: 'underline',
}

export default function TxLink({ txHash, short }: TxLinkProps) {
  if (txHash === null) return <span>—</span>

  return (
    <a
      href={`/transactions/${txHash}`}
      target="_blank"
      rel="noopener noreferrer"
      style={linkStyle}
      title={txHash}
    >
      {short ?? txHash}
    </a>
  )
}
