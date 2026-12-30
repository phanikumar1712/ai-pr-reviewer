import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function ReviewAutomation({ repoId }) {
  const [config, setConfig] = useState(null)
  const [revealed, setRevealed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const path = '/repos/' + repoId + '/automation'

  async function update(method, signal) {
    if (
      method === 'GET' &&
      !signal &&
      config?.secret &&
      !window.confirm('Refresh and hide this one-time secret?')
    )
      return
    setRevealed(false)
    setBusy(true)
    setError('')
    try {
      const result = await api(path, { method, signal })
      if (!signal?.aborted) setConfig(result)
    } catch (err) {
      if (!signal?.aborted) setError(err.message)
    } finally {
      if (!signal?.aborted) setBusy(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    update('GET', controller.signal)
    return () => controller.abort()
  }, [path])

  return (
    <details
      className="automation"
      onToggle={(event) => {
        if (!event.currentTarget.open) setRevealed(false)
      }}
    >
      <summary>Automatic reviews {config && (config.enabled ? '· Enabled' : '· Off')}</summary>
      <p>
        New and updated non-draft PRs send code to the configured AI provider. Reports appear in your history.
        Nothing is posted to GitHub.
      </p>
      {error && <p role="alert">{error}</p>}
      {config?.enabled && (
        <>
          <p>
            In GitHub repository settings, add a webhook for Pull requests using application/json and this
            public HTTPS endpoint.
          </p>
          <code>{config.url}</code>
          {!config.url.startsWith('https://') && (
            <p role="alert">
              Set WEBHOOK_BASE_URL to a publicly accessible HTTPS address before connecting GitHub.
            </p>
          )}
          {config.secret && (
            <div>
              <label>
                Save this secret before closing or refreshing.
                <input
                  type={revealed ? 'text' : 'password'}
                  autoComplete="off"
                  readOnly
                  value={config.secret}
                  onFocus={(e) => e.target.select()}
                />
              </label>
              <button
                className="btn secondary btn-small"
                aria-pressed={revealed}
                onClick={() => setRevealed(!revealed)}
              >
                {revealed ? 'Hide secret' : 'Reveal secret to copy'}
              </button>
            </div>
          )}
          {config.latest && (
            <p>
              Latest run · PR #{config.latest.number} · {config.latest.status}
            </p>
          )}
        </>
      )}
      <div className="row">
        {config && (
          <button
            className="btn secondary btn-small"
            disabled={busy}
            onClick={() => update(config.enabled ? 'DELETE' : 'POST')}
          >
            {config.enabled ? 'Disable automatic reviews' : 'Enable automatic reviews'}
          </button>
        )}
        <button className="btn secondary btn-small" disabled={busy} onClick={() => update('GET')}>
          Refresh status
        </button>
      </div>
    </details>
  )
}
