import { describe, expect, it } from "vitest"

import { directionsUrl, mapUrl } from "./maps.ts"

describe("Google Maps links", () => {
  it("point at the landing", () => {
    expect(mapUrl(44.29602, -64.361601)).toBe("https://www.google.com/maps/search/?api=1&query=44.29602,-64.361601")
  })

  it("give directions to the landing", () => {
    expect(directionsUrl(44.29602, -64.361601)).toBe(
      "https://www.google.com/maps/dir/?api=1&destination=44.29602,-64.361601",
    )
  })
})
