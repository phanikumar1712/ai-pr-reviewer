import test from 'node:test'
import assert from 'node:assert/strict'
import { scoreReview } from '../src/reviewScore.mjs'

test('combines mixed-case severities without overwriting findings', () => {
  assert.deepEqual(scoreReview({ HIGH: 1, high: 1, Medium: 1, warning: 1, LOW: 2 }), {
    criticalCount: 2,
    warningCount: 2,
    hintCount: 2,
    score: 48,
  })
})

test('a clean report scores 100 and severe findings never produce a negative score', () => {
  assert.equal(scoreReview().score, 100)
  assert.equal(scoreReview({ CRITICAL: 8 }).score, 0)
})
