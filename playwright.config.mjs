import {defineConfig} from '@playwright/test';

export default defineConfig({
  testDir: 'tests/browser',
  workers: 2,
  use: {
    baseURL: process.env.NEXUSGRAPH_WEB_URL || 'http://127.0.0.1:8767',
    channel: process.env.NEXUSGRAPH_BROWSER || 'chrome',
    trace: 'retain-on-failure',
    reducedMotion: 'reduce',
  },
  webServer: process.env.NEXUSGRAPH_WEB_URL ? undefined : {
    command: 'python -m http.server 8767 --bind 127.0.0.1 --directory web',
    url: 'http://127.0.0.1:8767',
    reuseExistingServer: true,
  },
});
