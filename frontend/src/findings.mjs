export function filterFindings(files, query, severity) {
  const needle = query.trim().toLowerCase()
  if (!needle && !severity) return files
  return files.flatMap(file => {
    const matchesPath = file.path.toLowerCase().includes(needle)
    const issues = file.issues.filter(issue => {
      if (severity && issue.severity.trim().toUpperCase() !== severity) return false
      return matchesPath || [issue.category, issue.problem, issue.recommendation]
        .some(text => text.toLowerCase().includes(needle))
    })
    return issues.length ? [{ ...file, issues, issue_count: issues.length }] : []
  })
}
