import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/e2e", timeout: 60_000, fullyParallel: false, retries: 0,
  use: { baseURL: "http://127.0.0.1:3000", headless: true, trace: "retain-on-failure", screenshot: "only-on-failure", video: "off",
    launchOptions: { executablePath: "/usr/bin/chromium", args: ["--no-sandbox", "--disable-dev-shm-usage"] } },
  reporter: [["list"], ["json", { outputFile: "test-results/playwright-results.json" }]],
});
