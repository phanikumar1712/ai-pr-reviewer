import { test } from 'node:test'
import assert from 'node:assert/strict'
import { compareCode } from '../src/comparison.mjs'

test('replaced blocks align subsequent lines and preserve indentation', () => {
  const rows = compareCode('a\r\nb\r\nc', 'a\n  new\n\nc')
  assert.deepEqual(
    rows.map((r) => r.changed),
    [false, true, true, false],
  )
  assert.equal(rows[1].new.text, '  new')
  assert.equal(rows[2].old, null)
  assert.equal(rows[2].new.text, '')
  assert.deepEqual(rows[3].old, { number: 3, text: 'c' })
  assert.equal(rows[3].new.number, 4)
})
test('insertions and deletions leave space on the opposite side', () => {
  const rows = compareCode('first\nkeep', 'keep\nlast')
  assert.equal(rows[0].new, null)
  assert.equal(rows[2].old, null)
  assert.equal(rows[1].changed, false)
})
