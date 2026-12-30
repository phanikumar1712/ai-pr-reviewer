import React from 'react'
import { scoreReview } from '../reviewScore.mjs'
import ReviewRisk from './ReviewRisk'
import ReviewText from './ReviewText'

export default function ReviewInsights({ report, incomplete }) {
  const { score, criticalCount, warningCount, hintCount } = scoreReview(report.stats?.by_severity)
  const scoreLabel = score >= 90 ? 'Excellent' : score >= 75 ? 'Good' : score >= 50 ? 'Fair' : 'Needs work'
  return (
    <>
      <section className="panel metrics">
        {!incomplete && !report.baseline_sha && (
          <div className="score-widget">
            <svg viewBox="0 0 80 80" aria-hidden="true">
              <circle cx="40" cy="40" r="34" />
              <circle cx="40" cy="40" r="34" pathLength="100" strokeDasharray={score + ' 100'} />
            </svg>
            <div>
              <h2>Quality score</h2>
              <strong>{score}/100</strong> · {scoreLabel}
            </div>
          </div>
        )}
        <dl>
          <div>
            <dt>High / critical</dt>
            <dd>{criticalCount}</dd>
          </div>
          <div>
            <dt>Medium / warning</dt>
            <dd>{warningCount}</dd>
          </div>
          <div>
            <dt>Low / info</dt>
            <dd>{hintCount}</dd>
          </div>
        </dl>
      </section>
      <ReviewRisk report={report} />
      <section className="panel">
        <h2>Review summary</h2>
        {report.summary_fallback && (
          <p role="status">The summary model was unavailable. Showing the finding count instead.</p>
        )}
        <ReviewText text={report.summary || 'No review summary provided.'} />
      </section>
    </>
  )
}
