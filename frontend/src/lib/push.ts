// Pure helpers for the alerts card. The browser calls stay in home/Alerts.tsx.

export type AlertsState =
  | "checking"
  | "hidden"
  | "add-to-home-screen"
  | "open-in-safari"
  | "open-in-browser"
  | "blocked"
  | "off"
  | "on"

/** Which browser an iPhone or iPad visitor is using. Each one puts its Share button somewhere else. */
export type IosBrowser = "safari" | "chrome" | "other" | "in-app"

export type Platform = {
  supportsPush: boolean
  ios: boolean
  android: boolean
  standalone: boolean
  permission: NotificationPermission | null
  iosBrowser: IosBrowser | null
}

// Browsers built into other apps. They cannot add a page to the Home Screen.
const IN_APP = /FBAN|FBAV|FB_IAB|FBIOS|Instagram|LinkedInApp|Snapchat|TikTok|musical_ly|Line\/|GSA\/|Pinterest/

/** Tells iPhone browsers apart by their user agent. Since iOS 16.4, Chrome, Edge, and Firefox
 * can add a page to the Home Screen too; browsers inside other apps cannot. */
export function iosBrowser(userAgent: string): IosBrowser {
  if (IN_APP.test(userAgent)) return "in-app"
  if (/CriOS\//.test(userAgent)) return "chrome"
  if (/FxiOS\/|EdgiOS\/|OPiOS\/|DuckDuckGo\//.test(userAgent)) return "other"
  // Real Safari says "Version/… Safari/…"; an app's web view usually leaves those out.
  if (/Version\/[\d.]+.*Safari\//.test(userAgent)) return "safari"
  return "in-app"
}

/** What the card can show before asking the browser about an existing subscription.
 * "checking" means push works here and the subscription still has to be looked up. */
export function initialAlertsState(platform: Platform): AlertsState {
  if (!platform.supportsPush) {
    // iPhones only allow web notifications once the site is on the Home Screen. On
    // Android, regular browsers support them, but the browsers built into apps like
    // Facebook and Instagram do not.
    if (platform.ios && !platform.standalone) {
      return platform.iosBrowser === "in-app" ? "open-in-safari" : "add-to-home-screen"
    }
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
