import type { CertificateListResponse, CertificateFilters, TransactionDetail } from '../types'

const BASE = '/v1/microsite'

export async function fetchCertificates(
  limit: number,
  cursor: number | null,
  filters?: CertificateFilters,
): Promise<CertificateListResponse> {
  const params = new URLSearchParams({ limit: String(limit) })
  if (cursor !== null) params.set('cursor', String(cursor))
  if (filters?.name) params.set('name', filters.name)
  if (filters?.dateFrom) params.set('date_from', filters.dateFrom)
  if (filters?.dateTo) params.set('date_to', filters.dateTo)
  if (filters?.merkleRoot) params.set('merkle_root', filters.merkleRoot)
  const res = await fetch(`${BASE}/certificates?${params}`)
  if (!res.ok) throw new Error(`Error ${res.status}: ${res.statusText}`)
  return res.json() as Promise<CertificateListResponse>
}

export async function fetchVerifyUrl(id: number): Promise<string> {
  const res = await fetch(`${BASE}/certificates/${id}/verify-url`)
  if (!res.ok) throw new Error(`Error ${res.status}`)
  const data = await res.json() as { url: string }
  return data.url
}

export async function sendCertificateEmail(id: number, email: string, sendingAccountId?: number): Promise<void> {
  const body: Record<string, unknown> = { email }
  if (sendingAccountId !== undefined) {
    body.sending_account_id = sendingAccountId
  }
  const res = await fetch(`${BASE}/certificates/${id}/send-email`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => null) as { detail?: string } | null
    throw new Error(typeof data?.detail === 'string' ? data.detail : `Error ${res.status}`)
  }
}

export async function revokeCertificate(id: number, reason?: string): Promise<void> {
  const res = await fetch(`/v1/certificates/${id}/revoke`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason: reason ?? null }),
  })
  if (!res.ok) throw new Error(`Error ${res.status}`)
}

export async function fetchTransactionDetail(txHash: string): Promise<TransactionDetail> {
  const res = await fetch(`${BASE}/transactions/${encodeURIComponent(txHash)}`)
  if (!res.ok) throw new Error(`Error ${res.status}: ${res.statusText}`)
  return res.json() as Promise<TransactionDetail>
}


