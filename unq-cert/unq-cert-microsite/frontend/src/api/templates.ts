import type { TemplateJson } from '../types'

export async function fetchTemplateList(): Promise<string[]> {
  const res = await fetch('/v1/templates')
  if (!res.ok) throw new Error(`Error ${res.status}`)
  const data = (await res.json()) as { templates: string[] }
  return data.templates
}

export async function fetchTemplate(name: string): Promise<TemplateJson> {
  const res = await fetch(`/v1/templates/${encodeURIComponent(name)}`)
  if (!res.ok) throw new Error(`Error ${res.status}`)
  return res.json() as Promise<TemplateJson>
}
