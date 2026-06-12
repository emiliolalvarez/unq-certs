export interface AuthUser {
  id: number
  username: string
  is_admin: boolean
  created_at: string
}

export async function fetchMe(): Promise<AuthUser> {
  const res = await fetch('/v1/auth/me')
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<AuthUser>
}

export async function login(username: string, password: string): Promise<void> {
  const res = await fetch('/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!res.ok) {
    throw new Error('Invalid credentials')
  }
}

export async function logout(): Promise<void> {
  const res = await fetch('/v1/auth/logout', { method: 'POST' })
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
}

export async function listUsers(): Promise<AuthUser[]> {
  const res = await fetch('/v1/auth/users')
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<AuthUser[]>
}

export async function createUser(input: { username: string; password: string; is_admin: boolean }): Promise<AuthUser> {
  const res = await fetch('/v1/auth/users', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
  if (!res.ok) {
    const message = res.status === 409 ? 'Username already exists' : `Error ${res.status}`
    throw new Error(message)
  }
  return res.json() as Promise<AuthUser>
}

export async function deleteUser(id: number): Promise<void> {
  const res = await fetch(`/v1/auth/users/${id}`, { method: 'DELETE' })
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
}

export async function updateUserPassword(id: number, password: string): Promise<void> {
  const res = await fetch(`/v1/auth/users/${id}/password`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ password }),
  })
  if (!res.ok) {
    if (res.status === 400) {
      throw new Error('New password must be different')
    }
    if (res.status === 404) {
      throw new Error('User not found')
    }
    throw new Error(`Error ${res.status}`)
  }
}

export interface EmailSettings {
  from_address: string | null
  from_name: string | null
}

export async function getEmailSettings(): Promise<EmailSettings> {
  const res = await fetch('/v1/auth/settings/email')
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<EmailSettings>
}

export async function updateEmailSettings(input: { from_address: string; from_name: string }): Promise<EmailSettings> {
  const res = await fetch('/v1/auth/settings/email', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<EmailSettings>
}
