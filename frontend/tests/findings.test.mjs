import assert from 'node:assert/strict'
import test from 'node:test'
import { fileLabels, filterFindings, severityOptions } from '../src/findings.mjs'

const files = [
  {
    path: 'src/App.js',
    issue_count: 2,
    issues: [
      { category: 'Quality', severity: 'low', problem: 'Spacing', recommendation: 'Format' },
      { category: 'Security', severity: 'HIGH', problem: 'Missing check', recommendation: 'Validate' },
    ],
  },
]

test('combines text and severity filters without changing the exported report', () => {
  const result = filterFindings(files, ' APP.js ', 'LOW')
  assert.equal(result[0].issue_count, 1)
  assert.equal(result[0].issues[0].problem, 'Spacing')
  assert.equal(files[0].issues.length, 2)
  assert.deepEqual(filterFindings(files, 'validate', 'LOW'), [])
})

test('searches category, problem and recommendation', () => {
  for (const query of ['security', 'CHECK', 'validate']) {
    assert.equal(filterFindings(files, query, '')[0].issue_count, 1)
  }
})

test('file tabs distinguish duplicate filenames while keeping unique names short', () => {
  const paths = ['src/main.js', 'test/main.js', 'src/auth.js']
  assert.deepEqual(fileLabels(paths.map((path) => ({ path }))), ['src/main.js', 'test/main.js', 'auth.js'])
})

test('severity options prioritize urgent findings and preserve custom labels', () => {
  const issues = ['High', ' note ', 'LOW', 'low', 'CRITICAL'].map((severity) => ({ severity }))
  assert.deepEqual(severityOptions([{ issues }]), ['CRITICAL', 'HIGH', 'LOW', 'NOTE'])
})
