import type { Case, InvestigationResult, Transaction } from '../types'

const BASE = '/api'

async function req<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export const api = {
  cases: {
    list: (params?: { status?: string; risk_level?: string }) => {
      const q = params ? '?' + new URLSearchParams(params as Record<string, string>).toString() : ''
      return req<Case[]>(`/cases${q}`)
    },
    get: (id: string) => req<Case>(`/cases/${id}`),
    create: (data: Partial<Case>) => req<Case>('/cases/', { method: 'POST', body: JSON.stringify(data) }),
    updateStatus: (id: string, status: string) =>
      req<{ case_id: string; status: string }>(`/cases/${id}/status?status=${status}`, { method: 'PATCH' }),
    transactions: (id: string) => req<Transaction[]>(`/cases/${id}/transactions`),
  },

  investigations: {
    start: (case_id: string) =>
      req<InvestigationResult>('/investigations/', {
        method: 'POST',
        body: JSON.stringify({ case_id }),
      }),
    get: (id: string) => req<InvestigationResult>(`/investigations/${id}`),
    listForCase: (case_id: string) => req<InvestigationResult[]>(`/investigations/case/${case_id}`),
    streamUrl: (case_id: string) => `${BASE}/investigations/stream/${case_id}`,
  },

  reports: {
    sarNarrative: (investigation_id: string) =>
      fetch(`${BASE}/reports/${investigation_id}/sar-narrative`).then(r => r.text()),
    summary: (investigation_id: string) =>
      req<Record<string, unknown>>(`/reports/${investigation_id}/summary`),
  },

  agents: {
    list: () => req<Array<{ id: string; name: string; description: string }>>('/agents/'),
  },
}
