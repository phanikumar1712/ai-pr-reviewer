import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function PullRequestList({ repo, onReviewStart }) {
  const [pulls, setPulls] = useState(null)
  const [error, setError] = useState('')
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    setPulls(null)
    setError('')
    api(`/repos/${repo.id}/pulls?state=open&page=${page}`, { signal })
      .then(data => {
        if (signal.aborted) return
        setPulls(data.pulls)
        setHasNext(data.has_next)
      })
      .catch(err => { if (!signal.aborted) setError(err.message) })
    return () => controller.abort()
  }, [repo.id, page, retry])

  if (error) return <div className="error-banner" role="alert">
    {error} <button className="btn secondary btn-small" onClick={() => setRetry(n => n + 1)}>Retry</button>
  </div>
  if (pulls === null) return <p className="muted-text">Loading pull requests…</p>


  return (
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
                {pr.draft && <span className="badge badge-pending">draft</span>}{' '}
                {pr.head} → {pr.base} · by {pr.user}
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
  )
}
