import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function RepoConnect({ onConnected, refreshKey }) {
  const [tab, setTab] = useState('list') // 'list' | 'url'
  const [repos, setRepos] = useState([])
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [connecting, setConnecting] = useState(null)
  const [error, setError] = useState('')

  const [query, setQuery] = useState('')
  const [hasNext, setHasNext] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    setLoading(true)
    setError('')
    const params = new URLSearchParams({ page, search: query })
    api('/repos/available?' + params, { signal })
      .then(data => {
        if (signal.aborted) return
        setRepos(data.repos)
        setHasNext(data.has_next)
      })
      .catch(err => {
        if (signal.aborted) return
        setRepos([])
        setHasNext(false)
        setError(err.message)
      })
      .finally(() => { if (!signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [page, query, refreshKey])

  function filterPage(event) {
    event.preventDefault()
    setPage(1)
    setQuery(search.trim())
  }

  const connect = async (payload) => {
    setError('')
    if (connecting) return
    setConnecting(payload.full_name || payload.url)
    try {
      const data = await api('/repos/connect', {
        method: 'POST',
        body: JSON.stringify(payload),
      })
      setUrl('')
      setRepos(rs => rs.map(r => r.full_name === data.repo.full_name ? { ...r, connected: true } : r))
      onConnected && onConnected(data.repo)
    } catch (err) {
      setError(err.message)
    } finally {
      setConnecting(null)
    }
  }

  return (
    <div className="repo-connect">
      <div className="row">
        <button className={`btn toggle ${tab === 'list' ? 'active' : ''}`} onClick={() => setTab('list')}>
          My repositories
        </button>
        <button className={`btn toggle ${tab === 'url' ? 'active' : ''}`} onClick={() => setTab('url')}>
          Paste a URL
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {tab === 'list' && (
        <div className="repo-picker">
          <form className="input-group" onSubmit={filterPage}>
            <input
              aria-label="Filter repositories on each page"
              placeholder="Filter each page…"
              maxLength={100}
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
            <button className="input-action" type="submit">Filter</button>
          </form>

          {loading ? (
            <p className="muted-text">Loading repositories…</p>
          ) : (
            <ul className="repo-options">
              {repos.map(r => (
                <li key={r.full_name} className="repo-option">
                  <div className="repo-option-info">
                    <span className="repo-option-name">{r.full_name}</span>
                    <span className="repo-option-meta">
                      {r.private ? '🔒 private' : 'public'}{r.language ? ` · ${r.language}` : ''}
                    </span>
                  </div>
                  {r.connected ? (
                    <span className="badge badge-synced">Connected</span>
                  ) : (
                    <button
                      className="btn secondary btn-small"
                      disabled={Boolean(connecting)}
                      onClick={() => connect({ full_name: r.full_name })}
                    >
                      {connecting === r.full_name ? 'Connecting…' : 'Connect'}
                    </button>
                  )}
                </li>
              ))}
              {!error && repos.length === 0 && <p className="muted-text">No matches on this page.</p>}
            </ul>
          )}

          <div className="row">
            <button className="btn toggle" disabled={page === 1 || loading}
              onClick={() => setPage(page - 1)}>← Prev</button>
            <span className="muted-text">Page {page}</span>
            <button className="btn toggle" disabled={loading || !hasNext}
              onClick={() => setPage(page + 1)}>Next →</button>
          </div>
        </div>
      )}

      {tab === 'url' && (
        <div className="input-group" style={{ marginTop: 16 }}>
          <input
            placeholder="https://github.com/owner/repo or owner/repo"
            value={url}
            onChange={e => setUrl(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && url.trim() && connect({ url })}
          />
          <button
            className="input-action"
            disabled={!url.trim() || Boolean(connecting)}
            onClick={() => connect({ url })}
          >
            {connecting === url ? 'Connecting…' : 'Connect'}
          </button>
        </div>
      )}
    </div>
  )
}
