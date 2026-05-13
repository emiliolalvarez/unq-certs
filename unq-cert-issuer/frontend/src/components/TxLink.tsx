import { CSSProperties } from 'react'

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

export default function TxLink({ txHash, url, short }: TxLinkProps) {
  if (url === null || txHash === null) {
    return <span>—</span>
  }

  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      style={linkStyle}
      title={txHash}
    >
      {short ?? txHash}
    </a>
  )
}
