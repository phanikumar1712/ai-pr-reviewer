import Pagination from './Pagination'
import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function ReviewHistory({ onOpen }) {
  const [page, setPage] = useState(1)
  const [version, refresh] = useState(0)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    setData(null)
    setError('')
    api('/reviews?page=' + page, { signal })
      .then((result) => {
        if (signal.aborted) return
        if (!result.reviews.length && page > 1) setPage(page - 1)
        else setData(result)
      })
      .catch((err) => {
        if (!signal.aborted) setError(err.message)
      })
    return () => controller.abort()
  }, [page, version])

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
      {error && <p role="alert">{error}</p>}
      {!data && !error && <p role="status">Loading history…</p>}
      {data?.reviews.length === 0 && <p>Your signed-in reviews will appear here.</p>}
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
        onPage={setPage}
      />
    </section>
  )
}
