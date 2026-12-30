import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function PullRequestList({ repo, onReviewStart }) {
  const [pulls, setPulls] = useState(null)
  const [error, setError] = useState('')
  const [state, setState] = useState('open')
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    setPulls(null)
    setError('')
    api(`/repos/${repo.id}/pulls?state=${state}&page=${page}`, { signal })
      .then(data => {
        if (signal.aborted) return
        setPulls(data.pulls)
        setHasNext(data.has_next)
      })
      .catch(err => { if (!signal.aborted) setError(err.message) })
    return () => controller.abort()
  }, [repo.id, page, state, retry])

  return (
    <>
      <div className="row" role="group" aria-label="Pull request status">
        {['open', 'closed', 'all'].map(value => (
          <button key={value} aria-pressed={state === value}
            className={state === value ? 'btn toggle active' : 'btn toggle'}
            onClick={() => { setPage(1); setState(value) }}>
            {value[0].toUpperCase() + value.slice(1)}
          </button>
        ))}
      </div>
      {error ? (
        <div className="error-banner" role="alert">
          {error} <button className="btn secondary btn-small" onClick={() => setRetry(n => n + 1)}>Retry</button>
        </div>
      ) : pulls === null ? <p role="status">Loading pull requests…</p> : (
        <>
          {pulls.length === 0 && <p className="muted-text">No pull requests on this page.</p>}
          <ul className="pr-list">
            {pulls.map(pr => (
              <li key={pr.number} className="pr-item">
                <div className="pr-item-main">
                  {pr.user_avatar && <img className="pr-avatar" src={pr.user_avatar} alt={pr.user} />}
                  <div className="pr-item-info">
                    <a className="pr-title" href={pr.html_url} target="_blank" rel="noreferrer">
                      #{pr.number} {pr.title}
                    </a>
                    <span className="pr-meta">
                      {pr.state === 'closed' && <span className="badge">Closed </span>}
                {pr.draft && <span className="badge badge-pending">draft</span>}{' '}
                      {pr.head} → {pr.base} · by {pr.user || 'deleted user'}
                    </span>
                  </div>
                  <button
                    className="btn primary btn-small"
                    onClick={() => onReviewStart(repo.full_name, pr.number)}
                  >
                    AI Review
                  </button>
                </div>
              </li>
            ))}
          </ul>
          {(page > 1 || hasNext) && (
            <nav className="row" aria-label="Pull request pages">
              <button className="btn toggle" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
              <span>Page {page}</span>
              <button className="btn toggle" disabled={!hasNext} onClick={() => setPage(page + 1)}>Next</button>
            </nav>
          )}
        </>
      )}
    </>
  )
}
