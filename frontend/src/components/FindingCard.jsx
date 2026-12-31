import React from 'react'
import { Copy } from 'lucide-react'
import FixPatch from './FixPatch'
import ReviewText from './ReviewText'

import CodeComparison, { Snippet } from './CodeComparison'
export default function FindingCard({ issue, path, onCopy }) {
  const severity = issue.severity.trim().toLowerCase()
  return (
    <article className="panel finding">
      <header className="row">
        <span className="severity" data-severity={severity}>
          {severity}
        </span>
        <strong>{issue.category}</strong>
        {issue.line && <span className="muted-text">Line {issue.line}</span>}
      </header>
      <section>
        <h3>Problem</h3>
        <ReviewText text={issue.problem} />
      </section>
      {issue.code_snippet && !issue.suggestion_snippet && (
        <Snippet label="Original code" value={issue.code_snippet} variant="old" />
      )}
      <section>
        <h3>Recommendation</h3>
        <ReviewText text={issue.recommendation} />
      </section>
      {issue.code_snippet && issue.suggestion_snippet && (
        <CodeComparison original={issue.code_snippet} suggested={issue.suggestion_snippet} />
      )}
      {!issue.code_snippet && issue.suggestion_snippet && (
        <Snippet label="Suggested fix" value={issue.suggestion_snippet} variant="new" />
      )}
      <FixPatch issue={issue} path={path} />
      <div className="row">
        {issue.suggestion_snippet && (
          <button className="btn primary btn-small" onClick={() => onCopy(issue.suggestion_snippet)}>
            <Copy /> Copy Solution Code
          </button>
        )}
        <button className="btn btn-small" onClick={() => onCopy(issue.recommendation)}>
          <Copy /> Copy Explanation
        </button>
      </div>
    </article>
  )
}
