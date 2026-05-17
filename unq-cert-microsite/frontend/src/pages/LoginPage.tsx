import { FormEvent, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import styles from './LoginPage.module.css'

export default function LoginPage() {
  const navigate = useNavigate()
  const { user, login, loading } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (!loading && user) {
    return <Navigate to="/upload" replace />
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      await login(username, password)
      navigate('/upload', { replace: true })
    } catch {
      setError('Credenciales incorrectas')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className={styles.container}>
      <form onSubmit={onSubmit} className={styles.form}>
        <h1 className={styles.title}>UNQ Cert Admin</h1>
        <label className={styles.label}>
          Usuario
          <input value={username} onChange={(e) => setUsername(e.target.value)} required className={styles.input} />
        </label>
        <label className={styles.labelLast}>
          Contraseña
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required className={styles.input} />
        </label>
        {error ? <p className={styles.error}>{error}</p> : null}
        <button type="submit" disabled={submitting} className={styles.submit}>
          {submitting ? 'Ingresando...' : 'Ingresar'}
        </button>
      </form>
    </div>
  )
}
