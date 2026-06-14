import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import type { ReactElement } from 'react'
import NavBar from './components/NavBar'
import UploadPage from './pages/UploadPage'
import CertificatesPage from './pages/CertificatesPage'
import LoginPage from './pages/LoginPage'
import UsersPage from './pages/UsersPage'
import SendingAccountsPage from './pages/SendingAccountsPage'
import AccountPage from './pages/AccountPage'
import TransactionPage from './pages/TransactionPage'
import { AuthProvider, useAuth } from './context/AuthContext'

function ProtectedRoute({ children }: { children: ReactElement }) {
  const { user, loading } = useAuth()
  if (loading) {
    return <div style={{ padding: 24 }}>Cargando...</div>
  }
  if (!user) {
    return <Navigate to="/login" replace />
  }
  return children
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div style={{ fontFamily: 'system-ui, -apple-system, sans-serif', background: '#f5f5f5', minHeight: '100vh' }}>
          <NavBar />
          <Routes>
            <Route path="/" element={<Navigate to="/upload" replace />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/upload" element={<ProtectedRoute><UploadPage /></ProtectedRoute>} />
            <Route path="/certificates" element={<ProtectedRoute><CertificatesPage /></ProtectedRoute>} />
            <Route path="/transactions/:txHash" element={<TransactionPage />} />
            <Route path="/account" element={<ProtectedRoute><AccountPage /></ProtectedRoute>} />
            <Route path="/users" element={<ProtectedRoute><UsersPage /></ProtectedRoute>} />
            <Route path="/sending-accounts" element={<ProtectedRoute><SendingAccountsPage /></ProtectedRoute>} />
          </Routes>
        </div>
      </BrowserRouter>
    </AuthProvider>
  )
}
