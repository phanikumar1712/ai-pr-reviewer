import React, { useState } from 'react'
import { Check, ChevronLeft, ChevronRight, FileCode2, GitPullRequest, Sparkles } from 'lucide-react'

const examples = [
  {
    title: 'Handle empty carts',
    number: 128,
    file: 'src/cart.ts',
    agent: 'Code quality',
    context: 'function subtotal(prices: number[]) {',
    before: '  return prices.reduce(add)',
    after: '  return prices.reduce(add, 0)',
    note: 'An empty cart throws when reduce has no initial value. Start at zero so checkout can continue.',
  },
  {
    title: 'Load customer profiles',
    number: 132,
    file: 'src/users.ts',
    agent: 'Performance',
    context: 'async function profiles(ids: string[]) {',
    before: '  for (const id of ids) await load(id)',
    after: '  await loadBatch(ids)',
    note: 'This loop makes a separate request for each user. Fetch the profiles in a batch to avoid repeated round trips.',
  },
  {
    title: 'Check session expiry',
    number: 147,
    file: 'tests/session.ts',
    agent: 'Testing',
    context: "test('session expires', () => {",
    before: '  expect(active(59)).toBe(true)',
    after: '  expect(active(60)).toBe(false)',
    note: 'The test misses the exact expiry time. Check the 60-minute boundary in a dedicated test.',
  },
]

export default function ExampleReview() {
  const [index, setIndex] = useState(0)
  const item = examples[index]
  const move = (delta) => setIndex((index + delta + examples.length) % examples.length)
  return (
    <section className="example" aria-label="Sample reviews">
      <div className="example-bar">
        <GitPullRequest /> <strong>{item.title}</strong>
        <span>#{item.number}</span>
        <small>
          <Check /> Reviewed
        </small>
      </div>
      <div className="example-path">
        <FileCode2 />
        {item.file}
      </div>
      <div aria-live="polite" aria-atomic="true">
        <div className="example-code">
          <code>
            <i>12</i>
            {item.context}
          </code>
          <code className="removed">
            <i>13</i>−{item.before}
          </code>
          <code className="added">
            <i>13</i>+{item.after}
          </code>
          <code>
            <i>14</i>
            {'}'}
          </code>
        </div>
        <div className="annotation">
          <strong>
            <Sparkles /> {item.agent} <span>Line 13</span>
          </strong>
          <p>{item.note}</p>
        </div>
      </div>
      <div className="example-controls">
        Example {index + 1} of {examples.length}
        <button aria-label="Previous example" onClick={() => move(-1)}>
          <ChevronLeft />
        </button>
        <button aria-label="Next example" onClick={() => move(1)}>
          <ChevronRight />
        </button>
      </div>
    </section>
  )
}
