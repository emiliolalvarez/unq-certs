import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import NavBar from './components/NavBar'
import UploadPage from './pages/UploadPage'
import CertificatesPage from './pages/CertificatesPage'

export default function App() {
  return (
    <BrowserRouter>
      <div style={{ fontFamily: 'system-ui, -apple-system, sans-serif', background: '#f5f5f5', minHeight: '100vh' }}>
        <NavBar />
        <Routes>
          <Route path="/" element={<Navigate to="/upload" replace />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/certificates" element={<CertificatesPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}
