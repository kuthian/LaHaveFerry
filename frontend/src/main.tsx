import { StrictMode } from "react"
import { createRoot } from "react-dom/client"

import AdminPage from "./admin/AdminPage.tsx"
import HomePage from "./home/HomePage.tsx"
import "./index.css"

const isAdmin = window.location.pathname.replace(/\/+$/, "") === "/admin"

// The service worker shows push alerts. It does not cache pages.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {})
}

const root = document.getElementById("root")
if (!root) throw new Error("index.html has no #root element")
createRoot(root).render(<StrictMode>{isAdmin ? <AdminPage /> : <HomePage />}</StrictMode>)
