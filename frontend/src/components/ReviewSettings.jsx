import AgentModels from './AgentModels'
import React, { useState } from 'react'
import { api } from '../api'

export default function ReviewSettings({ repoId }) {
  const [config, setConfig] = useState(null)
  const [draft, setDraft] = useState(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function request(method) {
    if (busy) return
    if (method === 'DELETE' && !window.confirm('Reset rules and model choices for this repository?')) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const result = await api('/repos/' + repoId + '/settings', {
        method,
        body: method === 'PUT' ? JSON.stringify(draft) : undefined,
      })
      setConfig(result)
      setDraft(result.preferences)
      if (method === 'PUT') setMessage('Review settings saved.')
      if (method === 'DELETE') setMessage('Default settings restored.')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  function edit(changes) {
    setDraft({ ...draft, ...changes })
    setMessage('Unsaved changes')
  }

  return (
    <details className="review-settings" onToggle={event => {
      if (event.currentTarget.open && !config) request('GET')
    }}>
      <summary>Review settings</summary>
      {busy && !draft && <p role="status">Loading review settings…</p>}
      {error && <p role="alert">{error}</p>}
      {!draft && error && <button className="btn secondary btn-small" onClick={() => request('GET')}>Retry</button>}
      {draft && (
        <form onSubmit={event => { event.preventDefault(); request('PUT') }}>
          <label>
            Repository rules
            <textarea value={draft.rules} disabled={busy} rows={4} maxLength={2000}
              placeholder="Require tests for new API endpoints."
              onChange={event => edit({ rules: event.target.value })} />
          </label>
          <small>{draft.rules.length} / 2000 · Sent to each specialist. Keep secrets out of these rules.</small>
          <AgentModels config={config} models={draft.models} disabled={busy}
            onChange={models => edit({ models })} />
          <div className="row">
            <button className="btn primary btn-small" disabled={busy}>Save settings</button>
            <button className="btn secondary btn-small" type="button" disabled={busy}
              onClick={() => request('DELETE')}>Reset defaults</button>
            <span role="status">{message}</span>
          </div>
        </form>
      )}
    </details>
  )
}
