import { useEffect, useState } from 'react'
import { STATUSES, listParcels, type ParcelPage, type ParcelStatus } from './api'
import { ParcelTable } from './ParcelTable'

const PAGE_SIZE = 10

type StatusFilter = ParcelStatus | ''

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

  const reload = () => setReloadKey((key) => key + 1)
  const totalPages = Math.max(1, Math.ceil((data?.total ?? 0) / PAGE_SIZE))

  function changeFilter(value: StatusFilter) {
    setStatus(value)
    setPage(1)
  }

  return (
    <main>
      <h1>Parcel Tracker</h1>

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
              <ParcelTable parcels={data.items} />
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
    </main>
  )
}
