import type { FerryStatus } from "../types.ts"

/** True when the ferry is known not to be running: a closure notice, or a fresh status from 511 that says so.
 * Countdowns to departures that will not happen would mislead, so the page hides them then. */
export function isNotRunning(data: FerryStatus) {
  if (data.notice?.closed) return true
  return Boolean(data.official && !data.official.stale && !data.official.running)
}
