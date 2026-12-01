import { describe, expect, it } from "vitest"

import type { FerryStatus, Official } from "../types.ts"
import { isNotRunning } from "./status.ts"

const official: Official = {
  status: "In Service",
  running: true,
  source_updated_at: null,
  details: {},
  checked_at: "2026-11-19T13:00:00Z",
  stale: false,
  source_url: "https://511.novascotia.ca/",
}

const base: FerryStatus = {
  now: "2026-11-19T13:00:00Z",
  on_call: false,
  on_call_phone: "902-527-7632",
  terminals: [],
  notice: null,
  official,
}

describe("isNotRunning", () => {
  it("is false when 511 says the ferry is in service", () => {
    expect(isNotRunning(base)).toBe(false)
  })

  it("is true when 511 says it is not", () => {
    expect(isNotRunning({ ...base, official: { ...official, status: "Out of Service", running: false } })).toBe(true)
  })

  it("does not trust a stale status either way", () => {
    expect(isNotRunning({ ...base, official: { ...official, running: false, stale: true } })).toBe(false)
  })

  it("is false before 511 has been read", () => {
    expect(isNotRunning({ ...base, official: null })).toBe(false)
  })

  it("is true for a closure notice, whatever 511 says", () => {
    const notice = { text: "Refit", closed: true, until: null, posted_at: "2026-11-19T12:00:00Z" }
    expect(isNotRunning({ ...base, notice })).toBe(true)
  })

  it("ignores a notice that is not a closure", () => {
    const notice = { text: "Road work", closed: false, until: null, posted_at: "2026-11-19T12:00:00Z" }
    expect(isNotRunning({ ...base, notice })).toBe(false)
  })
})
