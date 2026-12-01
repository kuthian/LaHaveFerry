import { minutesLabel } from "../lib/time.ts"
import type { Terminal } from "../types.ts"

export default function Schedule({ terminals, phone }: { terminals: Terminal[]; phone: string }) {
  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm">
      <h2 className="mb-2 font-semibold">Schedule</h2>
      <ul className="space-y-1 text-sm">
        {terminals.map((terminal) => (
          <li key={terminal.id}>
            <span className="font-medium">From {terminal.name}:</span> every half hour at{" "}
            {minutesLabel(terminal.minutes)}
          </li>
        ))}
        <li>
          <span className="font-medium">11:00 p.m. to 5:30 a.m.:</span> on call,{" "}
          <a className="underline" href={`tel:${phone}`}>
            {phone}
          </a>
        </li>
        <li className="text-slate-600">Free for all vehicles, passengers, and bicycles.</li>
      </ul>
    </section>
  )
}
