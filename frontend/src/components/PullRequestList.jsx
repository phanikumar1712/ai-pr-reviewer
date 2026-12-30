import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function PullRequestList({ repo, onReviewStart }) {
  const [pulls, setPulls] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let cancelled = false
    setPulls(null)
    setError('')
    api(`/repos/${repo.id}/pulls?state=open`)
      .then(data => { if (!cancelled) setPulls(data.pulls) })
      .catch(err => { if (!cancelled) setError(err.message) })
    return () => { cancelled = true }
  }, [repo.id])

  if (error) return <div className="error-banner">{error}</div>
  if (pulls === null) return <p className="muted-text">Loading pull requests…</p>
  if (pulls.length === 0) return <p className="muted-text">No open pull requests in this repository.</p>

  return (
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
  )
}
