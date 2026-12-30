import { test, expect } from '@playwright/test'
import { button, checkWidth, mockApi } from './fixtures'

test('sample navigation, PR validation and submission consent', async ({ page }) => {
  await mockApi(page, { '/auth/me': () => ({ status: 401, json: {} }) })
  await page.goto('/')
  await button(page, 'Next example').click()
  await expect(page.getByText('Load customer profiles')).toBeVisible()
  await checkWidth(page)
  await button(page, 'Quick Review').click()
  const field = page.getByRole('dialog').getByRole('textbox')
  await field.fill('invalid')
  await button(page, 'Preview review').click()
  await expect(field).toBeFocused()
  await expect(field).toHaveAttribute('aria-invalid', 'true')
  await field.fill('team/demo #7')
  const publish = page.getByLabel('Submit the review to GitHub')
  await publish.check()
  await field.fill('team/demo #8')
  await expect(publish).not.toBeChecked()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('one preview request, accurate partial results and chat retry', async ({ page }) => {
  const submissions = []
  const chats = []
  const report = {
    failed_agents: ['testing'],
    summary: 'First paragraph\n- A point\nAnother paragraph',
    files_with_issues: [
      {
        path: 'src/main.js',
        issue_count: 1,
        issues: [
          {
            severity: 'HIGH',
            category: 'QUALITY',
            problem: 'Missing check',
            recommendation: 'Validate',
            patch: 'source',
          },
        ],
      },
    ],
  }
  await mockApi(page, {
    '/auth/me': () => ({ status: 401, json: {} }),
    '/review/stream': (_, url) => {
      submissions.push(url.searchParams.get('post_to_github'))
      return {
        contentType: 'text/event-stream',
        body: 'event: complete\ndata: ' + JSON.stringify(report) + '\n\n',
      }
    },
    '/review/chat': (request) => {
      chats.push(request.postDataJSON())
      return chats.length === 1
        ? { status: 503, json: { detail: 'Offline' } }
        : { json: { response: 'Retry worked' } }
    },
  })
  await page.goto('/')
  await button(page, 'Quick Review').click()
  await page.getByRole('textbox').fill('team/demo #8')
  await button(page, 'Preview review').click()
  await expect(page.getByText('Partial review')).toBeVisible()
  await expect(page.getByText('Quality score')).toHaveCount(0)
  await expect(page.getByText('Another paragraph')).toBeVisible()
  await checkWidth(page)
  const question = page.getByLabel('Question for review assistant')
  await question.fill('Explain this')
  await question.press('Enter')
  await expect(question).toHaveValue('Explain this')
  await expect(page.getByText('Offline')).toBeVisible()
  await button(page, 'Send question').click()
  await expect(page.getByText('Retry worked')).toBeVisible()
  expect(chats[1].history).toEqual([])
  expect(chats[1].issues[0]).not.toHaveProperty('patch')
  expect(submissions).toEqual(['false'])
})
