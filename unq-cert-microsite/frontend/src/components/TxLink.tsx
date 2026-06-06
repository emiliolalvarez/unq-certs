import { CSSProperties } from 'react'
import { Link } from 'react-router-dom'

interface TxLinkProps {
  txHash: string | null
  url: string | null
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
    <Link
      to={`/transactions/${txHash}`}
      style={linkStyle}
      title={txHash}
    >
      {short ?? txHash}
    </Link>
  )
}
