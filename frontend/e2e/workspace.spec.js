import { test, expect } from '@playwright/test'
import { button, checkWidth, mockApi } from './fixtures'

test('account keyboard access, PR pages and saved review settings', async ({ page }) => {
  let preferences = { rules: '', models: {} }
  const repo = { id: 1, full_name: 'team/demo', sync_status: 'synced', open_prs: 31, stars: 2 }
  await mockApi(page, {
    '/auth/me': () => ({ json: { login: 'tester' } }),
    '/repos': () => ({ json: { repos: [repo] } }),
    '/repos/available': () => ({ json: { repos: [], has_next: true } }),
    '/reviews': () => ({ json: { reviews: [], has_next: false } }),
    '/repos/1/automation': () => ({ json: { enabled: false } }),
    '/repos/1/pulls': (_, url) => {
      const number = Number(url.searchParams.get('page'))
      const state = url.searchParams.get('state')
      const pulls = [
        { number, state, title: state + ' example', head: 'feat/' + 'x'.repeat(70), base: 'main' },
      ]
      return { json: { pulls, has_next: number === 1 } }
    },
    '/repos/1/settings': (request) => {
      if (request.method() === 'PUT') preferences = request.postDataJSON()
      if (request.method() === 'DELETE') preferences = { rules: '', models: {} }
      return { json: { agents: ['testing'], available_models: ['default', 'alternate'], preferences } }
    },
  })
  await page.goto('/')
  const account = button(page, 'Account for tester')
  await account.click()
  await button(page, 'Sign out').focus()
  await page.keyboard.press('Escape')
  await expect(account).toBeFocused()
  await expect(account).toHaveAttribute('aria-expanded', 'false')

  await page.getByRole('button', { name: /team\/demo/ }).press('Enter')
  await button(page.getByRole('navigation', { name: 'Pull request pages' }), 'Next').click()
  await expect(page.getByText('#2 open example')).toBeVisible()
  await button(page, 'Closed').click()
  await expect(page.getByText('#1 closed example')).toBeVisible()

  await page.getByText('Review settings', { exact: true }).click()
  await page.getByLabel('Repository rules').fill('Check migrations')
  await page.getByRole('combobox', { name: 'Testing' }).selectOption('alternate')
  await button(page, 'Save settings').click()
  await expect(page.getByText('Review settings saved.')).toBeVisible()
  expect(preferences).toEqual({ rules: 'Check migrations', models: { testing: 'alternate' } })
  await checkWidth(page)
  page.once('dialog', (dialog) => dialog.accept())
  await button(page, 'Reset defaults').click()
  await expect(page.getByText('Default settings restored.')).toBeVisible()
  await expect(page.getByLabel('Repository rules')).toHaveValue('')
})
