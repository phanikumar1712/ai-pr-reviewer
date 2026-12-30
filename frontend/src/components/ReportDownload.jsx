import React from 'react'

export default function ReportDownload({ repo, prNumber, report }) {
  function download() {
    const json = JSON.stringify({ repo, prNumber, report }, null, 2)
    const url = URL.createObjectURL(new Blob([json], { type: 'application/json' }))
    const link = document.createElement('a')
    link.href = url
    link.download = repo.replace('/', '-') + '-pr-' + prNumber + '.json'
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  return <button className="topbar-button secondary" onClick={download}>Export JSON</button>
}
