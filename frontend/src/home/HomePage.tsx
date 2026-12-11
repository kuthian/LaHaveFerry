import { useCallback, useEffect, useState } from "react"

import { REFRESH_MS } from "../config.ts"
import { isNotRunning } from "../lib/status.ts"
import type { FerryStatus } from "../types.ts"
import Alerts from "./Alerts.tsx"
import DepartureCard from "./DepartureCard.tsx"
import Directions from "./Directions.tsx"
import Footer from "./Footer.tsx"
import HomeSkeleton from "./HomeSkeleton.tsx"
import NoticeBanner from "./NoticeBanner.tsx"
import Schedule from "./Schedule.tsx"
import StatusCard from "./StatusCard.tsx"

export default function HomePage() {
  const [data, setData] = useState<FerryStatus | null>(null)
  const [error, setError] = useState("")
  const [now, setNow] = useState(() => new Date())

  const load = useCallback(async () => {
    try {
      const response = await fetch("/api/status")
      if (!response.ok) throw new Error(`Status ${response.status}`)
      setData(await response.json())
      setError("")
    } catch {
      setError("Could not reach the server. Showing the last information loaded.")
    }
  }, [])

  useEffect(() => {
    load()
    const refresh = setInterval(load, REFRESH_MS)
    const tick = setInterval(() => setNow(new Date()), 15 * 1000)
    const onVisible = () => {
      if (document.visibilityState === "visible") {
        setNow(new Date())
        load()
      }
    }
    document.addEventListener("visibilitychange", onVisible)
    return () => {
      clearInterval(refresh)
      clearInterval(tick)
      document.removeEventListener("visibilitychange", onVisible)
    }
  }, [load])

  const notRunning = data ? isNotRunning(data) : false

  return (
    <main className="min-h-screen bg-sky-50 text-slate-900">
      <div className="mx-auto flex max-w-xl flex-col gap-5 px-4 py-6">
        <header className="flex items-center gap-3">
          <img src="/icon.svg" alt="" width={44} height={44} className="size-11 shrink-0 rounded-xl" />
          <div>
            <h1 className="text-2xl font-bold">LaHave Ferry</h1>
            <p className="text-sm text-slate-600">LaHave ↔ Riverport (East LaHave) across the LaHave River</p>
          </div>
        </header>

        {error && (
          <p role="alert" className="rounded-lg bg-amber-100 px-4 py-3 text-sm text-amber-900">
            {error}
          </p>
        )}

        {!data ? (
          !error && <HomeSkeleton />
        ) : (
          <>
            {data.notice && !data.notice.closed && <NoticeBanner notice={data.notice} now={now} />}
            <StatusCard data={data} now={now} />
            <Alerts />

            {data.on_call && !notRunning && (
              <p className="rounded-2xl bg-indigo-100 px-4 py-3 text-sm text-indigo-900">
                From 11:00 p.m. to 5:30 a.m. the ferry runs on call. Phone{" "}
                <a className="font-semibold underline" href={`tel:${data.on_call_phone}`}>
                  {data.on_call_phone}
                </a>
                .
              </p>
            )}

            {!notRunning && (
              <section className="grid gap-3 sm:grid-cols-2">
                {data.terminals.map((terminal) => (
                  <DepartureCard key={terminal.id} terminal={terminal} now={now} />
                ))}
              </section>
            )}

            <Schedule terminals={data.terminals} phone={data.on_call_phone} />
            <Directions terminals={data.terminals} />
          </>
        )}

        <Footer sourceUrl={data?.official?.source_url} />
      </div>
    </main>
  )
}
