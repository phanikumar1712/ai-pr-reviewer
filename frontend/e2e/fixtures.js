import { expect } from '@playwright/test'

export async function mockApi(page, handlers = {}) {
  const headers = {
    'Access-Control-Allow-Origin': 'http://127.0.0.1:5198',
    'Access-Control-Allow-Credentials': 'true',
    'Access-Control-Allow-Headers': 'content-type',
    'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE',
  }
  await page.route('http://127.0.0.1:8000/**', async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers })
    const handler = handlers[url.pathname]
    if (!handler) return route.fulfill({ headers, status: 404, json: { detail: 'No fixture' } })
    return route.fulfill({ headers, ...(await handler(request, url)) })
  })
}

export async function checkWidth(page) {
  expect(await page.evaluate(() => document.body.scrollWidth)).toBeLessThanOrEqual(page.viewportSize().width)
}

export const button = (page, name) => page.getByRole('button', { name, exact: true })
