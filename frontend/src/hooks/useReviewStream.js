import { useEffect, useState } from 'react'
import { API_BASE } from '../api'
import { startProgress, updateProgress } from '../reviewProgress.mjs'

export default function useReviewStream({
  repo,
  prNumber,
  publish = false,
  incremental = false,
  reviewData,
}) {
  const [status, setStatus] = useState(() => startProgress(publish))
  const [result, setResult] = useState({ report: reviewData })

  useEffect(() => {
    if (reviewData) return
    const query = new URLSearchParams({
      pr_url: 'https://github.com/' + repo + '/pull/' + prNumber,
      post_to_github: String(publish),
      incremental: String(incremental),
    })
    let closed = false
    let stream
    function close() {
      closed = true
      stream?.close()
    }
    function finish(outcome) {
      if (closed) return
      close()
      setResult(outcome)
    }

    // Avoid starting a second review during React's development effect replay.
    queueMicrotask(() => {
      if (closed) return
      stream = new EventSource(API_BASE + '/review/stream?' + query, { withCredentials: true })
      for (const type of ['step', 'agent_done', 'agent_failed']) {
        stream.addEventListener(type, (event) => {
          if (!closed) setStatus((prev) => updateProgress(prev, event))
        })
      }
      stream.addEventListener('unchanged', (event) => finish({ unchanged: event.data }))
      stream.addEventListener('error', (event) =>
        finish({ error: event.data || 'Connection to the review stream was lost.' }),
      )
      stream.addEventListener('complete', (event) => {
        try {
          const report = JSON.parse(event.data)
          if (!Array.isArray(report?.files_with_issues)) throw new Error('Invalid report')
          finish({ report })
        } catch {
          finish({ error: 'The server returned an unreadable report.' })
        }
      })
    })
    return close
  }, [repo, prNumber, reviewData, publish, incremental])

  return { status, ...result }
}
