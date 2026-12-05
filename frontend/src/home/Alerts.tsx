import { useEffect, useState } from "react"

import { type AlertsState, initialAlertsState, iosBrowser, keyBytes, withTimeout } from "../lib/push.ts"
import InstallSteps from "./InstallSteps.tsx"

// Long enough for a slow phone, short enough that nobody stares at a disabled button.
const BROWSER_TIMEOUT_MS = 15_000

function detectPlatform() {
  const supportsPush = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window
  const ios =
    /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)
  return {
    supportsPush,
    ios,
    iosBrowser: ios ? iosBrowser(navigator.userAgent) : null,
    android: /Android/.test(navigator.userAgent),
    standalone:
      window.matchMedia("(display-mode: standalone)").matches ||
      (navigator as Navigator & { standalone?: boolean }).standalone === true,
    permission: supportsPush ? Notification.permission : null,
  }
}

function serviceWorker() {
  return withTimeout(navigator.serviceWorker.ready, BROWSER_TIMEOUT_MS)
}

async function post(path: string, body: unknown) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
  if (!response.ok) throw new Error(`Status ${response.status}`)
}

export default function Alerts() {
  const [platform] = useState(detectPlatform)
  const [state, setState] = useState<AlertsState>("checking")
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    const initial = initialAlertsState(platform)
    if (initial !== "checking") {
      setState(initial)
      return
    }
    serviceWorker()
      .then((registration) => registration.pushManager.getSubscription())
      .then((subscription) => setState(subscription ? "on" : "off"))
      .catch(() => setState("off"))
  }, [platform])

  async function turnOn() {
    setBusy(true)
    setError("")
    try {
      const permission = await Notification.requestPermission()
      if (permission !== "granted") {
        setState(permission === "denied" ? "blocked" : "off")
        return
      }
      const { public_key } = await (await fetch("/api/push/key")).json()
      const registration = await serviceWorker()
      const subscription = await withTimeout(
        registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(public_key) }),
        BROWSER_TIMEOUT_MS,
      )
      await post("/api/push/subscribe", subscription.toJSON())
      setState("on")
    } catch {
      setError("Alerts could not be turned on. Please try again.")
    } finally {
      setBusy(false)
    }
  }

  async function turnOff() {
    setBusy(true)
    setError("")
    try {
      const registration = await serviceWorker()
      const subscription = await registration.pushManager.getSubscription()
      if (subscription) {
        await post("/api/push/unsubscribe", { endpoint: subscription.endpoint })
        await subscription.unsubscribe()
      }
      setState("off")
    } catch {
      setError("Alerts could not be turned off. Please try again.")
    } finally {
      setBusy(false)
    }
  }

  if (state === "checking" || state === "hidden") return null

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm">
      <h2 className="font-semibold">Get alerts</h2>
      {state === "add-to-home-screen" && <InstallSteps browser={platform.iosBrowser ?? "safari"} />}
      {state === "open-in-safari" && (
        <p className="mt-1 text-sm text-slate-600">
          To get a notification when the ferry stops or starts again, open this page in Safari first. It's open inside
          another app, which can't add it to your Home Screen. Tap <span className="font-medium">⋯</span> or the menu
          and choose <span className="font-medium">Open in Safari</span> (or{" "}
          <span className="font-medium">Open in browser</span>), then follow the steps there.
        </p>
      )}
      {state === "open-in-browser" && (
        <p className="mt-1 text-sm text-slate-600">
          To get a notification when the ferry stops or starts again, open lahaveferry.ca in Chrome or your phone's
          browser and turn on alerts there. Browsers inside apps like Facebook can't show notifications.
        </p>
      )}
      {state === "blocked" && (
        <p className="mt-1 text-sm text-slate-600">
          Notifications are blocked for this site. To get alerts, allow notifications for lahaveferry.ca in your browser
          or phone settings, then reload this page.
        </p>
      )}
      {state === "off" && (
        <>
          <p className="mt-1 mb-3 text-sm text-slate-600">
            Get a notification when the ferry goes out of service or comes back.
          </p>
          <button
            type="button"
            onClick={turnOn}
            disabled={busy}
            className="rounded-xl bg-sky-700 px-4 py-2 font-semibold text-white hover:bg-sky-800 disabled:opacity-50"
          >
            Turn on alerts
          </button>
        </>
      )}
      {state === "on" && (
        <p className="mt-1 text-sm text-slate-600">
          Alerts are on. You'll get a notification when the ferry goes out of service or comes back.{" "}
          <button
            type="button"
            onClick={turnOff}
            disabled={busy}
            className="text-sky-700 underline disabled:opacity-50"
          >
            Turn off
          </button>
        </p>
      )}
      {error && <p className="mt-2 text-sm text-red-700">{error}</p>}
    </section>
  )
}
