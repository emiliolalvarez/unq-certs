import { CSSProperties } from 'react'
import { NavLink } from 'react-router-dom'

const navStyle: CSSProperties = {
  background: '#003366',
  color: '#ffffff',
  padding: '12px 24px',
  display: 'flex',
  alignItems: 'center',
  gap: '24px',
}

const logoStyle: CSSProperties = {
  fontWeight: 800,
  fontSize: '22px',
  letterSpacing: '2px',
  color: '#ffffff',
  userSelect: 'none',
  marginRight: 8,
}

const subtitleStyle: CSSProperties = {
  fontSize: '15px',
  color: 'rgba(255,255,255,0.75)',
  flex: 1,
}

const linkBase: CSSProperties = {
  color: 'rgba(255,255,255,0.80)',
  textDecoration: 'none',
  fontSize: '14px',
  fontWeight: 500,
  padding: '4px 10px',
  borderRadius: '4px',
  transition: 'background 0.15s',
}

const linkActiveStyle: CSSProperties = {
  ...linkBase,
  color: '#ffffff',
  background: 'rgba(255,255,255,0.15)',
}

export default function NavBar() {
  return (
    <nav style={navStyle}>
      <span style={logoStyle}>UNQ</span>
      <span style={subtitleStyle}>Universidad Nacional de Quilmes</span>
      <NavLink
        to="/upload"
        style={({ isActive }) => (isActive ? linkActiveStyle : linkBase)}
      >
        Emitir Certificados
      </NavLink>
      <NavLink
        to="/certificates"
        style={({ isActive }) => (isActive ? linkActiveStyle : linkBase)}
      >
        Certificados Emitidos
      </NavLink>
    </nav>
  )
}
