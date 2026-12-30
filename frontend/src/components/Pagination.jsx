import React from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'

export default function Pagination({ label, page, hasNext, disabled, onPage }) {
  if (page === 1 && !hasNext) return null
  return (
    <nav className="row pagination" aria-label={label}>
      <button className="btn toggle" disabled={disabled || page === 1} onClick={() => onPage(page - 1)}>
        <ChevronLeft aria-hidden="true" /> Previous
      </button>
      <span aria-current="page">Page {page}</span>
      <button className="btn toggle" disabled={disabled || !hasNext} onClick={() => onPage(page + 1)}>
        Next <ChevronRight aria-hidden="true" />
      </button>
    </nav>
  )
}
