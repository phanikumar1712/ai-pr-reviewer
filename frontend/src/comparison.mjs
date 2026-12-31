import { diffArrays } from 'diff'

export function compareCode(original, suggested) {
  const before = original.split(/\r?\n/)
  const after = suggested.split(/\r?\n/)
  const changes = diffArrays(before, after, { maxEditLength: 500 })
  if (!changes) return null

  const rows = []
  let left = 0,
    right = 0
  for (let i = 0; i < changes.length; i++) {
    const part = changes[i]
    const changed = Boolean(part.added || part.removed)
    const removed = part.added ? 0 : part.count
    const added = part.removed ? (changes[i + 1]?.added ? changes[++i].count : 0) : part.count
    for (let j = 0; j < Math.max(removed, added); j++) {
      rows.push({
        changed,
        old: j < removed ? { text: before[left], number: ++left } : null,
        new: j < added ? { text: after[right], number: ++right } : null,
      })
    }
  }
  return rows
}
