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

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json' },
  })
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    // Our 404/409s carry a readable `detail` string. 422 lists are blocked earlier
    // by the form's own validation, and anything else gets the generic message.
    const detail = body?.detail
    throw new Error(typeof detail === 'string' ? detail : `Request failed (${response.status})`)
  }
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
