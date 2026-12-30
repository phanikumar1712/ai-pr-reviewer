export function scoreReview(severities = {}) {
  const counts = {}
  for (const [name, value] of Object.entries(severities)) {
    const key = name.toLowerCase()
    counts[key] = (counts[key] ?? 0) + value
  }
  const { critical = 0, high = 0, medium = 0, warning = 0, low = 0, info = 0 } = counts
  const criticalCount = critical + high
  const warningCount = warning + medium
  const hintCount = info + low
  const score = Math.max(0, 100 - criticalCount * 15 - warningCount * 8 - hintCount * 3)
  return { criticalCount, warningCount, hintCount, score }
}
