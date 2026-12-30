export function filterFindings(files, query, severity) {
  const needle = query.trim().toLowerCase()
  if (!needle && !severity) return files
  return files.flatMap((file) => {
    const matchesPath = file.path.toLowerCase().includes(needle)
    const issues = file.issues.filter((issue) => {
      if (severity && issue.severity.trim().toUpperCase() !== severity) return false
      return (
        matchesPath ||
        [issue.category, issue.problem, issue.recommendation].some((text) =>
          text.toLowerCase().includes(needle),
        )
      )
    })
    return issues.length ? [{ ...file, issues, issue_count: issues.length }] : []
  })
}

export function fileLabels(files) {
  const names = files.map((file) => file.path.split('/').pop())
  const seen = new Set()
  const duplicates = new Set()
  for (const name of names) {
    if (seen.has(name)) duplicates.add(name)
    seen.add(name)
  }
  return names.map((name, i) => (duplicates.has(name) ? files[i].path : name))
}

const severityOrder = ['CRITICAL', 'HIGH', 'MEDIUM', 'WARNING', 'LOW', 'INFO']

export function severityOptions(files) {
  const levels = new Set(
    files.flatMap((file) => file.issues.map((issue) => issue.severity.trim().toUpperCase())),
  )
  const known = severityOrder.filter((level) => levels.delete(level))
  return [...known, ...[...levels].filter(Boolean).sort()]
}
