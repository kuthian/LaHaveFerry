import { useEffect, useState } from "react"

import { type AlertsState, initialAlertsState, keyBytes, withTimeout } from "../lib/push.ts"

// Long enough for a slow phone, short enough that nobody stares at a disabled button.
const BROWSER_TIMEOUT_MS = 15_000

function detectPlatform() {
  const supportsPush = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window
  return {
    supportsPush,
    ios:
      /iPhone|iPad|iPod/.test(navigator.userAgent) ||
      (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1),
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

// Safari's Share button: a box with an arrow pointing up out of it. Decorative; the word "Share" is beside it.
function ShareIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      width="1.1em"
      height="1.1em"
      className="inline-block align-[-0.2em] text-sky-700"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M12 3v12" />
      <path d="M8 7l4-4 4 4" />
      <path d="M8 10H6.5A1.5 1.5 0 0 0 5 11.5v8A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5v-8a1.5 1.5 0 0 0-1.5-1.5H16" />
    </svg>
  )
}

export default function Alerts() {
  const [state, setState] = useState<AlertsState>("checking")
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    const initial = initialAlertsState(detectPlatform())
    if (initial !== "checking") {
      setState(initial)
      return
    }
    serviceWorker()
      .then((registration) => registration.pushManager.getSubscription())
      .then((subscription) => setState(subscription ? "on" : "off"))
      .catch(() => setState("off"))
  }, [])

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
      {state === "add-to-home-screen" && (
        <p className="mt-1 text-sm text-slate-600">
          To get a notification when the ferry stops or starts again, open lahaveferry.ca in Safari, tap{" "}
          <span className="font-medium">Share</span> <ShareIcon />, then{" "}
          <span className="font-medium">Add to Home Screen</span>. Open it from your Home Screen and turn on alerts.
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
