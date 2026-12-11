import { useCallback, useEffect, useState } from "react"

import type { AdminData, Session } from "../types.ts"
import AdminSkeleton from "./AdminSkeleton.tsx"
import { ApiError, api } from "./api.ts"
import CheckPanel from "./CheckPanel.tsx"
import Login from "./Login.tsx"
import NoticeEditor from "./NoticeEditor.tsx"
import VisitorsPanel from "./VisitorsPanel.tsx"

// After a 401, keep knowing whether a password is set, but show the sign-in form.
const markSignedOut = (s: Session | null) => (s ? { ...s, signed_in: false } : s)

export default function AdminPage() {
  const [session, setSession] = useState<Session | null>(null)
  const [data, setData] = useState<AdminData | null>(null)
  const [error, setError] = useState("")

  const load = useCallback(async () => {
    try {
      setData(await api<AdminData>(""))
      setError("")
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) setSession(markSignedOut)
      else setError(e instanceof Error ? e.message : "Something went wrong.")
    }
  }, [])

  useEffect(() => {
    api<Session>("/session")
      .then((s) => {
        setSession(s)
        if (s.signed_in) load()
      })
      .catch(() => setError("Could not reach the server."))
  }, [load])

  async function run(action: () => Promise<AdminData>) {
    try {
      setData(await action())
      setError("")
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) setSession(markSignedOut)
      setError(e instanceof Error ? e.message : "Something went wrong.")
    }
  }

  async function logout() {
    setSession(await api<Session>("/logout", { method: "POST" }))
    setData(null)
  }

  return (
    <main className="min-h-screen bg-slate-100 text-slate-900">
      <div className="mx-auto flex max-w-3xl flex-col gap-5 px-4 py-6">
        <header className="flex items-baseline justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">LaHave Ferry admin</h1>
            <a href="/" className="text-sm text-sky-700 underline">
              Back to the public page
            </a>
          </div>
          {session?.signed_in && (
            <button type="button" onClick={logout} className="text-sm text-slate-600 underline">
              Sign out
            </button>
          )}
        </header>

        {error && (
          <p role="alert" className="rounded-lg bg-amber-100 px-4 py-3 text-sm text-amber-900">
            {error}
          </p>
        )}

        {!session ? (
          !error && <AdminSkeleton />
        ) : !session.password_set ? (
          <p className="rounded-2xl bg-white p-4 shadow-sm">
            No admin password is set. On the server, in the app folder, run{" "}
            <code className="rounded bg-slate-100 px-1">.venv/bin/python -m app.admin set-password</code>, then reload
            this page.
          </p>
        ) : !session.signed_in ? (
          <Login
            onSignedIn={(s) => {
              setSession(s)
              setError("")
              load()
            }}
            onError={setError}
          />
        ) : !data ? (
          !error && <AdminSkeleton />
        ) : (
          <>
            <NoticeEditor
              notice={data.notice}
              onSave={(body) => run(() => api("/notice", { method: "PUT", body: JSON.stringify(body) }))}
              onClear={() => run(() => api("/notice", { method: "DELETE" }))}
            />
            <VisitorsPanel visitors={data.visitors} />
            <CheckPanel data={data} onRefresh={load} />
          </>
        )}
      </div>
    </main>
  )
}
