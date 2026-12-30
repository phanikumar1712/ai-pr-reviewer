import test from 'node:test'
import assert from 'node:assert/strict'
import { startProgress, updateProgress } from '../src/reviewProgress.mjs'

const step = (status, data) => updateProgress(status, { type: 'step', data })

test('previews ignore submission and keep failed agent results', () => {
  const status = step(startProgress(false), 'fetch_diff_done')
  const failed = updateProgress(status, { type: 'agent_failed', data: 'quality' })
  assert.equal(status.quality, 'active')
  assert.equal(step(failed, 'summary_start').quality, 'failed')
  assert.equal(step(failed, 'github_post_start').github_post, undefined)
})

test('show optional analysis only when announced and wait for the real posting event', () => {
  const status = startProgress(true)
  assert.equal(status.static_analysis, undefined)
  assert.equal(step(status, 'static_analysis_start').static_analysis, 'active')
  assert.equal(step(status, 'summary_done').github_post, 'pending')
  assert.equal(step(status, 'github_post_start').github_post, 'active')
})

test('unknown SSE events cannot overwrite progress', () => {
  const status = startProgress(true)
  assert.equal(updateProgress(status, { type: 'agent_done', data: 'summary' }), status)
  assert.equal(step(status, 'unexpected_done'), status)
})
