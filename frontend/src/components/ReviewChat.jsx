import React, { useEffect, useRef, useState } from 'react'
import { Maximize2, Minimize2, Send, Sparkles } from 'lucide-react'
import { api } from '../api'
import ReviewText from './ReviewText'

export default function ReviewChat({ files }) {
  const [expanded, setExpanded] = useState(false)
  const [input, setInput] = useState('')
  const [messages, setMessages] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const log = useRef(null)
  const request = useRef(null)

  useEffect(() => () => request.current?.abort(), [])
  useEffect(() => {
    log.current.scrollTop = log.current.scrollHeight
  }, [messages, busy])

  async function send(event) {
    event.preventDefault()
    const message = input.trim()
    if (!message || request.current) return
    const controller = new AbortController()
    request.current = controller
    setBusy(true)
    setError('')
    const question = { sender: 'user', text: message }
    setMessages([...messages, question])
    setInput('')
    try {
      const issues = files.flatMap((file) =>
        file.issues.map(({ patch, ...issue }) => ({ ...issue, file: file.path })),
      )
      const data = await api('/review/chat', {
        method: 'POST',
        signal: controller.signal,
        body: JSON.stringify({ message, history: messages, issues }),
      })
      setMessages([...messages, question, { sender: 'ai', text: data.response }])
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err.message)
        setMessages(messages)
        setInput(message)
      }
    } finally {
      request.current = null
      setBusy(false)
    }
  }

  return (
    <section
      className="chat panel"
      data-expanded={expanded}
      onKeyDown={(event) => {
        if (event.key === 'Escape') setExpanded(false)
      }}
    >
      <div className="bar">
        <h2>
          <Sparkles /> Review assistant
        </h2>
        <button
          aria-label={expanded ? 'Collapse chat' : 'Expand chat'}
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? <Minimize2 /> : <Maximize2 />}
        </button>
      </div>
      <div className="chat-log" role="log" ref={log} aria-label="Review conversation" tabIndex={0}>
        {!messages.length && (
          <p className="muted-text">Ask about a finding, a suggested fix, or how to test it.</p>
        )}
        {messages.map((msg, index) => (
          <article data-sender={msg.sender} key={index}>
            <strong>{msg.sender === 'user' ? 'You' : 'Assistant'}</strong>
            <ReviewText text={msg.text} />
          </article>
        ))}
        {busy && <p role="status">Thinking…</p>}
        {error && <p role="alert">{error}</p>}
      </div>
      <form onSubmit={send}>
        <textarea
          value={input}
          readOnly={busy}
          rows={2}
          aria-label="Question for review assistant"
          placeholder="Ask about this PR…"
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) send(event)
          }}
        />
        <button className="btn primary" aria-label="Send question" disabled={busy || !input.trim()}>
          <Send />
        </button>
      </form>
    </section>
  )
}
