import test from 'node:test'
import assert from 'node:assert/strict'

globalThis.window = { location: { hostname: '127.0.0.1' } }
const { api } = await import('../src/api.js')

test('preserves JSON headers and credentials with caller headers', async (t) => {
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(options.headers['Content-Type'], 'application/json')
    assert.equal(options.headers.Accept, 'application/json')
    assert.equal(options.credentials, 'include')
    return new Response(null, { status: 204 })
  })
  assert.equal(await api('/test', { headers: { Accept: 'application/json' } }), null)
})

test('surfaces FastAPI field validation messages', async (t) => {
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json(
      {
        detail: [{ msg: 'Invalid URL' }, { msg: 'Missing field' }],
      },
      { status: 422 },
    ),
  )
  await assert.rejects(api('/test'), { status: 422, message: 'Invalid URL · Missing field' })
})
