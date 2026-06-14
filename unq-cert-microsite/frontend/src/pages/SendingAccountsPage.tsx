import { FormEvent, useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { listSendingAccounts, createSendingAccount, updateSendingAccount, deleteSendingAccount, setDefaultSendingAccount } from '../api/sending-accounts'
import type { SendingAccount, SendingAccountCreate, SendingAccountUpdate } from '../types'
import styles from './SendingAccountsPage.module.css'

type FormMode = 'create' | 'edit'

const emptyForm: SendingAccountCreate = {
  from_name: '',
  from_address: '',
  smtp_host: '',
  smtp_port: 587,
  smtp_use_tls: true,
  smtp_user: '',
  smtp_password: '',
  is_default: false,
}

export default function SendingAccountsPage() {
  const { user } = useAuth()
  const [accounts, setAccounts] = useState<SendingAccount[]>([])
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [showModal, setShowModal] = useState(false)
  const [formMode, setFormMode] = useState<FormMode>('create')
  const [editingId, setEditingId] = useState<number | null>(null)
  const [form, setForm] = useState<SendingAccountCreate>({ ...emptyForm })
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    void refreshAccounts()
  }, [])

  if (!user) return <Navigate to="/login" replace />
  if (!user.is_admin) return <Navigate to="/upload" replace />

  async function refreshAccounts() {
    try {
      setError(null)
      const data = await listSendingAccounts()
      setAccounts(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al cargar cuentas')
    }
  }

  function openCreateModal() {
    setFormMode('create')
    setEditingId(null)
    setForm({ ...emptyForm })
    setError(null)
    setSuccess(null)
    setShowModal(true)
  }

  function openEditModal(account: SendingAccount) {
    setFormMode('edit')
    setEditingId(account.id)
    setForm({
      from_name: account.from_name,
      from_address: account.from_address,
      smtp_host: account.smtp_host,
      smtp_port: account.smtp_port,
      smtp_use_tls: account.smtp_use_tls,
      smtp_user: account.smtp_user,
      smtp_password: '',
      is_default: account.is_default,
    })
    setError(null)
    setSuccess(null)
    setShowModal(true)
  }

  function closeModal() {
    setShowModal(false)
    setEditingId(null)
    setForm({ ...emptyForm })
    setError(null)
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSuccess(null)
    setSaving(true)

    try {
      if (formMode === 'create') {
        const data: SendingAccountCreate = {
          from_name: form.from_name,
          from_address: form.from_address,
          smtp_host: form.smtp_host,
          smtp_port: form.smtp_port,
          smtp_use_tls: form.smtp_use_tls,
          smtp_user: form.smtp_user,
          smtp_password: form.smtp_password,
          is_default: form.is_default,
        }
        await createSendingAccount(data)
        setSuccess('Cuenta creada correctamente.')
      } else if (editingId !== null) {
        const data: SendingAccountUpdate = {
          from_name: form.from_name,
          from_address: form.from_address,
          smtp_host: form.smtp_host,
          smtp_port: form.smtp_port,
          smtp_use_tls: form.smtp_use_tls,
          smtp_user: form.smtp_user,
          is_default: form.is_default,
        }
        if (form.smtp_password) {
          data.smtp_password = form.smtp_password
        }
        await updateSendingAccount(editingId, data)
        setSuccess('Cuenta actualizada correctamente.')
      }
      closeModal()
      await refreshAccounts()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al guardar')
    } finally {
      setSaving(false)
    }
  }

  async function handleSetDefault(id: number) {
    try {
      setError(null)
      await setDefaultSendingAccount(id)
      await refreshAccounts()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al establecer como default')
    }
  }

  async function handleDelete(id: number) {
    if (!window.confirm('¿Estás seguro de eliminar esta cuenta de envío? Esta acción no se puede deshacer.')) {
      return
    }
    try {
      setError(null)
      await deleteSendingAccount(id)
      await refreshAccounts()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al eliminar')
    }
  }

  return (
    <div className={styles.container}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 className={styles.sectionTitle}>Cuentas de envío</h2>
        <button className={`${styles.btn} ${styles.btnPrimary}`} onClick={openCreateModal}>
          + Nueva cuenta
        </button>
      </div>

      {error ? <p className={styles.error}>{error}</p> : null}
      {success ? <p className={styles.success}>{success}</p> : null}

      {accounts.length === 0 ? (
        <div className={styles.emptyState}>
          No hay cuentas de envío configuradas. Creá una para empezar a enviar emails.
        </div>
      ) : (
        <table className={styles.table}>
          <thead>
            <tr>
              <th className={styles.th}>Nombre</th>
              <th className={styles.th}>Email</th>
              <th className={styles.th}>Servidor SMTP</th>
              <th className={styles.th}>Puerto</th>
              <th className={styles.th}>TLS</th>
              <th className={styles.th}>Default</th>
              <th className={styles.th}>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {accounts.map((acc) => (
              <tr key={acc.id}>
                <td className={styles.td}>{acc.from_name}</td>
                <td className={styles.td}>{acc.from_address}</td>
                <td className={styles.td}>{acc.smtp_host}</td>
                <td className={styles.td}>{acc.smtp_port}</td>
                <td className={styles.td}>{acc.smtp_use_tls ? 'Sí' : 'No'}</td>
                <td className={styles.td}>
                  {acc.is_default ? <span className={styles.defaultBadge}>Default</span> : null}
                </td>
                <td className={styles.td}>
                  <div className={styles.actions}>
                    <button
                      className={`${styles.btn} ${styles.btnSecondary} ${styles.btnSmall}`}
                      onClick={() => openEditModal(acc)}
                    >
                      Editar
                    </button>
                    {!acc.is_default ? (
                      <button
                        className={`${styles.btn} ${styles.btnSecondary} ${styles.btnSmall}`}
                        onClick={() => void handleSetDefault(acc.id)}
                      >
                        Default
                      </button>
                    ) : null}
                    <button
                      className={`${styles.btn} ${styles.btnDanger} ${styles.btnSmall}`}
                      onClick={() => void handleDelete(acc.id)}
                    >
                      Eliminar
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Create/Edit modal */}
      {showModal ? (
        <div className={styles.overlay} onClick={closeModal}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <h3 className={styles.modalTitle}>
              {formMode === 'create' ? 'Nueva cuenta de envío' : 'Editar cuenta de envío'}
            </h3>
            <form onSubmit={(e) => void handleSubmit(e)}>
              <div className={styles.form}>
                <div className={styles.formRow}>
                  <div className={styles.fieldGroup}>
                    <label className={styles.fieldLabel}>Nombre remitente</label>
                    <input
                      className={styles.inputCompact}
                      value={form.from_name}
                      onChange={(e) => setForm({ ...form, from_name: e.target.value })}
                      required
                      placeholder="Ej: Universidad Nacional de Quilmes"
                    />
                  </div>
                  <div className={styles.fieldGroup}>
                    <label className={styles.fieldLabel}>Email remitente</label>
                    <input
                      className={styles.inputCompact}
                      type="email"
                      value={form.from_address}
                      onChange={(e) => setForm({ ...form, from_address: e.target.value })}
                      required
                      placeholder="Ej: no-reply@unq.edu.ar"
                    />
                  </div>
                </div>
                <div className={styles.formRow}>
                  <div className={styles.fieldGroup}>
                    <label className={styles.fieldLabel}>Host SMTP</label>
                    <input
                      className={styles.inputCompact}
                      value={form.smtp_host}
                      onChange={(e) => setForm({ ...form, smtp_host: e.target.value })}
                      required
                      placeholder="smtp.example.com"
                    />
                  </div>
                  <div className={styles.fieldGroup} style={{ minWidth: 100, maxWidth: 120 }}>
                    <label className={styles.fieldLabel}>Puerto</label>
                    <input
                      className={styles.inputCompact}
                      type="number"
                      value={form.smtp_port}
                      onChange={(e) => setForm({ ...form, smtp_port: Number(e.target.value) })}
                      required
                    />
                  </div>
                  <div className={styles.fieldGroup} style={{ minWidth: 80 }}>
                    <label className={styles.checkboxLabel}>
                      <input
                        type="checkbox"
                        checked={form.smtp_use_tls}
                        onChange={(e) => setForm({ ...form, smtp_use_tls: e.target.checked })}
                      />
                      Usar TLS
                    </label>
                  </div>
                </div>
                <div className={styles.formRow}>
                  <div className={styles.fieldGroup}>
                    <label className={styles.fieldLabel}>Usuario SMTP</label>
                    <input
                      className={styles.inputCompact}
                      value={form.smtp_user}
                      onChange={(e) => setForm({ ...form, smtp_user: e.target.value })}
                      required={formMode === 'create'}
                      placeholder="Usuario"
                    />
                  </div>
                  <div className={styles.fieldGroup}>
                    <label className={styles.fieldLabel}>
                      Contraseña SMTP
                      {formMode === 'edit' ? ' (dejá vacío para mantener la actual)' : ''}
                    </label>
                    <input
                      className={styles.inputCompact}
                      type="password"
                      value={form.smtp_password}
                      onChange={(e) => setForm({ ...form, smtp_password: e.target.value })}
                      required={formMode === 'create'}
                      placeholder={formMode === 'edit' ? '(sin cambios)' : 'Contraseña'}
                    />
                  </div>
                </div>
                <div className={styles.formRow}>
                  <label className={styles.checkboxLabel}>
                    <input
                      type="checkbox"
                      checked={form.is_default}
                      onChange={(e) => setForm({ ...form, is_default: e.target.checked })}
                    />
                    Establecer como cuenta predeterminada
                  </label>
                </div>
                {error ? <p className={styles.error}>{error}</p> : null}
                <div className={styles.formActions}>
                  <button
                    type="submit"
                    className={`${styles.btn} ${styles.btnPrimary}`}
                    disabled={saving}
                  >
                    {saving ? 'Guardando...' : formMode === 'create' ? 'Crear cuenta' : 'Guardar cambios'}
                  </button>
                  <button
                    type="button"
                    className={`${styles.btn} ${styles.btnSecondary}`}
                    onClick={closeModal}
                  >
                    Cancelar
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  )
}
