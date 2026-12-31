import pdfMake from 'pdfmake/build/pdfmake'
import fonts from 'pdfmake/build/vfs_fonts'

pdfMake.addVirtualFileSystem(fonts)

export function downloadPdf(filename, blocks) {
  const title = blocks[0].text
  const document = {
    info: { title, creator: 'AI PR Reviewer' },
    pageMargins: [44, 54, 44, 52],
    header: {
      text: 'AI PR REVIEWER',
      margin: [44, 24],
      fontSize: 9,
      bold: true,
      color: '#376808',
      characterSpacing: 1,
    },
    footer: (page, total) => ({
      text: page + ' / ' + total,
      alignment: 'right',
      margin: [44, 14],
      fontSize: 9,
    }),
    defaultStyle: { fontSize: 10, lineHeight: 1.25, color: '#1b2836' },
    styles: {
      title: { fontSize: 22, bold: true, margin: [0, 0, 0, 8] },
      heading: { fontSize: 15, bold: true, margin: [0, 15, 0, 5] },
      meta: { color: '#465666', margin: [0, 0, 0, 4] },
      warning: { color: '#9f2525', bold: true },
      finding: { fontSize: 11, bold: true, margin: [0, 10, 0, 4], color: '#315f0b' },
      label: { bold: true, margin: [0, 5, 0, 2] },
      code: { fontSize: 9, background: '#eff3f6', preserveLeadingSpaces: true, margin: [8, 4, 0, 6] },
    },
    content: blocks,
  }
  return new Promise((resolve) => pdfMake.createPdf(document).download(filename, resolve))
}
