# Generation 1 — Rastreador confiable programado en la PC

Goal: a free concert tracker run on a schedule from the developer's PC for Medellín and Bogotá that pulls real dates, venues and prices from more sources than today's three, merges duplicates, warns on Telegram about new concerts and broken sources, and publishes a dashboard on GitHub Pages.
Done-criteria: one scheduled Windows Task Scheduler run on the PC produces `data/events.json` with every event carrying a real date or an explicit `date_status`, one record per concert across ticket sites, a per-source health line, a Telegram alert only for truly new concerts, and a published dashboard; a week of runs is checked against a hand-made sample (phase 1.6).

## Phases

- 1.1 Python core and the three current sources | milestone: `python -m conciertos run --no-telegram` rebuilds the prototype's data from TuBoleta, Ticketmaster CO and La Tiquetera into `data/events.json` with a health line per source (0 results = FAIL), `pytest` is green on saved-page fixtures, and a manual GitHub Actions probe run shows which sources answer from the cloud | scope: port tracker.ps1 to a tested Python package; safe history; secrets from env/config; cloud probe workflow; fill the HOW_WE_WORK card | depends: — | status: open | phase-end: phase-ends/PhaseEnd_Phase1.1.md
- 1.2 Real data: dates, venues, prices, one record per concert | milestone: on a fresh run no event shows "Consultar fecha" without a `date_status` reason, Ticketmaster/La Tiquetera events carry their real venue, and the same concert sold on two sites appears once with both links (fixture test plus a count printed by the run) | scope: detail-page fetches, richer record (artist, venue, date, price, image, status sold-out/removed), cross-source merge, removed-event marking | depends: 1.1 | status: open | phase-end: phase-ends/PhaseEnd_Phase1.2.md
- 1.3 More sources, one at a time | milestone: each new source is a toggle in `sources.toml`, has a fixture test and a health line, and the run reports how many events it added that no other source had | scope: added Teatro Metropolitano, Plaza Mayor, El Corazón de Bogotá (ex Movistar Arena), Idartes; dropped Ticketmaster Discovery API (no CO), Alcaldía de Medellín, TuBoleta venue sub-sites, Pablo Tobón Uribe, Teatro Ateneo, Teatro Mayor (403 from the PC) | depends: 1.2 | status: open | phase-end: phase-ends/PhaseEnd_Phase1.3.md
- 1.4 Scheduled PC runs and alerts | milestone: a Windows Task Scheduler job on the developer's PC runs the tracker three times a day (08:00, 12:00, 20:00) plus 2 min after logon on its own, updates `data/`, sends Telegram alerts with the token from `Conciertos/config.json` or env, and Telegram warns when a source fails twice in a row or no run happened in 24 h; no workflow secrets; `probe.yml` kept as a manual tool | scope: scheduled job, run monitor and their docs | depends: 1.3 | status: open | phase-end: phase-ends/PhaseEnd_Phase1.4.md
- 1.5 Dashboard on GitHub Pages | milestone: the Pages site loads `data/events.json`, sorts by date, filters by city, source, venue and month, shows new / sold-out badges, and a page test opens it with sample data without script errors | scope: rewrite index.html as a static page (no build step), escaped rendering, auto-publish of `data/events.json` by the scheduled run (commit + push) on a public repo | depends: 1.4 | status: open | phase-end: phase-ends/PhaseEnd_Phase1.5.md
- 1.6 Validation week | milestone: seven days of scheduled PC runs compared with a hand-checked sample of 30 concerts: recall, wrong dates, duplicates and false alerts are counted in a short report the developer reads, and every defect found is fixed or listed for Generation 2 | scope: measurement and fixes only, no new features | depends: 1.5 | status: open | phase-end: phase-ends/PhaseEnd_Phase1.6.md

## Phase 1.1 outline (for judging the plan; the phase plan sets the tasks)

- Package `conciertos/` in Python: one module per source, a shared `Event` record, `run` command, `--no-telegram` and `--source` flags. Research: R0-001 (prototype shapes: tracker.ps1:103-109 Id, :124-275 scrapers, :28-58 Telegram, :315-324 output).
- Parsers tested against saved HTML pages in `tests/fixtures/`, so a test never hits the network.
- Health: a source with 0 results or an exception is FAIL and its previous events are kept, not deleted (fixes the prototype's "failed scrape makes old events reappear as new", R0-001 item 8).
- One data file `data/events.json` (replaces history.json + conciertos_detectados.json), `data.js` only if the old dashboard still needs it until 1.5.
- Telegram token read from env `TELEGRAM_BOT_TOKEN` first, then the gitignored `Conciertos/config.json`; message text HTML-escaped.
- Check whether latiquetera.com now redirects to ticketmaster.co (R0-002 reports the merger) and drop it as a separate source if so.
- `.github/workflows/probe.yml` (manual run only): fetches each source's listing page from GitHub's servers and prints the HTTP status and result count. The developer pushes and clicks Run; the answer decides 1.4's split between cloud and PC (R0-003). `review: yes`.
- Fill the HOW_WE_WORK card's build/run/test, paths and pins.

## Ordering rationale

- 1.1 first: everything later needs a tested core, and the cloud probe answers the biggest risk (cloud IPs blocked, R0-002, R0-003) before we build on it.
- 1.2 before 1.3: fix the record and the merge on three known sources before adding more; each added source then merges into a sound model instead of multiplying duplicates.
- 1.3 adds sources one at a time, each toggleable, so a broken or blocked source is isolated.
- 1.4 after 1.3: the probe from 1.1 and the source list from 1.3 set what the PC job runs; all sources run from the PC (R2: Ticketmaster CO 403 from Actions).
- 1.5 after 1.4: dashboard publishing is decided at 1.5 planning; until then the old index.html keeps working locally.
- 1.6 last: validation is its own phase and needs a week of real scheduled runs.

## Standing constraints

- Language: Python 3.12+ (ubuntu-latest has 3.12; local PC has 3.15). Libraries: `httpx`, `selectolax` (HTML), `pytest`; each further dependency needs the three-line justification. No Playwright unless a source cannot be read otherwise; it costs minutes per run (R0-003).
- Why Python, not PowerShell: PowerShell 7 also runs on the Linux runners (R0-003), so this is not forced; Python wins on HTML/JSON parsing libraries, `pytest` fixture tests, and on the developer's PC already having it. The prototype stays in `Conciertos/` untouched as the reference until 1.5 replaces it, then moves to `docs/retired/`.
- Data first from JSON/APIs, then embedded JSON (JSON-LD, `__NEXT_DATA__`), regex on HTML last. Every source has a fixture test and a health line; 0 results is FAIL, never silent.
- Be a polite visitor: at most a few runs a day, a delay between requests, an honest User-Agent with no personal data, respect robots.txt; never bypass a virtual queue or bot check (TuBoleta and Ticketmaster run queues, R0-002). A source that blocks us is dropped or moved to the PC run, not fought.
- Secrets: the Telegram token and any API key live only in env vars, the gitignored `Conciertos/config.json` (later `config.local.json`) and GitHub repo secrets; never in code, logs, commits, fixtures or chat.
- Free only: public GitHub repo (free Actions minutes and free Pages, R0-003), Telegram Bot API, free API keys. No paid service, proxy or server.
- The developer creates the GitHub repo, pushes, and adds the secrets; agents never push.
- Telegram: one message per new concert batch, at most ~1 message/second (R0-003).

## Key decisions (proposed for PROJECT_CONTEXT.md)

- Python package replaces tracker.ps1 (rejected: keep PowerShell; reason above).
- One `data/events.json`, keyed by a concert id built from normalized artist/title + city + date, with a list of ticket links per source (rejected: Id per source, which duplicates concerts; prototype Id ignores date, R0-001).
- Hosting: Windows Task Scheduler on the PC for all sources (rejected: GitHub Actions cron: Ticketmaster CO 403; self-hosted runner, unsafe on a public repo; Cloudflare Workers, also datacenter IPs and 10 ms CPU, R0-003).
- Sources not viable: Songkick and Bandsintown APIs (partner-only), Eticket (merged into Ticketmaster) (R0-002).

## Research

- R0-001 prototype survey: scrapers, record shape, Telegram, output, dashboard, fragilities.
- R0-002 concert sources for Medellín and Bogotá and their data paths.
- R0-003 free hosting limits, cloud-IP blocking evidence, Telegram limits, Python vs PowerShell on runners.
Per phase: 1.1 R0-001, R0-003; 1.2 R0-001, R0-002; 1.3 R0-002 (each source re-checked by its task); 1.4 R0-003; 1.5 R0-001 (index.html:58-201), R0-003 (Pages); 1.6 none yet.

## Developer decides

- Public repo. Free GitHub Pages needs a public repo; on a private repo Pages is not free and Actions gets about 2,000 minutes a month (R0-003). Public means anyone can see the code and the concert list, but not the Telegram token (it is a secret). Recommended: public.
- Ticketmaster Discovery API key (free, needs a developer account at developer.ticketmaster.com). Only worth it if it covers Colombia, which 1.3 tests first. Recommended: create it when 1.3 asks.

## Changes

<!-- - <date> claude|developer: <what> — <why> -->
