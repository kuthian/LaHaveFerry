import { useState } from "react"

import { bars, niceMax } from "../lib/chart.ts"
import type { Visitors } from "../types.ts"

const WIDTH = 600
const HEIGHT = 120
// Room on the left for the y-axis labels.
const LEFT = 28

const dayLabel = new Intl.DateTimeFormat("en-CA", { month: "short", day: "numeric", timeZone: "UTC" })
// Dates arrive as plain days ("2026-12-05"); read them at noon UTC so no time zone shifts the day.
const formatDay = (day: string) => dayLabel.format(new Date(`${day}T12:00:00Z`))
const visitorsLabel = (n: number) => (n === 1 ? "1 visitor" : `${n} visitors`)

/** Daily visitors over the last 30 days, from the counter in app/visits.py. */
export default function VisitorsPanel({ visitors }: { visitors: Visitors }) {
  const [hovered, setHovered] = useState<number | null>(null)
  const daily = visitors.daily
  const max = niceMax(Math.max(...daily.map((d) => d.visitors)))
  const marks = bars(
    daily.map((d) => d.visitors),
    WIDTH - LEFT,
    HEIGHT,
    max,
  )
  const slot = (WIDTH - LEFT) / daily.length
  const focus = hovered === null ? null : daily[hovered]

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm">
      <h2 className="font-semibold">Visitors</h2>
      <p className="mb-3 text-sm text-slate-600">
        People who opened the page, counted once a day. Week and month totals count someone again if they come back on
        another day. No IP addresses are stored.
      </p>

      <dl className="mb-4 grid grid-cols-3 gap-3">
        {[
          ["Today", visitors.today],
          ["Last 7 days", visitors.last_7_days],
          ["Last 30 days", visitors.last_30_days],
        ].map(([label, value]) => (
          <div key={label} className="rounded-xl bg-slate-50 px-3 py-2">
            <dt className="text-xs text-slate-500">{label}</dt>
            <dd className="text-2xl font-bold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>

      <p className="mb-1 h-5 text-sm text-slate-700 tabular-nums" aria-live="polite">
        {focus ? `${formatDay(focus.date)}: ${visitorsLabel(focus.visitors)}` : "Daily visitors, last 30 days"}
      </p>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT + 22}`}
        className="w-full"
        role="img"
        aria-label={`Daily visitors for the last 30 days, up to ${Math.max(...daily.map((d) => d.visitors))} a day`}
        onMouseLeave={() => setHovered(null)}
      >
        <g className="text-slate-400" fontSize="11" fill="currentColor">
          <text x={LEFT - 6} y={8} textAnchor="end">
            {max}
          </text>
          <text x={LEFT - 6} y={HEIGHT} textAnchor="end">
            0
          </text>
          <text x={LEFT} y={HEIGHT + 18}>
            {formatDay(daily[0].date)}
          </text>
          <text x={WIDTH} y={HEIGHT + 18} textAnchor="end">
            {formatDay(daily[daily.length - 1].date)}
          </text>
        </g>
        <line x1={LEFT} x2={WIDTH} y1={4} y2={4} className="stroke-slate-100" />
        <line x1={LEFT} x2={WIDTH} y1={HEIGHT} y2={HEIGHT} className="stroke-slate-300" />
        <g transform={`translate(${LEFT} 0)`}>
          {marks.map((bar, i) => (
            <path
              key={daily[i].date}
              d={bar.path}
              className={hovered === null || hovered === i ? "fill-sky-700" : "fill-sky-700/40"}
            />
          ))}
          {/* Hit targets: a full-height column per day, wider than its bar. */}
          {daily.map((day, i) => (
            // biome-ignore lint/a11y/noStaticElementInteractions: a pointer-only readout; the table below has the same numbers for keyboard and screen readers.
            <rect
              key={day.date}
              x={i * slot}
              y={0}
              width={slot}
              height={HEIGHT}
              fill="transparent"
              onMouseEnter={() => setHovered(i)}
              onClick={() => setHovered(i)}
            >
              <title>{`${formatDay(day.date)}: ${visitorsLabel(day.visitors)}`}</title>
            </rect>
          ))}
        </g>
      </svg>

      <details className="mt-2 text-sm">
        <summary className="cursor-pointer text-sky-700 underline">Show as a table</summary>
        <table className="mt-2 w-full max-w-xs tabular-nums">
          <thead className="text-left text-slate-500">
            <tr>
              <th className="py-1 font-medium">Day</th>
              <th className="py-1 text-right font-medium">Visitors</th>
            </tr>
          </thead>
          <tbody>
            {[...daily].reverse().map((day) => (
              <tr key={day.date} className="border-t border-slate-100">
                <td className="py-1">{formatDay(day.date)}</td>
                <td className="py-1 text-right">{day.visitors}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  )
}
