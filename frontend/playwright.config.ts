import os from "node:os";
import path from "node:path";
import { defineConfig, devices } from "@playwright/test";

const FRONTEND_URL = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5173";
const BACKEND_URL = process.env.E2E_API_URL ?? "http://127.0.0.1:8000";
const SKIP_SERVERS = process.env.E2E_SKIP_SERVERS === "1";

const backendDir = path.resolve(import.meta.dirname, "../backend");
const venvUvicorn =
  process.platform === "win32"
    ? path.join(backendDir, ".venv", "Scripts", "uvicorn.exe")
    : path.join(backendDir, ".venv", "bin", "uvicorn");
const e2eDbPath = path.join(os.tmpdir(), `devordead-e2e-${process.pid}.db`);

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: {
    timeout: 15_000,
  },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: FRONTEND_URL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    permissions: ["microphone", "clipboard-read", "clipboard-write"],
    launchOptions: {
      args: [
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
      ],
    },
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: SKIP_SERVERS
    ? undefined
    : [
        {
          command: `"${venvUvicorn}" app.main:app --host 127.0.0.1 --port 8000`,
          cwd: backendDir,
          url: `${BACKEND_URL}/health`,
          reuseExistingServer: !process.env.CI,
          timeout: 30_000,
          env: {
            ...process.env,
            DEVORDEAD_DB_PATH: process.env.DEVORDEAD_DB_PATH ?? e2eDbPath,
            DEVORDEAD_LLM_ENABLED: "0",
            DEVORDEAD_STT_ENABLED: "0",
          },
        },
        {
          command: "npm run dev -- --host 127.0.0.1 --port 5173",
          cwd: import.meta.dirname,
          url: FRONTEND_URL,
          reuseExistingServer: !process.env.CI,
          timeout: 30_000,
        },
      ],
});
