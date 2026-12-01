import { describe, expect, it, vi } from "vitest"

import { initialAlertsState, keyBytes, type Platform, withTimeout } from "./push.ts"

const desktop: Platform = { supportsPush: true, ios: false, android: false, standalone: false, permission: "default" }

describe("initialAlertsState", () => {
  it("looks up the subscription where push works", () => {
    expect(initialAlertsState(desktop)).toBe("checking")
  })

  it("explains blocked notifications", () => {
    expect(initialAlertsState({ ...desktop, permission: "denied" })).toBe("blocked")
  })

  it("asks iPhone users to add the site to the Home Screen first", () => {
    expect(initialAlertsState({ ...desktop, supportsPush: false, ios: true })).toBe("add-to-home-screen")
  })

  it("hides the card on an iPhone home screen app without push", () => {
    expect(initialAlertsState({ ...desktop, supportsPush: false, ios: true, standalone: true })).toBe("hidden")
  })

  it("sends Android in-app browsers to a real browser", () => {
    expect(initialAlertsState({ ...desktop, supportsPush: false, android: true })).toBe("open-in-browser")
  })

  it("hides the card elsewhere without push", () => {
    expect(initialAlertsState({ ...desktop, supportsPush: false })).toBe("hidden")
  })
})

describe("keyBytes", () => {
  it("decodes URL-safe base64 without padding", () => {
    // 0xfb 0xff 0xbf is "-_-_" in URL-safe base64 and "+/+/" in the standard alphabet.
    expect([...keyBytes("-_-_")]).toEqual([0xfb, 0xff, 0xbf])
    expect([...keyBytes("AQ")]).toEqual([1])
  })

  it("decodes a full 65-byte public key", () => {
    const bytes = new Uint8Array(65).map((_, i) => i)
    const encoded = btoa(String.fromCharCode(...bytes))
      .replace(/\+/g, "-")
      .replace(/\//g, "_")
      .replace(/=+$/, "")
    expect(keyBytes(encoded)).toEqual(bytes)
  })
})

describe("withTimeout", () => {
  it("passes a value through", async () => {
    await expect(withTimeout(Promise.resolve(42), 1000)).resolves.toBe(42)
  })

  it("passes an error through", async () => {
    await expect(withTimeout(Promise.reject(new Error("no")), 1000)).rejects.toThrow("no")
  })

  it("rejects a promise that never settles", async () => {
    vi.useFakeTimers()
    const result = withTimeout(new Promise(() => {}), 15_000)
    vi.advanceTimersByTime(15_000)
    await expect(result).rejects.toThrow("Timed out after 15000 ms")
    vi.useRealTimers()
  })
})
