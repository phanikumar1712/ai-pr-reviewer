import React from 'react'
import { Check, Circle, CircleAlert, Loader } from 'lucide-react'
import { steps } from '../reviewProgress.mjs'

const icons = { done: Check, pending: Circle, failed: CircleAlert, active: Loader }

export default function ReviewProgress({ repo, prNumber, status, error, unchanged, onReset }) {
  const visible = Object.keys(steps).filter((name) => status[name])
  const finished = visible.filter((name) => ['done', 'failed'].includes(status[name])).length
  return (
    <section className="progress-panel panel">
      <p className="eyebrow">
        {repo} #{prNumber}
      </p>
      {error || unchanged ? (
        <div role={error ? 'alert' : 'status'}>
          <h2>{error ? 'Review interrupted' : 'Already reviewed'}</h2>
          <p>{error || unchanged}</p>
        </div>
      ) : (
        <>
          <div className="bar">
            <h2>Review in progress</h2>
            <span role="status">
              {finished} of {visible.length} steps finished
            </span>
          </div>
          <progress value={finished} max={visible.length} aria-label="Review progress" />
          <ol>
            {visible.map((name) => {
              const Icon = icons[status[name]]
              return (
                <li key={name} data-status={status[name]}>
                  <Icon aria-hidden="true" /> {steps[name]} <span>{status[name]}</span>
                </li>
              )
            })}
          </ol>
        </>
      )}
      <button className="btn secondary" onClick={onReset}>
        {error || unchanged ? 'Back to repositories' : 'Cancel'}
      </button>
    </section>
  )
}
