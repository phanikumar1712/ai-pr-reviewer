import React from 'react'
import { ArrowUpRight, GitPullRequest } from 'lucide-react'

export default function ReviewOverview({ report, repo, prNumber, incomplete }) {
  const findings =
    report.stats?.total_issues ?? report.files_with_issues.reduce((sum, file) => sum + file.issues.length, 0)
  const files = report.files_with_issues.length
  const label = incomplete ? 'Partial review' : report.submitted ? 'Submitted' : 'Preview only'

  return (
    <section className="overview">
      <div className="bar">
        <p className="eyebrow">
          <GitPullRequest /> {report.baseline_sha ? 'Changes only' : 'Pull request review'}
        </p>
        <span className={'badge ' + (incomplete ? 'badge-pending' : 'badge-synced')}>{label}</span>
      </div>
      <h1>
        <a href={'https://github.com/' + repo + '/pull/' + prNumber} target="_blank" rel="noreferrer">
          {repo} <span>#{prNumber}</span> <ArrowUpRight />
        </a>
      </h1>
      <div className="row muted-text">
        <span>
          {findings} {findings === 1 ? 'finding' : 'findings'} across {files} {files === 1 ? 'file' : 'files'}
        </span>
        {report.head_sha && (
          <code>
            {report.baseline_sha && report.baseline_sha.slice(0, 8) + ' → '}
            {report.head_sha.slice(0, 8)}
          </code>
        )}
      </div>
      {report.history_error && (
        <p role="alert">History could not be saved. Export this report before closing.</p>
      )}
      {report.truncated && (
        <p role="alert">Only part of the diff fit in the model input. Nothing was submitted.</p>
      )}
      {report.failed_agents?.length > 0 && (
        <p role="alert">
          Failed checks: {report.failed_agents.join(', ')}. No review was submitted to GitHub.
        </p>
      )}
      {report.github_error && (
        <p role="alert">
          <strong>GitHub submission failed.</strong> {report.github_error}
        </p>
      )}
    </section>
  )
}
