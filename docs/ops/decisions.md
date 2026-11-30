# Standing decisions
- La Tiquetera stays a source: 2026-11-27 its search URLs returned 200, no redirect to Ticketmaster (T4); recheck if it starts redirecting.
- Scheduling: Ticketmaster returns 403 from GitHub Actions (cloud probe 2026-11-27, `docs/ops/cloud-probe.md`), so scheduled runs go on the PC via Windows Task Scheduler for all sources (developer decision).
- `data/events.json` changes after every scheduled run; the scheduled program commits and pushes it to `main` at the end of each run (1.5, R30; off with `schedule.ps1 install -NoPublish`). Guide: `publishing.md`.
- Runtime state and logs live in `var/` (gitignored): `var/monitor.json`, `var/logs/run-YYYY-MM-DD.log` kept 30 days, the run lock (1.4).
- Pushes: the developer, and the scheduled program for `data/events.json` only; the `origin` remote is https://github.com/sebs101395/ConciertosSeb.git (public). Agents never push.
