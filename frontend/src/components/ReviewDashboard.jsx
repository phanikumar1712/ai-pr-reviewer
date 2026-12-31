import ThemeToggle from './ThemeToggle'
import React, { useEffect, useRef, useState } from 'react'
import { Copy, X } from 'lucide-react'
import useReviewStream from '../hooks/useReviewStream'
import { Brand } from './Header'
import Findings from './Findings'
import ReportDownload from './ReportDownload'
import ReviewChat from './ReviewChat'
import ReviewInsights from './ReviewInsights'
import ReviewOverview from './ReviewOverview'
import ReviewProgress from './ReviewProgress'

export default function ReviewDashboard({ onReset, ...target }) {
  const { repo, prNumber } = target
  const { report, status, error, unchanged } = useReviewStream(target)
  const [notice, setNotice] = useState('')
  const timer = useRef(null)

  useEffect(() => () => clearTimeout(timer.current), [])

  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text)
      setNotice('Copied to clipboard')
    } catch {
      setNotice('Copy failed. Select the text and copy it manually.')
    }
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setNotice(''), 3000)
  }

  const incomplete = report?.failed_agents?.length > 0 || report?.truncated
  return (
    <>
      <header className="site-header">
        <div className="container bar">
          <div className="row">
            <button onClick={onReset} aria-label="Back to repositories">
              <Brand />
            </button>
            <ThemeToggle />
          </div>
          {report && (
            <div className="row topbar-right">
              <ReportDownload repo={repo} prNumber={prNumber} report={report} />
              <button
                className="btn btn-small"
                disabled={!report.summary}
                onClick={() => copy(report.summary)}
              >
                <Copy /> Copy Summary
              </button>
              <button className="btn primary btn-small" onClick={onReset}>
                <X /> Close Report
              </button>
            </div>
          )}
        </div>
      </header>
      <main className="container dashboard">
        {!report ? (
          <ReviewProgress
            repo={repo}
            prNumber={prNumber}
            status={status}
            error={error}
            unchanged={unchanged}
            onReset={onReset}
          />
        ) : (
          <>
            <ReviewOverview repo={repo} prNumber={prNumber} report={report} incomplete={incomplete} />
            <div className="report-layout">
              <Findings files={report.files_with_issues} incomplete={incomplete} onCopy={copy} />
              <aside className="insights-column">
                <ReviewInsights report={report} incomplete={incomplete} />
                <ReviewChat files={report.files_with_issues} />
              </aside>
            </div>
          </>
        )}
        {notice && (
          <div className="copy-status panel" role="status">
            {notice}
          </div>
        )}
      </main>
    </>
  )
}
