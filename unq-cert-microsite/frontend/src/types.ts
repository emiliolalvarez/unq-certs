// Certificates list
export interface CertificateSummary {
  id: number
  uid: string | null
  created_at: string
  merkle_root: string | null
  merkle_root_short: string | null
  tx_hash: string | null
  tx_hash_short: string | null
  chain_type: string
  chain_id: number | null
  filename: string
  recipient_name: string
  status: 'active' | 'revoked' | string
}

export interface CertificateListResponse {
  items: CertificateSummary[]
  next_cursor: number | null
  limit: number
  current_chain: string
  current_chain_id: number
}

export interface TransactionDetail {
  hash: string
  status: 'success' | 'failed' | 'pending' | string
  block_number: number | null
  block_hash: string | null
  confirmations: number
  timestamp: number | null
  from_address: string
  to_address: string | null
  value_wei: string
  nonce: number
  transaction_index: number | null
  input: string
  gas_limit: string
  gas_used: string | null
  gas_price: string | null
  effective_gas_price: string | null
  fee_wei: string | null
  chain: string
  chain_id: number
}

export interface CertificateFilters {
  name?: string
  dateFrom?: string   // YYYY-MM-DD
  dateTo?: string     // YYYY-MM-DD
  merkleRoot?: string
}

export const EMPTY_FILTERS: CertificateFilters = {}

// Upload / batch
export type TemplateJson = Record<string, unknown>

export interface BatchCertificateResult {
  id: string
  filename: string
  queued: boolean
}

export interface BatchResponse {
  certificates: BatchCertificateResult[]
}

// Email sending accounts
export interface SendingAccount {
  id: number
  from_name: string
  from_address: string
  smtp_host: string
  smtp_port: number
  smtp_use_tls: boolean
  smtp_user: string
  smtp_password_set: boolean
  is_default: boolean
}

export interface SendingAccountCreate {
  from_name: string
  from_address: string
  smtp_host: string
  smtp_port: number
  smtp_use_tls?: boolean
  smtp_user: string
  smtp_password: string
  is_default?: boolean
}

export interface SendingAccountUpdate {
  from_name?: string
  from_address?: string
  smtp_host?: string
  smtp_port?: number
  smtp_use_tls?: boolean
  smtp_user?: string
  smtp_password?: string | null
  is_default?: boolean
}
