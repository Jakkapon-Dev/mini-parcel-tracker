import { useEffect, useState } from 'react'
import {
  STATUSES,
  listParcels,
  updateStatus,
  type Parcel,
  type ParcelPage,
  type ParcelStatus,
} from './api'
import { CreateParcelForm } from './CreateParcelForm'
import { ParcelTable } from './ParcelTable'

const PAGE_SIZE = 10
const TOAST_MS = 4000

type StatusFilter = ParcelStatus | ''
type Toast = { kind: 'success' | 'error'; text: string }

// Each result is tagged with the query it answers, so "loading" just means
// the result we hold belongs to another query. Responses for a query the user
// has already left are dropped.
function useParcels(status: StatusFilter, page: number, reloadKey: number) {
  const query = `${status}|${page}|${reloadKey}`
  const [result, setResult] = useState<{ query: string; data?: ParcelPage; error?: string }>()

  useEffect(() => {
    let current = true
    listParcels(status, page, PAGE_SIZE)
      .then((data) => current && setResult({ query, data }))
      .catch((error: Error) => current && setResult({ query, error: error.message }))
    return () => {
      current = false
    }
  }, [query, status, page])

  const loading = result?.query !== query
  return { data: result?.data, error: loading ? undefined : result?.error, loading }
}

export default function App() {
  const [status, setStatus] = useState<StatusFilter>('')
  const [page, setPage] = useState(1)
  const [reloadKey, setReloadKey] = useState(0)
  const { data, error, loading } = useParcels(status, page, reloadKey)
  const [toast, setToast] = useState<Toast | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), TOAST_MS)
    return () => clearTimeout(timer)
  }, [toast])

  const reload = () => setReloadKey((key) => key + 1)
  const totalPages = Math.max(1, Math.ceil((data?.total ?? 0) / PAGE_SIZE))

  function changeFilter(value: StatusFilter) {
    setStatus(value)
    setPage(1)
  }

  function handleCreated(parcel: Parcel) {
    setToast({ kind: 'success', text: `Created parcel ${parcel.tracking_number}` })
    // Newest first, so the new parcel tops the unfiltered first page.
    changeFilter('')
    reload()
  }

  async function changeStatus(parcel: Parcel, next: ParcelStatus) {
    const cancelling = next === 'CANCELLED'
    if (cancelling && !window.confirm(`Cancel parcel ${parcel.tracking_number}? This is final.`)) {
      return
    }
    setBusyId(parcel.id)
    try {
      await updateStatus(parcel.id, next)
      setToast({ kind: 'success', text: `${parcel.tracking_number} is now ${next}` })
    } catch (error) {
      setToast({ kind: 'error', text: (error as Error).message })
    } finally {
      setBusyId(null)
      reload() // also after a 409: the row was probably stale, show the real status
    }
  }

  return (
    <main>
      <h1>Parcel Tracker</h1>

      <section className="card">
        <h2>New parcel</h2>
        <CreateParcelForm
          onCreated={handleCreated}
          onError={(text) => setToast({ kind: 'error', text })}
        />
      </section>

      <section className="card">
        <header className="toolbar">
          <h2>Parcels {loading && <small>Loading…</small>}</h2>
          <label>
            Status{' '}
            <select value={status} onChange={(e) => changeFilter(e.target.value as StatusFilter)}>
              <option value="">All</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
        </header>

        {error ? (
          <p className="error">
            Could not load parcels: {error} <button onClick={reload}>Retry</button>
          </p>
        ) : (
          data && (
            <div className={loading ? 'dimmed' : undefined}>
              <ParcelTable parcels={data.items} busyId={busyId} onChangeStatus={changeStatus} />
            </div>
          )
        )}

        <nav className="pagination">
          <button disabled={page <= 1 || loading} onClick={() => setPage(page - 1)}>
            Previous
          </button>
          <span>
            Page {page} of {totalPages} · {data?.total ?? 0} parcels
          </span>
          <button disabled={page >= totalPages || loading} onClick={() => setPage(page + 1)}>
            Next
          </button>
        </nav>
      </section>

      {toast && (
        <div className={`toast ${toast.kind}`} role={toast.kind === 'error' ? 'alert' : 'status'}>
          {toast.text}
        </div>
      )}
    </main>
  )
}
