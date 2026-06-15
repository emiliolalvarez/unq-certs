import { CSSProperties, useState, useRef, useEffect } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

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

const dropdownContainerStyle: CSSProperties = {
  position: 'relative',
  display: 'inline-flex',
}

const dropdownTriggerStyle: CSSProperties = {
  ...linkBase,
  cursor: 'pointer',
  display: 'inline-flex',
  alignItems: 'center',
  gap: 4,
  border: 'none',
  background: 'none',
  color: 'rgba(255,255,255,0.80)',
  fontFamily: 'inherit',
  fontSize: '14px',
  fontWeight: 500,
  padding: '4px 10px',
  borderRadius: '4px',
}

const dropdownMenuStyle: CSSProperties = {
  position: 'absolute',
  top: '100%',
  left: 0,
  background: '#fff',
  borderRadius: 6,
  boxShadow: '0 4px 16px rgba(0,0,0,0.15)',
  minWidth: 180,
  padding: '4px 0',
  zIndex: 100,
}

const dropdownLinkStyle: CSSProperties = {
  display: 'block',
  padding: '8px 16px',
  textDecoration: 'none',
  color: '#333',
  fontSize: '14px',
  transition: 'background 0.1s',
}

export default function NavBar() {
  const { user, logout } = useAuth()
  const { pathname } = useLocation()
  const [dropdownOpen, setDropdownOpen] = useState(false)
  const dropdownRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setDropdownOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    setDropdownOpen(false)
  }, [pathname])

  if (pathname === '/login') {
    return null
  }

  const activeAdmin = pathname === '/users' || pathname === '/sending-accounts'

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
      <NavLink
        to="/account"
        style={({ isActive }) => (isActive ? linkActiveStyle : linkBase)}
      >
        Mi Cuenta
      </NavLink>
      {user?.is_admin ? (
        <div
          ref={dropdownRef}
          style={dropdownContainerStyle}
          onMouseEnter={() => setDropdownOpen(true)}
          onMouseLeave={() => setDropdownOpen(false)}
        >
          <button
            style={{
              ...dropdownTriggerStyle,
              color: activeAdmin ? '#ffffff' : 'rgba(255,255,255,0.80)',
              background: activeAdmin ? 'rgba(255,255,255,0.15)' : 'transparent',
            }}
          >
            Administrar <span style={{ fontSize: 10 }}>▾</span>
          </button>
          {dropdownOpen ? (
            <div style={dropdownMenuStyle}>
              <NavLink
                to="/users"
                style={({ isActive }) => ({
                  ...dropdownLinkStyle,
                  background: isActive ? '#f0f4f8' : 'transparent',
                  fontWeight: isActive ? 600 : 400,
                })}
                onClick={() => setDropdownOpen(false)}
              >
                Usuarios
              </NavLink>
              <NavLink
                to="/sending-accounts"
                style={({ isActive }) => ({
                  ...dropdownLinkStyle,
                  background: isActive ? '#f0f4f8' : 'transparent',
                  fontWeight: isActive ? 600 : 400,
                })}
                onClick={() => setDropdownOpen(false)}
              >
                Cuentas de envío
              </NavLink>
            </div>
          ) : null}
        </div>
      ) : null}
      {user ? <span style={{ ...linkBase, cursor: 'default' }}>{user.username}</span> : null}
      {user ? (
        <button
          style={{ marginLeft: 4, padding: '6px 10px', borderRadius: 4, border: '1px solid rgba(255,255,255,0.35)', background: 'transparent', color: '#fff', cursor: 'pointer' }}
          onClick={() => void logout()}
        >
          Salir
        </button>
      ) : null}
    </nav>
  )
}
