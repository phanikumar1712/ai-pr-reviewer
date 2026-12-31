import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reportBlocks, markdownReport } from '../src/reportExport.mjs'

test('partial reviews preserve warnings even with no findings', () => {
  const result = markdownReport(
    reportBlocks('org/repo', 1, { files_with_issues: [], truncated: true, failed_agents: ['testing'] }),
  )
  assert.match(result, /Partial review/)
  assert.match(result, /Failed checks — testing/)
  assert.match(result, /Only part/)
  assert.match(result, /No findings from completed checks/)
})
test('Markdown includes all files, escapes raw markup and keeps backticks in code', () => {
  const issue = {
    severity: 'HIGH',
    category: 'QUALITY',
    line: 7,
    problem: '<img>',
    recommendation: 'Fix',
    code_snippet: '```',
    suggestion_snippet: 'fixed()',
  }
  const report = { files_with_issues: ['first.js', 'last.js'].map((path) => ({ path, issues: [issue] })) }
  const result = markdownReport(reportBlocks('org/repo', 1, report))
  for (const expected of ['first.js', 'last.js', 'Line 7', '&lt;img&gt;', '````\n```\n````', 'fixed()'])
    assert.ok(result.includes(expected), expected)
})
