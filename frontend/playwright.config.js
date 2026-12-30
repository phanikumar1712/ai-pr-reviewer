import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:5198'

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  use: { baseURL, channel: 'chromium', reducedMotion: 'reduce' },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1366, height: 900 } } },
    { name: 'mobile', use: { viewport: { width: 390, height: 844 }, hasTouch: true } },
  ],
  webServer: { command: 'npm run dev -- --port 5198 --strictPort', url: baseURL },
})
