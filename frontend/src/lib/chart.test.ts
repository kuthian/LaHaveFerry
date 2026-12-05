import { describe, expect, it } from "vitest"

import { bars, niceMax } from "./chart.ts"

describe("niceMax", () => {
  it.each([
    [0, 1],
    [1, 1],
    [3, 5],
    [7, 10],
    [12, 20],
    [80, 100],
    [150, 200],
  ])("%i rounds up to %i", (value, expected) => {
    expect(niceMax(value)).toBe(expected)
  })
})

describe("bars", () => {
  it("scales each value to the chart height", () => {
    const [a, b] = bars([50, 100], 200, 100, 100)
    expect(a.height).toBe(50)
    expect(a.y).toBe(50)
    expect(b.height).toBe(100)
    expect(b.y).toBe(0)
  })

  it("leaves a gap between bars", () => {
    const [a, b] = bars([1, 1], 100, 10, 1, 2)
    expect(a.width).toBe(48)
    expect(b.x - (a.x + a.width)).toBe(2)
  })

  it("draws nothing for a zero", () => {
    expect(bars([0, 3], 100, 10, 3)[0].path).toBe("")
  })

  it("sits every bar on the baseline", () => {
    for (const bar of bars([1, 4, 9], 90, 60, 10)) expect(bar.y + bar.height).toBe(60)
  })
})
