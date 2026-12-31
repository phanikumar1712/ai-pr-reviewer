import HistoryFilters from './HistoryFilters'
import Pagination from './Pagination'
import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function ReviewHistory({ onOpen, filters, onChange }) {
  const { page, q, ...options } = filters
  const params = new URLSearchParams({ page })
  if (q?.trim()) params.set('q', q.trim())
  for (const [key, value] of Object.entries(options)) if (value) params.set(key, value)
  const filtered = params.size > 1
  const query = params.toString()
  const [version, refresh] = useState(0)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    setData(null)
    setError('')
    const timer = setTimeout(
      () => {
        api('/reviews?' + query, { signal })
          .then((result) => {
            if (signal.aborted) return
            if (!result.reviews.length && page > 1) onChange((previous) => ({ ...previous, page: page - 1 }))
            else setData(result)
          })
          .catch((err) => {
            if (!signal.aborted) setError(err.message)
          })
      },
      q?.trim() ? 250 : 0,
    )
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [page, version, query, onChange, q])

  async function select(id, remove = false) {
    if (remove && !window.confirm('Delete this saved report? This cannot be undone.')) return
    setBusy(true)
    setError('')
    try {
      if (remove) {
        await api('/reviews/' + id, { method: 'DELETE' })
        refresh((n) => n + 1)
      } else {
        onOpen(await api('/reviews/' + id))
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section id="history" aria-label="Review history">
      <div className="row">
        <h2>Review history</h2>
        <button className="btn secondary btn-small" disabled={busy} onClick={() => refresh((n) => n + 1)}>
          Refresh history
        </button>
      </div>
      <HistoryFilters filters={filters} onChange={onChange} />
      {error && <p role="alert">{error}</p>}
      {!data && !error && <p role="status">Loading history…</p>}
      {data?.reviews.length === 0 && (
        <p>{filtered ? 'No reviews match your filters.' : 'Your signed-in reviews will appear here.'}</p>
      )}
      <ul className="repo-list">
        {data?.reviews.map((row) => (
          <li key={row.id} className="history-item panel">
            <div className="row">
              <strong className="history-name">
                {row.repo} #{row.number}
              </strong>
              <span className="muted-text">
                {row.issue_count} {row.issue_count === 1 ? 'finding' : 'findings'} · {row.source}
                {row.baseline_sha && ' · incremental'}
                {!row.complete && ' · partial'}
              </span>
            </div>
            <time dateTime={row.created_at}>{new Date(row.created_at).toLocaleString()}</time>
            <div className="row">
              <button className="btn secondary btn-small" disabled={busy} onClick={() => select(row.id)}>
                Open report
              </button>
              <button
                className="btn secondary btn-small destructive"
                disabled={busy}
                onClick={() => select(row.id, true)}
              >
                Delete report
              </button>
            </div>
          </li>
        ))}
      </ul>
      <Pagination
        label="History pages"
        page={page}
        hasNext={data?.has_next}
        disabled={busy || !data}
        onPage={(page) => onChange({ ...filters, page })}
      />
    </section>
  )
}
