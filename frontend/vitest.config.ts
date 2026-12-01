import { defineConfig } from "vitest/config"

export default defineConfig({
  test: {
    include: ["src/**/*.test.ts"],
    environment: "node",
    // The app shows Atlantic time; run in it so local-time helpers behave the same on every machine.
    env: { TZ: "America/Halifax" },
  },
})
