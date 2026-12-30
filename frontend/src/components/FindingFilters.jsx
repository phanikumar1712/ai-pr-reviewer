import React from 'react'

export default function FindingFilters({ files, filters, onChange }) {
  const levels = new Set(files.flatMap(file =>
    file.issues.map(issue => issue.severity.trim().toUpperCase())
  ))
  return (
    <div className="finding-filters">
      <input type="search" aria-label="Search findings" placeholder="Search files and findings"
        value={filters.query} onChange={e => onChange({ ...filters, query: e.target.value })} />
      <select aria-label="Filter severity" value={filters.severity}
        onChange={e => onChange({ ...filters, severity: e.target.value })}>
        <option value="">All severities</option>
        {[...levels].sort().map(level => <option key={level}>{level}</option>)}
      </select>
      {(filters.query || filters.severity) && (
        <button className="btn secondary btn-small" onClick={() => onChange({ query: '', severity: '' })}>
          Clear filters
        </button>
      )}
    </div>
  )
}
