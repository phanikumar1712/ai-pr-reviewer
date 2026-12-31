import React, { useMemo, useState } from 'react'
import { compareCode } from '../comparison.mjs'

function Cell({ line, variant, changed }) {
  return (
    <td data-variant={variant} data-changed={changed && !!line} data-line={line?.number}>
      <code>{line?.text}</code>
    </td>
  )
}

export default function CodeComparison({ original, suggested }) {
  const [stacked, setStacked] = useState(false)
  const rows = useMemo(() => compareCode(original, suggested), [original, suggested])
  return (
    <section className="comparison">
      <div className="bar">
        <h4>Code comparison</h4>
        {rows && (
          <button className="btn btn-small" onClick={() => setStacked(!stacked)}>
            {stacked ? 'Show side by side' : 'Stack snippets'}
          </button>
        )}
      </div>
      {stacked || !rows ? (
        <div className="snippet-pair">
          <Snippet label="Original code" value={original} variant="old" />
          <Snippet label="Suggested fix" value={suggested} variant="new" />
        </div>
      ) : (
        <table aria-label="Original code and suggested fix">
          <thead>
            <tr>
              <th scope="col">Original code</th>
              <th scope="col">Suggested fix</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i}>
                <Cell line={row.old} variant="old" changed={row.changed} />
                <Cell line={row.new} variant="new" changed={row.changed} />
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

export function Snippet({ label, value, variant }) {
  return (
    <section className="snippet" data-variant={variant}>
      <h4>{label}</h4>
      <pre tabIndex={0}>
        <code>{value}</code>
      </pre>
    </section>
  )
}
