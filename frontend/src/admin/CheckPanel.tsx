import { formatDuration, formatTime } from "../lib/time.ts"
import type { AdminData } from "../types.ts"

/** How the 511 check is going, so a broken check gets noticed. */
export default function CheckPanel({ data, onRefresh }: { data: AdminData; onRefresh: () => void }) {
  const now = new Date()
  const { check, official } = data
  const ago = (iso: string | null) =>
    iso ? `${formatTime(iso, now)} (${formatDuration(now.getTime() - Date.parse(iso))} ago)` : "never"
  const failing = Boolean(check.error)

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm">
      <div className="flex items-baseline justify-between">
        <h2 className="font-semibold">511 Nova Scotia check</h2>
        <button type="button" onClick={onRefresh} className="text-sm text-sky-700 underline">
          Refresh
        </button>
      </div>
      <p className="mb-3 text-sm text-slate-600">
        The site reads the LaHave entry on{" "}
        <a className="underline" href={check.source_url}>
          511 Nova Scotia
        </a>{" "}
        every 5 minutes. If checks keep failing, 511 may have changed its page.
      </p>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        <dt className="text-slate-500">Status</dt>
        <dd>{official ? official.status : "Not read yet"}</dd>
        <dt className="text-slate-500">Last check</dt>
        <dd className={failing ? "text-red-700" : ""}>
          {ago(check.last_attempt_at)}
          {failing ? " — failed" : check.last_attempt_at ? " — OK" : ""}
        </dd>
        <dt className="text-slate-500">Last success</dt>
        <dd>{ago(check.last_success_at)}</dd>
        <dt className="text-slate-500">Alert subscribers</dt>
        <dd>{data.subscribers}</dd>
        {official?.source_updated_at && (
          <>
            <dt className="text-slate-500">511 last changed it</dt>
            <dd>{ago(official.source_updated_at)}</dd>
          </>
        )}
        {check.error && (
          <>
            <dt className="text-slate-500">Error</dt>
            <dd className="font-mono text-xs break-all text-red-700">{check.error}</dd>
          </>
        )}
      </dl>
    </section>
  )
}
