import { formatDuration, formatTime } from "../lib/time.ts"
import type { FerryStatus } from "../types.ts"

/** The big card at the top: a closure notice if there is one, otherwise the status from 511. */
export default function StatusCard({ data, now }: { data: FerryStatus; now: Date }) {
  const { notice, official } = data

  if (notice?.closed) {
    return (
      <section className="rounded-2xl bg-red-700 p-5 text-white">
        <p className="text-sm font-medium opacity-90">Notice</p>
        <p className="text-3xl font-bold">Out of service</p>
        <p className="mt-2 whitespace-pre-line">{notice.text}</p>
        {notice.until && <p className="mt-1 text-sm">Until {formatTime(notice.until, now)}</p>}
      </section>
    )
  }

  if (!official || official.stale) {
    return (
      <section className="rounded-2xl bg-slate-200 p-5">
        <p className="text-sm font-medium text-slate-600">Ferry status</p>
        <p className="text-3xl font-bold">Status unavailable</p>
        <p className="mt-1 text-sm text-slate-700">
          Live status from 511 Nova Scotia is unavailable right now. Call {data.on_call_phone} to check.
        </p>
        {official && (
          <p className="mt-1 text-sm text-slate-700">
            Last known: {official.status}, {formatDuration(now.getTime() - Date.parse(official.checked_at))} ago.
          </p>
        )}
      </section>
    )
  }

  const details = Object.entries(official.details)
  return (
    <section className={`rounded-2xl p-5 text-white ${official.running ? "bg-emerald-600" : "bg-red-600"}`}>
      <p className="text-sm font-medium opacity-90">Official status</p>
      <p className="text-3xl font-bold">{official.status}</p>
      {details.map(([label, value]) => (
        <p key={label} className="mt-1">
          <span className="font-semibold">{label}:</span> {value}
        </p>
      ))}
      <p className="mt-2 text-sm opacity-90">
        Checked {formatDuration(now.getTime() - Date.parse(official.checked_at))} ago
      </p>
    </section>
  )
}
