import React, { useState } from 'react'
import { FileCode2 } from 'lucide-react'
import { fileLabels, filterFindings } from '../findings.mjs'
import FindingCard from './FindingCard'
import FindingFilters from './FindingFilters'

export default function Findings({ files, incomplete, onCopy }) {
  const [filters, setFilters] = useState({ query: '', severity: '' })
  const [selection, select] = useState('')
  const visible = filterFindings(files, filters.query, filters.severity)
  const active = visible.find((file) => file.path === selection) || visible[0]
  const labels = fileLabels(visible)

  if (!files.length)
    return (
      <p className="panel">
        {incomplete ? 'No findings from completed checks.' : 'No issues found in files.'}
      </p>
    )

  return (
    <section className="findings">
      <h2>Files with findings</h2>
      <FindingFilters files={files} filters={filters} onChange={setFilters} />
      <div className="row file-list" role="group" aria-label="Affected files">
        {visible.map((file, i) => (
          <button
            key={file.path}
            type="button"
            title={file.path}
            className={file === active ? 'btn toggle active' : 'btn toggle'}
            aria-pressed={file === active}
            onClick={() => select(file.path)}
          >
            <FileCode2 /> {labels[i]} ({file.issue_count})
          </button>
        ))}
      </div>
      {!active ? (
        <p role="status">No findings match these filters.</p>
      ) : (
        <>
          <div className="bar" role="status">
            <code>{active.path}</code>
            <span className="muted-text">
              {active.issues.length} {active.issues.length === 1 ? 'finding' : 'findings'}
            </span>
          </div>
          {active.issues.map((issue, i) => (
            <FindingCard
              key={active.path + ':' + (issue.line || i) + ':' + issue.problem + i}
              path={active.path}
              issue={issue}
              onCopy={onCopy}
            />
          ))}
        </>
      )}
    </section>
  )
}
