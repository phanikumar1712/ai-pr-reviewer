import ReviewSettings from './ReviewSettings'
import ReviewAutomation from './ReviewAutomation'
import React, { useEffect, useState } from 'react'
import { api } from '../api'
import PullRequestList from './PullRequestList'

const STATUS_META = {
  pending: { label: 'Queued', cls: 'badge-pending' },
  syncing: { label: 'Syncing…', cls: 'badge-syncing' },
  synced: { label: 'Synced', cls: 'badge-synced' },
  failed: { label: 'Sync failed', cls: 'badge-failed' },
}

export default function RepoList({ refreshKey, onReviewStart, onDisconnected }) {
  const [repos, setRepos] = useState([])
  const [loading, setLoading] = useState(true)
  const [expandedId, setExpandedId] = useState(null)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    let timer
    async function refresh() {
      try {
        const data = await api('/repos', { signal })
        if (signal.aborted) return
        setError('')
        setRepos(data.repos)
        if (data.repos.some(repo => ['pending', 'syncing'].includes(repo.sync_status))) {
          timer = setTimeout(refresh, 2000)
        }
      } catch (err) {
        if (!signal.aborted) setError(err.message)
      } finally {
        if (!signal.aborted) setLoading(false)
      }
    }
    refresh()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [refreshKey, retry])

  const disconnect = async (id) => {
    if (!window.confirm('Disconnect this repository?')) return
    try {
      await api(`/repos/${id}`, { method: 'DELETE' })
      setRepos(rs => rs.filter(r => r.id !== id))
      onDisconnected()
      if (expandedId === id) setExpandedId(null)
    } catch (err) {
      alert('Failed to disconnect: ' + err.message)
    }
  }

  if (loading) return <p className="muted-text">Loading connected repositories…</p>
  if (error) return (
    <div role="alert" className="error-banner">
      Could not load repositories. {error}
      <button className="btn secondary btn-small" onClick={() => setRetry(n => n + 1)}>Retry</button>
    </div>
  )
  if (repos.length === 0) return <p className="muted-text">No repositories connected yet. Connect one above to get started.</p>

  return (
    <ul className="repo-list">
      {repos.map(repo => {
        const meta = STATUS_META[repo.sync_status] || STATUS_META.pending
        const expanded = expandedId === repo.id
        return (
          <li key={repo.id} className={`repo-card glass-card ${expanded ? 'repo-card-expanded' : ''}`}>
            <button type="button" aria-expanded={expanded}
              className="repo-card-main repo-card-clickable"
              onClick={() => setExpandedId(expanded ? null : repo.id)}
            >
              <span className="repo-card-name">
                <span className="repo-card-chevron">{expanded ? '▾' : '▸'}</span> {repo.full_name}
              </span>
              <span className={`badge ${meta.cls}`}>{meta.label}</span>
            </button>
            <div className="repo-card-meta">
              {repo.language && <span>{repo.language}</span>}
              <span>⭐ {repo.stars}</span>
              {repo.sync_status === 'synced' && <span>{repo.open_prs} open PR{repo.open_prs === 1 ? '' : 's'}</span>}
              {repo.private && <span>🔒 private</span>}
            </div>
            {repo.description && <p className="repo-card-desc">{repo.description}</p>}

            {expanded && (
              <div className="repo-card-pulls">
                <h4 className="pr-list-title">Pull requests</h4>
                <PullRequestList repo={repo} onReviewStart={onReviewStart} />
                <ReviewSettings repoId={repo.id} />
                <ReviewAutomation repoId={repo.id} />
              </div>
            )}

            <div className="row">
              <a className="btn secondary btn-small" href={repo.html_url} target="_blank" rel="noreferrer">
                View on GitHub
              </a>
              <button className="btn secondary btn-small" onClick={() => disconnect(repo.id)}>Disconnect</button>
            </div>
          </li>
        )
      })}
    </ul>
  )
}
