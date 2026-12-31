import React, { useState } from 'react'
import { Download } from 'lucide-react'
import { downloadText } from '../download.mjs'
import { reportBlocks, markdownReport } from '../reportExport.mjs'

export default function ReportDownload({ repo, prNumber, report }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  const name = repo.replace('/', '-') + '-pr-' + prNumber

  async function download(format) {
    setError(false)
    try {
      if (format === 'json') {
        downloadText(name + '.json', JSON.stringify({ repo, prNumber, report }, null, 2), 'application/json')
        return
      }
      const blocks = reportBlocks(repo, prNumber, report)
      if (format === 'md') {
        downloadText(name + '.md', markdownReport(blocks), 'text/markdown;charset=utf-8')
        return
      }
      setBusy(true)
      const { downloadPdf } = await import('../pdfReport.mjs')
      await downloadPdf(name + '.pdf', blocks)
    } catch {
      setError(true)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="row report-exports" role="group" aria-label="Export report">
      <button className="btn btn-small" disabled={busy} onClick={() => download('pdf')}>
        <Download /> {busy ? 'Preparing PDF…' : 'Export PDF'}
      </button>
      <button className="btn btn-small" onClick={() => download('md')}>
        Export Markdown
      </button>
      <button className="btn btn-small" onClick={() => download('json')}>
        Export JSON
      </button>
      {error && <span role="alert">Download failed. Try again or choose another format.</span>}
    </div>
  )
}
