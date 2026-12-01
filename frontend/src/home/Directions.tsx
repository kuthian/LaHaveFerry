import { directionsUrl, mapUrl } from "../lib/maps.ts"
import type { Terminal } from "../types.ts"

export default function Directions({ terminals }: { terminals: Terminal[] }) {
  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm">
      <h2 className="mb-2 font-semibold">Getting to the ferry</h2>
      <ul className="divide-y divide-slate-100 text-sm">
        {terminals.map((terminal) => (
          <li key={terminal.id} className="flex items-center justify-between gap-3 py-2">
            <p className="font-medium">From {terminal.name}</p>
            <div className="flex shrink-0 gap-3">
              <a className="text-sky-700 underline" href={mapUrl(terminal.latitude, terminal.longitude)}>
                Map
              </a>
              <a className="text-sky-700 underline" href={directionsUrl(terminal.latitude, terminal.longitude)}>
                Directions
              </a>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
