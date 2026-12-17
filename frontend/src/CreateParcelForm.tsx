import { useState, type FormEvent } from 'react'
import { createParcel, type NewParcel, type Parcel } from './api'

// maxLength values match backend/app/schemas.py.
const FIELDS = [
  { name: 'tracking_number', label: 'Tracking number', maxLength: 50 },
  { name: 'sender_name', label: 'Sender', maxLength: 100 },
  { name: 'receiver_name', label: 'Receiver', maxLength: 100 },
  { name: 'destination', label: 'Destination', maxLength: 255 },
] as const

interface Props {
  onCreated: (parcel: Parcel) => void
  onError: (message: string) => void
}

export function CreateParcelForm({ onCreated, onError }: Props) {
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const parcel = Object.fromEntries(new FormData(form)) as NewParcel
    setSaving(true)
    try {
      onCreated(await createParcel(parcel))
      form.reset()
    } catch (error) {
      onError((error as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="create-form" onSubmit={handleSubmit}>
      {FIELDS.map((field) => (
        <label key={field.name}>
          {field.label}
          {/* The browser blocks empty or whitespace-only input; the API checks again. */}
          <input
            name={field.name}
            required
            maxLength={field.maxLength}
            pattern=".*\S.*"
            title="Cannot be blank"
          />
        </label>
      ))}
      <button type="submit" className="primary" disabled={saving}>
        {saving ? 'Saving…' : 'Create parcel'}
      </button>
    </form>
  )
}
