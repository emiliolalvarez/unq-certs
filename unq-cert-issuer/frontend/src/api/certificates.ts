import type { CertificateListResponse } from '../types'

const BASE = '/v1/microsite'

export async function fetchCertificates(
  limit: number,
  cursor: number | null,
): Promise<CertificateListResponse> {
  const params = new URLSearchParams({ limit: String(limit) })
  if (cursor !== null) params.set('cursor', String(cursor))
  const res = await fetch(`${BASE}/certificates?${params}`)
  if (!res.ok) throw new Error(`Error ${res.status}: ${res.statusText}`)
  return res.json() as Promise<CertificateListResponse>
}
