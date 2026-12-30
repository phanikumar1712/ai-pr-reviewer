const agents = {
  security: 'Security',
  quality: 'Code quality',
  performance: 'Performance',
  testing: 'Testing',
  architecture: 'Architecture',
}

export const steps = {
  fetch_diff: 'Fetch pull request',
  ...agents,
  static_analysis: 'Static analysis',
  summary: 'Summarize findings',
  github_post: 'Submit to GitHub',
}

export function startProgress(publish) {
  const status = { fetch_diff: 'active' }
  for (const name of Object.keys(agents)) status[name] = 'pending'
  status.summary = 'pending'
  if (publish) status.github_post = 'pending'
  return status
}

export function updateProgress(status, { type, data }) {
  if (type === 'agent_done' || type === 'agent_failed') {
    if (!Object.hasOwn(agents, data)) return status
    return { ...status, [data]: type === 'agent_done' ? 'done' : 'failed' }
  }
  if (type !== 'step') return status
  const next = { ...status }
  if (data === 'fetch_diff_done') {
    next.fetch_diff = 'done'
    for (const name of Object.keys(agents)) {
      if (next[name] === 'pending') next[name] = 'active'
    }
  } else {
    const match = /^(summary|github_post|static_analysis)_(start|done)$/.exec(data)
    if (!match || (match[1] === 'github_post' && !status.github_post)) return status
    next[match[1]] = match[2] === 'start' ? 'active' : 'done'
  }
  return next
}
