export interface EmailSettings {
  smtp_user: string | null
  smtp_password_set: boolean
}

export async function getEmailSettings(): Promise<EmailSettings> {
  const res = await fetch('/v1/email/settings')
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<EmailSettings>
}

export async function updateEmailSettings(input: { smtp_user: string; smtp_password: string }): Promise<EmailSettings> {
  const res = await fetch('/v1/email/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<EmailSettings>
}

export async function sendEmail(input: { to: string; subject: string; body: string; attachments?: Array<{ filename: string; content_base64: string }> }): Promise<{ status: string; sent_to: string }> {
  const res = await fetch('/v1/email/send', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => null) as { detail?: string } | null
    throw new Error(typeof data?.detail === 'string' ? data.detail : `Error ${res.status}`)
  }
  return res.json() as Promise<{ status: string; sent_to: string }>
}
