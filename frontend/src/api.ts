// The only module that knows API URLs. Types mirror backend/app/schemas.py.

export const STATUSES = ['PENDING', 'PACKED', 'SHIPPED', 'DELIVERED', 'CANCELLED'] as const
export type ParcelStatus = (typeof STATUSES)[number]

export interface Parcel {
  id: number
  tracking_number: string
  sender_name: string
  receiver_name: string
  destination: string
  status: ParcelStatus
  created_at: string
  updated_at: string
  allowed_next_statuses: ParcelStatus[]
}

export interface ParcelPage {
  items: Parcel[]
  total: number
}

export type NewParcel = Pick<
  Parcel,
  'tracking_number' | 'sender_name' | 'receiver_name' | 'destination'
>

interface ValidationIssue {
  loc: (string | number)[]
  msg: string
}

// FastAPI sends `detail` as a string for our own errors and as a list for 422s.
function errorMessage(status: number, body: { detail?: string | ValidationIssue[] } | null) {
  const detail = body?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((issue) => `${issue.loc.at(-1)}: ${issue.msg}`).join('; ')
  }
  return `Request failed (${status})`
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json' },
  })
  const body = await response.json().catch(() => null)
  if (!response.ok) throw new Error(errorMessage(response.status, body))
  return body as T
}

export function listParcels(status: ParcelStatus | '', page: number, pageSize: number) {
  const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
  if (status) params.set('status', status)
  return request<ParcelPage>(`/parcels?${params}`)
}

export function createParcel(parcel: NewParcel) {
  return request<Parcel>('/parcels', { method: 'POST', body: JSON.stringify(parcel) })
}

export function updateStatus(id: number, status: ParcelStatus) {
  return request<Parcel>(`/parcels/${id}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  })
}
