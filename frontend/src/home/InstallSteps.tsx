import type { IosBrowser } from "../lib/push.ts"

// Small icons that match what the person taps. Decorative: the words beside them say the same.
const iconProps = {
  viewBox: "0 0 24 24",
  width: "1.15em",
  height: "1.15em",
  className: "inline-block align-[-0.2em] text-sky-700",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
}

/** The Share button: a box with an arrow pointing up out of it. */
export function ShareIcon() {
  return (
    <svg {...iconProps} aria-hidden="true">
      <path d="M12 3v12" />
      <path d="M8 7l4-4 4 4" />
      <path d="M8 10H6.5A1.5 1.5 0 0 0 5 11.5v8A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5v-8a1.5 1.5 0 0 0-1.5-1.5H16" />
    </svg>
  )
}

/** The Add to Home Screen item: a rounded square with a plus. */
function AddIcon() {
  return (
    <svg {...iconProps} aria-hidden="true">
      <rect x="4" y="4" width="16" height="16" rx="4" />
      <path d="M12 8.5v7M8.5 12h7" />
    </svg>
  )
}

function Step({ n, children }: { n: number; children: React.ReactNode }) {
  return (
    <li className="flex gap-2.5">
      <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-sky-700 text-xs font-semibold text-white">
        {n}
      </span>
      <span>{children}</span>
    </li>
  )
}

const b = (text: string) => <span className="font-medium text-slate-900">{text}</span>

/** Where the Share button is in each iPhone browser. */
function shareStep(browser: IosBrowser) {
  if (browser === "chrome") {
    return (
      <>
        Tap {b("Share")} <ShareIcon /> at the right of the address bar.
      </>
    )
  }
  if (browser === "other") {
    return (
      <>
        Open your browser's menu ({b("⋯")} or {b("☰")}) and tap {b("Share")} <ShareIcon />.
      </>
    )
  }
  return (
    <>
      Tap {b("Share")} <ShareIcon /> in Safari's toolbar. If you don't see it, tap {b("⋯")} first.
    </>
  )
}

/** Steps for adding the site to an iPhone's Home Screen, which iPhones need before web alerts work. */
export default function InstallSteps({ browser }: { browser: IosBrowser }) {
  return (
    <>
      <p className="mt-1 text-sm text-slate-600">
        To get a notification when the ferry stops or starts again, add LaHave Ferry to your Home Screen:
      </p>
      <ol className="mt-3 flex flex-col gap-2 text-sm text-slate-600">
        <Step n={1}>{shareStep(browser)}</Step>
        <Step n={2}>
          Scroll down and tap {b("Add to Home Screen")} <AddIcon />.
        </Step>
        <Step n={3}>Tap {b("Add")}, then open LaHave Ferry from your Home Screen and turn on alerts here.</Step>
      </ol>
    </>
  )
}
