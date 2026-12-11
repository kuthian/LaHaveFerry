import type { ReactNode } from "react"

/** A grey placeholder bar. Pulses unless the visitor asked for reduced motion. */
export function Bone({ className = "" }: { className?: string }) {
  return <div className={`rounded-md bg-slate-200 motion-safe:animate-pulse ${className}`} />
}

/** A white card with placeholder lines, shaped like the cards on the page. */
export function BoneCard({ children, gap = "gap-2" }: { children: ReactNode; gap?: string }) {
  return <div className={`flex flex-col ${gap} rounded-2xl bg-white p-4 shadow-sm`}>{children}</div>
}

/** Wraps placeholders so screen readers hear "Loading" once instead of empty boxes. */
export function SkeletonGroup({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div role="status" aria-busy="true">
      <span className="sr-only">{label}</span>
      <div aria-hidden="true" className="flex flex-col gap-5">
        {children}
      </div>
    </div>
  )
}
