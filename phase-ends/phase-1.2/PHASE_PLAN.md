# Phase 1.2 — Real data: dates, venues, prices, one record per concert
Milestone: on a fresh run from the PC no event shows "Consultar fecha" without a `date_status` reason, TuBoleta, Ticketmaster and La Tiquetera events carry their real venue (or a `venue_status` reason), and the same concert sold on two sites appears once with both links: a fixture test proves the merge and `conciertos run --no-telegram` prints parsed / stored / merged / removed counts and a per-source health line counted after de-duplication.
Approved: 2026-11-27   Planner: claude-sonnet-5-5/medium   Plan-hash: bfb7f52bec37e5595656768007d738af0d6fb4ff5fedd56540ba3624494f5993

## Context
- Generation 1, phase 1.2; depends on 1.1 (closed: `src/conciertos/` package, 3 sources, safe history, Telegram, 22 tests).
- All scheduled runs happen on the developer's PC (Windows Task Scheduler); no cloud run in this phase (`docs/ops/decisions.md`). Ticketmaster CO detail pages may still show "detectamos actividad sospechosa" (R1.1-003): a blocked page is a FAIL for that field, never fought.
- Today (R1.1-001): `Event` is a frozen dataclass of 9 str fields, no price/image/status; id = md5(`source-city-title`)[:16], copied in all three sources; `merge` de-duplicates by id, so same-title shows in one city collapse and distinct dates of one show would too; events are never deleted or marked removed; HEALTH counts are taken before de-duplication.
- Live 2026-11-27 (R1.1-002): HEALTH tuboleta 46, ticketmaster 48, latiquetera 10; 104 parsed, 80 stored. The 24-event gap is Ticketmaster rendering each card twice (24 exact (city,title,url) pairs), not same-title shows. 5 listing GETs per run.
- Detail pages (R1.1-003, rendered text view only, raw HTML unverified): TuBoleta `/es/eventos/<slug>` shows date "27 de noviembre de 2026", time, venue, city, price "base + fee"; listing cards repeat a "27 Nov Vie" slot that is not the event date. Ticketmaster `/event/<slug>` shows date and "venue, city"; prices are image-only. La Tiquetera `/event/<slug>` shows full date+time, venue, address, price tiers "base + fee"; no "Agotado" text seen. robots.txt of all three allows event detail paths.
- Detail fetching multiplies requests (about 100 events x 2 s = over 3 minutes). Design: fetch a detail page only for a link never detailed or detailed more than 7 days ago; the cached fields live in `data/events.json`.
- Open items from 1.1 folded in: (a) id scheme -> T3; (b) HEALTH after de-dup -> T3; (c) La Tiquetera polite delay -> T1; (d) TuBoleta real dates -> T4; (e) real venues -> T4/T5/T6; (f) real Telegram send -> T9.
- Developer: beginner; recommendations, not questions; agents never push; Medellín and Bogotá only.

## Rationale
- T1 (shared polite client) first: every detail fetch after it goes through one place that enforces UA, 20 s timeout and the 2 s gap per host, which closes item (c) for good instead of patching La Tiquetera alone.
- T2 (probe and fixtures) before parsers: R1.1-003 saw only rendered text, so whether the pages carry JSON-LD or plain HTML, and whether Ticketmaster blocks the PC, is unknown. Parsers are written against saved pages, never guesses.
- T3 (record v2) before source work: the new fields, id scheme and file version are the contract T4-T8 fill. The new per-link id is md5 of `source` + the event URL path (stable per listing, distinct per date), with the title-based id kept only as a fallback when a card has no URL. Migration keeps every `first_seen`.
- Merge (T7) after the parsers: it needs real dates and venues to match on. `effort: high` on T7: the match rule (normalized title + city + same date, venue as tie-break) trades false merges against missed ones, and no test can arbitrate the trade-off on live data; the fixture test only proves the rule as written.
- Status marking (T8) after merge, because "removed" is judged per concert, not per link.
- T9 touches Telegram last, when the record shape is final; the live send is the developer's check (review: yes).
- T10 is the milestone run on the PC with the developer looking at the counts.

## Interfaces
- `src/conciertos/model.py:6` `Event(id, source, city, title, venue, date_raw, url, first_seen, last_seen)`, frozen dataclass, all `str`, no defaults (R1.1-001).
- id helper (identical md5 of normalized `source-city-title`, 16 hex) at `sources/tuboleta.py:33`, `sources/ticketmaster.py:24`, `sources/latiquetera.py:27` -> moves to `model.py` (T3).
- `store.py:48` `merge(previous, results, now, legacy=None) -> (events, new)`; decision logic `:56-72`; de-dup overwrite `:63-68`. `store.py:75` `save(path, events, health, now)`; file keys `version, updated, events, health` (`store.py:78`).
- `run.py:14` `scrape(mod, client) -> (list|None, health)`; OK count `len(found)` at `run.py:24` (pre-dedupe); printed `run.py:47`. `run.py:32` `run(source, data, legacy, client) -> (int, list[Event])`; client created `run.py:40` and `cli.py:18-19`.
- Sources: `tuboleta.py:17` `fetch -> dict[str,str]` (2 s sleep `:21-22`), `:38` `parse(html, city)`, "Consultar fecha" `:56`; `ticketmaster.py:17` `fetch -> {"all": html}`, `:29` `parse(html, city)` (city unused), "Consultar fecha" `:54`; `latiquetera.py:17` `fetch` (no sleep), `:32` `parse`, "Consultar fecha" `:49`.
- Constants: UA "conciertos-tracker/0.1" at `tuboleta.py:14`, `ticketmaster.py:12`, `latiquetera.py:13`; `timeout=20` literal at `tuboleta.py:26`, `ticketmaster.py:19`, `latiquetera.py:21`.
- `telegram.py:43` `format_event` reads title, city, venue, date_raw, source, url; `:51` `build_messages`; `:66` `send`; `:90` `notify(new_events, client, config, sleep)`; `:101` `test_message`; `MAX_CHARS :17`, `MIN_GAP_S :18`.
- `cli.py:7` `build_parser`; subcommands `run [--no-telegram] [--source]`, `probe`, `test-telegram`.
- Tests: `tests/test_store.py:9` builds `Event` with 9 positional args (breaks on any field change: use keywords in T3); `httpx.MockTransport` at `tests/test_probe.py:15`, `tests/test_telegram.py:33`. Fixtures: `tuboleta_medellin.html`, `tuboleta_bogota.html`, `ticketmaster_conciertos.html`, `latiquetera_medellin.html`, `latiquetera_bogota.html`.

## Cookbook
- C0001 Redact URL-embedded secrets from httpx error text (T9).

## Research
- R0-001 prototype survey (venue/date handling in the prototype parsers).
- R0-002 source ranking, structured-data paths, anti-bot notes (queue pages, Ticketmaster "actividad sospechosa").
- R1.1-001 code interfaces of `src/conciertos/` for 1.2 (all `## Interfaces` lines).
- R1.1-002 digest of 1.1 summaries: live counts, collision cause, store/Telegram design, open items.
- R1.1-003 detail-page data paths of the three sites, URL patterns, robots.txt (rendered view only).

## Developer decides
- Ticketmaster detail pages blocked from the PC (only if T2 finds it): recommended answer, leave Ticketmaster venues and dates as listed with `venue_status: blocked` in 1.2 and get them from the free Ticketmaster Discovery API in 1.3, where it is already in scope (the developer would register a free key then). The alternative, pulling the API into 1.2, makes this phase bigger and needs the key now.

## Triage
- P1.1-1: drop -- its text is "nothing" and no file mentions it (R1.1-002); not a deferred piece of work.

## Tasks
- T1 | done | title: one polite HTTP client for every source | done-when: all three sources and the future detail fetches use one client helper that sets the honest UA, a 20 s timeout and at least 2 s between requests to the same host; La Tiquetera now waits between its two GETs; a MockTransport test with a fake clock proves the gap; pytest green | files: src/conciertos/http.py (new), sources/*.py, run.py, cli.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55
  note: research R1.1-001 (constants and client sites), R1.1-002 (item c). Keep `fetch` signatures; inject a sleep/clock for tests as telegram.notify does.
- T2 | done | title: probe detail pages and save them as fixtures | done-when: from the PC, through the T1 client, 2 event detail pages per source (one Medellín, one Bogotá where the source has one) are saved under tests/fixtures/<source>_detail_*.html; the summary states per source whether the date, venue, price, image and sold-out wording come from JSON-LD, embedded JSON or plain HTML, with the selector or key, and whether Ticketmaster served the "actividad sospechosa" page or a 403 | deps: T1 | coder: none | reads: T1
  note: research R1.1-003 (URL patterns, rendered fields), R0-002 (anti-bot). At most 6 detail GETs plus their listings. A one-time fetch, not a tool. If Ticketmaster is blocked, save the block page as a fixture too (it becomes the "blocked" test) and return `question` with the Developer decides item.
- T3 | done | title: record v2: new id scheme, richer fields, health after de-dup | done-when: model.py holds the id function (md5 of source + URL path, title fallback) and an Event with venue, date (ISO date or None), date_status, time, price_min, currency, image, status, detail_fetched and links; data/events.json gains version 2 and an old v1 file migrates keeping every first_seen; the run's HEALTH count is taken after de-duplication; the Ticketmaster double-rendered cards store once; tests updated to keyword Event construction; pytest green | deps: T1 | files: model.py, store.py, run.py, sources/*.py, tests/test_store.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55
  note: research R1.1-001 (model/store/run lines), R1.1-002 (collision cause: 24 duplicate Ticketmaster renders). date_status values are a closed set the summary lists (e.g. ok, not_on_page, blocked, parse_failed). Migration test runs on a small v1 sample built in the test, never on data/events.json.
- T4 | done | title: TuBoleta real dates, venue and price from event pages | done-when: TuBoleta events take date, time, venue and lowest price from their detail page (fetched only when never detailed or detailed over 7 days ago); the listing's repeated "27 Nov Vie" slot is never used as the date; a fixture test on the T2 pages passes; an event without a readable date carries a date_status reason; pytest green | deps: T2, T3 | files: sources/tuboleta.py, tests/test_tuboleta.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55 | reads: T2, T3
  note: research R1.1-003 (TuBoleta detail fields, price "base + fee": store base+fee as the price the buyer pays), R1.1-002 (queue 302 parses to [] and is FAIL).
- T5 | done | title: Ticketmaster real venue and date from event pages | done-when: Ticketmaster events take venue and date from the detail page when it is served, and carry venue_status/date_status `blocked` when the "actividad sospechosa" page or a 403 comes back, without failing the listing health; fixture tests for both cases pass; pytest green | deps: T2, T3 | files: sources/ticketmaster.py, tests/test_ticketmaster.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55 | reads: T2, T3
  note: research R1.1-003 (Ticketmaster `/event/<slug>`, prices image-only: price stays None), R0-002. Shape follows the developer's answer if T2 raised the Developer decides item.
- T6 | done | title: La Tiquetera real venue, date and price from event pages | done-when: La Tiquetera events take date, time, venue and lowest price from the detail page; the "Su ubicación" selector is never read as the city; fixture test on the T2 pages passes; pytest green | deps: T2, T3 | files: sources/latiquetera.py, tests/test_latiquetera.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55 | reads: T2, T3
  note: research R1.1-003 (La Tiquetera detail fields, "Finalizado" tiers are not sold-out).
- T7 | done | title: one record per concert across ticket sites | done-when: store merges links from different sources into one concert when normalized title, city and date match (venue as tie-break), keeps each link's source, url and price; a fixture test with the same concert on two sources yields one record with both links, and two dates of one tour stay two records; the run prints parsed / stored / merged counts; pytest green | deps: T4, T5, T6 | effort: high | files: model.py, store.py, run.py, tests/test_store.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55 | reads: T3, T4, T5, T6
  note: research R1.1-001 (merge at store.py:48), R1.1-002. "New" for Telegram means a new concert, not a new link to a known concert. The summary states the match rule in one paragraph for 1.6 to measure.
- T8 | done | title: mark removed, past and sold-out concerts | done-when: a concert whose every link is missing from an OK source run is marked removed (never deleted; a FAIL source changes nothing); a concert with a date before today is past; sold-out is set only from wording T2 found reliable; the run prints the removed count; tests cover a FAIL source not removing anything; pytest green | deps: T7 | files: store.py, run.py, tests/test_store.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55 | reads: T2, T7
  note: research R1.1-002 (events never deleted today; --source keeps others' health), R1.1-003 (sold-out wording weak).
- T9 | done | title: Telegram alert for the new record and a real send | done-when: the alert shows title, city, venue, real date (or its reason) and every link with its price; tests updated; the developer runs `.venv/Scripts/python.exe -m conciertos test-telegram` and confirms the message arrived on the phone | deps: T7 | review: yes | files: telegram.py, tests/test_telegram.py | verify: .venv/Scripts/python.exe -m pytest -q | coder: opus55 | reads: T7
  note: research R1.1-001 (telegram.py lines), R1.1-002 (message split, credentials order, item f). Cookbook C0001. Never read Conciertos/config.json.
- T10 | done | title: milestone run on the PC | done-when: `.venv/Scripts/python.exe -m conciertos run --no-telegram` on the PC prints health after de-dup and parsed / stored / merged / removed counts; a check script lists every event still "Consultar fecha" without a date_status and every generic venue without a venue_status, and both lists are empty; the developer sees the counts | deps: T8, T9 | review: yes | verify: bash tools/run.sh m12 -- .venv/Scripts/python.exe -m conciertos run --no-telegram | coder: none | reads: T3, T7, T8
  note: no report covers this task: it uses the run itself. data/events.json is generated: never hand-edit it; commit it only as the run wrote it.
- T11 | done | title: phase cleanup | done-when: what the project still needs from .run/1.2/ is in its proper place in the repo | deps: T10 | coder: none
  note: no report covers this task.

## Risks
- Detail pages may need JavaScript, so plain HTTP sees no date (R1.1-003 saw only a rendered view): T2 settles it; if so, the field carries `date_status: not_on_page` and the milestone still holds by its own wording.
- Ticketmaster may block detail pages from the PC as it does from the cloud: T5 records `blocked`; the Developer decides item covers the fix.
- TuBoleta's Secutix queue may answer detail GETs with a 302 queue page, turning the detail fetch into many FAILs: treated as `date_status: blocked`, retried next run.
- A loose match rule in T7 merges different concerts; a strict one misses duplicates. 1.6 measures it.
- Run time grows with detail fetches; the 7-day cache keeps a normal run to the new links only.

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
- 2026-11-27 router: T11 next -> done
