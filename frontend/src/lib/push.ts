// Pure helpers for the alerts card. The browser calls stay in home/Alerts.tsx.

export type AlertsState = "checking" | "hidden" | "add-to-home-screen" | "open-in-browser" | "blocked" | "off" | "on"

export type Platform = {
  supportsPush: boolean
  ios: boolean
  android: boolean
  standalone: boolean
  permission: NotificationPermission | null
}

/** What the card can show before asking the browser about an existing subscription.
 * "checking" means push works here and the subscription still has to be looked up. */
export function initialAlertsState(platform: Platform): AlertsState {
  if (!platform.supportsPush) {
    // iPhones only allow web notifications once the site is on the Home Screen. On
    // Android, regular browsers support them, but the browsers built into apps like
    // Facebook and Instagram do not.
    if (platform.ios && !platform.standalone) return "add-to-home-screen"
    if (platform.android) return "open-in-browser"
    return "hidden"
  }
  if (platform.permission === "denied") return "blocked"
  return "checking"
}

/** The server's key comes as URL-safe base64 without padding; the browser wants raw bytes. */
export function keyBytes(base64: string) {
  const padded = (base64 + "=".repeat((4 - (base64.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/")
  return Uint8Array.from(atob(padded), (c) => c.charCodeAt(0))
}

/** Rejects if the promise has not settled in time. Some browsers never settle service worker and
 * push calls, for example in private windows, and a button must not stay disabled forever. */
export function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Timed out after ${ms} ms`)), ms)
    promise.then(
      (value) => {
        clearTimeout(timer)
        resolve(value)
      },
      (error: unknown) => {
        clearTimeout(timer)
        reject(error instanceof Error ? error : new Error(String(error)))
      },
    )
  })
}
