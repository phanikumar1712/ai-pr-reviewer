export function reportBlocks(repo, prNumber, report) {
  const blocks = []
  const add = (style, text) => {
    if (text) blocks.push({ style, text })
  }
  const files = report.files_with_issues
  const count = files.reduce((n, file) => n + file.issues.length, 0)
  const partial = report.failed_agents?.length || report.truncated
  add('title', repo + ' #' + prNumber)
  add(
    'meta',
    [
      partial ? 'Partial review' : report.submitted ? 'Submitted' : 'Preview only',
      report.baseline_sha ? 'Incremental' : 'Full review',
      count + ' findings',
      files.length + ' affected files',
    ].join(' · '),
  )
  if (report.head_sha) add('meta', [report.baseline_sha, report.head_sha].filter(Boolean).join(' → '))
  if (report.failed_agents?.length) add('warning', 'Failed checks — ' + report.failed_agents.join(', '))
  if (report.truncated) add('warning', 'Only part of the diff was reviewed.')
  if (report.github_error) add('warning', 'GitHub submission failed.')
  add('heading', 'Summary')
  add('body', report.summary)
  if (report.risk) {
    add('heading', 'Risk — ' + report.risk.level)
    for (const reason of report.risk.reasons) add('body', reason)
  }
  if (!files.length) add('body', partial ? 'No findings from completed checks.' : 'No findings.')
  for (const file of files) {
    add('heading', file.path)
    for (const issue of file.issues) {
      add(
        'finding',
        [issue.severity, issue.category, issue.line && 'Line ' + issue.line].filter(Boolean).join(' · '),
      )
      add('body', issue.problem)
      if (issue.code_snippet) {
        add('label', 'Original code')
        add('code', issue.code_snippet)
      }
      add('label', 'Recommendation')
      add('body', issue.recommendation)
      if (issue.suggestion_snippet) {
        add('label', 'Suggested fix')
        add('code', issue.suggestion_snippet)
      }
    }
  }
  return blocks
}

function markdownBlock({ style, text }) {
  if (style === 'code') {
    const longest = (text.match(/`+/g) || []).reduce((n, s) => Math.max(n, s.length), 2)
    const fence = '`'.repeat(longest + 1)
    return [fence, text, fence].join('\n')
  }
  const prefix = { title: '# ', heading: '## ', finding: '### ', label: '#### ', warning: '> ' }
  const safe = text
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replace(/[\\`*_{}[\]()#!|~]/g, '\\$&')
  return (prefix[style] || '') + safe
}

export function markdownReport(blocks) {
  return blocks.map(markdownBlock).join('\n\n') + '\n'
}
