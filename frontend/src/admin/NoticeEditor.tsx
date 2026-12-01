import { type FormEvent, useEffect, useState } from "react"

import { formatDuration, isoToLocalInput, localInputToIso } from "../lib/time.ts"
import type { Notice } from "../types.ts"

export type NoticeBody = { text: string; closed: boolean; until: string | null }

export default function NoticeEditor({
  notice,
  onSave,
  onClear,
}: {
  notice: Notice | null
  onSave: (body: NoticeBody) => void
  onClear: () => void
}) {
  const [text, setText] = useState(notice?.text ?? "")
  const [closed, setClosed] = useState(notice?.closed ?? true)
  const [until, setUntil] = useState(isoToLocalInput(notice?.until ?? null))
  const now = new Date()

  // Show what the server saved after each change.
  useEffect(() => {
    setText(notice?.text ?? "")
    setClosed(notice?.closed ?? true)
    setUntil(isoToLocalInput(notice?.until ?? null))
  }, [notice])

  function submit(event: FormEvent) {
    event.preventDefault()
    onSave({ text, closed, until: localInputToIso(until) })
  }

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm">
      <h2 className="font-semibold">Notice</h2>
      <p className="mb-3 text-sm text-slate-600">
        {notice
          ? `Showing now, posted ${formatDuration(now.getTime() - Date.parse(notice.posted_at))} ago.`
          : "No notice is showing."}{" "}
        A notice outranks the status from 511 Nova Scotia. Use it when 511 is wrong or slow to update. Posting an
        out-of-service notice sends an alert to everyone who turned alerts on.
      </p>
      <form onSubmit={submit} className="flex flex-col gap-3">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={3}
          maxLength={500}
          placeholder="Out of service for its refit until Friday, November 15. Use the Bridgewater route."
          className="rounded-lg border border-slate-300 px-3 py-2"
          required
        />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={closed} onChange={(e) => setClosed(e.target.checked)} />
          The ferry is out of service (replaces the status with "Out of service")
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Take the notice down automatically at (optional)
          <input
            type="datetime-local"
            value={until}
            onChange={(e) => setUntil(e.target.value)}
            className="self-start rounded-lg border border-slate-300 px-3 py-2"
          />
        </label>
        <div className="flex gap-3">
          <button type="submit" className="rounded-lg bg-sky-700 px-4 py-2 font-semibold text-white">
            {notice ? "Update notice" : "Post notice"}
          </button>
          {notice && (
            <button type="button" onClick={onClear} className="rounded-lg border border-slate-300 px-4 py-2">
              Take down
            </button>
          )}
        </div>
      </form>
    </section>
  )
}
