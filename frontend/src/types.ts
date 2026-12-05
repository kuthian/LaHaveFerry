// The shapes the API sends. They mirror the response models in app/routes/ and app/schemas.py.

export type Terminal = {
  id: string
  name: string
  minutes: number[]
  departures: string[]
  latitude: number
  longitude: number
}

export type Notice = {
  text: string
  closed: boolean
  until: string | null
  posted_at: string
}

export type Official = {
  status: string
  running: boolean
  source_updated_at: string | null
  details: Record<string, string>
  checked_at: string
  stale: boolean
  source_url: string
}

export type FerryStatus = {
  now: string
  on_call: boolean
  on_call_phone: string
  terminals: Terminal[]
  notice: Notice | null
  official: Official | null
}

export type Check = {
  last_attempt_at: string | null
  last_success_at: string | null
  error: string | null
  source_url: string
}

export type DayVisitors = { date: string; visitors: number }

export type Visitors = {
  today: number
  last_7_days: number
  last_30_days: number
  daily: DayVisitors[]
}

export type AdminData = {
  notice: Notice | null
  official: Official | null
  check: Check
  subscribers: number
  visitors: Visitors
}

export type Session = { signed_in: boolean; password_set: boolean }
