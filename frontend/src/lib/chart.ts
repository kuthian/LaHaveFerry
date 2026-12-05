// Geometry for the admin page's daily visitors chart. Pure, so it can be tested without a browser.

export type Bar = { x: number; y: number; width: number; height: number; path: string }

/** A "nice" top for the y axis: the smallest of 1, 2, 5 × 10ⁿ at or above the largest value. */
export function niceMax(value: number) {
  if (value <= 0) return 1
  const step = 10 ** Math.floor(Math.log10(value))
  return [1, 2, 5, 10].map((m) => m * step).find((n) => n >= value) ?? 10 * step
}

/** A bar whose top corners are rounded and whose bottom sits square on the baseline. */
function barPath(x: number, y: number, width: number, height: number, radius: number) {
  const r = Math.min(radius, width / 2, height)
  const bottom = y + height
  return [
    `M${x},${bottom}`,
    `V${y + r}`,
    `Q${x},${y} ${x + r},${y}`,
    `H${x + width - r}`,
    `Q${x + width},${y} ${x + width},${y + r}`,
    `V${bottom}`,
    "Z",
  ].join(" ")
}

/** One bar per value across ``width``, scaled so ``max`` reaches the top of ``height``.
 * Bars are separated by ``gap``; a zero gets no bar. */
export function bars(values: number[], width: number, height: number, max: number, gap = 2): Bar[] {
  const slot = width / values.length
  const barWidth = Math.max(slot - gap, 1)
  return values.map((value, i) => {
    const h = max > 0 ? (value / max) * height : 0
    const x = i * slot + gap / 2
    const y = height - h
    return { x, y, width: barWidth, height: h, path: h > 0 ? barPath(x, y, barWidth, h, 4) : "" }
  })
}
