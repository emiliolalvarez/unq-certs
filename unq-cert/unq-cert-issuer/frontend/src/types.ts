export interface CertificateSummary {
  id: number
  created_at: string        // "2026-04-05T03:13:17" (sin Z — DATETIME MySQL)
  merkle_root: string | null
  merkle_root_short: string | null
  tx_hash: string | null
  tx_hash_short: string | null
  tx_explorer_url: string | null
  chain_type: string
  filename: string
  recipient_name: string
}

export interface CertificateListResponse {
  items: CertificateSummary[]
  next_cursor: number | null
  limit: number
}
