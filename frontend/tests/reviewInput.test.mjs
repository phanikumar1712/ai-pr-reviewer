import test from 'node:test'
import assert from 'node:assert/strict'
import { parseReviewInput } from '../src/reviewInput.mjs'

test('normalizes GitHub tab links, repository URLs and shorthand', () => {
  for (const input of [
    'https://github.com/org/test.repo/pull/2/files?diff=split#L3',
    'https://github.com/org/test.repo/ 2',
    ' org/test.repo #2 ',
    'org/test.repo 2',
  ]) {
    assert.deepEqual(parseReviewInput(input), { repo: 'org/test.repo', prNumber: '2' })
  }
})

test('rejects malformed references and non-GitHub links', () => {
  for (const input of ['org/test 0', 'org/.. 2', 'org/test 3x', 'https://example.com/a/b/pull/1', '']) {
    assert.equal(parseReviewInput(input), null, input)
  }
})
