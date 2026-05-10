import { CSSProperties } from 'react'

interface HeaderProps {
  title: string
}

const headerStyle: CSSProperties = {
  background: '#003366',
  color: '#ffffff',
  padding: '12px 24px',
  display: 'flex',
  alignItems: 'center',
  gap: '20px',
}

const logoStyle: CSSProperties = {
  fontWeight: 800,
  fontSize: '22px',
  letterSpacing: '2px',
  color: '#ffffff',
  userSelect: 'none',
}

const titleStyle: CSSProperties = {
  fontWeight: 500,
  fontSize: '18px',
  color: '#ffffff',
  margin: 0,
}

export default function Header({ title }: HeaderProps) {
  return (
    <header style={headerStyle}>
      <span style={logoStyle}>UNQ</span>
      <h1 style={titleStyle}>{title}</h1>
    </header>
  )
}
