import React from 'react'
import { Download } from 'lucide-react'
import { downloadText } from '../download.mjs'

export default function ReportDownload({ repo, prNumber, report }) {
  function download() {
    const json = JSON.stringify({ repo, prNumber, report }, null, 2)
    downloadText(repo.replace('/', '-') + '-pr-' + prNumber + '.json', json, 'application/json')
  }

  return (
    <button className="btn btn-small" onClick={download}>
      <Download /> Export JSON
    </button>
  )
}
