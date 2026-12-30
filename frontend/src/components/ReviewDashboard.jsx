import ReviewInsights from './ReviewInsights'
import Findings from './Findings'
import ReportDownload from './ReportDownload'
import React, { useState, useEffect } from 'react'
import ReviewChat from './ReviewChat'
import useReviewStream from '../hooks/useReviewStream'
import ReviewProgress from './ReviewProgress'

export default function ReviewDashboard({ repo, prNumber, reviewData, publish = false, incremental = false, onReset }) {
  const { report: currentReviewData, status, error, unchanged } = useReviewStream({
    repo, prNumber, publish, incremental, reviewData,
  })

  const allFiles = currentReviewData?.files_with_issues || []
  const totalIssues = currentReviewData?.stats?.total_issues || 0
  const failedAgents = currentReviewData?.failed_agents || []
  const incomplete = failedAgents.length > 0 || currentReviewData?.truncated
  const [copyStatus, setCopyStatus] = useState('')
  useEffect(() => {
    if (!copyStatus) return
    const timer = setTimeout(() => setCopyStatus(''), 3000)
    return () => clearTimeout(timer)
  }, [copyStatus])

  async function copyToClipboard(text) {
    try {
      await navigator.clipboard.writeText(text)
      setCopyStatus('Copied to clipboard')
    } catch {
      setCopyStatus('Copy failed. Select the text and copy it manually.')
    }
  }

  if (!currentReviewData) {
    return <ReviewProgress status={status} error={error} unchanged={unchanged} onReset={onReset} />
  }

  return (
    <div className="dashboard-shell">
      {/* Sidebar Navigation */}
      <aside className="side-nav">
        <div className="side-brand" style={{ cursor: 'pointer', gap: '0px' }} onClick={onReset}>
          <div>
            <div className="brand-title" style={{ fontSize: '1.25rem', fontWeight: 800 }}>AI PR Reviewer</div>
            <div className="brand-label">Dashboard Workspace</div>
          </div>
        </div>

        <button className="nav-cta" onClick={onReset}>
          ← Back to Repos
        </button>

        <nav className="side-menu">
          <a className="nav-link active" href="#" onClick={(e) => e.preventDefault()}>
            <span className="material-symbols-outlined" style={{ marginRight: 8, fontSize: '1.2rem' }}>dashboard</span>
            Dashboard
          </a>
          <a className="nav-link" href="#" onClick={(e) => { e.preventDefault(); onReset(); }}>
            <span className="material-symbols-outlined" style={{ marginRight: 8, fontSize: '1.2rem' }}>list</span>
            Repositories
          </a>
        </nav>

        <div className="side-footer">
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 8 }}>
            Repository:
            <div style={{ fontWeight: 'bold', color: 'var(--text-dark)', wordBreak: 'break-all' }}>{repo}</div>
          </div>
          <a className="footer-link" href="#" onClick={(e) => e.preventDefault()}>Support & Docs</a>
        </div>
      </aside>

      {/* Main Dashboard Space */}
      <div className="dashboard-main">
        {/* Top bar */}
        <header className="topbar">
          <div className="topbar-left">
            <div className="topbar-title">PR #{prNumber || 'Review'}</div>
            <div className="topbar-bread">
              <span>{repo}</span>
              <span className="chevron">›</span>
              <span className="status">AI Reviewed</span>
            </div>
          </div>

          <div className="topbar-right">
            {copyStatus && <div className="copy-status" role="status">{copyStatus}</div>}
            <ReportDownload repo={repo} prNumber={prNumber} report={currentReviewData} />
            <button className="topbar-button secondary" onClick={() => copyToClipboard(currentReviewData?.summary || '')}>
              Copy Summary
            </button>
            <button className="topbar-button primary" onClick={onReset}>
              Close Report
            </button>
          </div>
        </header>

        {/* Workspace Layout */}
        <main className="workspace-area">
          {/* Code & Issues List */}
          <section className="code-column">
            {/* PR Overview Card */}
            <div className="review-header">
              <div>
                <div className="review-tag">{repo}</div>
                <p className="review-meta">
                  {currentReviewData?.baseline_sha ? 'New changes' : 'PR review'} • Found <span className="mono bold">{totalIssues}</span> issues across <span className="mono bold">{currentReviewData?.stats?.files_affected || allFiles.length}</span> file(s).
                </p>
              </div>
              <div className="review-statuses">
                <span className={incomplete ? 'status-chip' : 'status-chip success'}>{incomplete ? 'Partial review' : currentReviewData?.submitted ? 'Submitted' : 'Preview only'}</span>
              </div>
            </div>

            {currentReviewData?.history_error && <p role="alert">History could not be saved. Export this report before closing.</p>}
            {currentReviewData?.head_sha && (
              <p className="review-meta">
                {currentReviewData.baseline_sha
                  ? 'Changes only · ' + currentReviewData.baseline_sha.slice(0, 8) + ' → '
                  : 'Full PR · '}
                {currentReviewData.head_sha.slice(0, 8)}
              </p>
            )}
            {currentReviewData?.truncated && (
              <p className="error-banner" role="alert">The diff exceeded the model input limit. Only part was reviewed. Nothing was submitted.</p>
            )}
            {failedAgents.length > 0 && (
              <div role="alert" className="error-banner">
                Failed checks: {failedAgents.join(', ')}. No review was submitted to GitHub.
              </div>
            )}
            {currentReviewData?.github_error && (
              <div className="error-banner" style={{ marginTop: '0px', marginBottom: '20px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span className="material-symbols-outlined" style={{ fontSize: '1.2rem' }}>warning</span>
                  <strong>GitHub submission failed</strong>
                </div>
                <div style={{ fontSize: '0.85rem', fontWeight: 'normal', color: 'var(--text-gray)' }}>
                  We couldn't write the review comments back to your GitHub Pull Request because:
                  <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', backgroundColor: 'rgba(0, 0, 0, 0.2)', padding: '6px 10px', borderRadius: '4px', marginTop: '6px', border: '1px solid var(--border-light)', wordBreak: 'break-all' }}>
                    {currentReviewData.github_error}
                  </div>
                </div>
              </div>
            )}

            <Findings files={allFiles} incomplete={incomplete} onCopy={copyToClipboard} />
          </section>

          {/* Insights Panel (Clay/Beige background) */}
          <aside className="insights-column">
            <ReviewInsights report={currentReviewData} incomplete={incomplete} />
            <ReviewChat files={allFiles} />
          </aside>
        </main>
      </div>
    </div>
  )
}
