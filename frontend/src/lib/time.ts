// Times are shown in Atlantic time, where the ferry runs, whatever the viewer's time zone.
const TIME_ZONE = "America/Halifax"

const clock = new Intl.DateTimeFormat("en-CA", { timeZone: TIME_ZONE, hour: "numeric", minute: "2-digit" })
const dayAndClock = new Intl.DateTimeFormat("en-CA", {
  timeZone: TIME_ZONE,
  weekday: "short",
  hour: "numeric",
  minute: "2-digit",
})

function sameHalifaxDay(a: Date, b: Date) {
  const day = (d: Date) => d.toLocaleDateString("en-CA", { timeZone: TIME_ZONE })
  return day(a) === day(b)
}

/** "9:30 a.m." today, or "Tue 9:30 a.m." on another day. */
export function formatTime(iso: string, now: Date) {
  const date = new Date(iso)
  return sameHalifaxDay(date, now) ? clock.format(date) : dayAndClock.format(date)
}

/** A rough length of time: "less than a minute", "12 min", "2 hr 5 min", "3 days". */
export function formatDuration(ms: number) {
  const minutes = Math.round(Math.abs(ms) / 60000)
  if (minutes < 1) return "less than a minute"
  if (minutes < 60) return `${minutes} min`
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (hours < 24) return rest ? `${hours} hr ${rest} min` : `${hours} hr`
  const days = Math.floor(hours / 24)
  return days === 1 ? "1 day" : `${days} days`
}

/** Minutes past the hour as the schedule shows them: [0, 30] is ":00 and :30". */
export function minutesLabel(minutes: number[]) {
  return minutes.map((m) => `:${String(m).padStart(2, "0")}`).join(" and ")
}

/** Departures that have not left yet. One leaving this minute still counts. */
export function upcomingDepartures(departures: string[], now: Date) {
  const startOfMinute = now.getTime() - (now.getTime() % 60000)
  return departures.filter((d) => Date.parse(d) >= startOfMinute)
}

// <input type="datetime-local"> works in the browser's time zone; the server wants an offset.
export function localInputToIso(value: string) {
  return value ? new Date(value).toISOString() : null
}

export function isoToLocalInput(iso: string | null) {
  if (!iso) return ""
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, "0")
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}
