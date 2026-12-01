import { describe, expect, it } from "vitest"

import {
  formatDuration,
  formatTime,
  isoToLocalInput,
  localInputToIso,
  minutesLabel,
  upcomingDepartures,
} from "./time.ts"

const MIN = 60 * 1000

describe("formatDuration", () => {
  it.each([
    [0, "less than a minute"],
    [29 * 1000, "less than a minute"],
    [1 * MIN, "1 min"],
    [59 * MIN, "59 min"],
    [60 * MIN, "1 hr"],
    [125 * MIN, "2 hr 5 min"],
    [24 * 60 * MIN, "1 day"],
    [3 * 24 * 60 * MIN, "3 days"],
  ])("%i ms reads as %s", (ms, expected) => {
    expect(formatDuration(ms)).toBe(expected)
  })

  it("ignores the sign, so past and future read the same", () => {
    expect(formatDuration(-12 * MIN)).toBe("12 min")
  })
})

describe("formatTime", () => {
  // 13:30 UTC on Nov 19 2026 is 9:30 a.m. in Halifax (AST, UTC-4).
  const now = new Date("2026-11-19T13:00:00Z")

  it("shows only the time for today in Halifax", () => {
    expect(formatTime("2026-11-19T13:30:00Z", now)).toBe("9:30 a.m.")
  })

  it("adds the weekday for another day", () => {
    expect(formatTime("2026-11-20T10:00:00Z", now)).toBe("Fri 6:00 a.m.")
  })

  it("uses Halifax's date, not UTC's, near midnight", () => {
    // 02:30 UTC on the 20th is still 10:30 p.m. on the 19th in Halifax.
    expect(formatTime("2026-11-20T02:30:00Z", now)).toBe("10:30 p.m.")
  })
})

describe("minutesLabel", () => {
  it("formats minutes past the hour", () => {
    expect(minutesLabel([0, 30])).toBe(":00 and :30")
    expect(minutesLabel([15, 45])).toBe(":15 and :45")
    expect(minutesLabel([5])).toBe(":05")
  })
})

describe("upcomingDepartures", () => {
  const departures = ["2026-11-19T13:00:00Z", "2026-11-19T13:30:00Z", "2026-11-19T14:00:00Z"]

  it("drops departures that have left", () => {
    expect(upcomingDepartures(departures, new Date("2026-11-19T13:10:00Z"))).toEqual(departures.slice(1))
  })

  it("keeps a departure leaving this minute", () => {
    expect(upcomingDepartures(departures, new Date("2026-11-19T13:30:45Z"))).toEqual(departures.slice(1))
  })

  it("can run out until the next refresh", () => {
    expect(upcomingDepartures(departures, new Date("2026-11-19T15:00:00Z"))).toEqual([])
  })
})

describe("datetime-local conversion", () => {
  it("round-trips a time through the input's local format", () => {
    const iso = "2026-11-20T21:15:00.000Z"
    expect(isoToLocalInput(iso)).toBe("2026-11-20T17:15")
    expect(localInputToIso(isoToLocalInput(iso))).toBe(iso)
  })

  it("treats an empty value as no time", () => {
    expect(localInputToIso("")).toBeNull()
    expect(isoToLocalInput(null)).toBe("")
  })
})
