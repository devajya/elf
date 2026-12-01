import { defineConfig } from "@playwright/test";

// The tests start the real server with a fixed clock (Dec 3 2026, 12:00 UTC).
// Build the front end first: `npm run build`.
export default defineConfig({
  testDir: "e2e",
  workers: 1,
  use: { baseURL: "http://localhost:8199", headless: true },
  webServer: {
    command: "rm -rf .e2e-workspace && uv run elf --no-open",
    url: "http://localhost:8199/api/health",
    reuseExistingServer: false,
    env: { ELF_DEMO: "1", ELF_CONFIG: "e2e/config.toml", ELF_NOW: "2026-12-03T12:00:00+00:00" },
  },
});
