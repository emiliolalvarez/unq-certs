import { FormEvent, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { updateUserPassword } from '../api/auth'
import { useAuth } from '../context/AuthContext'
import styles from './AccountPage.module.css'

export default function AccountPage() {
  const { user } = useAuth()
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  if (!user) {
    return <Navigate to="/login" replace />
  }
  const currentUser = user

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSuccess(null)

    if (password.length < 8) {
      setError('La contraseña debe tener al menos 8 caracteres')
      return
    }
    if (password !== confirmPassword) {
      setError('Las contraseñas no coinciden')
      return
    }

    setSubmitting(true)
    try {
      await updateUserPassword(currentUser.id, password)
      setPassword('')
      setConfirmPassword('')
      setSuccess('Contraseña actualizada correctamente')
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error'
      setError(message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className={styles.container}>
      <div className={styles.card}>
        <h2 className={styles.title}>Mi cuenta</h2>
        <p className={styles.subtitle}>Usuario: <strong>{currentUser.username}</strong></p>
        <form onSubmit={onSubmit}>
          <label className={styles.label}>
            Nueva contraseña
            <input
              className={styles.input}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
            />
          </label>
          <label className={styles.label}>
            Repetir contraseña
            <input
              className={styles.input}
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              minLength={8}
              required
            />
          </label>
          <div className={styles.actions}>
            <button className={styles.button} type="submit" disabled={submitting}>
              {submitting ? 'Guardando...' : 'Cambiar contraseña'}
            </button>
          </div>
          {error ? <p className={styles.error}>{error}</p> : null}
          {success ? <p className={styles.success}>{success}</p> : null}
        </form>
      </div>
    </div>
  )
}
