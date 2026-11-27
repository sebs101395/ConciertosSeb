# Phase 1.1 — Python core and the three current sources

Milestone: `python -m conciertos run --no-telegram` rebuilds the prototype's data from TuBoleta, Ticketmaster CO and La Tiquetera (or records why La Tiquetera is dropped) into `data/events.json` with a health line per source (0 results = FAIL), `pytest` is green on saved-page fixtures, and a manual GitHub Actions probe run shows which sources answer from the cloud.
Approved: 2026-11-27   Planner: claude-sonnet-5-5/medium   Plan-hash: d352f868d6223ab7a0e0c3e81d2a2ab66b94cf41a65ae4b50b6bf94b35d9a1c4

## Context
- Prototype: `Conciertos/tracker.ps1` (PowerShell, regex scrapers, Telegram, JSON out) + `Conciertos/index.html`. It is the reference; never edited in this phase (Gen plan standing constraint). `Conciertos/` is untracked in git today; `Conciertos/config.json` is gitignored and holds the Telegram token: never Read it whole, never print, log or commit it. Code reads it with `json.load` only.
- Target: package `conciertos/` at repo root, `python -m conciertos run [--no-telegram] [--source NAME]` and `python -m conciertos probe`; one module per source; one data file `data/events.json` (replaces `history.json` + `conciertos_detectados.json`). No `data.js`: the old dashboard keeps reading the prototype's own files until 1.5 replaces it.
- Python: local `PY` is 3.15; GitHub runners have 3.12. `requires-python >=3.12`, deps in a project venv `.venv/` (gitignored), exact pins in `requirements.txt`. Libraries: `httpx`, `selectolax`, `pytest` only (Gen plan standing constraint); anything more needs the three-line justification.
- Tests never touch the network: parsers run on saved pages in `tests/fixtures/`; HTTP and Telegram are tested with `httpx.MockTransport`.
- Polite visitor: honest User-Agent with no personal data (e.g. `conciertos-tracker/0.1 (+repo url)`), >= 2 s between requests to one host, timeout 20 s, respect robots.txt; never bypass a queue or bot check. A blocked source is reported FAIL, not fought.
- Scope: Medellín and Bogotá only. The developer is a beginner and pushes; agents never push.
- Repo visibility is still undecided; this phase assumes a public repo (Gen plan recommendation). The probe works the same on a private repo (it uses about 1 Actions minute).

## Rationale
- Order: scaffold and record first (T1), then each source alone with its fixture (T2-T4) so a broken site never blocks the others; the cloud probe (T5) comes right after the sources so its review stop (developer pushes and clicks Run) overlaps the remaining work instead of ending the phase.
- Store/health (T6) before Telegram (T7): "what is new" must be right before anything is sent; the prototype's bug (a failed source makes its events vanish, then reappear as new and alert again, R0-001 item 8) is fixed in the store, not in Telegram.
- Event id in 1.1: `id = sha1(f"{source}|{city}|{canonical_url}")[:16]`. The URL is the most stable per-source key (the prototype's title-only id breaks on retitles and ignores the date, R0-001). The cross-source concert id (artist + city + date) is phase 1.2's job, not this phase's.
- First run of the new tool (no `data/events.json`) sends no alerts, as the prototype did; `first_seen` is imported from `Conciertos/history.json` when an event's URL matches, so old concerts keep their first-seen date.
- No task is `effort: high`: every done-when is checked by a test or a printed count.
- Coder tier: no external coder is configured (`.claude/pa.json`), so all tasks use the default.

## Interfaces
Prototype (read directly by the planner, 2026-11-27; R0-001 covers the same file):
- Record, `Conciertos/tracker.ps1:154-163`: `{Id, Title, City, Venue, Date, Source, Url, FirstSeen}`; `Date` is a raw string or `"Consultar fecha"`; `FirstSeen` = `yyyy-MM-ddTHH:mm:ss` local time.
- Old id, `tracker.ps1:103-109`: `md5(lower("$source-$city-$title") with [^a-z0-9] removed)[:16]` hex upper. Replaced (see Rationale).
- TuBoleta, `tracker.ps1:128-175`: cities `Medellín`=`12030`, `Bogotá`=`12012`; GET `https://www.tuboleta.com/es/resultados-de-busqueda?ciudades={id}&categorias=26838`; card `a.content-link-container[href]`, title in `div.fs-8.fs-md-7.text-uppercase.fw-bold.mb-1 > span`, venue in `div.fs-8.fs-md-7.text-grey > span`, date `span.fs-7.fw-bold.d-block.d-md-none` within the card (prototype: first one within 1,200 chars), url prefixed `https://www.tuboleta.com`.
- Ticketmaster CO, `tracker.ps1:181-226`: GET `https://www.ticketmaster.co/page/CONCIERTOS`; item `div[role=listitem].grid_element > a[href]`, `h3.item_title` title, next `strong` date, next `span` city; href strips `../`, prefix `https://www.ticketmaster.co/`; city map: `Bogot|Cota|Chía` -> `Bogotá`, `Medell|Envigado|Poblado` -> `Medellín`, others dropped; venue = `"Ver en boletería ({rawCity})"`.
- La Tiquetera, `tracker.ps1:233-275`: GET `https://latiquetera.com/events/search?city={medellin|bogota}&category=1`; `div.item-box.*event*`, `h3.item-box-content-title`, `div.item-box-content-subtitle` date, `a.item-box-bottom-action[href]`; venue constant `"La Tiquetera"`. R0-002 reports La Tiquetera merged into Ticketmaster.
- Telegram, `tracker.ps1:28-58`: POST `https://api.telegram.org/bot{token}/sendMessage` JSON `{chat_id, text, parse_mode:"HTML", disable_web_page_preview:false}`, success = `ok:true`; config keys `telegram.enabled`, `telegram.bot_token`, `telegram.chat_id`; placeholder token contains `PEGA_AQUI`; 600 ms between messages (`:304`). Message fields `:292-302` are not escaped (bug).
- Output, `tracker.ps1:318-324`: writes `history.json`, `conciertos_detectados.json`, `data.js` (`window.CONCERT_DATA = …;`); `index.html:87` loads `./data.js`, `:100` fetches `./conciertos_detectados.json`.
New (this phase defines them; the expert of T1 may adjust names, then they bind T2-T9):
- `conciertos/model.py`: `@dataclass(frozen=True) class Event: id, source, city, title, venue, date_raw, url, first_seen, last_seen` (ISO 8601 with offset, America/Bogota).
- `conciertos/sources/<name>.py`: `NAME: str`; `def fetch(client: httpx.Client) -> dict[str, str]` (city -> html, polite); `def parse(html: str, city: str) -> list[Event]` (pure, no I/O, fixture-tested).
- `conciertos/store.py`: `data/events.json` = `{"version": 1, "updated": iso, "events": [Event...], "health": [{"source","status":"OK|FAIL","count","error"}]}`; sorted by `(source, city, id)`; written atomically (temp file + `os.replace`).
- Health line printed per source: `HEALTH <source> OK <n>` or `HEALTH <source> FAIL <n> <reason>`.

## Cookbook
- (none yet: the cookbook is empty; T2 banks the fixture-saving technique, T7 the token-redaction one, if they generalize)

## Research
- R0-001 prototype survey: scrapers, record shape, Telegram, output, fragilities (item 8: failed scrape resurrects events). Covers T1-T4, T6, T7.
- R0-002 sources for Medellín and Bogotá: La Tiquetera/Eticket merger into Ticketmaster, queues on TuBoleta and Ticketmaster. Covers T3, T4.
- R0-003 free hosting: Actions limits, cloud-IP blocking evidence, Telegram rate limit, Python on runners. Covers T5, T7.
- No new reports were commissioned for this draft: the prototype was read directly and the rest is covered above. T8 and T9 need no research.

## Developer decides
- Repo visibility (public or private). Not needed to finish this phase: the probe needs the repo to exist on GitHub, and it costs about 1 free Actions minute either way. Public is what makes Pages free in 1.5. Recommended: public, created before T5's review stop.

## Triage
- (none)

## Tasks
- T1 | done | title: package scaffold, Event record and CLI | done-when: `.venv/Scripts/python.exe -m conciertos run --help` lists `--no-telegram` and `--source`, and `.venv/Scripts/python.exe -m pytest` runs green with one smoke test | files: pyproject.toml, requirements.txt, conciertos/__init__.py, conciertos/__main__.py, conciertos/cli.py, conciertos/model.py, tests/test_smoke.py, .gitignore | verify: .venv/Scripts/python.exe -m pytest -q
  Research: R0-001. Create `.venv` from `PY`, install `httpx`, `selectolax`, `pytest`, pin exact versions in `requirements.txt`; add `.venv/` to `.gitignore`. If `selectolax` has no wheel for 3.15 and will not build, stop and return `question` with the pip error (fallback options: a 3.12/3.13 interpreter for the venv, or stdlib `html.parser`). Commit the prototype folder `Conciertos/` as the reference (every file except the gitignored `config.json`; confirm with `git check-ignore Conciertos/config.json` before staging), unchanged.
- T2 | done | title: TuBoleta source with saved-page fixtures | done-when: `parse()` on the saved Medellín and Bogotá pages returns the same titles as the prototype's regex on the same pages (count printed in the test) and every event has title, city, venue, url | files: conciertos/sources/tuboleta.py, tests/fixtures/tuboleta_*.html, tests/test_tuboleta.py | deps: T1 | verify: .venv/Scripts/python.exe -m pytest -q tests/test_tuboleta.py
  Research: R0-001 (selectors in Interfaces), R0-002 (TuBoleta runs a virtual queue: if the fetch returns a queue page, save it as a fixture too and make `parse` return 0 so health shows FAIL). Save each fixture once with a polite fetch; strip nothing but keep the file as fetched. Test the expected count against a number the test asserts (taken from the fixture), never `> 0` alone.
- T3 | done | title: Ticketmaster CO source with saved-page fixture | done-when: `parse()` on the saved CONCIERTOS page returns only Bogotá/Medellín events with the prototype's city mapping, count asserted in the test | files: conciertos/sources/ticketmaster.py, tests/fixtures/ticketmaster_*.html, tests/test_ticketmaster.py | deps: T1 | verify: .venv/Scripts/python.exe -m pytest -q tests/test_ticketmaster.py
  Research: R0-001, R0-002 (queue; possibly JSON embedded in the page: prefer it over HTML when present, per the standing constraint). Same fixture and count rules as T2.
- T4 | done | title: La Tiquetera: check the redirect, then port or drop | done-when: either `parse()` passes on saved Medellín/Bogotá fixtures with asserted counts, or the summary records the redirect evidence (status codes and final URL) and the source is absent from the run with a one-line reason in `conciertos/sources/__init__.py` | files: conciertos/sources/latiquetera.py, conciertos/sources/__init__.py, tests/test_latiquetera.py | deps: T1
  Research: R0-002 (merger into Ticketmaster). If the search URL now lands on ticketmaster.co, drop the source: its events are already in T3's page. Record the decision as `binding:` for the card.
- T5 | done | title: cloud probe workflow (manual run) | done-when: `.github/workflows/probe.yml` (trigger `workflow_dispatch` only) runs `python -m conciertos probe`, which prints per source the HTTP status, final URL host and parsed count and exits 0 even on FAIL; locally `.venv/Scripts/python.exe -m conciertos probe` prints those lines; the developer pushes, runs it once on GitHub, and the result is written to `docs/ops/cloud-probe.md` | files: .github/workflows/probe.yml, conciertos/cli.py, docs/ops/cloud-probe.md, docs/ops/INDEX.md | deps: T2, T3, T4 | review: yes
  Research: R0-003 (cloud-IP blocking evidence, ubuntu-latest Python 3.12). The workflow uses no secrets, writes no files, sends no Telegram, sets `permissions: contents: read`. At the review stop Claude gives the developer step-by-step push and Run instructions for a beginner (create repo, `git remote add`, `git push`, Actions tab, Run workflow) and the assumption that the repo is public; the developer pastes or describes the log, and the expert writes the table of source / local result / cloud result to `docs/ops/cloud-probe.md`.
- T6 | done | title: run, store and per-source health with safe history | done-when: tests show (a) a FAIL source (exception or 0 results) keeps its previous events and marks none of them new, (b) an event absent from one OK run keeps `first_seen` and is not new when it returns, (c) a first run (no data file) marks nothing new, (d) `first_seen` is imported from `Conciertos/history.json` on matching URL; and `.venv/Scripts/python.exe -m conciertos run --no-telegram` writes `data/events.json` and prints one `HEALTH` line per source | files: conciertos/store.py, conciertos/run.py, conciertos/cli.py, tests/test_store.py | deps: T2, T3, T4 | verify: .venv/Scripts/python.exe -m pytest -q
  Research: R0-001 item 8. Events of an OK source missing from its new results stay in the file with their `last_seen` unchanged (1.2 adds the removed status); do not delete them. `--source NAME` runs one source and leaves the others' events untouched. Exit code 0 when at least one source is OK, 1 when all FAIL. `data/events.json` is generated: tracked, never hand-edited.
- T7 | done | title: Telegram alerts with safe token handling | done-when: tests with `httpx.MockTransport` show one message per new event batch, HTML-escaped fields (a title with `<&>` arrives escaped), >= 1 s between sends, no send under `--no-telegram` or on a first run, and the token never appears in any printed line or exception text (test asserts on captured output); `python -m conciertos test-telegram` exists for the developer | files: conciertos/telegram.py, conciertos/cli.py, tests/test_telegram.py | deps: T6 | verify: .venv/Scripts/python.exe -m pytest -q tests/test_telegram.py
  Research: R0-001 (`tracker.ps1:28-58`, `:292-302`), R0-003 (Telegram rate limit). Token and chat id: env `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` first, then `Conciertos/config.json` keys `telegram.bot_token`, `telegram.chat_id`, `telegram.enabled`; a placeholder containing `PEGA_AQUI` counts as missing. httpx error text includes the URL, which holds the token: redact it before printing. No agent runs a real send; `test-telegram` is for the developer.
- T8 | done | title: live end-to-end run against the prototype | done-when: one live `.venv/Scripts/python.exe -m conciertos run --no-telegram` prints a `HEALTH` line per source and its per-source counts are compared, in the task summary, with a fresh prototype run's counts (`powershell -File Conciertos/tracker.ps1` writes only inside `Conciertos/`; take its counts from its console output), each difference explained | deps: T6, T7 | verify: .venv/Scripts/python.exe -m conciertos run --no-telegram
  No research needed beyond R0-001. Run the prototype with Telegram effectively off: copy nothing, but check `telegram.enabled` with a Python script that prints only that boolean; if it is true, skip the prototype run and compare with the committed `Conciertos/conciertos_detectados.json` counts instead (say so). A difference the new code causes is fixed here or returned as `blocked` with evidence.
- T9 | done | title: fill the HOW_WE_WORK card | done-when: `PY tools/card.py slice expert` shows no `TODO` in Build / run / test, Paths, Conventions or Environment pins, and each command written there was run once in this task | files: HOW_WE_WORK.md, docs/ops/INDEX.md | deps: T6, T7, T8
  No research needed. Build: create `.venv` and `pip install -r requirements.txt`; Run: `.venv/Scripts/python.exe -m conciertos run [--no-telegram]`; Test: `.venv/Scripts/python.exe -m pytest -q`, green = all pass, no network. Paths: data `data/events.json`; generated `data/events.json`; hand-edited `conciertos/`, `tests/`, `.github/workflows/`; oracles: `tests/fixtures/` saved pages and the prototype `Conciertos/`; secrets: `Conciertos/config.json` (gitignored, never read whole). Pins from `requirements.txt`. Remove the TODO rows in Tools and Skills or fill them; record the La Tiquetera decision from T4 and the probe result from T5 under Standing decisions.
- T10 | done | title: phase cleanup | done-when: what the project still needs from .run/1.1/ is in its proper place in the repo | deps: T1, T2, T3, T4, T5, T6, T7, T8, T9

## Risks
- `selectolax` may have no wheel for Python 3.15 on Windows; T1 stops with a `question` (fallbacks named there). The runner's 3.12 is unaffected.
- TuBoleta or Ticketmaster may serve a queue or bot-check page even from the PC (R0-002); then that source is FAIL and the milestone's "rebuilds the prototype's data" holds only for the sources that answer: the run must say so in its health lines, not hide it.
- Sites change their HTML: fixtures freeze today's markup, so a green test with a FAIL live run means the site changed; T8 catches that.
- The probe needs the developer to create the GitHub repo and push; until they do, T5 stays open and the phase cannot close.
- The cloud probe may show every source blocked from GitHub's servers (R0-003); that does not fail this phase, it moves those sources to the PC run in 1.4.

## Changes
- 2026-11-27 router: T1 next -> done
- 2026-11-27 router: T2 next -> done
- 2026-11-27 router: T3 next -> done
- 2026-11-27 router: T4 next -> done
- 2026-11-27 router: T5 next -> done
- 2026-11-27 router: T6 next -> done
- 2026-11-27 router: T7 next -> done
- 2026-11-27 router: T8 next -> done
- 2026-11-27 router: T9 next -> done
- 2026-11-27 router: T10 next -> done
