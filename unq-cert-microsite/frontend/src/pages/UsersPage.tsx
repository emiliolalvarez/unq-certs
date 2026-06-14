import { FormEvent, useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { createUser, deleteUser, listUsers, updateUserPassword } from '../api/auth'

import { useAuth } from '../context/AuthContext'
import type { AuthUser } from '../api/auth'
import styles from './UsersPage.module.css'

export default function UsersPage() {
  const { user } = useAuth()
  const [users, setUsers] = useState<AuthUser[]>([])
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [isAdmin, setIsAdmin] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function refreshUsers() {
    try {
      const data = await listUsers()
      setUsers(data)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error'
      setError(message)
    }
  }

  useEffect(() => {
    void refreshUsers()
  }, [])

  if (!user) {
    return <Navigate to="/login" replace />
  }
  if (!user.is_admin) {
    return <Navigate to="/upload" replace />
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await createUser({ username, password, is_admin: isAdmin })
      setUsername('')
      setPassword('')
      setIsAdmin(false)
      await refreshUsers()
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error'
      setError(message)
    }
  }

  async function onDelete(userId: number) {
    if (!window.confirm('¿Estás seguro de eliminar este usuario?')) {
      return
    }
    try {
      await deleteUser(userId)
      await refreshUsers()
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error'
      setError(message)
    }
  }

  async function onChangePassword(target: AuthUser) {
    const nextPassword = window.prompt(`Nueva contraseña para ${target.username} (min 8 caracteres):`)
    if (!nextPassword) {
      return
    }
    if (nextPassword.length < 8) {
      setError('La contraseña debe tener al menos 8 caracteres')
      return
    }
    try {
      setError(null)
      await updateUserPassword(target.id, nextPassword)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error'
      setError(message)
    }
  }

  return (
    <div className={styles.container}>
      <h2>Usuarios</h2>
      <form onSubmit={onSubmit} className={styles.form}>
        <input value={username} onChange={(e) => setUsername(e.target.value)} required placeholder="Usuario" className={styles.inputCompact} />
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} placeholder="Contraseña" className={styles.inputCompact} />
        <label className={styles.checkboxLabel}>
          <input type="checkbox" checked={isAdmin} onChange={(e) => setIsAdmin(e.target.checked)} />
          Admin
        </label>
        <button type="submit">Crear usuario</button>
      </form>
      {error ? <p className={styles.error}>{error}</p> : null}
      <table className={styles.table}>
        <thead>
          <tr>
            <th className={styles.th}>ID</th>
            <th className={styles.th}>Usuario</th>
            <th className={styles.th}>Rol</th>
            <th className={styles.th}>Acciones</th>
          </tr>
        </thead>
        <tbody>
          {users.map((item) => (
            <tr key={item.id}>
              <td className={styles.td}>{item.id}</td>
              <td className={styles.td}>{item.username}</td>
              <td className={styles.td}>{item.is_admin ? 'admin' : 'user'}</td>
              <td className={styles.td}>
                <div className={styles.actions}>
                  <button onClick={() => void onChangePassword(item)}>Cambiar clave</button>
                  {item.id !== user.id ? <button onClick={() => void onDelete(item.id)}>Eliminar</button> : <span>Actual</span>}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
