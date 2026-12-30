import React from 'react'

function inline(text) {
  return text.split(/(`[^`\n]+`|\*\*[^*\n]+\*\*)/g).map((part, i) => {
    if (part.startsWith('`') && part.endsWith('`')) return <code key={i}>{part.slice(1, -1)}</code>
    if (part.startsWith('**') && part.endsWith('**')) return <strong key={i}>{part.slice(2, -2)}</strong>
    return part
  })
}

// Keep model output as text nodes. Only render the supported Markdown subset.
export default function ReviewText({ text }) {
  return (
    <div className="review-text">
      {text.split(/(```[\s\S]*?```)/g).map((block, index) => {
        if (block.startsWith('```') && block.endsWith('```')) {
          const code = block.slice(3, -3).replace(/^[\w+#.-]*\r?\n/, '')
          return (
            <pre key={index} tabIndex={0}>
              <code>{code}</code>
            </pre>
          )
        }
        return (
          <div key={index}>
            {block.split('\n').map((line, i) => {
              if (/^#{1,6} /.test(line)) return <strong key={i}>{inline(line.replace(/^#+ /, ''))}</strong>
              if (/^[-*•] /.test(line))
                return (
                  <div className="bullet-line" key={i}>
                    {inline(line.slice(2))}
                  </div>
                )
              if (!line) return null
              return <p key={i}>{inline(line)}</p>
            })}
          </div>
        )
      })}
    </div>
  )
}
