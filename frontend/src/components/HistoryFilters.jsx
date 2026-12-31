import React from 'react'

export default function HistoryFilters({ filters, onChange }) {
  function update({ target }) {
    onChange({ ...filters, [target.name]: target.value, page: 1 })
  }

  return (
    <div role="search" aria-label="Review history" className="history-filters">
      <input
        type="search"
        aria-label="Search by repository or PR number"
        placeholder="Repository or #PR"
        maxLength={150}
        name="q"
        value={filters.q || ''}
        onChange={update}
      />
      <select aria-label="Review source" name="source" value={filters.source || ''} onChange={update}>
        <option value="">All sources</option>
        <option value="manual">Manual</option>
        <option value="webhook">Webhook</option>
      </select>
      <select aria-label="Review status" name="status" value={filters.status || ''} onChange={update}>
        <option value="">All statuses</option>
        <option value="complete">Complete</option>
        <option value="partial">Partial</option>
      </select>
      <select aria-label="Review findings" name="findings" value={filters.findings || ''} onChange={update}>
        <option value="">All reviews</option>
        <option value="with">With findings</option>
        <option value="without">No findings</option>
      </select>
      <button className="btn btn-small" onClick={() => onChange({ page: 1 })}>
        Clear filters
      </button>
    </div>
  )
}
