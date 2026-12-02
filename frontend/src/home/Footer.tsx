import { AUTHOR_URL, SUPPORT_URL } from "../config.ts"

export default function Footer({ sourceUrl }: { sourceUrl: string | undefined }) {
  return (
    <footer className="text-xs text-slate-500">
      Ferry status from{" "}
      <a className="underline" href={sourceUrl ?? "https://511.novascotia.ca/"}>
        511 Nova Scotia
      </a>{" "}
      (Nova Scotia Department of Public Works), checked every 5 minutes. This site is not run by the province. Schedule
      from the Department of Public Works; it can change during refits or bad weather.
      <span className="mt-2 block">
        <a className="whitespace-nowrap underline" href={SUPPORT_URL} target="_blank" rel="noopener noreferrer">
          Support LaHaveFerry.ca
        </a>
        <span aria-hidden="true"> · </span>
        <a className="whitespace-nowrap underline" href={AUTHOR_URL} target="_blank" rel="noopener noreferrer">
          About the author
        </a>
      </span>
    </footer>
  )
}
