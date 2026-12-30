import React from 'react'

export default function FixPatch({ issue, path }) {
  if (!issue.patch) return null
  function download() {
    const url = URL.createObjectURL(new Blob([issue.patch], { type: 'text/x-diff' }))
    const a = document.createElement('a')
    a.href = url
    a.download = path.split('/').pop() + '-L' + issue.line + '.patch'
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  return (
    <details className="automation">
      <summary>Preview AI patch · line {issue.line}</summary>
      <p>Check the changes against the reviewed revision. Downloading does not modify the repository.</p>
      <pre style={{ overflowX: 'auto' }}>{issue.patch}</pre>
      <button className="btn secondary btn-small" onClick={download}>Download patch</button>
    </details>
  )
}
