// Shows LaHave Ferry alerts. It only handles push notifications: pages are not cached,
// so the site never shows an old status when offline.

self.addEventListener("install", () => self.skipWaiting())
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()))

self.addEventListener("push", (event) => {
  let message = { title: "LaHave Ferry", body: "", url: "/" }
  try {
    message = { ...message, ...event.data.json() }
  } catch {
    // Show the default text rather than nothing.
  }
  event.waitUntil(
    self.registration.showNotification(message.title, {
      body: message.body,
      icon: "/icon-192.png",
      // Android draws this in the status bar from its shape alone, so it must be transparent.
      badge: "/badge-96.png",
      // A new status replaces the last alert instead of piling up.
      tag: "ferry-status",
      renotify: true,
      data: { url: message.url },
    }),
  )
})

self.addEventListener("notificationclick", (event) => {
  event.notification.close()
  const url = new URL(event.notification.data?.url || "/", self.location.origin).href
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
      const open = windows.find((w) => new URL(w.url).origin === self.location.origin)
      return open ? open.focus() : self.clients.openWindow(url)
    }),
  )
})
