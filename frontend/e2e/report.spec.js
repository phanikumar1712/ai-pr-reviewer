import { test, expect } from '@playwright/test'
import { readFile } from 'node:fs/promises'
import { button, checkWidth, mockApi } from './fixtures'

test('theme persists and history filters survive opening a report', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  const row = {
    id: 1,
    repo: 'team/demo',
    number: 8,
    source: 'manual',
    issue_count: 1,
    complete: true,
    created_at: '2026-06-01T00:00:00Z',
  }
  const issue = {
    severity: 'HIGH',
    category: 'QUALITY',
    problem: 'Wrong result',
    recommendation: 'Return the sum',
    code_snippet: 'const x = a - b\nreturn x',
    suggestion_snippet: 'const x = a + b\nreturn x',
  }
  const data = {
    summary: 'Review summary text',
    files_with_issues: [{ path: 'source.js', issue_count: 1, issues: [issue] }],
  }
  await mockApi(page, {
    '/auth/me': () => ({ json: { login: 'tester' } }),
    '/repos': () => ({ json: { repos: [] } }),
    '/repos/available': () => ({ json: { repos: [] } }),
    '/reviews': (_, url) => {
      const p = url.searchParams
      const match =
        p.get('q') === 'team #8' &&
        p.get('status') === 'complete' &&
        p.get('source') === 'manual' &&
        p.get('findings') === 'with' &&
        p.get('page') === '1'
      return { json: { reviews: match ? [row] : [], has_next: false } }
    },
    '/reviews/1': () => ({ json: { repo: row.repo, prNumber: 8, data } }),
  })
  await page.goto('/')
  await button(page, 'Switch to light theme').click()
  await page.reload()
  await expect(page.locator('html')).toHaveCSS('color-scheme', 'light')
  const query = page.getByRole('searchbox', { name: 'Search by repository or PR number' })
  await query.fill('team #8')
  await expect(page.getByText('No reviews match your filters.')).toBeVisible()
  await page.getByLabel('Review source').selectOption('manual')
  await page.getByLabel('Review status').selectOption('complete')
  await page.getByLabel('Review findings').selectOption('with')
  await button(page, 'Open report').click()
  await button(page, 'Switch to dark theme').click()
  await expect(page.locator('html')).toHaveCSS('color-scheme', 'dark')
  await expect(page.locator('td[data-changed=true]')).toHaveCount(2)
  await checkWidth(page)
  await button(page, 'Stack snippets').click()
  await expect(page.locator('.snippet')).toHaveCount(2)
  await button(page, 'Show side by side').click()
  for (const [format, ext, expected] of [
    ['Markdown', 'md', 'const x = a + b'],
    ['PDF', 'pdf', '%PDF-'],
    ['JSON', 'json', 'Wrong result'],
  ]) {
    const pending = page.waitForEvent('download', { timeout: 12000 })
    await button(page, 'Export ' + format).click()
    const file = await pending
    expect(file.suggestedFilename()).toBe('team-demo-pr-8.' + ext)
    expect(await readFile(await file.path(), 'utf8')).toContain(expected)
  }
  await button(page, 'Close Report').click()
  await expect(query).toHaveValue('team #8')
  await expect(button(page, 'Open report')).toBeVisible()
  await button(page, 'Clear filters').click()
  await expect(query).toHaveValue('')
  await checkWidth(page)
})
