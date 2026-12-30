import React, { useEffect, useRef, useState } from 'react'
import { parseReviewInput } from '../reviewInput.mjs'

export default function ReviewForm({ signedIn, initialValue, onStart, onCancel }) {
  const dialog = useRef(null)
  const field = useRef(null)
  const [input, setInput] = useState(initialValue)
  const [publish, setPublish] = useState(false)
  const [incremental, setIncremental] = useState(false)
  const [invalid, setInvalid] = useState(false)

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    field.current.focus()
    return () => element.close()
  }, [])

  function submit(event) {
    event.preventDefault()
    const target = parseReviewInput(input)
    if (!target) {
      setInvalid(true)
      field.current.focus()
      return
    }
    onStart({ ...target, publish, incremental })
  }

  return (
    <dialog ref={dialog} className="review-dialog" aria-labelledby="review-title" onCancel={onCancel}>
      <form className="review-form" onSubmit={submit}>
        <h2 id="review-title">Review a pull request</h2>
        <label>
          GitHub PR link or owner/repo #123
          <input
            ref={field}
            type="text"
            required
            value={input}
            aria-describedby={invalid ? 'input-error' : undefined}
            aria-invalid={invalid}
            placeholder="https://github.com/owner/repo/pull/123"
            onChange={(event) => {
              setInput(event.target.value)
              setInvalid(false)
              setPublish(false)
            }}
          />
        </label>
        {invalid && (
          <p id="input-error" role="alert">
            Enter a GitHub pull request URL or a repository and positive PR number.
          </p>
        )}
        {signedIn && (
          <label>
            <input
              type="checkbox"
              checked={incremental}
              onChange={(event) => {
                setIncremental(event.target.checked)
                setPublish(false)
              }}
            />{' '}
            Review changes since my last complete review
          </label>
        )}
        {incremental && <p>Preview only. Without a comparable revision, the full PR will be reviewed.</p>}
        <label>
          <input
            type="checkbox"
            disabled={incremental}
            checked={publish}
            onChange={(event) => setPublish(event.target.checked)}
          />{' '}
          Submit the review to GitHub
        </label>
        <p className={publish ? 'publish-note' : 'muted-text'} aria-live="polite">
          {publish
            ? 'The review can approve or request changes. Signed-in submissions include matched inline comments.'
            : 'Preview only. Nothing will be posted to GitHub.'}
        </p>
        <div className="row">
          <button type="button" className="btn secondary" onClick={onCancel}>
            Cancel
          </button>
          <button className="btn primary">{publish ? 'Review and submit' : 'Preview review'}</button>
        </div>
      </form>
    </dialog>
  )
}
