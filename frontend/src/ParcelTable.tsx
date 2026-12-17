import type { Parcel, ParcelStatus } from './api'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

interface Props {
  parcels: Parcel[]
  busyId: number | null
  onChangeStatus: (parcel: Parcel, status: ParcelStatus) => void
}

export function ParcelTable({ parcels, busyId, onChangeStatus }: Props) {
  if (parcels.length === 0) return <p className="empty">No parcels found.</p>

  return (
    <table>
      <thead>
        <tr>
          <th>Tracking no.</th>
          <th>Sender</th>
          <th>Receiver</th>
          <th>Destination</th>
          <th>Status</th>
          <th>Updated</th>
          <th>Change status</th>
        </tr>
      </thead>
      <tbody>
        {parcels.map((parcel) => (
          <tr key={parcel.id}>
            <td className="mono">{parcel.tracking_number}</td>
            <td>{parcel.sender_name}</td>
            <td>{parcel.receiver_name}</td>
            <td>{parcel.destination}</td>
            <td>
              <span className={`badge ${parcel.status.toLowerCase()}`}>{parcel.status}</span>
            </td>
            <td>{dateFormat.format(new Date(parcel.updated_at))}</td>
            <td className="actions">
              {/* The server decides which moves are allowed; a final status has none. */}
              {parcel.allowed_next_statuses.length === 0
                ? '—'
                : parcel.allowed_next_statuses.map((next) => (
                    <button
                      key={next}
                      className={next === 'CANCELLED' ? 'danger' : undefined}
                      disabled={busyId === parcel.id}
                      onClick={() => onChangeStatus(parcel, next)}
                    >
                      {next === 'CANCELLED' ? 'Cancel' : `→ ${next}`}
                    </button>
                  ))}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
