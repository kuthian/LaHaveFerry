import { formatTime } from "../lib/time.ts"
import type { Notice } from "../types.ts"

/** A notice that is not a closure, shown above the status. */
export default function NoticeBanner({ notice, now }: { notice: Notice; now: Date }) {
  return (
    <section className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-amber-950">
      <p className="text-sm font-semibold">Notice</p>
      <p className="mt-1 whitespace-pre-line">{notice.text}</p>
      {notice.until && <p className="mt-1 text-sm">Until {formatTime(notice.until, now)}</p>}
    </section>
  )
}
