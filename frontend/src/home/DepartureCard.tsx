import { formatDuration, formatTime, upcomingDepartures } from "../lib/time.ts"
import type { Terminal } from "../types.ts"

export default function DepartureCard({ terminal, now }: { terminal: Terminal; now: Date }) {
  const [next, ...later] = upcomingDepartures(terminal.departures, now)
  return (
    <div className="rounded-2xl bg-white p-4 shadow-sm">
      <p className="text-sm text-slate-600">Next from {terminal.name}</p>
      {next ? (
        <>
          <p className="text-3xl font-bold">{formatTime(next, now)}</p>
          <p className="text-sm text-slate-700">
            {Date.parse(next) - now.getTime() < 60000
              ? "Leaving now"
              : `in ${formatDuration(Date.parse(next) - now.getTime())}`}
          </p>
          {later.length > 0 && (
            <p className="mt-2 text-xs text-slate-500">Then {later.map((d) => formatTime(d, now)).join(", ")}</p>
          )}
        </>
      ) : (
        <p className="text-slate-600">Updating…</p>
      )}
    </div>
  )
}
