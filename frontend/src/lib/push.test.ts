import { describe, expect, it, vi } from "vitest"

import { initialAlertsState, iosBrowser, keyBytes, type Platform, withTimeout } from "./push.ts"

const desktop: Platform = {
  supportsPush: true,
  ios: false,
  android: false,
  standalone: false,
  permission: "default",
  iosBrowser: null,
}

describe("initialAlertsState", () => {
  it("looks up the subscription where push works", () => {
    expect(initialAlertsState(desktop)).toBe("checking")
  })

  it("explains blocked notifications", () => {
    expect(initialAlertsState({ ...desktop, permission: "denied" })).toBe("blocked")
  })

  it("asks iPhone users to add the site to the Home Screen first", () => {
    expect(initialAlertsState({ ...desktop, supportsPush: false, ios: true, iosBrowser: "safari" })).toBe(
      "add-to-home-screen",
    )
    expect(initialAlertsState({ ...desktop, supportsPush: false, ios: true, iosBrowser: "chrome" })).toBe(
      "add-to-home-screen",
    )
  })

  it("sends iPhone in-app browsers to Safari first", () => {
    expect(initialAlertsState({ ...desktop, supportsPush: false, ios: true, iosBrowser: "in-app" })).toBe(
      "open-in-safari",
    )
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

describe("iosBrowser", () => {
  const ios = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko)"
  it.each([
    ["safari", `${ios} Version/18.0 Mobile/15E148 Safari/604.1`],
    ["chrome", `${ios} CriOS/131.0.6778.73 Mobile/15E148 Safari/604.1`],
    ["other", `${ios} FxiOS/133.0 Mobile/15E148 Safari/605.1.15`],
    ["other", `${ios} EdgiOS/131.0.2903.68 Version/18.0 Mobile/15E148 Safari/604.1`],
    ["in-app", `${ios} Mobile/15E148 [FBAN/FBIOS;FBAV/490.0.0.40.104;FBBV/700000000;FBDV/iPhone15,2]`],
    ["in-app", `${ios} Mobile/15E148 Instagram 350.0.0.25.84 (iPhone15,2; iOS 18_0; en_CA)`],
    ["in-app", `${ios} Mobile/15E148`],
  ])("detects %s", (expected, userAgent) => {
    expect(iosBrowser(userAgent)).toBe(expected)
  })
})
