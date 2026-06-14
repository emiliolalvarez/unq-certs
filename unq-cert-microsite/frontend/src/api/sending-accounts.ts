import type { SendingAccount, SendingAccountCreate, SendingAccountUpdate } from '../types'

const BASE = '/v1/email/sending-accounts'

export async function listSendingAccounts(): Promise<SendingAccount[]> {
  const res = await fetch(BASE)
  if (!res.ok) throw new Error(`Error ${res.status}`)
  return res.json() as Promise<SendingAccount[]>
}

export async function getSendingAccount(id: number): Promise<SendingAccount> {
  const res = await fetch(`${BASE}/${id}`)
  if (!res.ok) throw new Error(`Error ${res.status}`)
  return res.json() as Promise<SendingAccount>
}

export async function createSendingAccount(data: SendingAccountCreate): Promise<SendingAccount> {
  const res = await fetch(BASE, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => null) as { detail?: string } | null
    throw new Error(typeof err?.detail === 'string' ? err.detail : `Error ${res.status}`)
  }
  return res.json() as Promise<SendingAccount>
}

export async function updateSendingAccount(id: number, data: SendingAccountUpdate): Promise<SendingAccount> {
  const res = await fetch(`${BASE}/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => null) as { detail?: string } | null
    throw new Error(typeof err?.detail === 'string' ? err.detail : `Error ${res.status}`)
  }
  return res.json() as Promise<SendingAccount>
}

export async function deleteSendingAccount(id: number): Promise<void> {
  const res = await fetch(`${BASE}/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Error ${res.status}`)
}

export async function setDefaultSendingAccount(id: number): Promise<SendingAccount> {
  const res = await fetch(`${BASE}/${id}/default`, { method: 'POST' })
  if (!res.ok) throw new Error(`Error ${res.status}`)
  return res.json() as Promise<SendingAccount>
}
