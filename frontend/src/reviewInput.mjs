const link =
  /^https:\/\/github\.com\/([\w-]+\/[\w.-]+)\/pull\/([1-9]\d*)(?:\/files|\/commits|\/checks)?\/?(?:[?#]\S*)?$/
const short = /^(?:https:\/\/github\.com\/)?([\w-]+\/[\w.-]+)\/?\s+#?([1-9]\d*)$/

export function parseReviewInput(input) {
  const text = input.trim()
  const match = link.exec(text) || short.exec(text)
  if (!match || !/^[A-Za-z0-9-]+\/(?!\.{1,2}$)/.test(match[1])) return null
  return { repo: match[1], prNumber: match[2] }
}
