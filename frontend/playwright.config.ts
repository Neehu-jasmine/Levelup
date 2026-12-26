import { defineConfig, devices } from "@playwright/test";

/** Plays the built game in a real browser, on a phone and a laptop, with a stand-in for Sarvam. */
export default defineConfig({
  testDir: "tests",
  fullyParallel: true,
  use: {
    baseURL: "http://localhost:8765",
    // The smaller test browser that is used otherwise refuses every notification.
    channel: "chromium",
    permissions: ["microphone"],
    launchOptions: { args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] },
  },
  projects: [
    { name: "phone", use: devices["Pixel 7"] },
    { name: "laptop", use: devices["Desktop Chrome"] },
  ],
  webServer: {
    command: "uv run python -m tests.play_server",
    cwd: "../backend",
    url: "http://localhost:8765/api/v1/health",
  },
});
