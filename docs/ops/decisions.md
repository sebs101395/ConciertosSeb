# Standing decisions
- La Tiquetera stays a source: 2026-11-27 its search URLs returned 200, no redirect to Ticketmaster (T4); recheck if it starts redirecting.
- Scheduling: Ticketmaster returns 403 from GitHub Actions (cloud probe 2026-11-27, `docs/ops/cloud-probe.md`), so scheduled runs go on the PC via Windows Task Scheduler for all sources (developer decision).
- The developer pushes; the `origin` remote is https://github.com/sebs101395/ConciertosSeb.git. Agents never push.
