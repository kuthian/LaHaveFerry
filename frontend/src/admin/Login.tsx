import { type FormEvent, useState } from "react"

import type { Session } from "../types.ts"
import { api } from "./api.ts"

export default function Login({
  onSignedIn,
  onError,
}: {
  onSignedIn: (s: Session) => void
  onError: (message: string) => void
}) {
  const [password, setPassword] = useState("")
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      onSignedIn(await api<Session>("/login", { method: "POST", body: JSON.stringify({ password }) }))
    } catch (e) {
      onError(e instanceof Error ? e.message : "Could not sign in.")
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-3 rounded-2xl bg-white p-4 shadow-sm">
      <label className="flex flex-col gap-1 text-sm font-medium">
        Password
        <input
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 font-normal"
          required
        />
      </label>
      <button
        type="submit"
        disabled={busy}
        className="self-start rounded-lg bg-sky-700 px-4 py-2 font-semibold text-white disabled:opacity-50"
      >
        Sign in
      </button>
    </form>
  )
}
