import { defineConfig } from "@playwright/test";

export default defineConfig({
  timeout: 120000,
  testDir: "./e2e",
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL ?? "http://web:3000",
    launchOptions: { args: ["--disable-dev-shm-usage"] },
  },
});
