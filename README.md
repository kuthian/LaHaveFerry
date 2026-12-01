# LaHave Ferry

**Is the LaHave ferry running? Live status, push alerts when it stops and when it's back, and the next departures, on one fast page.**

[![CI](https://github.com/kuthian/LaHaveFerry/actions/workflows/ci.yml/badge.svg)](https://github.com/kuthian/LaHaveFerry/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Live at [lahaveferry.ca](https://lahaveferry.ca)**

<p>
  <img src="docs/status.jpg" alt="The page with the ferry in service, the alerts card, and the next departures" width="260">
  <img src="docs/out-of-service.jpg" alt="The page when 511 Nova Scotia lists the ferry as out of service, with the reason" width="260">
  <img src="docs/schedule.jpg" alt="The schedule, map and directions links, and the footer" width="260">
</p>

The LaHave ferry is a small cable ferry across the LaHave River in Lunenburg County, Nova Scotia. It runs every half hour, but it stops now and then for weather, repairs, or its yearly refit, and the detour is a 36 km drive. The province publishes each ferry's status on 511 Nova Scotia, alongside road and traffic information. This site turns that into one page that loads quickly on a phone, and sends an alert when the status changes.

## Features

- **Official status** from 511 Nova Scotia, checked every five minutes, with any reason 511 gives for a suspension. If 511 can't be reached for half an hour, the page says the status is unavailable instead of showing an old one.
- **Push alerts** when the ferry goes out of service or comes back, with no account and no app store. They work in Chrome, Edge, and Firefox, and on iPhone once the site is added to the Home Screen. The page explains what to do on an iPhone, or in a browser inside an app like Facebook.
- **Next departures** from each side, with countdowns that are hidden while the ferry is not running.
- **Schedule** and **map and directions links** for both landings.
- **Admin page** for posting a notice that outranks 511 (for example, a refit 511 hasn't listed yet), which also alerts subscribers, and for checking that the 511 check is working.
- **Installable** as a home screen app, with link previews, a sitemap, and text for search engines that don't run JavaScript.

<p><img src="docs/admin.jpg" alt="The admin page: the notice editor and the 511 check panel" width="640"></p>

## How it works

```
511 Nova Scotia ──(every 5 min)──▶ FastAPI app ──▶ data/*.json
                                       │  ▲
                 push service ◀────────┘  └──── React page: GET /api/status every minute
          (Google, Apple, Mozilla)
```

- A background task in the FastAPI app reads the LaHave entry on 511 Nova Scotia every five minutes, using the small map popup that 511's robots.txt allows. A restart waits for the next due check, so deploys don't add requests.
- When the status changes between two successful reads, the app sends a [Web Push](https://developer.mozilla.org/docs/Web/API/Push_API) notification to every subscribed browser, signed with a VAPID key the app makes on first run. It only sends to the known push services, so a fake subscription can't point the server at a private address.
- State lives in a few JSON files in `data/`: the last status, the notice, push subscriptions, and keys. Writes go through a lock and an atomic rename. There is no database and no user accounts; for alerts, the app keeps only each browser's push address and keys.
- The admin password is stored as a scrypt hash. Sessions are signed cookies (HttpOnly, SameSite=Strict) that a new password invalidates, and login attempts are rate limited.
- The React app is built with Vite and Tailwind CSS and served by FastAPI. Its pure logic (time formatting, departure filtering, alert state) lives in `frontend/src/lib/` and is unit tested without a browser.

## Project layout

```
app/
  main.py           Builds the FastAPI app and starts the 511 check
  routes/           HTTP routes: status, alerts, admin, and the built web app
  official.py       Reads and parses the status from 511 Nova Scotia
  push.py           Push subscriptions and sending alerts
  admin.py          Admin password, sessions, and the notice
  ferry.py          Timetable and landing locations
  ratelimit.py      Per-visitor cooldowns
  storage.py        JSON files in data/
frontend/
  src/home/         The public page, one component per card
  src/admin/        The admin page
  src/lib/          Pure helpers, with Vitest tests beside them
  public/           Service worker, icons, manifest, robots.txt, sitemap
tests/              pytest tests for the API, 511 parsing, alerts, and admin
deploy/             Example production setup: systemd unit, Caddy site, sudoers, deploy script
dev.sh              Runs the app locally with live reload
```

## Running it locally

You need Python 3.11 or later, [uv](https://docs.astral.sh/uv/), and Node.js 22 or later.

```bash
./dev.sh
```

Then open http://localhost:5173. The first run installs everything. The API runs on port 8008 and restarts when Python files change, and the page updates as you edit the frontend. Add `--host` to open it from a phone on the same network. Push alerts need HTTPS or `localhost`, so they won't work over a local network address.

The app checks 511 Nova Scotia when it starts and every five minutes after. Everything it saves goes in `data/` (set `LAHAVEFERRY_DATA_DIR` to use another folder). To try the admin page, set a password and open http://localhost:5173/admin:

```bash
.venv/bin/python -m app.admin set-password
```

## Development

```bash
# Python
.venv/bin/ruff check .          # lint
.venv/bin/ruff format .         # format
.venv/bin/python -m pytest      # tests

# Frontend (in frontend/)
npm run lint                    # Biome lint and format check
npm run format                  # apply Biome fixes and formatting
npm run typecheck
npm test                        # Vitest
```

The Python tests use a temporary data folder, a recorded push sender, and a copy of a real 511 popup, so they never touch the network. CI runs the linters and both test suites on every push and pull request.

## Deployment

lahaveferry.ca runs on a small Ubuntu server: uvicorn on `127.0.0.1` as a systemd service, behind [Caddy](https://caddyserver.com/) for HTTPS. On every push to `main` that passes CI, GitHub Actions connects over SSH with a key the server pins to `deploy/deploy.sh`, which pulls `main`, installs dependencies, builds the frontend, restarts the service, and checks that it answers. [`deploy/`](deploy/) has the systemd unit, Caddy site, sudoers rule, and that script as an example.

## Credits

- Ferry status from [511 Nova Scotia](https://511.novascotia.ca/list/pois/ferryterminals) (Nova Scotia Department of Public Works), reproduced for non-commercial use under its [terms](https://511.novascotia.ca/about/about). This site is not run by or affiliated with the Province of Nova Scotia.
- Schedule from the Nova Scotia Department of Public Works.

## Licence

[MIT](LICENSE) © 2026 Miguel Morales
