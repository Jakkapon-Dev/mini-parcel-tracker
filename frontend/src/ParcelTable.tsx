import type { Parcel } from './api'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

export function ParcelTable({ parcels }: { parcels: Parcel[] }) {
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
          </tr>
        ))}
      </tbody>
    </table>
  )
}
