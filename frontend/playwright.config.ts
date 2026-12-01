import { defineConfig } from "@playwright/test";
import { join } from "node:path";
import { tmpdir } from "node:os";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:8194",
    channel: process.env.TESTLAB_BROWSER || undefined,
    viewport: { width: 1420, height: 1000 },
  },
  webServer: {
    command:
      '"' +
      (process.env.TESTLAB_PYTHON || "python") +
      '" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8194',
    cwd: "..",
    url: "http://127.0.0.1:8194/api/config",
    reuseExistingServer: false,
    env: {
      TESTLAB_DB: join(tmpdir(), "testlab-ui-" + Date.now() + ".sqlite"),
      TESTLAB_ENABLE_RUNNER: "0",
    },
  },
});
