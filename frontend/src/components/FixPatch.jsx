import React from 'react'
import { Download } from 'lucide-react'
import { downloadText } from '../download.mjs'

function lineClass(line) {
  if (line.startsWith('+++ ') || line.startsWith('--- ')) return 'muted-text'
  if (line.startsWith('+')) return 'added'
  if (line.startsWith('-')) return 'removed'
  return ''
}

export default function FixPatch({ issue, path }) {
  if (!issue.patch) return null
  const filename = path.split('/').pop() + '-L' + issue.line + '.patch'
  return (
    <details className="patch">
      <summary>Preview AI patch · line {issue.line}</summary>
      <p>Check the changes against the reviewed revision. Downloading does not modify the repository.</p>
      <pre tabIndex={0} aria-label="Patch preview">
        <code>
          {issue.patch.split('\n').map((line, index) => (
            <span key={index} className={lineClass(line)}>
              {line}
              {'\n'}
            </span>
          ))}
        </code>
      </pre>
      <button className="btn btn-small" onClick={() => downloadText(filename, issue.patch, 'text/x-diff')}>
        <Download /> Download patch
      </button>
    </details>
  )
}
